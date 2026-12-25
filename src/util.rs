//! Small things the whole program uses: locks, JSON, files, text.
pub use serde_json::{json, Value as J};
use std::{os::windows::process::CommandExt, path::{Path, PathBuf}, process::Command, sync::{Mutex, MutexGuard}, time::{Duration, SystemTime, UNIX_EPOCH}};

pub fn lock<T: ?Sized>(m: &Mutex<T>) -> MutexGuard<'_, T> { m.lock().unwrap_or_else(|e| e.into_inner()) }
pub fn spawn(f: impl FnOnce() + Send + 'static) { let _ = std::thread::Builder::new().stack_size(512 << 10).spawn(f); }
pub fn nap_ms(ms: u64) { std::thread::sleep(Duration::from_millis(ms)) }
/// Seconds since 1970, with fractions.
pub fn now() -> f64 { SystemTime::now().duration_since(UNIX_EPOCH).map_or(0.0, |d| d.as_secs_f64()) }

// ---- JSON
pub fn text(v: &J) -> String { v.as_str().unwrap_or("").to_string() }
/// A number between lo and hi (true and false are not numbers).
pub fn is_num(v: &J, lo: f64, hi: f64) -> bool { v.as_f64().is_some_and(|n| lo <= n && n <= hi) }
pub fn is_int(v: &J) -> Option<i64> { v.as_i64() }
/// What Python calls true.
pub fn truthy(v: &J) -> bool { match v { J::Null => false, J::Bool(b) => *b, J::Number(n) => n.as_f64() != Some(0.0), J::String(s) => !s.is_empty(), J::Array(a) => !a.is_empty(), J::Object(o) => !o.is_empty() } }
pub fn read_value(p: &Path) -> Option<J> {
    let raw = std::fs::read_to_string(p).ok()?;
    serde_json::from_str(raw.trim_start_matches('\u{feff}')).ok()
}
/// Saves atomically: a crash mid-write never leaves a broken file.
pub fn write_atomic(p: &Path, data: &[u8]) -> std::io::Result<()> {
    let mut tmp = p.as_os_str().to_owned();
    tmp.push(".tmp");
    std::fs::write(&tmp, data)?;
    std::fs::rename(&tmp, p)
}

// ---- system
pub fn env(k: &str) -> String { std::env::var(k).unwrap_or_default() }
/// The program file, asked once at the start: an update renames the running file.
pub fn exe() -> PathBuf { static P: std::sync::OnceLock<PathBuf> = std::sync::OnceLock::new(); P.get_or_init(|| std::env::current_exe().unwrap_or_default()).clone() }
/// The program's folder: settings, routes and the log are next to the program.
pub fn here() -> PathBuf { exe().parent().map(Into::into).unwrap_or_default() }
/// %LOCALAPPDATA%
pub fn local() -> Option<PathBuf> { Some(env("LOCALAPPDATA")).filter(|s| !s.is_empty()).map(Into::into) }
/// A console program without its window.
pub fn hidden(exe: impl AsRef<std::ffi::OsStr>) -> Command { let mut c = Command::new(exe); c.creation_flags(0x0800_0000); c }
pub fn rand_hex(n: usize) -> String {
    use windows::Win32::Security::Cryptography::{BCryptGenRandom, BCRYPT_USE_SYSTEM_PREFERRED_RNG};
    let mut b = vec![0u8; n / 2 + 1];
    unsafe { let r = BCryptGenRandom(None, &mut b, BCRYPT_USE_SYSTEM_PREFERRED_RNG); assert!(r.is_ok(), "no random numbers from Windows"); }
    let mut s = hex(&b);
    s.truncate(n);
    s
}
pub fn hex(b: &[u8]) -> String { b.iter().map(|x| format!("{x:02x}")).collect() }

// ---- versions
pub fn ver_nums(v: &str) -> [u64; 3] {
    let mut out = [0; 3];
    for (o, p) in out.iter_mut().zip(v.trim().trim_start_matches('v').splitn(3, '.')) {
        *o = p.bytes().take_while(u8::is_ascii_digit).fold(0u64, |n, d| n.saturating_mul(10).saturating_add((d - b'0') as u64));
    }
    out
}
/// a > b
pub fn newer(a: &str, b: &str) -> bool { ver_nums(a) > ver_nums(b) }

// ---- secrets: only this Windows account on this PC can read them back
fn crypt(b: &[u8], seal: bool) -> Option<Vec<u8>> {
    use windows::Win32::{Foundation::{LocalFree, HLOCAL}, Security::Cryptography::*};
    let from = CRYPT_INTEGER_BLOB { cbData: b.len() as u32, pbData: b.as_ptr() as *mut u8 };
    let mut to = CRYPT_INTEGER_BLOB::default();
    unsafe {
        if seal { CryptProtectData(&from, None, None, None, None, CRYPTPROTECT_UI_FORBIDDEN, &mut to) } else { CryptUnprotectData(&from, None, None, None, None, CRYPTPROTECT_UI_FORBIDDEN, &mut to) }.ok()?;
        let out = std::slice::from_raw_parts(to.pbData, to.cbData as usize).to_vec();
        LocalFree(Some(HLOCAL(to.pbData as _)));
        Some(out)
    }
}
pub fn seal(s: &str) -> String { crypt(s.as_bytes(), true).map_or(String::new(), |b| hex(&b)) }
pub fn unseal(s: &str) -> String {
    let b: Option<Vec<u8>> = (0..s.len() / 2).map(|i| s.get(2 * i..2 * i + 2).and_then(|x| u8::from_str_radix(x, 16).ok())).collect();
    b.filter(|b| !b.is_empty()).and_then(|b| crypt(&b, false)).and_then(|b| String::from_utf8(b).ok()).unwrap_or_default()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn keeps_a_secret() { let s = seal("zażółć:123"); assert!(s.len() > 40 && !s.contains("123:")); assert_eq!(unseal(&s), "zażółć:123"); assert_eq!(unseal("00ff"), ""); assert_eq!(unseal("zła"), "") }
}
