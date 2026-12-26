//! The program: settings, routes, counters, what the page shows and what it may ask for.
mod discord;
use crate::{core::Core, pack, routes::{self, *}, say, text, text::tr, update, util::*, win, VERSION};
use std::{collections::VecDeque, fmt::Display, io::Write, path::PathBuf, sync::{atomic::{AtomicBool, AtomicI32, Ordering::*}, Arc, Mutex}, time::Instant};

const TOGGLES: [&str; 11] = ["hold", "auto", "auto_check", "swap", "swap_bag", "steps", "use_route", "wait_tables", "keep_awake", "auto_update", "stats"];
const NUMBERS: [(&str, f64, f64); 5] = [("z_every", 0.0, 60.0), ("speed", 0.6, 2.5), ("test_laps", 1.0, 10.0), ("turn_table2", -360.0, 360.0), ("turn_safe", -360.0, 360.0)];
/// (name in the settings, name in the macro, the key at first)
const HOTKEYS: [(&str, &str, &str); 7] = [("start", "KEY_START", "F8"), ("test", "KEY_TEST", "F5"), ("record", "KEY_RECORD", "F4"), ("finish", "KEY_FINISH", "F3"), ("calib", "KEY_CALIB", "F7"), ("diag", "KEY_DIAG", "F6"), ("quit", "KEY_QUIT", "F9")];
const GAME_KEYS: [(&str, &str, &str); 2] = [("interact", "KEY_INTERACT", "E"), ("periodic", "KEY_PERIODIC", "Z")];
/// The safe: how many slots T1, T2 and T3 have; a slot holds 10 bags of one kind.
const SAFE_SLOTS: [i64; 3] = [54, 108, 162];
const STACK: i64 = 10;
/// What a bag is worth: green, purple, gold.
const PRICE: [i64; 3] = [4000, 6000, 8000];
/// Minutes to grow with (fan, pump, lamp).
const GROW: [(&str, i64); 8] = [("000", 60), ("100", 54), ("010", 53), ("001", 48), ("110", 48), ("101", 44), ("011", 43), ("111", 40)];
// where the macro reads the game's screen (x, y, width, height at 1920x1080)
const PROMPT: [i32; 4] = [980, 596, 290, 190];
const COMPASS: [i32; 4] = [700, 51, 520, 18];
const BAG: [i32; 4] = [590, 135, 1295, 810];

fn settings_file() -> PathBuf { here().join("makro_harvest_ustawienia.json") }
fn log_file() -> PathBuf { here().join("makro_harvest_log.txt") }
fn old_route() -> PathBuf { here().join("makro_harvest_trasa.json") }
fn hotkey_ok(k: &str) -> bool { matches!(k, "INSERT" | "HOME" | "END" | "PGUP" | "PGDN" | "PAUSE" | "SCROLL") || k.strip_prefix('F').and_then(|n| n.parse().ok()).is_some_and(|n: u8| (1..=12).contains(&n) && k == format!("F{n}")) || k.strip_prefix("NUM").is_some_and(|n| n.len() == 1 && n.as_bytes()[0].is_ascii_digit()) }
fn game_key_ok(k: &str) -> bool { k.len() == 1 && k.bytes().all(|b| b.is_ascii_uppercase() || b.is_ascii_digit()) }
/// The keys from the settings; wrong or repeated ones: the usual keys stay.
fn keys_of(saved: &J, strict: bool) -> Option<Vec<(&'static str, String)>> {
    let mut out = vec![];
    for (acts, ok) in [(&HOTKEYS[..], hotkey_ok as fn(&str) -> bool), (&GAME_KEYS[..], game_key_ok)] {
        let got: Vec<(&str, String)> = acts.iter().map(|a| (a.0, saved[a.0].as_str().map_or(if strict { String::new() } else { a.2.into() }, |s| s.to_uppercase()))).collect();
        let good = got.iter().enumerate().all(|(i, k)| ok(&k.1) && !got[..i].iter().any(|x| x.1 == k.1));
        if good { out.extend(got) } else if strict { return None } else { out.extend(acts.iter().map(|a| (a.0, a.2.to_string()))) }
    }
    Some(out)
}

fn plants(v: &J) -> Option<[i64; 6]> { let a = v.as_array().filter(|a| a.len() == 6)?; let mut o = [0; 6]; for (o, v) in o.iter_mut().zip(a) { *o = v.as_i64().filter(|n| (-1..=2).contains(n))? } Some(o) }
/// How many plants of every kind a table has.
fn plant_counts(t: &J) -> [i64; 3] { let p = plants(&t["plants"]).unwrap_or_default(); [0, 1, 2].map(|k| p.iter().filter(|x| **x == k).count() as i64) }
/// A table: {"fan", "pump", "lamp": 0/1, "color": the most common kind, "plants": 6 places with a kind 0..2 or -1 = empty}.
fn table(all: &J, slot: &str) -> J {
    let t = &all[slot];
    let on = |k: &str| t.get(k).is_none_or(truthy) as i64;
    let color = t["color"].as_i64().filter(|c| (0..3).contains(c)).unwrap_or(0);
    let mut o = json!({"fan": on("fan"), "pump": on("pump"), "lamp": on("lamp"), "color": color, "plants": plants(&t["plants"]).unwrap_or([color; 6])});
    let n = plant_counts(&o);
    if n != [0; 3] { let m = *n.iter().max().unwrap(); o["color"] = json!(n.iter().position(|x| *x == m)) }
    o
}
fn three(v: &J) -> [i64; 3] { let mut o = [0; 3]; for (o, v) in o.iter_mut().zip(v.as_array().into_iter().flatten()) { *o = v.as_f64().unwrap_or(0.0) as i64 } o }
fn slots_used(c: [i64; 3]) -> i64 { c.iter().map(|n| (n + STACK - 1).div_euclid(STACK)).sum() }
/// Roughly how many bags were in this many slots, from the plants harvested; the last stack of a kind is half empty on average.
fn packages(slots: i64, bag: [i64; 3]) -> [i64; 3] {
    let kinds = bag.iter().filter(|n| **n != 0).count() as i64;
    if slots <= 0 || kinds == 0 { return [0; 3] }
    let (total, all) = (slots.max(slots * STACK - STACK / 2 * slots.min(kinds)), bag.iter().sum::<i64>() as f64);
    bag.map(|n| ((total * n) as f64 / all).round_ties_even() as i64)
}
fn round(v: f64, n: i32) -> f64 { let k = 10f64.powi(n); (v * k).round() / k }

/// What the macro said about itself last.
#[derive(Default)]
struct Macro { status: String, act: String, at: Option<(i64, bool, f64, f64, Instant)>, n: [i64; 3], recording: bool, stops: Vec<String>, last: Option<String>, c360: f64, comp: f64, way: usize }
/// The game's window: its size and how its picture lies on the screen (as at 1920x1080).
struct Game { w: i32, h: i32, k: f64, x: f64, y: f64 }
impl Game {
    fn of(r: win::Rect) -> Game { let (w, h) = (r.2 as f64, r.3 as f64); let k = (w / 1920.0).min(h / 1080.0); Game { w: r.2, h: r.3, k, x: r.0 as f64 + (w - 1920.0 * k) / 2.0, y: r.1 as f64 + (h - 1080.0 * k) / 2.0 } }
    fn wide(&self) -> bool { (self.w as f64 / self.h as f64 - 16.0 / 9.0).abs() < 0.02 }
}
type Seen = (Option<String>, Option<bool>, Option<bool>);

