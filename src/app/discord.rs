//! Discord: messages to the player's channel through a webhook, which can only send. How often and what is up to the player.
//! Everything is optional and goes straight from this program to Discord. The texts are in the program's language.
use super::*;
use crate::net;
use std::{io, time::Duration};

const T: Duration = Duration::from_secs(10);
const AGENT: &str = concat!("DiscordBot (https://github.com/Yasaiek/HarvestMacro-RobRun, ", env!("CARGO_PKG_VERSION"), ")");
const ICON: &str = "https://yasaiek.github.io/HarvestMacro-RobRun/img/icon.png";
/// Kinds of messages: (name, on at first). "one": the update changes its last message instead of sending a new one.
pub(super) const TELL: [(&str, bool); 6] = [("update", true), ("one", false), ("run", true), ("trouble", true), ("full", true), ("ready", false)];
/// What an update can show: (name, on at first).
const SHOW: [(&str, bool); 9] = [("value", true), ("used", true), ("bags", true), ("laps", true), ("tables", true), ("money", true), ("total", false), ("time", false), ("next", false)];
/// When an update is sent: every so many minutes, laps, harvested tables or deposits. (unit, the number at first, the biggest)
const UNITS: [(&str, i64, i64); 4] = [("min", 30, 1440), ("lap", 1, 100), ("table", 1, 100), ("safe", 1, 100)];
const GREEN: u32 = 0x5fe08c;
const GREY: u32 = 0x8a91a8;
const RED: u32 = 0xff5b5b;
const GOLD: u32 = 0xffd34d;
const COLORS: [(&str, &str); 3] = [("🟩", "Zielony"), ("🟪", "Fioletowy"), ("🟨", "Złoty")];
fn api() -> String { if cfg!(debug_assertions) && !env("HARVEST_TEST_DISCORD").is_empty() { env("HARVEST_TEST_DISCORD") } else { "https://discord.com/api/v10".into() } } // tests only: a pretend Discord
/// The path of a webhook, from the address copied from Discord. Any other address: None, nothing is ever sent elsewhere.
fn hook_path(url: &str) -> Option<String> {
    let u = net::Url::parse(url.trim())?;
    if !u.https || u.port != 443 || !matches!(u.host.as_str(), "discord.com" | "discordapp.com" | "ptb.discord.com" | "canary.discord.com") { return None }
    let (path, query) = u.path.split_once('?').unwrap_or((&u.path, ""));
    let p: Vec<&str> = path.trim_matches('/').split('/').collect();
    let p = match &p[..] { ["api", rest @ ..] => rest, _ => return None };
    let p = match p { [v, rest @ ..] if v.starts_with('v') && v[1..].bytes().all(|b| b.is_ascii_digit()) => rest, p => p };
    let ["webhooks", id, key] = p else { return None };
    let ok = is_id(id) && (20..=200).contains(&key.len()) && key.bytes().all(|b| b.is_ascii_alphanumeric() || matches!(b, b'_' | b'-'));
    let thread = query.split('&').find_map(|q| q.strip_prefix("thread_id=")).filter(|t| is_id(t)).map_or(String::new(), |t| format!("?thread_id={t}"));
    ok.then(|| format!("/webhooks/{id}/{key}{thread}"))
}
fn is_id(s: &str) -> bool { (5..=22).contains(&s.len()) && s.bytes().all(|b| b.is_ascii_digit()) }
/// "/webhooks/1/x?thread_id=2" + "/messages/3" + "wait=true"
fn at(hook: &str, more: &str, query: &str) -> String {
    let (p, q) = hook.split_once('?').unwrap_or((hook, ""));
    let q: Vec<&str> = [q, query].into_iter().filter(|q| !q.is_empty()).collect();
    format!("{p}{more}{}{}", if q.is_empty() { "" } else { "?" }, q.join("&"))
}
/// One request: (status, answer). A secret never gets into an error text.
fn ask(method: &str, path: &str, body: Option<&J>) -> io::Result<(u16, J)> {
    let b = body.map(|b| b.to_string());
    let mut r = net::ask(method, &(api() + path), &[("User-Agent", AGENT), ("Content-Type", "application/json")], Some(b.as_deref().unwrap_or("").as_bytes()).filter(|_| method != "GET"), T)?;
    let s = r.status;
    let v = r.bytes(4 << 20)?;
    Ok((s, serde_json::from_slice(&v).unwrap_or_default()))
}

