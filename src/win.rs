//! Windows: the program's own window (a page shown by Edge, Chrome or Brave), the game's window, keys.
use crate::{pack, util::*};
use std::{os::windows::ffi::OsStrExt, path::PathBuf, process::Command};
use windows::{core::*, Win32::{Foundation::*, Graphics::Gdi::*, System::{Power::*, Threading::*}, UI::{HiDpi::*, Input::KeyboardAndMouse::*, Shell::*, WindowsAndMessaging::*}}};

pub type Rect = (i32, i32, i32, i32); // x, y, width, height
pub const FULL: (i32, i32) = (1180, 860);
pub const MINI: (i32, i32) = (400, 470);
/// A window is kept as a number: the program shares it between threads.
pub fn h(n: isize) -> HWND { HWND(n as _) }
pub fn wide(s: impl AsRef<std::ffi::OsStr>) -> Vec<u16> { s.as_ref().encode_wide().chain([0]).collect() }

pub fn exists(w: isize) -> bool { unsafe { w != 0 && IsWindow(Some(h(w))).as_bool() } }
pub fn iconic(w: isize) -> bool { unsafe { w != 0 && IsIconic(h(w)).as_bool() } }
pub fn front() -> isize {
    if cfg!(debug_assertions) { if let Ok(n) = env("HARVEST_TEST_FRONT").parse() { return n } } // tests only: the pretend game
    unsafe { GetForegroundWindow().0 as isize }
}
pub fn pid_of(w: isize) -> u32 { let mut p = 0; if w != 0 { unsafe { GetWindowThreadProcessId(h(w), Some(&mut p)); } } p }
pub fn title(w: isize) -> String { let mut b = [0u16; 160]; let n = unsafe { GetWindowTextW(h(w), &mut b) }; String::from_utf16_lossy(&b[..n.max(0) as usize]) }
pub fn class(w: isize) -> String { let mut b = [0u16; 128]; let n = unsafe { GetClassNameW(h(w), &mut b) }; String::from_utf16_lossy(&b[..n.max(0) as usize]) }
pub fn screen() -> (i32, i32) { unsafe { (GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN)) } }
/// The inside of a window, in screen coordinates.
pub fn client(w: isize) -> Option<Rect> {
    if !exists(w) || iconic(w) { return None }
    let (mut r, mut p) = (RECT::default(), POINT::default());
    unsafe { GetClientRect(h(w), &mut r).ok()?; if !ClientToScreen(h(w), &mut p).as_bool() { return None } }
    Some((p.x, p.y, r.right - r.left, r.bottom - r.top))
}
pub fn rect(w: isize) -> Option<Rect> { let mut r = RECT::default(); if w == 0 { return None } unsafe { GetWindowRect(h(w), &mut r).ok()? } Some((r.left, r.top, r.right - r.left, r.bottom - r.top)) }
pub fn close(w: isize) { if w != 0 { unsafe { let _ = PostMessageW(Some(h(w)), WM_CLOSE, WPARAM(0), LPARAM(0)); } } }
fn dpi(w: isize) -> f64 { (unsafe { GetDpiForWindow(h(w)) } as f64 / 96.0).max(1.0) }
fn set_pos(w: isize, after: HWND, x: i32, y: i32, cx: i32, cy: i32, f: SET_WINDOW_POS_FLAGS) { unsafe { let _ = SetWindowPos(h(w), Some(after), x, y, cx, cy, f); } }
/// Moves a window without changing its size or order.
pub fn shift(w: isize, x: i32, y: i32) { set_pos(w, HWND_TOP, x, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE) }
pub fn minimize(w: isize) { unsafe { let _ = ShowWindow(h(w), SW_SHOWMINNOACTIVE); } }
/// Brings a window up, also from the taskbar.
pub fn show(w: isize) {
    unsafe {
        if iconic(w) { let _ = ShowWindowAsync(h(w), SW_RESTORE); }
        let _ = SetForegroundWindow(h(w));
    }
}
/// The work area (left, top, right, bottom) of the monitor this rectangle is on; None: no such monitor now.
pub fn work_area(x: i32, y: i32, w: i32, hh: i32) -> Option<Rect> {
    let r = RECT { left: x, top: y, right: x + w, bottom: y + hh };
    let mut i = MONITORINFO { cbSize: size_of::<MONITORINFO>() as u32, ..Default::default() };
    unsafe { let m = MonitorFromRect(&r, MONITOR_DEFAULTTONULL); if m.is_invalid() || !GetMonitorInfoW(m, &mut i).as_bool() { return None } }
    Some((i.rcWork.left, i.rcWork.top, i.rcWork.right, i.rcWork.bottom))
}
/// Finds the program's window by the mark in its title (the page removes it later).
pub fn find(mark: &str) -> isize {
    struct Hit<'a>(&'a str, isize);
    unsafe extern "system" fn each(w: HWND, l: LPARAM) -> BOOL {
        let hit = &mut *(l.0 as *mut Hit);
        if IsWindowVisible(w).as_bool() && title(w.0 as isize).contains(hit.0) { hit.1 = w.0 as isize; return false.into() }
        true.into()
    }
    let mut hit = Hit(mark, 0);
    unsafe { let _ = EnumWindows(Some(each), LPARAM(&mut hit as *mut _ as isize)); }
    hit.1
}
/// The small window where the player left it, whole on the screen. false: that place is gone (a monitor unplugged).
pub fn place_at(w: isize, size: (i32, i32), pos: (i32, i32)) -> bool {
    if rect(w).is_none() || iconic(w) { return false }
    for _ in 0..2 { // again when that monitor has another scale
        let k = dpi(w);
        let (ww, hh) = ((size.0 as f64 * k) as i32, (size.1 as f64 * k) as i32);
        let Some(a) = work_area(pos.0, pos.1, ww, hh) else { return false };
        set_pos(w, HWND_TOPMOST, a.0.max(pos.0.min(a.2 - ww)), a.1.max(pos.1.min(a.3 - hh)), ww, hh, SWP_NOACTIVATE);
        if dpi(w) == k { break }
    }
    true
}
/// Changes the size (in points of the page) and pins the window on top or lets it go. Never takes the focus.
pub fn place(w: isize, size: (i32, i32), mini: bool) {
    let Some(r) = rect(w).filter(|_| !iconic(w)) else { return };
    let k = dpi(w);
    let (mut ww, mut hh) = ((size.0 as f64 * k) as i32, (size.1 as f64 * k) as i32);
    let ((mut x, mut y), (sw, sh), bar) = ((r.0, r.1), screen(), (44.0 * k) as i32);
    if work_area(x, y, r.2, r.3).is_none() { (x, y) = ((sw - ww).div_euclid(2), (sh - hh).div_euclid(2)) } // off the screen: to the middle of the main monitor
    if (0..sw).contains(&(x + 40)) && (0..sh).contains(&(y + 40)) { // the main monitor: the whole window has to fit
        (ww, hh) = (ww.min(sw), hh.min(sh - bar));
        if mini { x += r.2 - ww } // the small one stays at the right edge
        (x, y) = (x.min(sw - ww).max(0), y.min(sh - bar - hh).max(0));
    }
    set_pos(w, if mini { HWND_TOPMOST } else { HWND_NOTOPMOST }, x, y, ww, hh, SWP_NOACTIVATE);
}
fn topmost(w: HWND) -> bool { unsafe { GetWindowLongW(w, GWL_EXSTYLE) as u32 & WS_EX_TOPMOST.0 != 0 } }
/// The small window is not on top: it lost its pin, or the active window (the game) lies above it.
pub fn buried(w: isize) -> bool {
    if !topmost(h(w)) { return true }
    let f = front();
    if f == 0 || f == w || topmost(h(f)) { return false }
    let mut x = h(w);
    for _ in 0..300 { match unsafe { GetWindow(x, GW_HWNDPREV) } { Ok(n) if n.0 as isize == f => return true, Ok(n) if !n.is_invalid() => x = n, _ => return false } }
    false
}
/// Pins again (lets go and pins), without moving it or taking the game's focus.
pub fn pin(w: isize) { for a in [HWND_NOTOPMOST, HWND_TOPMOST] { set_pos(w, a, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE) } }

