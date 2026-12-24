//! Updates come from the releases of the project on GitHub. A newer HarvestMacro.exe is downloaded next to this one, checked
//! against the release's SHA256SUMS.txt, started once with --check, and only then put in place of this file.
use crate::{net, say, util::*, VERSION};
use std::{io::Read, path::{Path, PathBuf}, sync::atomic::{AtomicU32, Ordering::Relaxed}, time::{Duration, Instant}};

pub const REPO: &str = "https://github.com/Yasaiek/HarvestMacro-RobRun";
const FILE: &str = "HarvestMacro.exe";
/// How much of the new version is downloaded, in %.
pub static PART: AtomicU32 = AtomicU32::new(0);

fn base() -> String {
    if cfg!(debug_assertions) { let u = env("HARVEST_UPDATE"); if !u.is_empty() { return u } } // tests only
    REPO.into()
}
fn fetch(url: &str, t: u64) -> Result<net::Resp, String> {
    let r = net::get(url, Duration::from_secs(t)).map_err(|e| e.to_string())?;
    let h = net::host_of(&r.url);
    if url.starts_with("https://github.com/") && h != "github.com" && !h.ends_with(".githubusercontent.com") { return Err(format!("unexpected download host {h}")) }
    if r.status != 200 { return Err(format!("HTTP {}", r.status)) }
    Ok(r)
}
/// The newest release, when it is newer than this program. The release's page names it without the limits of GitHub's API.
pub fn check() -> Result<Option<String>, String> {
    let r = net::ask("HEAD", &(base() + "/releases/latest"), &[], None, Duration::from_secs(15)).map_err(|e| e.to_string())?;
    let to = r.header("Location");
    let tag = to.rsplit_once("/tag/").map(|x| x.1).ok_or_else(|| format!("HTTP {}", r.status))?;
    let v = tag.trim_start_matches(['v', 'V']);
    if v.is_empty() || !v.bytes().all(|b| b.is_ascii_digit() || b == b'.') { return Err("bad version".into()) }
    Ok(newer(v, VERSION).then(|| v.to_string()))
}
fn beside(s: &str) -> PathBuf { exe().with_extension(s) }
/// Where the running file can go. Another copy of the program, still open, may be running from the first of these.
fn baks() -> impl Iterator<Item = PathBuf> { (1..10).map(|n| beside(&if n == 1 { "exe.bak".into() } else { format!("exe.{n}.bak") })) }
fn free(f: &Path) -> bool { !f.exists() || std::fs::remove_file(f).is_ok() }
/// Does this file start here by itself, and is it the version v?
fn works(f: &Path, v: &str) -> std::io::Result<bool> {
    let mut c = hidden(f).args(["--check", v]).current_dir(here()).spawn()?;
    let t = Instant::now();
    loop { match c.try_wait()? { Some(s) => return Ok(s.success()), None if t.elapsed().as_secs() > 90 => { let _ = (c.kill(), c.wait()); return Ok(false) } None => nap_ms(100) } }
}
pub fn install(v: &str) -> Result<(), String> {
    use sha2::{Digest, Sha256};
    let io = |e: std::io::Error| e.to_string();
    // another copy of the program has put it in already, this one only has to start again
    if works(&exe(), v).unwrap_or(false) { return Ok(()) }
    let at = format!("{}/releases/download/v{v}/", base());
    let mut r = fetch(&(at.clone() + FILE), 60)?;
    let size: u64 = r.header("Content-Length").parse().unwrap_or(0);
    let (mut data, mut b) = (vec![], vec![0u8; 131072]);
    loop {
        let n = r.read(&mut b).map_err(|_| say!("plik pobrał się tylko w części"))?;
        if n == 0 { break }
        data.extend_from_slice(&b[..n]);
        if data.len() > 200 << 20 { return Err("too big".into()) }
        if size > 0 { PART.store((data.len() as u64 * 100 / size).min(100) as u32, Relaxed) }
    }
    if size > 0 && data.len() as u64 != size { return Err(say!("plik pobrał się tylko w części")) }
    PART.store(100, Relaxed);
    let sums = String::from_utf8_lossy(&net::Resp::bytes(&mut fetch(&(at + "SHA256SUMS.txt"), 30)?, 65536).map_err(io)?).into_owned();
    let want = sums.lines().find(|l| l.trim().ends_with(FILE)).and_then(|l| l.split_whitespace().next()).unwrap_or("").to_lowercase();
    if want.len() != 64 || hex(&Sha256::digest(&data)) != want { return Err(say!("suma kontrolna się nie zgadza")) }
    let (me, new) = (exe(), beside("new.exe"));
    let done = (|| {
        std::fs::write(&new, &data).map_err(io)?;
        // until the new file has shown that it works, the old one stays where it is
        if !works(&new, v).map_err(io)? { return Err(say!("wersja w pliku się nie zgadza")) }
        // a running file cannot be overwritten or deleted, but it can be renamed
        let bak = baks().find(|f| free(f)).unwrap_or_else(|| beside("exe.bak"));
        std::fs::rename(&me, &bak).map_err(io)?;
        std::fs::rename(&new, &me).map_err(|e| { let _ = std::fs::rename(&bak, &me); e.to_string() })
    })();
    if done.is_err() { let _ = std::fs::remove_file(&new); }
    done
}
/// Removes what an update left behind, as soon as the old version has closed.
pub fn clean() {
    spawn(|| {
        for _ in 0..60 {
            if baks().chain([beside("new.exe")]).filter(|f| !free(f)).count() == 0 { return }
            nap_ms(3000);
        }
    })
}
