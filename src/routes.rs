//! Routes: every one is a file in the folder "trasy" next to the program. Reading, checking, saving, and working out where in
//! the room the tables of a route stand (for the map).
use crate::{pack, say, text, util::*};
use std::{collections::BTreeMap, path::{Path, PathBuf}};

pub const BUILTIN: &str = "builtin:";
/// The game puts the tables in order: the right column from the top (A1, B1, C1), then the left one (A2, B2, C2).
/// Metres: y grows towards the wall with the safe (right on the map), x down the map.
pub const SLOTS: [(&str, f64, f64); 6] = [("A1", -3.3, 0.0), ("B1", 0.0, 0.0), ("C1", 3.3, 0.0), ("A2", -3.3, -3.5), ("B2", 0.0, -3.5), ("C2", 3.3, -3.5)];
const SAFE: (f64, f64) = (1.35, 2.6); // where one stands at the safe
const LANE: f64 = 1.65; // a lane is this far from the middle of a table
const KEYS: [&str; 8] = ["W", "A", "S", "D", "SHIFT", "SPACE", "CTRL", "C"];
const BIG: u64 = 8 << 20;
pub type Named = Vec<(String, J)>;

pub fn is_slot(s: &str) -> bool { SLOTS.iter().any(|x| x.0 == s) }
fn slot(s: &str) -> (f64, f64) { SLOTS.iter().find(|x| s.starts_with(x.0)).map_or((0.0, 0.0), |x| (x.1, x.2)) }
pub fn dir() -> PathBuf { here().join("trasy") }
pub fn stops(r: &J) -> &[J] { r["stops"].as_array().map_or(&[], |a| a) }
pub fn kind(s: &J) -> &str { s["type"].as_str().unwrap_or("") }
/// (tables, safes), with table 1, where the route starts.
pub fn counts(r: &J) -> (usize, usize) { (1 + stops(r).iter().filter(|s| kind(s) == "table").count(), stops(r).iter().filter(|s| kind(s) == "safe").count()) }

/// Checks a route, also somebody else's. Only the mouse and the walking keys get through, in sane amounts: a route file cannot
/// press anything else.
pub fn check(mut r: J) -> Option<J> {
    let o = r.as_object_mut()?;
    if o.get("version").and_then(J::as_f64) == Some(1.0) && o.get("segments").is_some_and(truthy) { // the old format: table 2 (or not), the safe, home
        let kinds: Vec<&str> = o.get("use_table2").is_some_and(truthy).then_some("table").into_iter().chain(["safe", "home"]).collect();
        let segs = o.shift_remove("segments")?;
        let list: Option<Vec<J>> = segs.as_array()?.iter().zip(kinds).map(|(s, k)| { let mut s = s.clone(); s.as_object_mut()?.insert("type".into(), json!(k)); Some(s) }).collect();
        o.insert("stops".into(), J::Array(list?));
        o.insert("version".into(), json!(2));
    }
    if o.get("version")?.as_f64() != Some(2.0) { return None }
    let list = o.get("stops")?.as_array()?;
    let (last, before) = list.split_last()?;
    if list.len() > 60 || kind(last) != "home" || before.iter().any(|s| !matches!(kind(s), "table" | "safe")) { return None }
    for s in list {
        let ev = s.get("events")?.as_array()?;
        if ev.len() > 200_000 || !s.get("dur").is_none_or(|d| is_num(d, 0.0, 400.0)) { return None }
        let mut last = 0.0;
        for e in ev {
            if !is_num(e.get(0)?, last - 0.01, 400.0) { return None }
            last = e[0].as_f64()?;
            let k = e.get(2)?;
            match e.get(1)?.as_str()? {
                "m" => if e.as_array()?.len() != 4 || !(is_int(k)?.abs() < 100_000 && is_int(&e[3])?.abs() < 100_000) { return None },
                "d" | "u" => if !KEYS.contains(&k.as_str()?) { return None },
                _ => return None,
            }
        }
        if let Some(c) = s.get("compass").filter(|c| !c.is_null()) { if !c.as_array()?.iter().all(|v| is_num(v, 0.0, 1000.0)) { return None } }
        if let Some(g) = s.get("gates") { if !g.as_object()?.values().all(|v| is_num(v, -1.0, 400.0)) { return None } }
    }
    if o.get("c360").is_some_and(|c| !is_num(c, 200.0, 200_000.0)) { o.shift_remove("c360"); }
    let place = |x: &J| x.as_str().is_some_and(|x| x.is_char_boundary(2) && x.len() >= 2 && is_slot(&x[..2]) && matches!(&x[2..], "" | "<" | ">"));
    if o.get("map").is_some_and(|m| !m.is_null() && !m.as_array().is_some_and(|a| a.iter().all(place))) { o.shift_remove("map"); }
    Some(r)
}
pub fn read(p: &Path) -> Option<J> { if std::fs::metadata(p).ok()?.len() > BIG { return None } check(read_value(p)?) }
fn cut(s: &str, n: usize) -> String { s.trim().chars().take(n).collect() }
fn stem(f: &str) -> &str { f.rsplit_once('.').map_or(f, |x| x.0) }