/// Edge gives its window a 16 px icon, stretched on the taskbar. This puts in our own, sharp, in the size for this screen.
#[derive(Default)]
pub struct Icons(f64, [isize; 2]);
impl Icons {
    pub fn put(&mut self, w: isize) {
        let k = dpi(w);
        if self.0 != k {
            let make = |px: i32| {
                let n = [16, 20, 24, 32, 40, 48, 64].into_iter().find(|n| *n >= px).unwrap_or(64);
                unsafe { CreateIconFromResourceEx(pack::ui(&format!("icon-{n}.png")), true, 0x30000, px, px, LR_DEFAULTCOLOR).map_or(0, |i| i.0 as isize) }
            };
            *self = Icons(k, [make((16.0 * k).round_ties_even() as i32), make((32.0 * k).round_ties_even() as i32)]);
        }
        for (which, icon) in self.1.into_iter().enumerate() { // 0: small (the corner), 1: big (the taskbar)
            let mut now = 0usize;
            let ask = |m, l, now: &mut usize| unsafe { SendMessageTimeoutW(h(w), m, WPARAM(which), LPARAM(l), SMTO_ABORTIFHUNG, 100, Some(now)).0 != 0 };
            if icon != 0 && ask(WM_GETICON, 0, &mut now) && now as isize != icon { ask(WM_SETICON, icon, &mut now); }
        }
    }
}

