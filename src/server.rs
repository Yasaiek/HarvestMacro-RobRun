//! A tiny server only for the program's window: 127.0.0.1, a random port and a random password in the address.
use crate::{app::App, pack, util::*};
use std::{io::{BufRead, BufReader, Read, Write}, net::{TcpListener, TcpStream}, sync::{atomic::Ordering::*, Arc}, time::{Duration, Instant}};

const HEAD: &str = "Cache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nReferrer-Policy: no-referrer\r\nContent-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; connect-src 'self'; frame-ancestors 'none'\r\n";
const MAX: usize = 9 << 20;

/// Starts it; returns the address of the page.
pub fn start(app: &Arc<App>) -> std::io::Result<String> {
    let l = TcpListener::bind(("127.0.0.1", 0))?;
    let (port, key, app) = (l.local_addr()?.port(), rand_hex(48), app.clone());
    let url = format!("http://127.0.0.1:{port}/{key}/");
    spawn(move || for c in l.incoming().flatten() { let (app, key) = (app.clone(), key.clone()); spawn(move || { let _ = serve(c, &app, port, &key); }) });
    Ok(url)
}
fn same(a: &str, b: &str) -> bool { a.len() == b.len() && a.bytes().zip(b.bytes()).fold(0, |n, (a, b)| n | (a ^ b)) == 0 }
fn serve(c: TcpStream, app: &Arc<App>, port: u16, key: &str) -> std::io::Result<()> {
    let _ = c.set_nodelay(true);
    c.set_read_timeout(Some(Duration::from_secs(90)))?;
    c.set_write_timeout(Some(Duration::from_secs(20)))?;
    let (mut r, mut w) = (BufReader::new(c.try_clone()?), c);
    let own = format!("127.0.0.1:{port}");
    loop {
        let mut line = String::new();
        let mut top = r.by_ref().take(16384);
        if top.read_line(&mut line)? == 0 { return Ok(()) }
        let mut part = line.split_whitespace();
        let (method, path) = (part.next().unwrap_or("").to_string(), part.next().unwrap_or("").to_string());
        let (mut host, mut origin, mut len) = (String::new(), String::new(), 0usize);
        loop {
            let mut h = String::new();
            if top.read_line(&mut h)? == 0 { return Ok(()) }
            let h = h.trim_end();
            if h.is_empty() { break }
            let Some((k, v)) = h.split_once(':') else { continue };
            match k.to_ascii_lowercase().as_str() { "host" => host = v.trim().into(), "origin" => origin = v.trim().into(), "content-length" => len = v.trim().parse().unwrap_or(usize::MAX), _ => {} }
        }
        let mut send = |code: &str, kind: &str, body: &[u8], end: bool| -> std::io::Result<()> {
            let h = format!("HTTP/1.1 {code}\r\nContent-Type: {kind}; charset=utf-8\r\nContent-Length: {}\r\n{HEAD}{}\r\n", body.len(), if end { "Connection: close\r\n" } else { "" });
            w.write_all(h.as_bytes())?;
            w.write_all(body)
        };
        let js = "application/json";
        // only the window knows the password; a page of anybody else gets nothing
        let what = path.split('?').next().unwrap_or("").strip_prefix('/').and_then(|p| p.split_once('/')).filter(|p| host == own && same(p.0, key)).map(|p| p.1.to_string());
        match (method.as_str(), what.as_deref()) {
            ("GET", Some("")) => send("200 OK", "text/html", String::from_utf8_lossy(pack::ui("page.html")).replace("{{MARK}}", &app.mark).as_bytes(), false)?,
            ("GET", Some("pics")) => send("200 OK", js, pack::ui("pics.json"), false)?,
            ("GET", Some("boot")) => { let b = app.st().boot(&app.mark).to_string(); send("200 OK", js, b.as_bytes(), false)? }
            ("GET", Some("live")) => return live(w, app),
            ("GET", Some(_)) => send("404 Not Found", js, b"{}", false)?,
            ("POST", Some("do")) if len <= MAX && origin == format!("http://{own}") => {
                let mut b = vec![0; len];
                r.read_exact(&mut b)?;
                match serde_json::from_slice::<J>(&b) {
                    Ok(a) if a.is_object() => { let o = app.command(a["do"].as_str().unwrap_or(""), &a); send("200 OK", js, json!({"out": o.as_ref().ok(), "err": o.as_ref().err()}).to_string().as_bytes(), false)? }
                    _ => send("400 Bad Request", js, b"{}", false)?,
                }
            }
            _ => { send("403 Forbidden", js, b"{}", true)?; return Ok(()) }
        }
    }
}
/// The stream of the state: something is sent only when something changed.
fn live(mut w: TcpStream, app: &Arc<App>) -> std::io::Result<()> {
    w.write_all(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream; charset=utf-8\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n")?;
    struct Seat<'a>(&'a App);
    impl Drop for Seat<'_> { fn drop(&mut self) { *lock(&self.0.last_client) = Some(Instant::now()); self.0.clients.fetch_sub(1, SeqCst); } }
    app.clients.fetch_add(1, SeqCst);
    let _seat = Seat(app);
    let (mut last, mut line, mut ev, mut beat) = (J::Null, 0, app.st().events.back().map_or(0, |e| e.0), Instant::now());
    while !app.left() {
        let out = {
            let mut s = app.st();
            let mut now_ = s.state();
            let mut cmp = now_.clone();
            if let Some(a) = cmp["at"].as_array_mut() { a.remove(2); } // how long a leg has taken alone is not news
            (cmp != last).then(|| {
                last = cmp;
                now_["now"] = json!(now());
                now_["lines"] = json!(s.lines.iter().filter(|x| x.0 > line).map(|x| (&x.1, x.2)).collect::<Vec<_>>());
                now_["evs"] = json!(s.events.iter().filter(|x| x.0 > ev).map(|x| (x.1, &x.2)).collect::<Vec<_>>());
                (line, ev) = (now_["log"].as_u64().unwrap_or(0), now_["ev"].as_u64().unwrap_or(0));
                now_
            })
        };
        if let Some(o) = out { w.write_all(format!("data: {o}\n\n").as_bytes())?; beat = Instant::now() }
        else if beat.elapsed().as_secs() >= 5 { beat = Instant::now(); w.write_all(b": .\n\n")? }
        nap_ms(80);
    }
    Ok(())
}