/// The player's routes from the folder, the oldest first: (file, route).
pub fn list() -> Named {
    let mut names: Vec<String> = std::fs::read_dir(dir()).into_iter().flatten().flatten().map(|f| f.file_name().to_string_lossy().into_owned()).filter(|n| n.to_lowercase().ends_with(".json")).collect();
    names.sort();
    let mut out: Named = names.into_iter().filter_map(|n| {
        let mut r = read(&dir().join(&n))?;
        let name = if truthy(&r["name"]) { text(&r["name"]) } else { stem(&n).into() };
        r["name"] = json!(first(cut(&name, 40), "?"));
        Some((n, r))
    }).collect();
    let made = |r: &J| if is_num(&r["created"], 0.0, 1e11) { r["created"].as_f64().unwrap_or(0.0) } else { 0.0 };
    out.sort_by(|a, b| made(&a.1).total_cmp(&made(&b.1)).then_with(|| a.0.cmp(&b.0)));
    out
}
pub fn first(s: String, or: &str) -> String { if s.is_empty() { or.into() } else { s } }
/// Saves a route; without a file name it gets a free one. Returns the file name.
pub fn save(r: &J, file: Option<&str>) -> std::io::Result<String> {
    std::fs::create_dir_all(dir())?;
    let name = file.map_or_else(|| {
        let base: String = text(&r["name"]).chars().filter(|c| c.is_alphanumeric() || matches!(c, '_' | '-' | ' ')).collect();
        let base = first(cut(&base, 40), "trasa");
        (1..).map(|i| if i == 1 { format!("{base}.json") } else { format!("{base} ({i}).json") }).find(|f| !dir().join(f).exists()).unwrap()
    }, Into::into);
    write_atomic(&dir().join(&name), &serde_json::to_vec(r)?)?;
    Ok(name)
}
/// A name for a new route: "Trasa 2 - 6 stołów".
pub fn free_name(r: &J) -> String {
    let used: Vec<String> = list().into_iter().map(|x| text(&x.1["name"])).collect();
    let mut set = used.clone();
    set.sort();
    set.dedup();
    let mut i = set.len() + 1;
    loop {
        let n = say!("Trasa %d", i);
        if !used.iter().any(|u| *u == n || u.starts_with(&format!("{n} "))) { return format!("{n} - {}", text::tables(counts(r).0)) }
        i += 1;
    }
}
/// The routes that come with the program.
pub fn builtin() -> Named {
    let all: Vec<J> = serde_json::from_slice(pack::ui("routes.json")).unwrap_or_default();
    all.into_iter().enumerate().filter_map(|(i, r)| { let mut r = check(r)?; r["builtin"] = json!(true); Some((format!("{BUILTIN}{}", i + 1), r)) }).collect()
}