fn cash(n: i64) -> String {
    let s = n.abs().to_string();
    let mut o = String::new();
    for (i, c) in s.chars().enumerate() { if i > 0 && (s.len() - i) % 3 == 0 { o.push('.') } o.push(c) }
    format!("{}${o}", if n < 0 { "-" } else { "" })
}
fn field(name: &str, value: impl Display, inline: bool) -> J { let v = value.to_string(); json!({"name": tr(name), "value": if v.is_empty() { "—".into() } else { v }, "inline": inline}) }
fn embed(color: u32, title: String, text: String, fields: Vec<J>) -> J { json!({"color": color, "title": title, "description": text, "fields": fields}) }
fn when(t: f64) -> String { format!("<t:{}:R>", t as i64) } // Discord counts it down by itself
fn time(s: i64) -> String { if s >= 3600 { format!("{} h {} min", s / 3600, s / 60 % 60) } else { format!("{} min", s / 60) } }
impl St {
    pub(super) fn dc_load(&mut self) { self.dc.hook = hook_path(&format!("https://discord.com/api{}", unseal(&text(&self.cfg["dc"]["hook"])))).unwrap_or_default() }
    fn dc_on(&self, k: &str) -> bool { self.cfg["dc"]["on"][k].as_bool().unwrap_or(TELL.iter().chain(&SHOW).any(|t| t.0 == k && t.1)) }
    /// (unit, every how many)
    fn dc_every(&self) -> (&'static str, i64) {
        let d = &self.cfg["dc"];
        let u = UNITS.iter().find(|u| d["unit"] == json!(u.0)).unwrap_or(&UNITS[3]);
        (u.0, d["every"][u.0].as_i64().unwrap_or(u.1).clamp(1, u.2))
    }
    fn dc_pct(&self) -> bool { self.cfg["dc"]["fill"] != json!("num") }
    pub(super) fn dc_boot(&self) -> J {
        let every = UNITS.iter().map(|u| (u.0.to_string(), json!(self.cfg["dc"]["every"][u.0].as_i64().unwrap_or(u.1).clamp(1, u.2)))).collect();
        json!({"hook": !self.dc.hook.is_empty(), "on": J::Object(TELL.iter().chain(&SHOW).map(|t| (t.0.to_string(), json!(self.dc_on(t.0)))).collect()), "unit": self.dc_every().0, "every": J::Object(every), "fill": if self.dc_pct() { "pct" } else { "num" }})
    }
    pub(super) fn dc_state(&self) -> J { json!(self.dc.said) }
    fn dc_set(&mut self, k: &str, v: J) { if !self.cfg["dc"].is_object() { self.cfg["dc"] = json!({}) } self.cfg["dc"][k] = v }