pub struct St {
    pub cfg: J, routes: Named, /// the route the macro walks
    route: Option<J>, m: Macro, pub running: bool, testing: bool, pub demo: bool,
    pub target: isize, locked: bool, /// the program's own window, and whether it is minimised
    pub top: isize, pub iconic: bool, pub tab: bool, game: Game,
    t0: Option<f64>, elapsed: i64, base: [i64; 3], packs: i64, money: i64, money_sure: bool, bag: [i64; 3],
    timers: serde_json::Map<String, J>, pub lines: VecDeque<(u64, String, &'static str)>, pub events: VecDeque<(u64, &'static str, J)>,
    pub rev: u64, keys: Vec<(&'static str, String)>, held: Vec<&'static str>, keys_open: bool,
    want: Option<(isize, bool)>, seen: Seen, news_from: Option<String>, pub upd: (&'static str, String), pub restart: bool, pub resize: bool,
    pub usage: J, rec: (Option<usize>, Option<char>, bool), core_pid: u32, dc: discord::Dc,
}
pub struct App {
    pub s: Mutex<St>, pub core: Core, pub mark: String, pub leaving: AtomicBool, pub clients: AtomicI32, pub last_client: Mutex<Option<Instant>>,
    stop: AtomicBool, done: AtomicBool, updating: Mutex<()>, /// the last messages to Discord are out
    pub dc_done: AtomicBool,
}

impl St {
    // ---- the log
    pub fn log(&mut self, msg: impl Display) {
        let l = format!("{} {msg}", clock());
        if let Ok(mut f) = std::fs::OpenOptions::new().append(true).create(true).open(log_file()) { let _ = f.write_all(format!("{l}\r\n").as_bytes()); }
        self.line(l);
    }
    fn line(&mut self, l: String) {
        let has = |w: &[&str]| w.iter().any(|w| l.contains(w));
        let kind = if has(&["STOP:", "STOP :", "BŁĄD", "BLAD", "ERROR"]) { "bad" } else if has(&["UWAGA", "WARNING", "ACHTUNG", "ATENCIÓN", "ATTENTION", "ATENÇÃO", "ВНИМАНИЕ", "УВАГА"]) { "warn" } else if has(&["OK"]) { "ok" } else { "" };
        if kind == "bad" { self.dc.why = l.split_once("] ").map_or(&*l, |x| x.1).trim_start_matches("STOP:").trim_start_matches("STOP :").trim().into() }
        self.lines.push_back((self.lines.back().map_or(1, |x| x.0 + 1), l, kind));
        while self.lines.len() > 300 { self.lines.pop_front(); }
    }
    fn event(&mut self, kind: &'static str, data: J) {
        self.events.push_back((self.events.back().map_or(1, |x| x.0 + 1), kind, data));
        while self.events.len() > 50 { self.events.pop_front(); }
    }

    // ---- settings
    pub fn save(&self) {
        let mut b = vec![];
        let mut w = serde_json::Serializer::with_formatter(&mut b, serde_json::ser::PrettyFormatter::with_indent(b" "));
        if serde::Serialize::serialize(&self.cfg, &mut w).is_ok() { let _ = write_atomic(&settings_file(), &b); }
    }
    fn is(&self, k: &str) -> bool { self.cfg.get(k).is_none_or(truthy) }
    fn number(&self, k: &str, or: f64) -> f64 { self.cfg[k].as_f64().unwrap_or(or) }
    pub fn mini(&self) -> bool { truthy(&self.cfg["mini"]) }
    fn key(&self, k: &str) -> &str { self.keys.iter().find(|x| x.0 == k).map_or("", |x| &x.1) }
    /// The settings the macro works with.
    fn for_core(&self) -> J {
        let mut s = json!({
            "HARVEST_MODE": if self.is("hold") { "hold" } else { "tap" }, "TURN_TABLE2": self.number("turn_table2", -174.0), "TURN_SAFE": self.number("turn_safe", -78.0),
            "SPEED": self.number("speed", 1.0), "TEST_LAPS": self.number("test_laps", 3.0).round_ties_even() as i64, "USE_ROUTE": self.is("use_route"), "KEEP_AWAKE": self.is("keep_awake"),
            "WAIT_TABLES": self.is("wait_tables"), "AUTO_CHECK": self.is("auto_check"), "SWAP": self.is("swap"), "SWAP_BAG": self.is("swap_bag"), "STEPS": self.is("steps"), "Z_EVERY_MIN": self.number("z_every", 3.0).max(0.0)});
        for a in HOTKEYS.iter().chain(&GAME_KEYS) { s[a.1] = json!(self.key(a.0)) }
        json!({"do": "cfg", "set": s, "c360": self.cfg["c360"].as_f64(), "comp": self.number("comp", 1.0).clamp(0.25, 4.0)})
    }

    // ---- routes
    fn route_index(&self, id: &str) -> Option<usize> { self.routes.iter().position(|r| r.0 == id) }
    fn route_name(r: &J) -> String { if truthy(&r["builtin"]) { text::tables(counts(r).0) } else { first(text(&r["name"]), "?") } }
    fn all_routes() -> Named {
        let mut out = builtin();
        let own: Named = list().into_iter().filter(|r| !out.iter().any(|b| b.1["stops"] == r.1["stops"])).collect(); // without copies of the ready ones
        out.extend(own);
        for r in &mut out { map(&mut r.1); }
        out
    }
    fn hidden(&self) -> Vec<String> { self.cfg["hidden_routes"].as_array().map_or(vec![], |a| a.iter().map(text).collect()) }
    fn visible(&self) -> Vec<String> { let h = self.hidden(); self.routes.iter().map(|r| r.0.clone()).filter(|r| !h.contains(r)).collect() }
    /// Reads the folder. The very first time it moves the one route of the oldest versions there (the old file stays).
    fn load_routes(&mut self) {
        let mut fallback = None;
        if !truthy(&self.cfg["routes_moved"]) {
            let mut moved = false;
            if let Some(mut r) = read(&old_route()) {
                r["name"] = json!(format!("{} - {}", tr("Moja trasa"), text::tables(counts(&r).0)));
                r["created"] = json!(1);
                if truthy(&self.cfg["c360"]) && !truthy(&r["c360"]) { r["c360"] = json!(round(self.number("c360", 0.0), 1)) }
                map(&mut r);
                match routes::save(&r, None) { Ok(f) => { self.cfg["route"] = json!(f); moved = true } Err(e) => { self.log(say!("UWAGA: nie mogę zapisać trasy: %s", e)); fallback = Some(r) } }
            }
            if moved || !old_route().exists() { self.cfg["routes_moved"] = json!(true) }
            self.save();
        }
        self.routes = St::all_routes();
        let names = self.visible();
        let now = text(&self.cfg["route"]);
        if !now.is_empty() && !names.contains(&now) { // a copy of a ready route was chosen
            let old = std::path::Path::new(&now).file_name().and_then(|f| read(&dir().join(f)));
            self.cfg["route"] = json!(old.and_then(|o| self.routes.iter().find(|r| names.contains(&r.0) && r.1["stops"] == o["stops"]).map(|r| r.0.clone())));
        }
        if !names.contains(&text(&self.cfg["route"])) { self.cfg["route"] = json!(names.first()) }
        self.route = fallback;
        self.apply_route();
    }
    fn apply_route(&mut self) {
        if let Some(i) = self.route_index(&text(&self.cfg["route"])) { self.route = Some(self.routes[i].1.clone()) } else if truthy(&self.cfg["routes_moved"]) { self.route = None }
    }
    fn stopped(&mut self, why: &str) -> bool { if self.running { self.log(tr(why)) } !self.running }
    fn can_change(&mut self) -> bool { self.stopped("Zatrzymaj makro (F8), zanim zmienisz trasę.") }
    /// What the automatic mode may use instead of checking: the tables from its last full lap, the boosts, how long ago each table was harvested.
    fn memo(&self) -> J {
        let all: Vec<&str> = SLOTS.iter().map(|s| s.0).collect();
        let set: Vec<&str> = all.iter().copied().filter(|s| self.cfg["tables"][*s].is_object()).collect();
        let boost: serde_json::Map<String, J> = set.iter().map(|s| { let t = table(&self.cfg["tables"], s); (s.to_string(), json!([t["fan"], t["pump"], t["lamp"]])) }).collect();
        let age: serde_json::Map<String, J> = all.iter().filter_map(|s| { let a = now() - self.timers.get(*s)?.as_f64()?; (0.0..3600.0).contains(&a).then(|| (s.to_string(), json!(a))) }).collect();
        let bare: Vec<&str> = set.iter().copied().filter(|s| plant_counts(&table(&self.cfg["tables"], s)) == [0; 3]).collect();
        json!({"known": self.cfg["auto_known"], "boost": boost, "age": age, "bare": bare})
    }
    /// The tables the automatic mode found last time (all of them until it has looked around).
    fn found(&self) -> Vec<String> {
        let from = if self.m.way == 0 && self.cfg["auto_known"].is_array() { "auto_known" } else { "auto_tables" }; // a lap stopped halfway does not count
        let v: Vec<String> = SLOTS.iter().map(|s| s.0.to_string()).filter(|s| self.cfg[from].as_array().is_some_and(|a| a.iter().any(|x| x == s))).collect();
        if v.is_empty() { SLOTS.iter().map(|s| s.0.to_string()).collect() } else { v }
    }
    /// The automatic mode walks the program's own routes: the one for this many tables.
    fn way(&self) -> usize { if self.m.way > 0 { self.m.way } else { let f = self.found(); SLOTS.iter().zip([1, 2, 3, 4, 5, 6]).filter(|(s, _)| f.iter().any(|x| x == s.0)).map(|(_, n)| n).max().unwrap_or(6) } }
    /// The tables on the chosen route.
    pub fn route_tables(&self) -> Vec<String> {
        if self.is("auto") { return self.found() }
        let Some(r) = self.route.as_ref().filter(|_| self.is("use_route")) else { return vec!["A1".into()] };
        let mut v: Vec<String> = r["map"].as_array().into_iter().flatten().map(|x| text(x)[..2].to_string()).collect();
        v.sort();
        v.dedup();
        v
    }

    // ---- for the page
    /// What changes seldom: texts, settings, routes.
    pub fn boot(&self, mark: &str) -> J {
        let hidden = self.hidden();
        let list: Vec<J> = self.routes.iter().map(|(id, r)| {
            let mut slots: Vec<String> = r["map"].as_array().into_iter().flatten().map(text).collect();
            if slots.is_empty() { slots = vec!["A1".into()] }
            let kinds: Vec<&str> = stops(r).iter().map(kind).collect();
            let mut left = slots[1..].iter().map(|s| &s[..2]);
            let one = &slots[0][..2];
            let keys: Vec<&str> = [one].into_iter().chain(kinds.iter().map(|k| match *k { "table" => left.next().unwrap_or(one), "safe" => "safe", _ => one })).collect();
            let (tables, safes) = counts(r);
            json!({"id": id, "name": St::route_name(r), "builtin": truthy(&r["builtin"]), "hidden": hidden.contains(id), "tables": tables, "safes": safes,
                "secs": stops(r).iter().map(|s| s["dur"].as_f64().unwrap_or(0.0)).sum::<f64>() as i64, "legs": path(&slots, &kinds), "keys": keys})
        }).collect();
        let news: J = serde_json::from_slice(pack::ui("news.json")).unwrap_or_default();
        let texts: J = serde_json::from_slice(pack::ui("texts.json")).unwrap_or_default();
        let mut words: serde_json::Map<String, J> = texts.as_array().into_iter().flatten().map(|k| { let k = text(k); let t = tr(&k); (k, json!(t)) }).collect();
        words.extend((1..31).map(|i| (format!("#t{i}"), json!(text::tables(i)))));
        let mut cfg: serde_json::Map<String, J> = TOGGLES.iter().map(|k| (k.to_string(), json!(self.is(k)))).collect();
        cfg.extend(NUMBERS.iter().map(|n| (n.0.to_string(), json!(self.number(n.0, 0.0)))));
        let keys = |f: &dyn Fn(&(&str, &str, &str)) -> String| -> J { J::Object(HOTKEYS.iter().chain(&GAME_KEYS).map(|a| (a.0.to_string(), json!(f(a)))).collect()) };
        json!({
            "rev": self.rev, "lang": text::lang(), "langs": text::LANGS, "version": VERSION, "mark": mark, "routes": list, "route": self.cfg["route"],
            "slots": J::Object(SLOTS.iter().map(|s| (s.0.to_string(), json!([s.1, s.2]))).collect()), "grow": J::Object(GROW.iter().map(|g| (g.0.to_string(), json!(g.1))).collect()),
            "tables": J::Object(SLOTS.iter().map(|s| (s.0.to_string(), table(&self.cfg["tables"], s.0))).collect()), "tier": self.cfg["safe"]["tier"],
            "found": self.found(), "way": self.way(), "caps": {"1": SAFE_SLOTS[0], "2": SAFE_SLOTS[1], "3": SAFE_SLOTS[2]}, "price": PRICE, "mini": self.mini(), "look": if self.cfg["look"].is_object() { self.cfg["look"].clone() } else { json!({}) },
            "cfg": cfg, "keys": keys(&|a| self.key(a.0).into()), "defkeys": keys(&|a| a.2.into()), "news": news.get(text::lang()).unwrap_or(&news["en"]), "from": self.news_from, "dc": self.dc_boot(), "text": words})
    }
    /// What changes while the macro works.
    pub fn state(&mut self) -> J {
        let run = self.running;
        let (st, inv, comp) = if self.want.is_some() { self.seen.clone() } else { (if run { self.m.last.clone() } else { None }, None, None) };
        let (tip, kind, step) = self.guide(run, st.as_deref(), comp);
        let m = &self.m;
        let at = m.at.map(|a| json!([a.0, a.1, if a.1 { json!(round(a.2 + a.4.elapsed().as_secs_f64(), 1)) } else { json!(0) }, round(a.3, 2)]));
        let route = if m.recording { tr("nagrywam...") } else if self.is("auto") { tr("niepotrzebna (tryb automatyczny)") } else if let Some(r) = &self.route { let (t, s) = counts(r); say!("nagrana: stołów %d, sejfów %d%s", t, s, if self.is("use_route") { String::new() } else { tr(" (wył.)") }) } else { tr("brak nagrania (wyliczana)") };
        let g = &self.game;
        let size = if self.target == 0 && !self.demo { tr("kliknij w grę") } else { format!("{} × {}{}", g.w, g.h, if g.wide() { String::new() } else { tr("  (nie 16:9)") }) };
        let yn = |v: Option<bool>, a: &str, b: &str| v.map_or("—".to_string(), |v| tr(if v { a } else { b }));
        let sees = match st.as_deref() { Some("grow_ready") => tr("Harvest gotowy"), Some("grow_wait") => tr("stół rośnie"), Some("single") => tr("sejf (jedna opcja)"), Some("dim") => tr("ramka przygaszona"), Some("none") => tr("brak ramki"), _ => "—".into() };
        let (safe, any) = (&self.cfg["safe"], |v: &J| three(v) != [0; 3]);
        let earned = self.number("earned", 0.0) as i64;
        json!({
            "rev": self.rev, "win": self.top != 0, "run": run, "rec": m.recording, "status": if run { m.status.clone() } else { tr("Zatrzymane") }, "act": if run { m.act.as_str() } else { "" },
            "at": at, "n": ([0, 1, 2].map(|i| m.n[i] - self.base[i])), "total": self.number("total", 0.0) as i64, "time": self.elapsed, "use": self.usage,
            "safe": safe["in"], "used": slots_used(three(&safe["in"])), "money": self.money, "dep": self.packs, "earned": earned,
            "upd": [json!(self.upd.0), json!(self.upd.1), json!(if self.upd.0 == "load" { update::PART.load(Relaxed) } else { 0 })],
            "sure": [truthy(&safe["sure"]) || !any(&safe["in"]), self.money_sure || self.money == 0, truthy(&self.cfg["earned_sure"]) || earned == 0],
            "timers": J::Object(self.timers.iter().map(|(k, v)| (k.clone(), json!(round(v.as_f64().unwrap_or(0.0), 1)))).collect()), "tip": tip, "kind": kind, "step": step,
            "warn": self.overlap(), "dc": self.dc_state(), "log": self.lines.back().map_or(0, |l| l.0), "ev": self.events.back().map_or(0, |l| l.0),
            "see": [sees, yn(inv, "otwarty", "zamknięty"), yn(comp, "widoczny", "nie widzę"), size, if m.c360 > 0.0 { tr("%.0f / obrót").replace("%.0f", &format!("{:.0}", m.c360)) } else { tr("zmierzę przy starcie") }, route]})
    }
    /// One sentence: what to do now. (text, "" / "hit" / "warn", step 1-3 or 0)
    fn guide(&mut self, run: bool, st: Option<&str>, comp: Option<bool>) -> (String, &'static str, i32) {
        let (table, safe) = (matches!(st, Some("grow_ready" | "grow_wait")), st == Some("single"));
        if self.m.recording {
            let kind = if table { Some('t') } else if safe { Some('s') } else { None };
            let key = Some(self.m.stops.len());
            if self.rec.0 != key { self.rec = (key, kind, false) } // a new leg: still standing in the old place
            if kind != self.rec.1 { self.rec.2 = true }
            let (record, moved) = (self.key("record"), self.rec.2);
            let count = |k: &str| self.m.stops.iter().filter(|s| *s == k).count();
            let nt = 1 + count("table");
            let (now, hit) = match kind {
                Some('s') if moved => (say!("Widzę SEJF. Puść klawisze i wciśnij %s, żeby go zapisać", record), "hit"),
                Some('t') if !self.m.stops.is_empty() => (say!("Widzę STÓŁ. Kolejny stół (nr %d)? Wciśnij %s. Wróciłeś do stołu 1? Wciśnij %s", nt + 1, record, self.key("finish")), "hit"),
                Some('t') if moved => (say!("Widzę STÓŁ nr %d. Puść klawisze i wciśnij %s, żeby go zapisać", nt + 1, record), "hit"),
                _ => (say!("Podejdź albo obróć się do następnego stołu lub sejfu i wyceluj w niego, aż pokaże się ramka. Wtedy %s", record), ""),
            };
            return (now + &say!("   (stołów: %d, sejfów: %d)", nt, count("safe")), hit, 0);
        }
        if run { return (String::new(), "", 0) }
        if self.target == 0 && !self.demo { return (tr("Kliknij w okno gry (makro zapamięta, które to okno)"), "", 1) }
        let g = &self.game;
        if !g.wide() { return (say!("Okno gry ma %d × %d (nie 16:9). Makro dopasuje obraz, ale jeśli nie widzi ramki albo kompasu, ustaw w grze proporcje 16:9 (np. 1280×720, 1920×1080, 2560×1440).", g.w, g.h), "warn", 0) }
        if comp == Some(false) { return (tr("Nie widzę kompasu u góry gry. Gra musi być widoczna na ekranie (okno albo bez ramki), nic nie może jej zasłaniać."), "warn", 0) }
        if safe { return (tr("Teraz celujesz w sejf - makro startuje spod stołu 1."), "warn", 0) }
        if table || self.demo { return (tr("Wciśnij F8 - makro zaczyna pracę (drugi raz F8 = stop)"), "", 3) }
        (tr("W grze stań przy stole 1 i wyceluj w stół, aż pokaże się ramka „Harvest”"), "", 2)
    }
    /// Does the small window cover a place the macro reads?
    fn overlap(&self) -> String {
        if self.top == 0 || !self.mini() || self.target == 0 || self.iconic { return String::new() }
        let Some(r) = win::rect(self.top) else { return String::new() };
        let g = &self.game;
        let at = |x: i32, y: i32| ((g.x + x as f64 * g.k).round_ties_even() as i32, (g.y + y as f64 * g.k).round_ties_even() as i32);
        for (name, [x, y, w, h]) in [("ramkę opcji", PROMPT), ("kompas", COMPASS), ("ekwipunek", BAG)] {
            let ((x1, y1), (x2, y2)) = (at(x, y), at(x + w, y + h));
            if r.0 < x2 && r.0 + r.2 > x1 && r.1 < y2 && r.1 + r.3 > y1 { return say!("To okienko zasłania %s w grze - przesuń je (np. w lewy dolny róg).", tr(name)) }
        }
        String::new()
    }

    // ---- what the macro reports
    /// A table was just harvested: the clock above it starts again.
    fn on_harvest(&mut self, at: Option<i64>, here: Option<String>) {
        self.cfg["total"] = json!(self.number("total", 0.0) as i64 + 1);
        let slot = here.filter(|s| is_slot(s)).or_else(|| self.route.as_ref().zip(at).and_then(|(r, at)| {
            let m: Vec<String> = r["map"].as_array()?.iter().map(|x| text(x)[..2].to_string()).collect();
            let mut left = m.iter().skip(1);
            let all: Vec<Option<&String>> = [m.first()].into_iter().chain(stops(r).iter().map(|s| match kind(s) { "table" => left.next(), "safe" => None, _ => m.first() })).collect();
            all.get(at as usize).copied().flatten().cloned()
        }));
        if let Some(s) = &slot {
            self.timers.insert(s.clone(), json!(now()));
            let n = plant_counts(&table(&self.cfg["tables"], s));
            for (b, n) in self.bag.iter_mut().zip(n) { *b += n }
        }
        self.keep_timers();
        self.tell_harvest();
        self.event("harvest", json!(slot));
    }
    /// The automatic mode looked at a table: what grows there and which boosts are on.
    fn on_table(&mut self, a: &J) {
        let Some(slot) = a["slot"].as_str().filter(|s| is_slot(s)) else { return };
        let mut t = table(&self.cfg["tables"], slot);
        if plants(&a["plants"]).is_some() { t["plants"] = a["plants"].clone() }
        if let Some(b) = a["boost"].as_array().filter(|b| b.len() == 3) { for (k, v) in ["fan", "pump", "lamp"].iter().zip(b) { t[*k] = json!(truthy(v) as i64) } }
        if !self.cfg["tables"].is_object() { self.cfg["tables"] = json!({}) }
        self.cfg["tables"][slot] = table(&json!({"x": t}), "x");
        self.save();
        self.rev += 1;
    }
    fn keep_timers(&mut self) { self.cfg["timers"] = J::Object(self.timers.clone()); self.save(); self.rev += 1 }
    /// This many slots went into the safe. read: what was read in the bag (plant, amount, price), the rest is worked out from
    /// what was harvested. inside: what is really in the safe (or null). tossed: cheaper stacks thrown out to make room (plant, amount).
    fn on_deposit(&mut self, a: &J) {
        let read: Vec<[i64; 3]> = a["read"].as_array().into_iter().flatten().map(three).collect();
        let seen = [0, 1, 2].map(|i| read.iter().filter(|t| t[0] == i).map(|t| t[1]).sum::<i64>());
        let rest = (a["slots"].as_i64().unwrap_or(0) - read.len() as i64).max(0);
        let mut bag = [0, 1, 2].map(|i| (self.bag[i] - seen[i]).max(0));
        if rest > 0 && bag == [0; 3] { bag = self.bag }
        if bag == [0; 3] { // nobody knows of what: as the tables on this route
            let on = if self.is("auto") { self.found() } else { self.route.as_ref().map_or(vec!["A1".to_string()], |r| { let mut v: Vec<String> = r["map"].as_array().into_iter().flatten().map(|x| text(x)[..2].to_string()).collect(); v.sort(); v.dedup(); v }) };
            for s in on { for (b, n) in bag.iter_mut().zip(plant_counts(&table(&self.cfg["tables"], &s))) { *b += n } }
        }
        let mut got = packages(rest, bag);
        let worth = got.iter().zip(PRICE).map(|(n, p)| n * p).sum::<i64>() + read.iter().map(|t| t[2]).sum::<i64>();
        let exact = !(rest > 0 && got != [0; 3]); // counted to the last one
        for (g, s) in got.iter_mut().zip(seen) { *g += s }
        let sum: i64 = got.iter().sum();
        let mut safe = self.cfg["safe"].clone();
        if let Some(t) = a["tier"].as_i64().filter(|t| matches!(t, 2 | 3) && safe["tier"] != json!(t)) { safe["tier"] = json!(t); self.rev += 1 } // the game itself says MEDIUM SAFE or LARGE SAFE
        let mut out = [0; 3];
        for [kind, n, _] in a["tossed"].as_array().into_iter().flatten().map(three) { if let Some(o) = out.get_mut(kind as usize) { *o += n } }
        let lost: i64 = out.iter().zip(PRICE).map(|(n, p)| n * p).sum();
        let one = self.is("auto") || self.route.as_ref().is_none_or(|r| counts(r).1 <= 1);
        let old = three(&safe["in"]);
        let inside = a["inside"].is_array().then(|| three(&a["inside"])).filter(|i| one && (0..3).all(|k| i[k] + out[k] >= seen[k]));
        if let Some(i) = inside { safe["in"] = json!(i); safe["sure"] = json!(true) }
        else if sum != 0 { safe["sure"] = json!(exact && (truthy(&safe["sure"]) || old == [0; 3])); safe["in"] = json!(([0, 1, 2].map(|i| (old[i] + got[i] - out[i]).max(0)))) }
        self.cfg["safe"] = safe;
        if sum != 0 {
            self.bag = [0; 3];
            let earned = self.number("earned", 0.0) as i64;
            self.cfg["earned_sure"] = json!(exact && (truthy(&self.cfg["earned_sure"]) || earned == 0));
            self.money_sure = exact && (self.money_sure || self.money == 0);
            self.money = (self.money + worth - lost).max(0);
            self.packs += sum;
            self.cfg["earned"] = json!((earned + worth - lost).max(0));
        }
        self.keep_timers();
        if sum != 0 { self.tell_deposit(); self.event("deposit", json!([sum, worth])) }
    }
}
fn clock() -> String { let t = unsafe { windows::Win32::System::SystemInformation::GetLocalTime() }; format!("[{:02}:{:02}:{:02}]", t.wHour, t.wMinute, t.wSecond) }

impl App {
    pub fn new(demo: bool) -> Arc<App> {
        let saved = read_value(&settings_file()).filter(J::is_object);
        text::set_lang(saved.as_ref().and_then(|s| text::known(s["lang"].as_str()?)).unwrap_or_else(text::of_windows));
        let mut cfg = json!({"hold": true, "turn_table2": -174.0, "test_laps": 3, "use_route": true, "keep_awake": true, "wait_tables": true, "z_every": 3.0, "turn_safe": -78.0, "speed": 1.0, "mini": false, "auto": false, "auto_check": true, "swap": false, "swap_bag": false, "steps": true,
            "c360": null, "lang": text::lang(), "auto_update": true, "stats": true, "route": null, "look": {}, "total": 0, "safe": {}, "earned": 0, "dc": {}});
        let mut news_from = None;
        if let Some(J::Object(s)) = saved {
            for (k, v) in s { if k != "use_table2" { cfg[k] = v } }
            let seen = first(text(&cfg["seen"]), "1.2.2"); // older versions did not write it down
            news_from = newer(VERSION, &seen).then_some(seen);
        } else if settings_file().exists() { let _ = std::fs::rename(settings_file(), here().join("makro_harvest_ustawienia.zepsute.json")); } // unreadable: kept aside, not overwritten
        if news_from.is_none() { cfg["seen"] = json!(VERSION) }
        let keys = keys_of(&cfg["keys"], false).unwrap();
        text::set_keys(HOTKEYS.iter().map(|a| (a.2.to_string(), keys.iter().find(|k| k.0 == a.0).unwrap().1.clone())).collect());
        let timers = cfg["timers"].as_object().map_or(Default::default(), |t| t.iter().filter(|(k, v)| is_slot(k) && is_num(v, 0.0, now() + 60.0)).map(|(k, v)| (k.clone(), v.clone())).collect());
        let s = &cfg["safe"];
        let inside: Vec<i64> = match s["in"].as_array() { Some(a) if a.len() == 3 => a.iter().map(|v| if is_num(v, 0.0, 1e6) { v.as_f64().unwrap() as i64 } else { 0 }).collect(), _ => vec![0; 3] };
        cfg["safe"] = json!({"tier": s["tier"].as_i64().filter(|t| (1..=3).contains(t)).unwrap_or(1), "sure": s["sure"] == json!(true), "in": inside});
        let size = if demo { (1920, 1080) } else { win::screen() };
        let c360 = cfg["c360"].as_f64().unwrap_or(0.0);
        let mut st = St {
            cfg, routes: vec![], route: None, m: Macro { c360, comp: 1.0, ..Default::default() }, running: false, testing: false, demo, target: 0, locked: false, top: 0, iconic: false, tab: false,
            game: Game::of((0, 0, size.0, size.1)), t0: None, elapsed: 0, base: [0; 3], packs: 0, money: 0, money_sure: true, bag: [0; 3], timers, lines: VecDeque::new(), events: VecDeque::new(), rev: 1, keys, held: vec![],
            keys_open: false, want: None, seen: (None, None, None), news_from, upd: ("", String::new()), restart: false, resize: false, usage: J::Null, rec: (None, None, false), core_pid: 0, dc: Default::default(),
        };
        st.load_routes();
        st.dc_load();
        Arc::new(App { s: Mutex::new(st), core: Core::default(), mark: rand_hex(8), leaving: AtomicBool::new(false), clients: AtomicI32::new(0), last_client: Mutex::new(None), stop: AtomicBool::new(false), done: AtomicBool::new(false), updating: Mutex::new(()), dc_done: AtomicBool::new(false) })
    }
    pub fn st(&self) -> std::sync::MutexGuard<'_, St> { lock(&self.s) }
    pub fn left(&self) -> bool { self.leaving.load(Relaxed) }

    // ---- the macro's process
    /// Keeps the macro's process running and listens to it.
    pub fn core_loop(self: &Arc<Self>) {
        let mut fails = 0;
        while !self.left() {
            let t = Instant::now();
            let r = self.core.run(|pid| { self.st().core_pid = pid; self.core_setup() }, |v| self.on_core(&v));
            if self.left() { return }
            fails = if t.elapsed().as_secs() > 60 { 1 } else { fails + 1 };
            let s = &mut *self.st();
            s.core_pid = 0;
            // the counters start again with the new process
            for i in 0..3 { s.base[i] -= s.m.n[i] }
            s.m = Macro { c360: s.m.c360, comp: s.m.comp, ..Default::default() };
            if s.running { win::release(s.key("interact").bytes().next().unwrap_or(b'E')) }
            if s.running || fails == 1 || fails == 5 { s.log(say!("BŁĄD: %r", match r { Err(e) => e.to_string(), Ok(()) => "proces makra się zamknął".into() })) }
            self.done.store(true, Relaxed);
            if fails >= 5 { return }
            nap_ms(500);
        }
    }
    /// Everything a fresh process has to know. Called without the lock.
    fn core_setup(&self) {
        let (cfg, route, target) = { let s = self.st(); (s.for_core(), s.route.clone(), s.target) };
        self.send_cfg(cfg, true);
        self.core.send(json!({"do": "route", "route": route}));
        if target != 0 { self.core.send(json!({"do": "window", "hwnd": target})) }
        let mut s = self.st();
        s.want = None;
    }
    fn send_cfg(&self, mut cfg: J, words: bool) {
        if words { let (t, k) = text::for_core(); cfg["lang"] = json!(text::lang()); cfg["texts"] = t; cfg["keymap"] = k }
        self.core.send(cfg);
    }
    fn on_core(&self, v: &J) {
        let s = &mut *self.st();
        match v["t"].as_str().unwrap_or("") {
            "log" => s.line(text(&v["s"])),
            "state" => {
                if v["way"].as_u64().unwrap_or(0) as usize != s.m.way { s.rev += 1 } // the window draws the route it walks now
                let at = v["at"].as_array().map(|a| (a[0].as_i64().unwrap_or(0), truthy(&a[1]), a[2].as_f64().unwrap_or(0.0), a[3].as_f64().unwrap_or(0.0), Instant::now()));
                s.m = Macro {
                    status: text(&v["status"]), act: text(&v["act"]), at, n: ["cycles", "harvests", "deposited"].map(|k| v[k].as_i64().unwrap_or(0)), recording: truthy(&v["recording"]),
                    stops: v["stops"].as_array().into_iter().flatten().map(text).collect(), last: v["last"].as_str().map(Into::into), c360: v["c360"].as_f64().unwrap_or(s.m.c360), comp: s.m.comp, way: v["way"].as_u64().unwrap_or(0) as usize,
                };
                if v["tabs"].as_array().is_some_and(|t| !t.is_empty()) && v["tabs"] != s.cfg["auto_tables"] { s.cfg["auto_tables"] = v["tabs"].clone(); s.save(); s.rev += 1 }
                if truthy(&v["known"]) && v["tabs"].as_array().is_some_and(|t| !t.is_empty()) && v["tabs"] != s.cfg["auto_known"] { s.cfg["auto_known"] = v["tabs"].clone(); s.save() }
            }
            "seen" => { let a = &v["v"]; s.seen = (a[0].as_str().map(Into::into), a[1].as_bool(), a[2].as_bool()) }
            "harvest" => s.on_harvest(v["at"].as_i64(), v["slot"].as_str().map(Into::into)),
            "table" => s.on_table(v),
            "deposit" => s.on_deposit(v),
            "calibrated" => { s.cfg["c360"] = v["c360"].clone(); s.cfg["comp"] = v["comp"].clone(); (s.m.c360, s.m.comp) = (v["c360"].as_f64().unwrap_or(0.0), v["comp"].as_f64().unwrap_or(1.0)); s.save() }
            "recorded" => { // a new route is on the list at once, and chosen
                s.cfg["route"] = v["file"].clone();
                s.cfg["use_route"] = json!(true);
                s.cfg["auto"] = json!(false);
                s.routes = St::all_routes();
                s.apply_route();
                s.save();
                s.rev += 1;
                let (cfg, route) = (s.for_core(), s.route.clone());
                self.core.send(cfg);
                self.core.send(json!({"do": "route", "route": route}));
            }
            "done" => self.done.store(true, Relaxed),
            _ => {}
        }
    }

    // ---- work
    fn job(self: &Arc<Self>, s: &mut St, what: &'static str, target: isize) {
        s.running = true;
        self.stop.store(false, Relaxed);
        self.done.store(false, Relaxed);
        let (me, own, awake) = (self.clone(), s.top, s.is("keep_awake"));
        let real = matches!(what, "run" | "auto");
        if real { s.tell_start() }
        spawn(move || {
            let held = awake.then(win::Awake::new);
            if let Some(a) = &held { me.st().log(say!("Pilnuję, żeby Windows nie uśpił komputera: prośba do systemu%s + co ok. minutę znak aktywności podczas czekania.", if a.0 { String::new() } else { tr(" (odrzucona)") })) }
            if me.ready(target, own) {
                let ways: Vec<J> = if what.starts_with("auto") { builtin().into_iter().map(|r| r.1).collect() } else { vec![] };
                let memo = if what.starts_with("auto") { me.st().memo() } else { J::Null };
                me.core.send(json!({"do": "job", "kind": what, "hwnd": target, "ways": ways, "memo": memo}));
                if me.stop.load(Relaxed) { me.core.send(json!({"do": "stop"})) }
                while !me.done.load(Relaxed) && !me.left() { nap_ms(15) }
            } else {
                let why = if me.stop.load(Relaxed) { "zatrzymane klawiszem" } else { "okno gry straciło fokus (alt-tab)" };
                me.st().log(say!("STOP: %s", tr(why)));
                win::beep(500, 160);
            }
            let mut s = me.st();
            s.running = false;
            s.m.at = None;
            s.m.way = 0;
            s.rev += 1;
            s.m.recording = false;
            s.m.status = tr("Zatrzymane");
            if real { let asked = me.stop.load(Relaxed) || me.left(); s.tell_end(asked) }
        });
    }
    /// The game's window in front; if Windows did not let the program do it, the player has 20 seconds to click it.
    fn ready(&self, target: isize, own: isize) -> bool {
        if !self.core.alive() { nap_ms(1500); if !self.core.alive() { return false } }
        if win::focus(target, own) { return true }
        { let mut s = self.st(); s.m.status = tr("kliknij w grę"); s.log(tr("Kliknij w okno gry (makro zapamięta, które to okno)")); }
        let t = Instant::now();
        while win::front() != target { if self.stop.load(Relaxed) || self.left() || t.elapsed().as_secs() >= 20 { return false } nap_ms(50) }
        nap_ms(800);
        true
    }
    fn halt(&self) { self.stop.store(true, Relaxed); self.core.send(json!({"do": "stop"})) }
    /// Which window is the game: the one in front (when a key was pressed) or the last one the player was in.
    fn pick(&self, s: &mut St, hotkey: bool) -> isize {
        if s.demo { s.log(tr("Tryb demo - bez gry nic nie uruchamiam.")); return 0 }
        let f = win::front();
        let t = if hotkey && f != 0 && f != s.top { f } else { s.target };
        if !win::exists(t) { s.log(tr("Nie wiem, które okno to gra. Kliknij w grę i wciśnij tam F8.")); return 0 }
        (s.target, s.locked) = (t, true);
        s.measure();
        t
    }
    fn toggle(self: &Arc<Self>, s: &mut St, hotkey: bool, test: bool) {
        if s.running { return self.halt() }
        if s.route.is_none() && s.is("use_route") && !s.is("auto") { let k = s.key("record").to_string(); s.log(say!("UWAGA: najpierw wybierz trasę w zakładce Trasy albo nagraj własną (%s).", k)); return }
        let t = self.pick(s, hotkey);
        if t != 0 { s.t0 = Some(now()); s.testing = test; let auto = s.is("auto"); self.job(s, match (auto, test) { (true, true) => "autotest", (true, false) => "auto", (false, true) => "test", _ => "run" }, t) }
    }
    fn other(self: &Arc<Self>, s: &mut St, hotkey: bool, what: &'static str) {
        if s.running { return } // while recording the recorder reads its keys itself
        let t = self.pick(s, hotkey);
        if t != 0 { self.job(s, what, t) }
    }
    fn diagnose(&self, s: &mut St) { if s.demo { s.log(tr("Tryb demo - brak gry do diagnozy.")) } else { self.core.send(json!({"do": "diagnose"})) } }

    /// Forty times a second: keys, the game's window, clocks.
    pub fn step(self: &Arc<Self>, last: bool) {
        let s = &mut *self.st();
        if !s.demo && !last {
            let mut hit = vec![];
            for k in ["quit", "start", "test", "record", "calib", "diag"] {
                let d = win::down(win::vk(s.key(k)));
                if d && !s.held.contains(&k) { hit.push(k); s.held.push(k) } else if !d { s.held.retain(|h| *h != k) }
            }
            if !s.keys_open { // while keys are being changed, pressing them starts nothing
                for k in hit { match k { "quit" => { self.leaving.store(true, Relaxed); return } "start" => self.toggle(s, true, false), "test" => self.toggle(s, true, true), "record" => self.other(s, true, "record"), "calib" => self.other(s, true, "calibrate"), _ => self.diagnose(s) } }
            }
            if s.track() { self.core.send(json!({"do": "window", "hwnd": s.target})) }
            s.measure();
        }
        let rec = s.running && s.m.recording;
        let want = (s.target != 0 && !s.demo && (rec || !s.running) && self.clients.load(Relaxed) > 0 && !s.iconic).then_some((s.target, rec));
        if want != s.want {
            s.want = want;
            s.seen = (None, None, None);
            self.core.send(want.map_or(json!({"do": "look"}), |w| json!({"do": "look", "hwnd": w.0, "rec": w.1})));
        }
        if s.running { if let Some(t) = s.t0 { s.elapsed = (now() - t) as i64 } }
    }

    // ---- what the page may ask for (nothing else; every value is checked)
    pub fn command(self: &Arc<Self>, name: &str, a: &J) -> Result<J, String> {
        let s = &mut *self.st();
        let id = a["id"].as_str().unwrap_or("").to_string();
        let known = s.route_index(&id).is_some();
        let slot = a["slot"].as_str().filter(|x| is_slot(x)).map(String::from);
        match name {
            "start" => self.toggle(s, false, false),
            "test" => self.toggle(s, false, true),
            "record" => self.other(s, false, "record"),
            "calibrate" => self.other(s, false, "calibrate"),
            "diagnose" => self.diagnose(s),
            "seen" => { s.news_from = None; self.set(s, "seen", json!(VERSION)) }
            "update" => { let (me, now) = (self.clone(), matches!(s.upd.0, "new" | "fail")); spawn(move || me.update(true, now)) }
            "mini" => { self.set(s, "mini", json!(truthy(&a["on"]))); s.resize = true }
            "look" if a["look"].is_object() && a["look"].to_string().len() < 4000 => { s.cfg["look"] = a["look"].clone(); s.save() } // the page shows it already, only save it
            "set" => {
                let (k, v) = (a["key"].as_str().unwrap_or(""), &a["value"]);
                if k == "auto" { if truthy(v) != s.is(k) && s.stopped("Zatrzymaj makro (F8), zanim zmienisz tryb.") { self.set(s, k, json!(truthy(v))) } } else if TOGGLES.contains(&k) { self.set(s, k, json!(truthy(v))) } else if let Some(n) = NUMBERS.iter().find(|n| n.0 == k && is_num(v, n.1, n.2)) { self.set(s, n.0, json!(round(v.as_f64().unwrap(), 2))) } else { return Err(name.into()) }
            }
            "lang" => { let Some(l) = text::known(a["lang"].as_str().unwrap_or("")) else { return Err(name.into()) }; if l != text::lang() && s.stopped("Zatrzymaj makro (F8), zanim zmienisz język.") { text::set_lang(l); self.set(s, "lang", json!(l)); self.words(s) } }
            "table" if slot.is_some() => {
                let slot = slot.unwrap();
                let mut t = table(&s.cfg["tables"], &slot);
                for k in ["fan", "pump", "lamp"] { if let Some(v) = a[k].as_i64().or(a[k].as_bool().map(|b| b as i64)).filter(|v| matches!(v, 0 | 1)) { t[k] = json!(v) } }
                if plants(&a["plants"]).is_some() { t["plants"] = a["plants"].clone() }
                let t = table(&json!({"x": t}), "x");
                let mut all = if s.cfg["tables"].is_object() { s.cfg["tables"].clone() } else { json!({}) };
                for x in SLOTS.iter().filter(|x| truthy(&a["all"]) || x.0 == slot) { all[x.0] = t.clone() }
                self.set(s, "tables", all)
            }
            "tier" => { let Some(t) = a["tier"].as_i64().filter(|t| (1..=3).contains(t)) else { return Err(name.into()) }; s.cfg["safe"]["tier"] = json!(t); self.saved(s) }
            "reset" => if a["what"] == json!("earned") { self.set(s, "earned", json!(0)) } else { (s.base, s.packs, s.money, s.elapsed) = (s.m.n, 0, 0, 0); s.t0 = s.t0.map(|_| now()) }, // the counters at the top, or the money
            "empty" => { s.cfg["safe"]["in"] = json!([0, 0, 0]); self.saved(s) } // the player sold everything
            "timer" if slot.is_some() => { let slot = slot.unwrap(); s.timers.shift_remove(&slot); if truthy(&a["start"]) { s.timers.insert(slot, json!(now())); } s.keep_timers() }
            "route" if known => self.pick_route(s, &id),
            "hide" if known || a["id"].is_null() => self.hide(s, a["id"].as_str()),
            "unhide" => {
                let left: Vec<String> = s.hidden().into_iter().filter(|f| a["id"].is_string() && *f != id).collect();
                self.set(s, "hidden_routes", json!(left));
                let vis = s.visible();
                if !truthy(&s.cfg["route"]) && !vis.is_empty() { let r = if vis.contains(&id) { id } else { vis[0].clone() }; self.pick_route(s, &r) }
            }
            "rename" if known => {
                let i = s.route_index(&id).unwrap();
                let n: String = text(&a["name"]).split_whitespace().collect::<Vec<_>>().join(" ").chars().take(40).collect();
                if !n.is_empty() && !truthy(&s.routes[i].1["builtin"]) && s.can_change() { s.routes[i].1["name"] = json!(n); self.store(s, i) }
            }
            "delete" if known => self.delete(s, &id),
            "map" if known => { // places of the tables pointed out by hand (only the drawing, the route stays as it is)
                let i = s.route_index(&id).unwrap();
                let ok = a["slots"].as_array().is_some_and(|l| l.len() == counts(&s.routes[i].1).0 && l.iter().all(|x| x.as_str().is_some_and(is_slot)));
                if ok && !truthy(&s.routes[i].1["builtin"]) && s.can_change() { s.routes[i].1["map"] = a["slots"].clone(); self.store(s, i); s.log(tr("Mapka poprawiona.")) }
            }
            "import" => return Ok(json!(self.import(s, &text(&a["name"]), &text(&a["data"])))),
            "folder" => { let d = dir(); if let Err(e) = std::fs::create_dir_all(&d) { s.log(say!("Folder z trasami: %s (%s)", d.display(), e)) } else { spawn(move || { win::shell(d); }) } }
            "keysopen" => s.keys_open = truthy(&a["on"]),
            "keys" if a["keys"].is_object() => return Ok(json!(self.keys(s, &a["keys"]))),
            _ => return self.dc_command(s, name, a).ok_or_else(|| name.into()),
        }
        Ok(J::Null)
    }
    fn set(&self, s: &mut St, k: &str, v: J) { s.cfg[k] = v; self.saved(s) }
    /// A setting was changed: save, tell the macro and the page.
    fn saved(&self, s: &mut St) { s.save(); s.rev += 1; self.core.send(s.for_core()) }
    /// The language or the keys changed: all texts are different.
    fn words(&self, s: &mut St) { self.send_cfg(s.for_core(), true); s.rev += 1 }
    fn keys(&self, s: &mut St, new: &J) -> bool {
        if !s.stopped("Zatrzymaj makro (F8), zanim zmienisz klawisze.") { return false }
        let Some(k) = keys_of(new, true) else { return false };
        s.cfg["keys"] = J::Object(k.iter().map(|k| (k.0.to_string(), json!(k.1))).collect());
        text::set_keys(HOTKEYS.iter().map(|a| (a.2.to_string(), k.iter().find(|k| k.0 == a.0).unwrap().1.clone())).collect());
        s.keys = k;
        s.held = HOTKEYS.iter().map(|a| a.0).collect(); // a key held right now starts nothing
        s.save();
        self.words(s);
        true
    }
    fn pick_route(&self, s: &mut St, id: &str) {
        if s.cfg["route"].as_str() == Some(id) && !s.is("auto") || !s.can_change() { return }
        s.cfg["route"] = json!(id);
        s.apply_route();
        if let Some(r) = &s.route { let n = St::route_name(r); s.log(say!("Wybrana trasa: %s.", n)); s.cfg["use_route"] = json!(true); s.cfg["auto"] = json!(false) }
        self.routed(s);
    }
    /// The route the macro walks may have changed.
    fn routed(&self, s: &mut St) { self.saved(s); self.core.send(json!({"do": "route", "route": s.route})) }
    /// None: all the ready ones at once.
    fn hide(&self, s: &mut St, id: Option<&str>) {
        let (vis, now) = (s.visible(), text(&s.cfg["route"]));
        let out: Vec<String> = vis.iter().filter(|f| id.map_or(f.starts_with(BUILTIN), |i| i == **f)).cloned().collect();
        if out.is_empty() || out.contains(&now) && !s.can_change() { return }
        if out.contains(&now) { // take the next visible one, then the one before; when there is none, nothing
            let i = vis.iter().position(|v| *v == now).unwrap();
            match vis[i..].iter().chain(vis[..i].iter().rev()).find(|f| !out.contains(f)).cloned() { Some(f) => self.pick_route(s, &f), None => { s.cfg["route"] = J::Null; s.route = None; self.routed(s) } }
        }
        let all: Vec<String> = s.hidden().into_iter().chain(out).collect();
        self.set(s, "hidden_routes", json!(all));
    }
    fn store(&self, s: &mut St, i: usize) {
        let (f, r) = s.routes[i].clone();
        if let Err(e) = routes::save(&r, Some(&f)) { s.log(say!("UWAGA: nie mogę zapisać trasy: %s", e)) }
        s.apply_route();
        self.routed(s);
    }
    /// A deleted route goes to the folder "usuniete": after a mistake it can be added again from the file.
    fn delete(&self, s: &mut St, f: &str) {
        if f.starts_with(BUILTIN) || !s.can_change() { return }
        let bin = dir().join("usuniete");
        let to = (1..).map(|i| bin.join(if i == 1 { f.to_string() } else { format!("{} ({i}).json", &f[..f.len() - 5]) })).find(|p| !p.exists()).unwrap();
        match std::fs::create_dir_all(&bin).and_then(|_| std::fs::rename(dir().join(f), to)) { Ok(()) => s.log(tr("Trasa usunięta. Plik leży jeszcze w folderze trasy\\usuniete.")), Err(e) => s.log(say!("UWAGA: nie mogę usunąć trasy: %s", e)) }
        s.load_routes();
        self.routed(s);
    }
    fn import(&self, s: &mut St, name: &str, data: &str) -> bool {
        if !s.can_change() { return false }
        let r = (data.len() < 8 << 20).then(|| serde_json::from_str(data.trim_start_matches('\u{feff}')).ok()).flatten().and_then(check);
        let Some(mut r) = r else { s.log(say!("UWAGA: to nie jest plik z trasą: %s", name.chars().take(60).collect::<String>())); return false };
        r.as_object_mut().unwrap().shift_remove("builtin");
        let n = if truthy(&r["name"]) { text(&r["name"]) } else { name.rsplit_once('.').map_or(name, |x| x.0).into() };
        let n: String = n.trim().chars().take(40).collect();
        r["name"] = json!(if n.is_empty() { free_name(&r) } else { n });
        r["created"] = json!(now() as i64);
        map(&mut r);
        match routes::save(&r, None) {
            Ok(f) => {
                s.log(say!("Dodana trasa: %s (%s).", text(&r["name"]), text::tables(counts(&r).0)));
                s.routes = St::all_routes();
                if s.route_index(&f).is_some() { self.pick_route(s, &f) }
                s.rev += 1;
                true
            }
            Err(e) => { s.log(say!("UWAGA: nie mogę zapisać trasy: %s", e)); false }
        }
    }

    // ---- updates and the counter
    /// Is there a newer version? In the background at the start, or when the player asks. St.upd is what the settings show.
    pub fn update(&self, asked: bool, install: bool) {
        let Ok(_one) = self.updating.try_lock() else { return }; // checking or downloading already
        if self.st().restart { return }
        let put = |a, b: &str| self.st().upd = (a, b.into());
        put("check", "");
        let v = match update::check() { Err(_) => return put(if asked { "err" } else { "" }, ""), Ok(None) => return put("none", VERSION), Ok(Some(v)) => v };
        if !install && !self.st().is("auto_update") {
            put("new", &v);
            if !asked { self.st().log(say!("Jest nowa wersja %s. Zainstalujesz ją w Ustawieniach, w zakładce Program.", v)) }
            return;
        }
        update::PART.store(0, Relaxed);
        put("load", &v);
        self.st().log(say!("Jest nowa wersja %s - pobieram...", v));
        if let Err(e) = update::install(&v) {
            put("fail", &v);
            return self.st().log(say!("UWAGA: aktualizacja się nie udała (%s). Działam dalej na starej wersji.", e));
        }
        let mut s = self.st();
        s.log(tr("Zainstalowane. Uruchamiam nową wersję, gdy makro nie pracuje..."));
        s.upd = ("ready", v);
        s.restart = true;
    }
    /// Every 5 s it measures the PC's use. Every 10 minutes (and after a start or stop) it tells the anonymous counter: whether
    /// the macro works, on how many tables, how many harvests, the average use. The number is random at every start. The switch:
    /// Settings, Program.
    pub fn stats(&self) {
        const EVERY: u64 = 600;
        let me = rand_hex(32);
        let mut u = crate::usage::Usage::new();
        let (mut sent, mut was, mut at) = (Instant::now(), false, 0);
        let mut wait = 20;
        while !self.left() {
            let (core, top) = { let s = self.st(); (s.core_pid, if s.tab { 0 } else { s.top }) };
            if let Some(v) = u.sample(core, win::pid_of(top)) { self.st().usage = v }
            let (run, on, tables, n) = { let s = self.st(); (s.running && !s.testing, s.is("stats"), s.route_tables().len(), s.m.n[1] - s.base[1]) };
            let t = sent.elapsed().as_secs();
            if on && (t > wait || run != was && t > 20) {
                let (cpu, ram, pct) = u.average();
                (sent, was, wait) = (Instant::now(), run, EVERY);
                let b = json!({"app": "harvest", "id": me, "v": VERSION, "run": run, "tables": if run { tables } else { 0 }, "done": (n - at).max(0), "cpu": cpu, "ram": ram, "ramPct": pct}).to_string();
                let r = crate::net::ask("POST", &(crate::STATS.to_string() + "/ping"), &[("Content-Type", "application/json")], Some(b.as_bytes()), std::time::Duration::from_secs(10));
                if r.is_ok_and(|r| r.status == 200) { at = n }
            }
            for _ in 0..20 { if self.left() { return } nap_ms(250) }
        }
    }
}
impl St {
    /// The game is the last big window the player was in. true: it is another one now.
    fn track(&mut self) -> bool {
        if self.locked { if !win::exists(self.target) { (self.locked, self.target) = (false, 0) } return false }
        let f = win::front();
        if f == 0 || f == self.top || f == self.target { return false }
        let big = win::client(f).is_some_and(|r| r.2 >= 640 && r.3 >= 360);
        if !big || matches!(win::class(f).as_str(), "Shell_TrayWnd" | "Shell_SecondaryTrayWnd" | "Progman" | "WorkerW" | "ConsoleWindowClass" | "CASCADIA_HOSTING_WINDOW_CLASS") { return false }
        self.target = f;
        true
    }
    fn measure(&mut self) {
        let s = win::screen();
        self.game = Game::of(win::client(self.target).filter(|r| r.2 >= 320 && r.3 >= 180).unwrap_or((0, 0, s.0, s.1)));
    }
    pub fn mini_pos(&self) -> Option<(i32, i32)> {
        let p = self.cfg["mini_pos"].as_array().filter(|p| p.len() == 2 && p.iter().all(|v| is_num(v, -30000.0, 30000.0)))?;
        let p = (p[0].as_f64()? as i32, p[1].as_f64()? as i32);
        win::work_area(p.0, p.1, win::MINI.0, win::MINI.1).map(|_| p) // that monitor may be unplugged by now
    }
}