// ---- where the tables of a route stand
/// Where the tables stand: saved in the file (corrected by hand, for example) or worked out from the recording.
pub fn map(r: &mut J) -> Vec<String> {
    let n = counts(r).0;
    if let Some(a) = r["map"].as_array() { if a.len() == n { return a.iter().map(text).collect() } }
    let m = guess(r);
    let m = if m.len() == n { m } else { (0..n).map(|i| SLOTS[i % 6].0.to_string()).collect() };
    r["map"] = json!(m);
    m
}
fn off(a: f64, b: f64) -> f64 { ((a - b + 180.0).rem_euclid(360.0) - 180.0).abs() }
/// Adds up the recorded steps and turns and looks for the placing that fits the room best (tables, lanes, the safe). The sign
/// at the end says from which side the table is reached: "A1>" from the right, "B1<" from the left.
fn guess(r: &J) -> Vec<String> {
    let c360 = r["c360"].as_f64().filter(|c| *c != 0.0).unwrap_or(8000.0);
    let (mut legs, mut yaw) = (vec![], 0.0f64);
    for s in stops(r) { // the shift of every leg, seen from the start
        let (mut held, mut last, mut x, mut y): (Vec<&str>, f64, f64, f64) = (vec![], 0.0, 0.0, 0.0);
        let end = json!([s["dur"].as_f64().unwrap_or(0.0), "", ""]);
        for e in s["events"].as_array().into_iter().flatten().chain([&end]) {
            let on = |k: &str| held.contains(&k) as i32 as f64;
            let (f, r) = (on("W") - on("S"), on("D") - on("A"));
            let t = e[0].as_f64().unwrap_or(0.0);
            if f != 0.0 || r != 0.0 {
                let v = (t - last).max(0.0) * if on("SHIFT") > 0.0 { 1.5 } else { 1.0 } / f.hypot(r);
                let a = yaw.to_radians();
                x += (f * a.sin() + r * a.cos()) * v;
                y += (f * a.cos() - r * a.sin()) * v;
            }
            last = t;
            let k = e[2].as_str().unwrap_or("");
            match e[1].as_str() { Some("m") => yaw += e[2].as_f64().unwrap_or(0.0) * 360.0 / c360, Some("d") => if !held.contains(&k) { held.push(k) }, Some("u") => held.retain(|h| *h != k), _ => {} }
        }
        legs.push((kind(s), x, y, yaw));
    }
    let spots: Vec<(usize, char, f64, f64, f64)> = SLOTS.iter().enumerate().flat_map(|(i, s)| [(i, '<', s.1 - LANE, s.2, 90.0), (i, '>', s.1 + LANE, s.2, 270.0)]).collect();
    let tables = counts(r).0;
    let late = |i: usize| if i < tables { 0.0 } else { 1.5 }; // n tables are usually the first n places
    #[derive(Clone)]
    struct Way { cost: f64, used: Vec<(usize, char)>, x: f64, y: f64, home: (f64, f64) }
    let mut best: Option<(f64, Vec<(usize, char)>)> = None;
    for base in [270.0, 90.0] {
        for tilt in (-45..=45).step_by(15) {
            let h0 = base + tilt as f64;
            let (co, si) = (f64::cos(f64::to_radians(h0)), f64::sin(f64::to_radians(h0)));
            for speed in [3.0, 3.7] {
                let mut beam: Vec<Way> = spots.iter().filter(|s| off(h0, s.4) <= 60.0).map(|s| Way { cost: off(h0, s.4) / 90.0 + late(s.0), used: vec![(s.0, s.1)], x: s.2, y: s.3, home: (s.2, s.3) }).collect();
                for (kind, dx, dy, yw) in &legs {
                    let (wx, wy) = ((dx * co + dy * si) * speed, (dy * co - dx * si) * speed);
                    let mut next = vec![];
                    for w in &beam {
                        let mut go = |n: Option<(usize, char)>, x: f64, y: f64, face: f64| {
                            let mut c = (x - w.x - wx).hypot(y - w.y - wy) * if *kind == "home" { 0.5 } else { 1.0 };
                            c += (off(h0 + yw, face) - 50.0).max(0.0) / 20.0;
                            c += n.map_or(0.0, |n| late(n.0));
                            next.push(Way { cost: w.cost + c, used: w.used.iter().copied().chain(n).collect(), x, y, home: w.home });
                        };
                        match *kind {
                            "table" => for s in &spots { if w.used.len() >= 6 || !w.used.iter().any(|u| u.0 == s.0) { go(Some((s.0, s.1)), s.2, s.3, s.4) } },
                            "safe" => go(None, SAFE.0, SAFE.1, 0.0),
                            _ => go(None, w.home.0, w.home.1, h0),
                        }
                    }
                    next.sort_by(|a, b| a.cost.total_cmp(&b.cost));
                    next.truncate(80);
                    beam = next;
                }
                if let Some(w) = beam.first() { if best.as_ref().is_none_or(|b| w.cost < b.0) { best = Some((w.cost, w.used.clone())) } }
            }
        }
    }
    best.map_or(vec![], |b| b.1.iter().map(|u| format!("{}{}", SLOTS[u.0].0, u.1)).collect())
}