    // ---- what is sent
    fn tell(&mut self, kind: &str, e: J) {
        if self.dc.hook.is_empty() || self.demo || !self.dc_on(kind) { return }
        let mut e = e;
        e["timestamp"] = json!(iso(now()));
        self.dc.out.push_back(e);
        while self.dc.out.len() > 30 { self.dc.out.pop_front(); }
    }
    fn table_no(slot: &str) -> usize { SLOTS.iter().position(|s| s.0 == slot).map_or(0, |i| i + 1) }
    /// When a table will be ready, by its clock and boosts.
    fn ready_at(&self, slot: &str) -> Option<f64> {
        let t = table(&self.cfg["tables"], slot);
        if plant_counts(&t) == [0; 3] { return None }
        let k = format!("{}{}{}", t["fan"], t["pump"], t["lamp"]);
        Some(self.timers.get(slot)?.as_f64()? + GROW.iter().find(|g| g.0 == k).map_or(60, |g| g.1) as f64 * 60.0)
    }
    fn next_ready(&self) -> String {
        let l = self.route_tables().into_iter().filter_map(|s| self.ready_at(&s).map(|t| (t, s))).min_by(|a, b| a.0.total_cmp(&b.0));
        l.map_or(String::new(), |(t, s)| format!("{} {}", say!("stół %d", St::table_no(&s)), if t <= now() { format!("✅ {}", tr("gotowy")) } else { when(t) }))
    }
    fn cap(&self) -> i64 {
        let safes = if self.is("auto") { 1 } else { self.route.as_ref().map_or(1, |r| counts(r).1.max(1)) };
        SAFE_SLOTS[(self.cfg["safe"]["tier"].as_i64().unwrap_or(1).clamp(1, 3) - 1) as usize] * safes as i64
    }
    fn inside(&self) -> [i64; 3] { three(&self.cfg["safe"]["in"]) }
    fn about(sure: bool) -> &'static str { if sure { "" } else { "~" } }
    fn safe_sure(&self) -> bool { truthy(&self.cfg["safe"]["sure"]) || self.inside() == [0; 3] }
    fn bags_text(b: [i64; 3], a: &str) -> String { (0..3).filter(|i| b[*i] > 0).map(|i| format!("{} {} **{a}{}** × {} = {a}{}", COLORS[i].0, tr(COLORS[i].1), b[i], cash(PRICE[i]), cash(b[i] * PRICE[i]))).collect::<Vec<_>>().join("\n") }
    /// "40%" or "22 / 54", as the player likes
    fn fill_text(&self) -> String {
        let (n, cap) = (slots_used(self.inside()), self.cap());
        if self.dc_pct() { format!("{}%", percent(n, cap)) } else { format!("{n} / {cap}") }
    }
    /// The fields the player has chosen.
    fn fields(&self) -> Vec<J> {
        let (b, a, m) = (self.inside(), St::about(self.safe_sure()), St::about(self.money_sure || self.money == 0));
        let n = [0, 1].map(|i| self.m.n[i] - self.base[i]);
        let mut v = vec![];
        for (k, _) in SHOW {
            if !self.dc_on(k) { continue }
            v.push(match k {
                "value" => field("Wartość sejfu", format!("{a}{}", cash(b.iter().zip(PRICE).map(|(n, p)| n * p).sum())), true),
                "used" => field("Zapełnienie sejfu", self.fill_text(), true),
                "bags" => field("Woreczki w sejfie", if b == [0; 3] { tr("Sejf jest pusty.") } else { St::bags_text(b, a) }, false),
                "laps" => field("Okrążenia", n[0], true),
                "tables" => field("Zebrane stoły", n[1], true),
                "money" => {
                    let hour = if self.elapsed >= 600 && self.money > 0 { format!("\n{}", say!("%s na godzinę", format!("~{}", cash((self.money as f64 / self.elapsed as f64 * 3.6).round() as i64 * 1000)))) } else { String::new() };
                    field("Zarobek od startu", format!("{m}{}{hour}", cash(self.money)), true)
                }
                "total" => { let e = self.number("earned", 0.0) as i64; field("Zarobione łącznie", format!("{}{}", St::about(truthy(&self.cfg["earned_sure"]) || e == 0), cash(e)), true) }
                "time" => field("Czas pracy", time(self.elapsed), true),
                _ => field("Następny zbiór", self.next_ready(), true),
            })
        }
        v
    }
    fn way_name(&self) -> String { if self.is("auto") { tr("Tryb automatyczny") } else { self.route.as_ref().filter(|_| self.is("use_route")).map_or(String::new(), St::route_name) } }
    fn update(&self) -> J {
        let state = if self.running { format!("🟢 {} · {}", tr("Pracuje"), self.way_name()) } else { format!("⚪ {}", tr("Zatrzymane")) };
        embed(GOLD, format!("📊 {}", tr("Aktualizacja")), state.trim_end_matches(" · ").into(), self.fields())
    }
    /// How much there is of what the updates are counted in.
    fn dc_count(&self) -> i64 {
        match self.dc_every().0 { "min" => self.dc.from.map_or(0, |t| t.elapsed().as_secs() as i64 / 60), "lap" => (self.m.n[0] - self.base[0]) as i64, "table" => self.dc.tables, _ => self.dc.deposits }
    }
    /// Is it time for the next update?
    fn tell_due(&mut self) {
        if !self.dc.live { return }
        let (n, every) = (self.dc_count(), self.dc_every().1);
        if n < self.dc.at { self.dc.at = n } // the counters were set to zero
        if n - self.dc.at < every { return }
        self.dc.at = n;
        if self.dc_on("update") { self.tell_update() }
    }
    fn tell_update(&mut self) {
        let e = self.update();
        if self.dc_on("one") { if !self.dc.hook.is_empty() && !self.demo { let mut e = e; e["timestamp"] = json!(iso(now())); self.dc.upd = Some(e) } } else { self.tell("update", e) }
    }

