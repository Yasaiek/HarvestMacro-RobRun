//! The languages of the program. The texts in the code are Polish; lang/*.json hold the others.
use crate::{pack, util::*};
use std::{collections::HashMap, fmt::Display, sync::RwLock};

pub const LANGS: [(&str, &str); 8] = [("pl", "Polski"), ("en", "English"), ("de", "Deutsch"), ("es", "Español"), ("fr", "Français"), ("pt", "Português"), ("ru", "Русский"), ("uk", "Українська")];
struct Now { lang: &'static str, texts: HashMap<String, String>, keys: Vec<(String, String)> }
static NOW: RwLock<Option<Now>> = RwLock::new(None);

pub fn known(l: &str) -> Option<&'static str> { LANGS.iter().find(|x| x.0 == l).map(|x| x.0) }
/// The first start: the language of Windows (an unknown one: English).
pub fn of_windows() -> &'static str {
    match unsafe { windows::Win32::Globalization::GetUserDefaultUILanguage() } & 0x3ff { 0x15 => "pl", 0x07 => "de", 0x0a => "es", 0x0c => "fr", 0x16 => "pt", 0x19 => "ru", 0x22 => "uk", _ => "en" }
}
pub fn set_lang(l: &'static str) {
    let mut texts = HashMap::new();
    if l != "pl" {
        for f in ["en", l] { // what a language does not have is shown in English
            if let Ok(J::Object(m)) = serde_json::from_slice(pack::ui(&format!("lang/{f}.json"))) { texts.extend(m.into_iter().map(|(k, v)| (k, text(&v)))) }
        }
    }
    let keys = NOW.read().unwrap().as_ref().map_or(vec![], |n| n.keys.clone());
    *NOW.write().unwrap() = Some(Now { lang: l, texts, keys });
}
/// The keys the player assigned: "F8" in a text becomes the key that does it.
pub fn set_keys(k: Vec<(String, String)>) { if let Some(n) = NOW.write().unwrap().as_mut() { n.keys = k } }
pub fn lang() -> &'static str { NOW.read().unwrap().as_ref().map_or("en", |n| n.lang) }
/// For the macro: its texts and keys.
pub fn for_core() -> (J, J) { NOW.read().unwrap().as_ref().map_or((json!({}), json!({})), |n| (json!(n.texts), J::Object(n.keys.iter().map(|(a, b)| (a.clone(), json!(b))).collect()))) }

pub fn tr(k: &str) -> String {
    let g = NOW.read().unwrap();
    let Some(n) = g.as_ref() else { return k.into() };
    let t = n.texts.get(k).map_or(k, |s| s.as_str());
    if n.keys.iter().all(|(a, b)| a == b) { return t.into() }
    keys_in(t, &n.keys)
}
fn keys_in(t: &str, keys: &[(String, String)]) -> String {
    let (c, mut out, mut i): (Vec<char>, String, usize) = (t.chars().collect(), String::new(), 0);
    let word = |c: Option<&char>| c.is_some_and(|c| c.is_alphanumeric() || *c == '_');
    while i < c.len() {
        if c[i] == 'F' && !(i > 0 && word(c.get(i - 1))) {
            let n = c[i + 1..].iter().take_while(|x| word(Some(x))).count();
            let k: String = c[i..=i + n].iter().collect();
            if let Some(x) = keys.iter().find(|x| x.0 == k) { out += &x.1; i += n + 1; continue }
        }
        out.push(c[i]);
        i += 1;
    }
    out
}
/// Puts the values where a text has %d and %s.
pub fn fill(t: &str, a: &[&dyn Display]) -> String {
    let (mut out, mut a, mut c) = (String::new(), a.iter(), t.chars());
    while let Some(x) = c.next() {
        if x != '%' { out.push(x); continue }
        match c.next() { Some('%') => out.push('%'), Some('d' | 's' | 'r') => if let Some(v) = a.next() { out += &v.to_string() }, Some(o) => { out.push('%'); out.push(o) } None => out.push('%') }
    }
    out
}
#[macro_export]
macro_rules! say { ($t:expr) => { $crate::text::tr($t) }; ($t:expr, $($a:expr),+) => { $crate::text::fill(&$crate::text::tr($t), &[$(&$a),+]) } }

pub fn tables(n: usize) -> String {
    let few = matches!(n % 10, 2..=4) && !matches!(n % 100, 12..=14);
    let slav = |a: &'static str, b, c| if n % 10 == 1 && n % 100 != 11 { a } else if few { b } else { c };
    let two = |a: &'static str, b| if n == 1 { a } else { b };
    let w = match lang() {
        "en" => two("table", "tables"), "de" => two("Tisch", "Tische"), "es" | "pt" => two("mesa", "mesas"), "fr" => two("table", "tables"),
        "ru" => slav("стол", "стола", "столов"), "uk" => slav("стіл", "столи", "столів"),
        _ => if n == 1 { "stół" } else if few { "stoły" } else { "stołów" },
    };
    format!("{n} {w}")
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn fills() { assert_eq!(fill("%d z %s, 100%%", &[&3, &"pięciu"]), "3 z pięciu, 100%"); }
    #[test] fn swaps_keys() {
        let k = [("F8", "F10"), ("F1", "HOME"), ("F10", "F8")].map(|(a, b)| (a.to_string(), b.to_string()));
        assert_eq!(keys_in("F8, F10 (F1) i F12 oraz xF8 F88", &k), "F10, F8 (HOME) i F12 oraz xF8 F88");
    }
}