// ---- the line on the map: 4 lanes (x) and 5 cross passages (y)
const LANES: [f64; 4] = [-4.75, -1.65, 1.65, 4.75];
const ROWS: [f64; 5] = [2.05, 0.0, -1.75, -3.5, -5.2];
type Node = (usize, usize);
/// The shortest way along the lanes between two points: (length, points).
fn walk(a: Node, b: Node) -> (f64, Vec<Node>) {
    let (mut dist, mut prev, mut open): (BTreeMap<Node, f64>, BTreeMap<Node, Node>, Vec<(f64, Node)>) = (BTreeMap::from([(a, 0.0)]), BTreeMap::new(), vec![(0.0, a)]);
    while !open.is_empty() {
        let i = (0..open.len()).min_by(|x, y| open[*x].0.total_cmp(&open[*y].0).then_with(|| open[*x].1.cmp(&open[*y].1))).unwrap();
        let (d, u) = open.swap_remove(i);
        if u == b {
            let mut path = vec![b];
            while let Some(p) = prev.get(path.last().unwrap()) { path.push(*p) }
            path.reverse();
            return (d, path);
        }
        if d > dist[&u] { continue }
        let (i, j) = u;
        let mut near: Vec<(Node, f64)> = [j.checked_sub(1), Some(j + 1)].into_iter().flatten().filter(|k| *k < ROWS.len()).map(|k| ((i, k), (ROWS[k] - ROWS[j]).abs())).collect();
        if j % 2 == 0 { // across only above, between and below the tables
            near.extend([i.checked_sub(1), Some(i + 1)].into_iter().flatten().filter(|k| *k < LANES.len()).map(|k| ((k, j), (LANES[k] - LANES[i]).abs() * if j == 2 { 1.5 } else { 1.0 })));
        }
        for (v, w) in near { if d + w < *dist.get(&v).unwrap_or(&1e9) { dist.insert(v, d + w); prev.insert(v, u); open.push((d + w, v)) } }
    }
    (1e9, vec![a, b])
}
/// The line of a route: slots are the places of its tables, kinds the points after table 1. One list of points (metres) a leg.
pub fn path(slots: &[String], kinds: &[&str]) -> Vec<Vec<(f64, f64)>> {
    let mut left = slots.iter().map(|s| s.as_str());
    let Some(one) = left.next() else { return vec![] };
    let mut order = vec![one];
    for k in kinds { order.push(match *k { "table" => match left.next() { Some(s) => s, None => return vec![] }, "safe" => "safe", _ => "home" }) }
    let nodes = |o: &str| -> Vec<Node> {
        if o == "safe" { return vec![(1, 0), (2, 0)] }
        let (cx, cy) = slot(o);
        let row = ROWS.iter().position(|r| *r == cy).unwrap_or(1);
        let sides: &[f64] = match &o[2..] { "<" => &[-1.0], ">" => &[1.0], _ => &[-1.0, 1.0] };
        sides.iter().map(|sd| { let x = cx + sd * LANE; ((0..4).min_by(|a, b| (LANES[*a] - x).abs().total_cmp(&(LANES[*b] - x).abs())).unwrap(), row) }).collect()
    };
    let cost = |a: Node, b: Node, o: &str| walk(a, b).0 + if o == "safe" { (LANES[b.0] - SAFE.0).abs() } else { 0.0 };
    let mut best: Option<(f64, Vec<Node>)> = None;
    let less = |a: &(f64, Vec<Node>), b: &(f64, Vec<Node>)| a.0.total_cmp(&b.0);
    for start in nodes(order[0]) {
        let mut layer = vec![(if matches!(start.0, 1 | 2) { 0.0 } else { 0.4 }, vec![start])]; // the middle lanes are more comfortable
        for o in &order[1..] {
            let to = if *o == "home" { vec![start] } else { nodes(o) };
            layer = to.into_iter().map(|b| layer.iter().map(|(c, p)| (c + cost(*p.last().unwrap(), b, o), p.iter().copied().chain([b]).collect::<Vec<_>>())).min_by(less).unwrap()).collect();
        }
        let w = layer.into_iter().min_by(less).unwrap();
        if best.as_ref().is_none_or(|b| w.0 < b.0) { best = Some(w) }
    }
    let p = best.unwrap().1;
    (1..order.len()).map(|i| {
        let mut l: Vec<(f64, f64)> = walk(p[i - 1], p[i]).1.into_iter().map(|(a, b)| (LANES[a], ROWS[b])).collect();
        if order[i] == "safe" { l.push(SAFE) }
        if order[i - 1] == "safe" { l.insert(0, SAFE) }
        l
    }).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    /// The ready routes: their places are found again from the recording alone.
    #[test] fn ready_routes() {
        let all = builtin();
        assert_eq!(all.iter().map(|r| counts(&r.1).0).collect::<Vec<_>>(), [1, 2, 3, 4, 5, 6]);
        for (id, mut r) in all {
            let known = map(&mut r);
            r.as_object_mut().unwrap().shift_remove("map");
            assert_eq!(map(&mut r), known, "{id}");
            let kinds: Vec<String> = stops(&r).iter().map(|s| kind(s).into()).collect();
            assert_eq!(path(&known, &kinds.iter().map(|k| k.as_str()).collect::<Vec<_>>()).len(), kinds.len());
        }
    }
    /// A route file cannot press other keys or do anything wild.
    #[test] fn bad_files() {
        let good = builtin().remove(1).1;
        for e in [json!([399, "d", "ALT"]), json!([399, "d", "F9"]), json!([399, "m", 1.5, 0]), json!([399, "m", 1_000_000_000, 0]), json!([399, "x", "W"]), json!([500, "d", "W"]), json!(["1", "d", "W"]), json!([])] {
            let mut r = good.clone();
            r["stops"][0]["events"].as_array_mut().unwrap().push(e.clone());
            assert!(check(r).is_none(), "{e}");
        }
        for r in [json!(null), json!([1]), json!({"version": 2, "stops": []}), json!({"version": 9, "stops": good["stops"]})] { assert!(check(r).is_none()) }
        assert!(check(good).is_some());
    }
    /// Against what the Python version said.
    #[test] fn same_as_python() {
        let from = env("HARVEST_ROUTES_REF");
        if from.is_empty() { return }
        let raw = std::fs::read(from.trim()).unwrap();
        let all: Vec<J> = serde_json::from_slice(&raw).unwrap();
        assert!(!all.is_empty());
        println!("{} routes", all.len());
        for (i, c) in all.iter().enumerate() {
            let r = check(c["route"].clone());
            assert_eq!(r.is_some(), c["ok"] == json!(true), "{i} {}", c["name"]);
            let Some(mut r) = r else { continue };
            let kinds: Vec<String> = stops(&r).iter().map(|s| kind(s).into()).collect();
            let m = map(&mut r);
            assert_eq!(json!(m), c["map"], "{i} {}", c["name"]);
            let p = path(&m, &kinds.iter().map(|k| k.as_str()).collect::<Vec<_>>());
            assert_eq!(json!(p), c["legs"], "{i} {}", c["name"]);
        }
    }
}
