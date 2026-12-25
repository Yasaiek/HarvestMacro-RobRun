//! Harvest Macro. The window, settings, routes and updates are here, in Rust; the macro itself (reading the game's screen,
//! walking, harvesting) is core/macro.py, started as a process of its own (core.rs).
#![windows_subsystem = "windows"]
mod app;
mod core;
mod eyes;
mod net;
mod pack;
mod routes;
mod server;
mod text;
mod update;
mod usage;
mod util;
mod win;

use app::App;
use std::{process::Child, sync::{atomic::Ordering::Relaxed, Arc}, time::Instant};
use util::*;

pub const APP: &str = "HarvestMacro";
pub const VERSION: &str = env!("CARGO_PKG_VERSION");
/// The anonymous counter.
pub const STATS: &str = "https://orbek-stats.yasaiiek.workers.dev";

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let has = |a: &str| args.iter().any(|x| x == a);
    if has("--core") { std::process::exit(core::python(has("--check"))) }
    // an update asks: does this file work here, and which version is it
    if has("--check") { std::process::exit(if args.last().map(|v| v.trim_start_matches(['v', 'V'])) != Some(VERSION) { 3 } else if core::check() { 0 } else { 4 }) }
    exe();
    unsafe { let _ = windows::Win32::UI::HiDpi::SetProcessDpiAwarenessContext(windows::Win32::UI::HiDpi::DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2); }
    // left by the version before, which was packed in another way
    for k in std::env::vars().map(|v| v.0).filter(|k| k.starts_with("_PYI") || k.starts_with("PYINSTALLER")) { std::env::remove_var(k) }
    std::panic::set_hook(Box::new(|p| { use std::io::Write; if let Ok(mut f) = std::fs::OpenOptions::new().append(true).create(true).open(here().join("makro_harvest_log.txt")) { let _ = writeln!(f, "{} {p}\r", VERSION); } }));
    let only = if has("--demo") { None } else { match win::Only::new(std::env::var_os("HARVEST_OLD").is_some()) { None => return, o => o } };
    let app = App::new(has("--demo"));
    match server::start(&app) { Ok(url) => run(&app, &url, &args, only), Err(e) => win::message(&text::tr("Harvest Macro - błąd przy starcie"), &e.to_string()) }
}

/// The program's window: where the small one stands, its icon, its pin.
struct Window { icons: win::Icons, opened: Instant, icon_at: Option<Instant>, /// this many seconds after opening the small window is pinned once more
    repin: Vec<f64>, seen: Option<((i32, i32), Instant)>, looked: Instant }
impl Window {
    /// Remembers where the small window stands once the player has moved it and let go (half a second without a move).
    fn watch(&mut self, app: &App, last: bool) {
        if !last && self.looked.elapsed().as_millis() < 250 { return }
        self.looked = Instant::now();
        let (w, mini, icon) = { let s = app.st(); (s.top, s.mini(), s.iconic) };
        if !mini { return }
        let r = if icon { None } else { win::rect(w) };
        if r.is_some() && !last { // Windows or Edge can unpin it, most of all right after the start
            let age = self.opened.elapsed().as_secs_f64();
            let n = self.repin.len();
            self.repin.retain(|t| age < *t);
            if n != self.repin.len() || win::buried(w) { win::pin(w) }
        }
        if let Some(r) = r { if self.seen.is_none_or(|s| s.0 != (r.0, r.1)) { self.seen = Some(((r.0, r.1), Instant::now())) } }
        if let Some((p, t)) = self.seen { let mut s = app.st(); if (last || t.elapsed().as_millis() >= 500) && s.mini_pos() != Some(p) { s.cfg["mini_pos"] = json!([p.0, p.1]); s.save() } }
    }
    fn resize(&mut self, app: &App) {
        let (w, mini, pos) = { let s = app.st(); (s.top, s.mini(), s.mini_pos()) };
        self.seen = None;
        if !(mini && pos.is_some_and(|p| win::place_at(w, win::MINI, p))) { win::place(w, if mini { win::MINI } else { win::FULL }, mini) }
    }
}