/// The browser that shows the window.
fn browser() -> Option<PathBuf> {
    ["Microsoft\\Edge\\Application\\msedge.exe", "Google\\Chrome\\Application\\chrome.exe", "BraveSoftware\\Brave-Browser\\Application\\brave.exe"].into_iter()
        .flat_map(|p| ["ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"].map(|r| (env(r), p))).filter(|x| !x.0.is_empty()).map(|(r, p)| PathBuf::from(r).join(p)).find(|p| p.is_file())
}
/// Opens the page in a window of its own; false: there is no such browser, so it opened as an ordinary tab.
pub fn open(url: &str, size: (i32, i32), pos: Option<(i32, i32)>) -> bool {
    let Some(b) = browser() else { shell(url); return false };
    let mut prof = PathBuf::from(env("HARVEST_PROFILE"));
    if prof.as_os_str().is_empty() { prof = local().unwrap_or_else(here).join("HarvestMacro").join("okno") }
    if std::fs::create_dir_all(&prof).is_err() { prof = here().join("okno") }
    let mut dir = std::ffi::OsString::from("--user-data-dir=");
    dir.push(&prof);
    let mut c = Command::new(b);
    c.arg(format!("--app={url}")).arg(dir).arg(format!("--window-size={},{}", size.0, size.1));
    if let Some(p) = pos { c.arg(format!("--window-position={},{}", p.0, p.1)); }
    c.args(["--no-first-run", "--no-default-browser-check", "--disable-sync", "--disable-background-networking", "--disable-extensions", "--disable-background-mode",
        "--autoplay-policy=no-user-gesture-required", "--install-autogenerated-theme=16,17,24"]);
    if c.spawn().is_err() { shell(url); return false }
    true
}
/// Opens an address or a folder the way Windows does.
pub fn shell(what: impl AsRef<std::ffi::OsStr>) -> bool { let w = wide(what); unsafe { ShellExecuteW(None, w!("open"), PCWSTR(w.as_ptr()), None, None, SW_SHOWNORMAL).0 as isize > 32 } }
pub fn message(title: &str, body: &str) { let (t, b) = (wide(title), wide(body)); unsafe { MessageBoxW(None, PCWSTR(b.as_ptr()), PCWSTR(t.as_ptr()), MB_ICONERROR); } }

/// Switches to the game. Start was clicked in Edge's window, so Windows does not always allow it at once.
pub fn focus(w: isize, own: isize) -> bool {
    if front() == w { return true }
    unsafe {
        let _ = SetForegroundWindow(h(w));
        nap_ms(150);
        if front() != w && front() != 0 && front() == own { // only when our own window is on top
            let (me, other) = (GetCurrentThreadId(), GetWindowThreadProcessId(h(front()), None));
            if other != 0 && other != me {
                let _ = AttachThreadInput(me, other, true);
                let _ = SetForegroundWindow(h(w));
                let _ = AttachThreadInput(me, other, false);
            }
        }
    }
    for _ in 0..20 { if front() == w { nap_ms(600); return true } nap_ms(50) }
    false
}