    pub(super) fn tell_start(&mut self) {
        self.dc.why.clear();
        (self.dc.live, self.dc.from, self.dc.at, self.dc.tables, self.dc.deposits) = (true, Some(Instant::now()), 0, 0, 0);
        if self.dc_on("one") { self.dc_set("msg", json!("")) } // every start gets a message of its own
        let e = embed(GREEN, format!("▶️ {}", tr("Makro ruszyło")), self.way_name(), vec![]);
        self.tell("run", e);
    }
    pub(super) fn tell_end(&mut self, asked: bool) {
        self.dc.live = false;
        let (why, f) = (std::mem::take(&mut self.dc.why), self.fields());
        if asked { let e = embed(GREY, format!("⏹️ {}", tr("Makro zatrzymane")), String::new(), f); self.tell("run", e) }
        else { let e = embed(RED, format!("⚠️ {}", tr("Makro samo się zatrzymało")), if why.is_empty() { String::new() } else { format!("**{why}**") }, f); self.tell("trouble", e) }
    }
    pub(super) fn tell_harvest(&mut self) { self.dc.tables += 1; self.tell_due() }
    pub(super) fn tell_deposit(&mut self) {
        self.dc.deposits += 1;
        self.tell_due();
        let full = slots_used(self.inside()) * 10 >= self.cap() * 9;
        if full && !self.dc.full { let e = embed(RED, format!("📦 {}", tr("Sejf jest prawie pełny.")), String::new(), vec![field("Zapełnienie sejfu", self.fill_text(), true)]); self.tell("full", e) }
        self.dc.full = full;
    }
    /// A table became ready while the macro rests.
    fn tell_ready(&mut self) {
        for s in self.route_tables() {
            let (Some(from), Some(t)) = (self.timers.get(&s).and_then(J::as_f64), self.ready_at(&s)) else { continue };
            if t > now() || self.dc.ready.get(&s) == Some(&from) { continue }
            self.dc.ready.insert(s.clone(), from);
            if !self.running && now() - t < 120.0 { let e = embed(GREEN, format!("✅ {}", say!("Stół %d jest gotowy do zbioru", St::table_no(&s))), String::new(), vec![]); self.tell("ready", e) }
        }
    }
}
/// Whole percent; 0 only when empty, 100 only when full.
fn percent(n: i64, cap: i64) -> i64 { if n <= 0 { 0 } else if n >= cap { 100 } else { (n * 100 / cap).clamp(1, 99) } }
/// 2026-12-25T10:20:30Z
fn iso(t: f64) -> String {
    let (d, s) = ((t as i64).div_euclid(86400), (t as i64).rem_euclid(86400));
    let z = d + 719468;
    let (era, doe) = (z.div_euclid(146097), z.rem_euclid(146097));
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    format!("{:04}-{m:02}-{:02}T{:02}:{:02}:{:02}Z", yoe + era * 400 + (m <= 2) as i64, doy - (153 * mp + 2) / 5 + 1, s / 3600, s / 60 % 60, s % 60)
}

#[derive(Default)]
pub(super) struct Dc {
    hook: String, /// what the settings show: "" / "wait" / "ok" / "bad" / "net"
    said: &'static str, out: VecDeque<J>, /// the update that goes into the last message ("one")
    upd: Option<J>, /// a real run (no test) is on, since when, and the count at the last update
    live: bool, from: Option<Instant>, at: i64, tables: i64, deposits: i64,
    pub(super) why: String, full: bool, ready: std::collections::HashMap<String, f64>,
}

