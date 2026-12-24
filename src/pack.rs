//! The files inside the .exe, packed by tools/pack.py: the window's page (ui) and the Python that runs the macro (core).
//! Packed with the compression built into Windows.
use crate::util::*;
use sha2::{Digest, Sha256};
use std::{io, path::PathBuf, sync::OnceLock};
use windows::Win32::Storage::Compression::*;

static UI: &[u8] = include_bytes!("../pack/ui.bin");
static CORE: &[u8] = include_bytes!("../pack/core.bin");
const CORE_ID: &str = include_str!("../pack/core.id");

fn unpack(b: &[u8]) -> io::Result<Vec<u8>> {
    let e = |e: windows::core::Error| io::Error::other(e.to_string());
    unsafe {
        let mut h = DECOMPRESSOR_HANDLE::default();
        CreateDecompressor(COMPRESS_ALGORITHM_LZMS, None, &mut h).map_err(e)?;
        let size = u64::from_le_bytes(b[..8].try_into().unwrap()) as usize;
        let mut out = vec![0u8; size];
        let mut n = 0;
        let r = Decompress(h, Some(b[8..].as_ptr() as _), b.len() - 8, Some(out.as_mut_ptr() as _), size, Some(&mut n));
        let _ = CloseDecompressor(h);
        r.map_err(e)?;
        if n != size { return Err(io::Error::other("bad pack")) }
        Ok(out)
    }
}
/// [length of the list, the list: name, size, SHA-256][the files, one after another]
type Files = Vec<(String, String, std::ops::Range<usize>)>;
fn index(b: &[u8]) -> Files {
    let n = u32::from_le_bytes(b[..4].try_into().unwrap()) as usize;
    let l: J = serde_json::from_slice(&b[4..4 + n]).expect("pack");
    let mut at = 4 + n;
    l.as_array().unwrap().iter().map(|f| { let r = at..at + f[1].as_u64().unwrap() as usize; at = r.end; (text(&f[0]), text(&f[2]), r) }).collect()
}
pub fn ui(name: &str) -> &'static [u8] {
    static ALL: OnceLock<(Vec<u8>, Files)> = OnceLock::new();
    let (b, f) = ALL.get_or_init(|| { let b = unpack(UI).expect("the window's files"); let f = index(&b); (b, f) });
    f.iter().find(|x| x.0 == name).map_or(&[], |x| &b[x.2.clone()])
}
fn base() -> PathBuf { local().unwrap_or_else(here).join("HarvestMacro") }
fn sha(b: &[u8]) -> String { hex(&Sha256::digest(b)) }
/// The folder with the macro's Python: unpacked the first time, checked at every start.
pub fn core() -> io::Result<PathBuf> {
    if cfg!(debug_assertions) && !env("HARVEST_TEST_CORE").is_empty() { return Ok(env("HARVEST_TEST_CORE").into()) } // tests only: a pretend game
    let dir = base().join(format!("core-{}", CORE_ID.trim()));
    let good = |list: &J| list.as_array().is_some_and(|a| !a.is_empty() && a.iter().all(|f| std::fs::read(dir.join(text(&f[0]))).is_ok_and(|b| sha(&b) == text(&f[2]))));
    // the list of the files is in the program itself, so a changed file next to it is noticed
    static LIST: &str = include_str!("../pack/core.json");
    if good(&serde_json::from_str(LIST)?) { return Ok(dir) }
    let b = unpack(CORE)?;
    std::fs::create_dir_all(&dir)?;
    for (name, _, r) in index(&b) {
        let to = dir.join(&name);
        if std::fs::read(&to).is_ok_and(|x| x == b[r.clone()]) { continue }
        let tmp = dir.join(format!("{name}.{}", std::process::id())); // two copies may be starting at once
        std::fs::write(&tmp, &b[r])?;
        if let Err(e) = std::fs::rename(&tmp, &to) { let _ = std::fs::remove_file(&tmp); return Err(e) }
    }
    Ok(dir)
}
/// Removes the Python of older versions.
pub fn clean() {
    let keep = format!("core-{}", CORE_ID.trim());
    for f in std::fs::read_dir(base()).into_iter().flatten().flatten() {
        let n = f.file_name().to_string_lossy().into_owned();
        if n.starts_with("core-") && n != keep { let _ = std::fs::remove_dir_all(f.path()); } // one still in use stays until the next start
    }
}
