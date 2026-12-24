//! The macro runs in Python, in a process of its own: this same program started with --core, which loads the Python unpacked
//! by pack.rs and hands it bridge.py. The two talk in lines of JSON.
use crate::{pack, util::*, win};
use std::{ffi::c_int, io::{BufRead, BufReader, Write}, os::windows::process::CommandExt, process::{Child, ChildStdin, Command, Stdio}, sync::Mutex};
use windows::{core::*, Win32::{Foundation::FreeLibrary, System::LibraryLoader::*}};

#[derive(Default)]
pub struct Core { to: Mutex<Option<ChildStdin>> }
impl Core {
    pub fn send(&self, v: J) {
        let mut b = v.to_string().into_bytes();
        b.push(b'\n');
        if let Some(s) = lock(&self.to).as_mut() { let _ = s.write_all(&b); }
    }
    pub fn alive(&self) -> bool { lock(&self.to).is_some() }
    /// Starts the macro's process; got is called with everything it says, and the function returns when it ends.
    pub fn run(&self, started: impl FnOnce(u32), mut got: impl FnMut(J)) -> std::io::Result<()> {
        let dir = pack::core()?;
        let mut c: Child = Command::new(running()).arg("--core").env("HARVEST_CORE", dir).env("HARVEST_HERE", here()).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).creation_flags(0x0800_0000).spawn()?;
        *lock(&self.to) = c.stdin.take();
        started(c.id());
        for l in BufReader::new(c.stdout.take().unwrap()).split(b'\n') { match l { Ok(l) => if let Ok(v) = serde_json::from_slice(&l) { got(v) }, Err(_) => break } }
        *lock(&self.to) = None;
        let _ = c.wait();
        Ok(())
    }
    /// Tells it to let go of the keys and end; closing the pipe means the same.
    pub fn quit(&self) { self.send(json!({"do": "quit"})); *lock(&self.to) = None }
}
/// The file this process was started from, also after an update gave it another name.
fn running() -> std::path::PathBuf {
    let mut b = vec![0u16; 32768];
    let n = unsafe { GetModuleFileNameW(None, &mut b) } as usize;
    let p = std::path::PathBuf::from(<std::ffi::OsString as std::os::windows::ffi::OsStringExt>::from_wide(&b[..n]));
    if p.is_file() { return p }
    let mut bak = exe().into_os_string();
    bak.push(".bak");
    let bak = std::path::PathBuf::from(bak);
    if bak.is_file() { bak } else { exe() }
}
/// Does the macro's Python work on this PC? (asked by an update before it puts the new version in)
pub fn check() -> bool {
    let Ok(dir) = pack::core() else { return false };
    hidden(running()).args(["--core", "--check"]).env("HARVEST_CORE", dir).env("HARVEST_HERE", here()).stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null()).status().is_ok_and(|s| s.success())
}
/// The macro's process.
pub fn python(check: bool) -> i32 {
    let dir = std::path::PathBuf::from(env("HARVEST_CORE"));
    // the macro finds the icons above the tables with this
    let eyes: extern "C" fn(*const u8, i32, i32, f32, f32, f32, *mut f32, i32) -> i32 = crate::eyes::harvest_icons;
    std::env::set_var("HARVEST_EYES", (eyes as usize).to_string());
    // libraries only from the unpacked folder and from Windows
    let t = std::thread::Builder::new().stack_size(4 << 20).spawn(move || unsafe {
        let _ = SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
        let d = win::wide(&dir);
        AddDllDirectory(PCWSTR(d.as_ptr()));
        let lib = win::wide(dir.join("python314.dll"));
        let Ok(m) = LoadLibraryExW(PCWSTR(lib.as_ptr()), None, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_DEFAULT_DIRS) else { return 4 };
        let Some(f) = GetProcAddress(m, s!("Py_Main")) else { let _ = FreeLibrary(m); return 5 };
        let main: extern "C" fn(c_int, *const *const u16) -> c_int = std::mem::transmute(f);
        let mut args = vec!["HarvestMacro", "-I", "-S", "-B", "-m", "bridge"];
        if check { args.push("--check") }
        let args: Vec<Vec<u16>> = args.into_iter().map(win::wide).collect();
        let mut p: Vec<*const u16> = args.iter().map(|a| a.as_ptr()).collect();
        p.push(std::ptr::null());
        main(args.len() as c_int, p.as_ptr())
    });
    t.ok().and_then(|t| t.join().ok()).unwrap_or(6)
}