impl App {
    /// Commands of the page that belong here. None: not one of them.
    pub(super) fn dc_command(&self, s: &mut St, name: &str, a: &J) -> Option<J> {
        match name {
            "hook" => {
                let url = text(&a["url"]);
                let p = if url.is_empty() { Some(String::new()) } else { hook_path(&url) };
                let Some(p) = p else { return Some(json!(false)) };
                s.dc_set("hook", json!(if p.is_empty() { p.clone() } else { seal(&p) }));
                s.dc_set("msg", json!(""));
                (s.dc.hook, s.dc.said, s.dc.upd) = (p, "", None);
                s.dc.out.clear();
                if !s.dc.hook.is_empty() {
                    s.dc.said = "wait";
                    let mut e = embed(GREEN, format!("✅ {}", tr("Powiadomienia działają")), tr("Tutaj będą trafiać wiadomości z Harvest Macro."), vec![]);
                    e["timestamp"] = json!(iso(now()));
                    if !s.demo { s.dc.out.push_back(e) }
                }
            }
            "hooknow" => if !s.dc.hook.is_empty() && s.dc.said != "wait" {
                s.dc.said = "wait";
                let mut e = s.update();
                e["timestamp"] = json!(iso(now()));
                if !s.demo { s.dc.out.push_back(e) }
            },
            "dcset" => {
                let (k, v) = (a["key"].as_str().unwrap_or(""), &a["value"]);
                match k {
                    "unit" if UNITS.iter().any(|u| *v == json!(u.0)) => s.dc_set(k, v.clone()),
                    "every" => {
                        let ((u, _), Some(n)) = (s.dc_every(), v.as_i64()) else { return Some(json!(false)) };
                        let mut e = if s.cfg["dc"]["every"].is_object() { s.cfg["dc"]["every"].clone() } else { json!({}) };
                        e[u] = json!(n.clamp(1, UNITS.iter().find(|x| x.0 == u).map_or(1, |x| x.2)));
                        s.dc_set(k, e)
                    }
                    "fill" if *v == json!("pct") || *v == json!("num") => s.dc_set(k, v.clone()),
                    k if TELL.iter().chain(&SHOW).any(|t| t.0 == k) => { let mut on = if s.cfg["dc"]["on"].is_object() { s.cfg["dc"]["on"].clone() } else { json!({}) }; on[k] = json!(truthy(v)); s.dc_set("on", on) }
                    _ => return Some(json!(false)),
                }
                if matches!(k, "unit" | "every" | "update") { s.dc.from = s.dc.live.then(Instant::now); s.dc.at = s.dc_count() } // counted anew from now
            }
            _ => return None,
        }
        s.save();
        s.rev += 1;
        Some(json!(true))
    }
    // ---- the webhook
    pub fn hook_loop(self: &Arc<Self>) {
        let (mut rest, mut wait) = (None::<Instant>, 5);
        let mut left = None::<Instant>;
        loop {
            let last = self.left();
            if last {
                let t = left.get_or_insert_with(Instant::now).elapsed().as_millis();
                if t > 3500 { break }
                if self.st().running { nap_ms(50); continue }
            }
            let ready = rest.is_none_or(|t| t <= Instant::now());
            let (hook, bad, msgs, upd, id) = {
                let s = &mut *self.st();
                s.tell_due();
                s.tell_ready();
                let n = s.dc.out.len().min(10);
                (s.dc.hook.clone(), s.dc.said == "bad", s.dc.out.iter().take(n).cloned().collect::<Vec<_>>(), s.dc.upd.clone(), text(&s.cfg["dc"]["msg"]))
            };
            if hook.is_empty() || bad && msgs.is_empty() || !ready || msgs.is_empty() && upd.is_none() { if last { break } nap_ms(250); continue }
            let with = |e: J| json!({"username": "Harvest Macro", "avatar_url": ICON, "allowed_mentions": {"parse": []}, "embeds": e});
            // messages first, then the update that keeps to one message
            let one = msgs.is_empty();
            let r = if !one { ask("POST", &at(&hook, "", "wait=true"), Some(&with(json!(msgs)))) }
                else if is_id(&id) { ask("PATCH", &at(&hook, &format!("/messages/{id}"), ""), Some(&json!({"embeds": [upd]}))) }
                else { ask("POST", &at(&hook, "", "wait=true"), Some(&with(json!([upd])))) };
            let s = &mut *self.st();
            if s.dc.hook != hook { continue } // changed meanwhile
            let known = |s: &mut St, id: &str| { s.dc_set("msg", json!(id)); s.save() };
            let sent = |s: &mut St| if one { if s.dc.upd == upd { s.dc.upd = None } } else { for m in &msgs { if s.dc.out.front() == Some(m) { s.dc.out.pop_front(); } } };
            rest = None;
            match r {
                Ok((200..=299, v)) => {
                    (s.dc.said, wait) = ("ok", 5);
                    sent(s);
                    if one && !is_id(&id) { known(s, &text(&v["id"])) }
                    if !last { rest = Some(Instant::now() + Duration::from_millis(400)) }
                }
                Ok((429, v)) => rest = Some(Instant::now() + Duration::from_secs_f64(v["retry_after"].as_f64().unwrap_or(5.0).clamp(0.5, 600.0))),
                Ok((404, v)) if one && is_id(&id) && v["code"] != json!(10015) => known(s, ""), // that message was deleted by hand: a new one
                Ok((401 | 403 | 404, _)) => { s.dc.said = "bad"; s.dc.out.clear(); s.dc.upd = None; s.log(tr("Discord nie zna tego webhooka. Skopiuj jego adres jeszcze raz.")) }
                Ok((400..=499, _)) => { s.dc.said = "ok"; sent(s) } // refused: the same again would be refused too
                _ => { s.dc.said = "net"; rest = Some(Instant::now() + Duration::from_secs(wait)); wait = (wait * 2).min(60) }
            }
        }
        self.dc_done.store(true, Relaxed);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn only_discord() {
        let k = "a".repeat(68);
        for u in ["https://discord.com/api/webhooks/123456789/", "https://ptb.discord.com/api/v10/webhooks/123456789/", " https://discordapp.com/api/webhooks/123456789/"] { assert_eq!(hook_path(&format!("{u}{k}")), Some(format!("/webhooks/123456789/{k}"))) }
        assert_eq!(hook_path(&format!("https://discord.com/api/webhooks/123456789/{k}?thread_id=987654&x=1")), Some(format!("/webhooks/123456789/{k}?thread_id=987654")));
        for u in ["http://discord.com/api/webhooks/123456789/", "https://discord.com.evil.net/api/webhooks/123456789/", "https://evil.net/api/webhooks/123456789/", "https://discord.com@evil.net/api/webhooks/123456789/", "https://discord.com:8443/api/webhooks/123456789/", "https://discord.com/api/webhooks/12x456789/", "https://discord.com/api/v10/channels/123456789/"] { assert_eq!(hook_path(&format!("{u}{k}")), None, "{u}") }
        assert_eq!(hook_path("https://discord.com/api/webhooks/123456789/a/../b"), None);
    }
    #[test] fn addresses() { assert_eq!(at("/w/1/x?thread_id=2", "/messages/3", ""), "/w/1/x/messages/3?thread_id=2"); assert_eq!(at("/w/1/x?thread_id=2", "", "wait=true"), "/w/1/x?thread_id=2&wait=true"); assert_eq!(at("/w/1/x", "", ""), "/w/1/x") }
    #[test] fn money() { assert_eq!((cash(0), cash(999), cash(96000), cash(1840000)), ("$0".into(), "$999".into(), "$96.000".into(), "$1.840.000".into())) }
    #[test] fn dates() { assert_eq!((iso(0.0), iso(1798194030.0), iso(951782400.0)), ("1970-01-01T00:00:00Z".into(), "2026-12-25T10:20:30Z".into(), "2000-02-29T00:00:00Z".into())) }
    #[test] fn percents() { assert_eq!([(0, 54), (1, 162), (21, 54), (161, 162), (54, 54), (60, 54)].map(|(n, c)| percent(n, c)), [0, 1, 38, 99, 100, 100]) }
}