/// One open copy per folder, because the settings and routes are there. The open copy holds two events: with the first one
/// a copy started later asks it to show its window, with the second one it answers.
pub struct Only { show: HANDLE, done: HANDLE }
impl Only {
    /// None: another copy is open and has shown its window. next: this is the new version, the old one is just closing.
    pub fn new(next: bool) -> Option<Only> {
        use sha2::{Digest, Sha256};
        let id = hex(&Sha256::digest(here().to_string_lossy().to_lowercase().as_bytes()));
        let event = |what: &str| unsafe {
            let n = wide(format!("Local\\HarvestMacro-{}-{what}", &id[..16]));
            let e = CreateEventW(None, false, false, PCWSTR(n.as_ptr())).unwrap_or_default();
            (e, GetLastError() == ERROR_ALREADY_EXISTS)
        };
        let ((show, open), (done, _)) = (event("show"), event("done"));
        let me = Only { show, done };
        if !open || next { return Some(me) }
        unsafe {
            let _ = AllowSetForegroundWindow(ASFW_ANY); // the player has just clicked this copy, so it may let the other one come up
            let _ = (ResetEvent(done), SetEvent(show));
            if WaitForSingleObject(done, 5000) == WAIT_OBJECT_0 { return None }
            let _ = ResetEvent(show); // it hangs, so this copy works instead
        }
        Some(me)
    }
    pub fn asked(&self) -> bool { unsafe { WaitForSingleObject(self.show, 0) == WAIT_OBJECT_0 } }
    pub fn answer(&self) { unsafe { let _ = SetEvent(self.done); } }
}
impl Drop for Only { fn drop(&mut self) { unsafe { let _ = (CloseHandle(self.show), CloseHandle(self.done)); } } }

/// While it lives, Windows does not put the PC to sleep or turn the screen off (the macro reads the screen).
pub struct Awake(pub bool);
impl Awake {
    pub fn new() -> Awake { Awake(unsafe { SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED) }.0 != 0) }
}
impl Drop for Awake { fn drop(&mut self) { if self.0 { unsafe { SetThreadExecutionState(ES_CONTINUOUS); } } } }

pub fn beep(freq: u32, ms: u32) { unsafe { let _ = windows::Win32::System::Diagnostics::Debug::Beep(freq, ms); } }

// ---- keys
pub fn vk(name: &str) -> i32 {
    let n = |s: &str| s.parse::<i32>().ok();
    match name {
        "INSERT" => 0x2d, "HOME" => 0x24, "END" => 0x23, "PGUP" => 0x21, "PGDN" => 0x22, "PAUSE" => 0x13, "SCROLL" => 0x91,
        _ => if let Some(i) = name.strip_prefix("NUM").and_then(n) { 0x60 + i } else if let Some(i) = name.strip_prefix('F').and_then(n) { 0x6f + i } else { 0 },
    }
}
pub fn down(vk: i32) -> bool { vk != 0 && unsafe { GetAsyncKeyState(vk) } as u16 & 0x8000 != 0 }
/// Lets go of the game's keys if something is still holding them (the macro's process ended in the middle of work).
pub fn release(letter: u8) {
    for v in [b'W', b'A', b'S', b'D', b'C', letter, 0x10, 0x11, 0x20] {
        if !down(v as i32) { continue }
        let scan = unsafe { MapVirtualKeyW(v as u32, MAPVK_VK_TO_VSC) } as u16;
        let i = INPUT { r#type: INPUT_KEYBOARD, Anonymous: INPUT_0 { ki: KEYBDINPUT { wVk: VIRTUAL_KEY(0), wScan: scan, dwFlags: KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, time: 0, dwExtraInfo: 0 } } };
        unsafe { SendInput(&[i], size_of::<INPUT>() as i32); }
    }
}