fn run(app: &Arc<App>, url: &str, args: &[String], only: Option<win::Only>) {
    // the window of the old version, which this one replaces
    let mut old: isize = env("HARVEST_OLD").parse().unwrap_or(0);
    std::env::remove_var("HARVEST_OLD");
    let demo = {
        let mut s = app.st();
        s.log(text::tr("Gotowe. Wejdź do gry, stań przy stole 1 i wciśnij F8 (albo F5 = test trasy)."));
        s.demo
    };
    let show = env("HARVEST_NO_WINDOW").is_empty();
    let mut win_ = Window { icons: Default::default(), opened: Instant::now(), icon_at: None, repin: vec![3.0, 6.0], seen: None, looked: Instant::now() };
    if show {
        let (mini, pos) = { let s = app.st(); (s.mini(), s.mini_pos()) };
        let tab = !win::open(&format!("{url}{}", if old != 0 { "#up" } else { "" }), if mini { win::MINI } else { win::FULL }, pos.filter(|_| mini));
        app.st().tab = tab;
    } else if cfg!(debug_assertions) { let _ = std::fs::write(here().join("adres.txt"), url); } // tests only
    if !demo {
        for f in [App::core_loop as fn(&Arc<App>), |a| a.update(false, false), |a| a.stats(), App::hook_loop] { let a = app.clone(); spawn(move || f(&a)) }
        update::clean();
        spawn(pack::clean);
    }
    let mut child: Option<(Child, Instant)> = None;
    let mut sized = false;
    while !app.left() {
        app.step(child.is_some());
        if let Some((c, since)) = &mut child { // the new version closes this window as soon as it shows its own; if it fails, this one works on
            if let Ok(Some(code)) = c.try_wait() {
                let mut s = app.st();
                s.upd = ("", String::new());
                s.log(say!("BŁĄD: nie mogę uruchomić programu ponownie (%r). Zamknij go i otwórz jeszcze raz.", code));
                drop(s);
                child = None;
            } else if since.elapsed().as_secs() > 60 { break }
        }
        let top = app.st().top;
        if top == 0 && show && win_.opened.elapsed().as_secs() < 120 { let w = win::find(&app.mark); if w != 0 { app.st().top = w } }
        else if top != 0 {
            if !win::exists(top) { break } // the window closed: the end
            app.st().iconic = win::iconic(top);
            if !sized || std::mem::take(&mut app.st().resize) { sized = true; win_.resize(app) }
            if old != 0 && app.clients.load(Relaxed) > 0 { take_over(app, std::mem::take(&mut old), top) }
            if child.is_none() { win_.watch(app, false) }
            if win_.icon_at.is_none_or(|t| t.elapsed().as_secs() >= 2) { win_.icon_at = Some(Instant::now()); win_.icons.put(top) } // Edge puts its own in again when the page loads
        }
        let gone = *lock(&app.last_client);
        let alone = app.clients.load(Relaxed) == 0;
        let (tab, running) = { let s = app.st(); (s.tab, s.running) };
        if show && alone && gone.is_none() && !tab && win_.opened.elapsed().as_secs() > 20 { app.st().tab = true; win::shell(url); }
        if alone && gone.is_some_and(|t| t.elapsed().as_secs() > 20) && top == 0 && !running { break }
        if let Some(o) = only.as_ref().filter(|o| child.is_none() && o.asked()) { // the program was started once more
            if top != 0 { win::show(top) } else if tab { win::shell(url); }
            o.answer();
        }
        let go = { let mut s = app.st(); !s.running && std::mem::take(&mut s.restart) };
        if go {
            win_.watch(app, true);
            let mut c = std::process::Command::new(exe());
            c.args(args).current_dir(here());
            c.env("HARVEST_OLD", top.to_string()); // 0: no window of its own, but the new version still has to know it comes after this one
            match c.spawn() {
                Ok(_) if top == 0 => break,
                Ok(c) => child = Some((c, Instant::now())),
                Err(e) => { let mut s = app.st(); s.log(say!("BŁĄD: nie mogę uruchomić programu ponownie (%r). Zamknij go i otwórz jeszcze raz.", e)); s.upd = ("", String::new()) }
            }
        }
        nap_ms(25);
    }
    drop(only); // from now on a new copy can start
    if child.is_none() { win_.watch(app, true) } // a new version already runs and saves the settings itself
    app.leaving.store(true, Relaxed);
    app.core.quit();
    win::close(app.st().top);
    // the macro lets go of the keys before the program ends
    let t = Instant::now();
    while app.st().running && t.elapsed().as_secs() < 3 { nap_ms(20) }
    // and Discord hears that the program is closed
    while !demo && !app.dc_done.load(Relaxed) && t.elapsed().as_secs() < 5 { nap_ms(20) }
    nap_ms(150);
}
/// The new version stands exactly where the old one's window was, and only then closes it.
fn take_over(app: &App, old: isize, top: isize) {
    if !win::title(old).starts_with("Harvest Macro") || old == top { return }
    if win::iconic(old) { win::minimize(top) } else if let Some(r) = win::rect(old).filter(|_| !app.st().mini()) { win::shift(top, r.0, r.1) }
    win::close(old);
}
