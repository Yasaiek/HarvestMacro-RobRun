//! Finds the icons the game draws above the grow tables (growing, ready, empty) in a picture of the screen. The macro's
//! Python is too slow for that, so it calls this through a function pointer (see core.rs). It only looks at pixels.

const W: usize = 22;
const H: usize = 24;
const KINDS: usize = 3; // growing, ready, empty
static PICS: &[u8; W * H * KINDS] = include_bytes!("../assets/icons.bin");

struct Img { w: usize, h: usize, p: Vec<f32> }
struct Tpl { w: usize, h: usize, p: Vec<f32> } // mean 0, length 1
#[derive(Clone, Copy, Debug)]
pub struct Found { pub x: f32, pub y: f32, pub size: f32, pub kind: usize, pub score: f32 }

fn tpl(p: Vec<f32>, w: usize, h: usize) -> Tpl {
    let m = p.iter().sum::<f32>() / p.len() as f32;
    let l = p.iter().map(|v| (v - m) * (v - m)).sum::<f32>().sqrt().max(1e-6);
    Tpl { w, h, p: p.iter().map(|v| (v - m) / l).collect() }
}
fn half(p: &[f32], w: usize, h: usize) -> Vec<f32> {
    let (a, b) = (w / 2, h / 2);
    let mut o = Vec::with_capacity(a * b);
    for y in 0..b { for x in 0..a { let i = y * 2 * w + x * 2; o.push((p[i] + p[i + 1] + p[i + w] + p[i + w + 1]) / 4.0) } }
    o
}
fn patterns() -> &'static ([Tpl; KINDS], [Tpl; KINDS]) {
    static T: std::sync::OnceLock<([Tpl; KINDS], [Tpl; KINDS])> = std::sync::OnceLock::new();
    T.get_or_init(|| {
        let raw = |k: usize| PICS[k * W * H..(k + 1) * W * H].iter().map(|v| *v as f32).collect::<Vec<f32>>();
        ([0, 1, 2].map(|k| tpl(raw(k), W, H)), [0, 1, 2].map(|k| tpl(half(&raw(k), W, H), W / 2, H / 2)))
    })
}
/// Smaller copy; each pixel is the mean of the area it covers (through a table of sums).
struct Sums { w: usize, h: usize, s: Vec<f64> }
impl Sums {
    fn new(i: &Img) -> Sums {
        let (w, h) = (i.w + 1, i.h + 1);
        let mut s = vec![0f64; w * h];
        for y in 1..h { let mut r = 0f64; for x in 1..w { r += i.p[(y - 1) * i.w + x - 1] as f64; s[y * w + x] = s[(y - 1) * w + x] + r } }
        Sums { w, h, s }
    }
    fn at(&self, x: f32, y: f32) -> f64 {
        let (x, y) = (x.clamp(0.0, self.w as f32 - 1.001) as f64, y.clamp(0.0, self.h as f32 - 1.001) as f64);
        let (i, j) = (x as usize, y as usize);
        let (a, b, o) = (x - i as f64, y - j as f64, j * self.w + i);
        (self.s[o] * (1.0 - a) + self.s[o + 1] * a) * (1.0 - b) + (self.s[o + self.w] * (1.0 - a) + self.s[o + self.w + 1] * a) * b
    }
    /// w x h cells of the given size, the first one starting at x, y.
    fn cells(&self, x: f32, y: f32, c: f32, w: usize, h: usize) -> Img {
        let mut p = Vec::with_capacity(w * h);
        let (mut up, mut dn) = (vec![0f64; w + 1], vec![0f64; w + 1]);
        for (i, v) in up.iter_mut().enumerate() { *v = self.at(x + i as f32 * c, y) }
        for j in 0..h {
            for (i, v) in dn.iter_mut().enumerate() { *v = self.at(x + i as f32 * c, y + (j + 1) as f32 * c) }
            for i in 0..w { p.push(((dn[i + 1] - dn[i] - up[i + 1] + up[i]) / (c * c) as f64) as f32) }
            std::mem::swap(&mut up, &mut dn);
        }
        Img { w, h, p }
    }
}
fn dot(a: &[f32], b: &[f32]) -> f32 {
    let (mut s, n) = ([0f32; 8], a.len() / 8 * 8);
    for (x, y) in a[..n].chunks_exact(8).zip(b[..n].chunks_exact(8)) { for i in 0..8 { s[i] += x[i] * y[i] } }
    s.iter().sum::<f32>() + a[n..].iter().zip(&b[n..]).map(|(x, y)| x * y).sum::<f32>()
}
/// How well the pattern fits at x, y (1 = exactly); weak = contrast too low to be an icon.
fn fit(i: &Img, t: &Tpl, x: usize, y: usize) -> f32 {
    let (mut s, mut q, mut d) = (0f32, 0f32, 0f32);
    for r in 0..t.h {
        let a = &i.p[(y + r) * i.w + x..][..t.w];
        d += dot(a, &t.p[r * t.w..][..t.w]);
        s += a.iter().sum::<f32>();
        q += dot(a, a);
    }
    let n = (t.w * t.h) as f32;
    let v = q - s * s / n;
    if v < n * 20.0 { 0.0 } else { d / v.sqrt() }
}
const STEP: f32 = 1.16;
/// px: BGRA rows of w pixels. small/big: the icon's width in the picture to look for.
pub fn icons(px: &[u8], w: usize, h: usize, small: f32, big: f32, least: f32) -> Vec<Found> {
    let img = Img { w, h, p: px.chunks_exact(4).map(|c| c[0].min(c[1]).min(c[2]) as f32).collect() };
    let sums = Sums::new(&img);
    let (fine, rough) = patterns();
    // the icon's outline takes 20 of the 22 columns
    let mut sizes = vec![];
    let mut s = small;
    while s < big * STEP { sizes.push(s); s *= STEP }
    // two threads: the game needs the processor more
    let one = |s: f32| {
            let c = s / 20.0 * 2.0; // one cell of the rough pattern
            let (a, b) = ((w as f32 / c) as usize, (h as f32 / c) as usize);
            let mut out = vec![];
            if a <= W / 2 || b <= H / 2 { return out }
            let im = sums.cells(0.0, 0.0, c, a, b);
            let (nx, ny) = (a - W / 2 + 1, b - H / 2 + 1);
            // most places are too plain to hold a white icon: they are skipped
            let sq = Sums::new(&Img { w: a, h: b, p: im.p.iter().map(|v| v * v).collect() });
            let sm = Sums::new(&im);
            let busy: Vec<bool> = (0..nx * ny).map(|i| {
                let (x, y) = (i % nx, i / nx);
                let area = |t: &Sums| { let g = |x: usize, y: usize| t.s[y * t.w + x]; g(x + W / 2, y + H / 2) - g(x, y + H / 2) - g(x + W / 2, y) + g(x, y) };
                let (n, m) = ((W / 2 * (H / 2)) as f64, area(&sm));
                area(&sq) - m * m / n > n * 250.0
            }).collect();
            for (k, t) in rough.iter().enumerate() {
                let m: Vec<f32> = (0..nx * ny).map(|i| if busy[i] { fit(&im, t, i % nx, i / nx) } else { 0.0 }).collect();
                for y in 0..ny { for x in 0..nx {
                    let v = m[y * nx + x];
                    if v < 0.68 { continue }
                    let near = |i: usize, n: usize| i.saturating_sub(1)..(i + 2).min(n);
                    if near(y, ny).all(|j| near(x, nx).all(|i| m[j * nx + i] <= v)) { out.push(Found { x: (x as f32 + W as f32 / 4.0) * c, y: (y as f32 + H as f32 / 4.0) * c, size: s, kind: k, score: v }) }
                } }
            }
            out
    };
    let part = |odd: usize| sizes.iter().enumerate().filter(|(i, _)| i % 2 == odd).flat_map(|(_, &s)| one(s)).collect::<Vec<Found>>();
    let mut found = std::thread::scope(|sc| {
        let other = sc.spawn(|| part(1));
        let mut a = part(0);
        a.extend(other.join().unwrap_or_default());
        a
    });
    found.sort_by(|a, b| b.score.total_cmp(&a.score));
    found.truncate(24);
    let mut good: Vec<Found> = vec![];
    for f in found {
        if good.iter().any(|g| (g.x - f.x).hypot(g.y - f.y) < g.size * 0.35 && g.score > 0.9) { continue }
        let Some(f) = polish(&sums, fine, f) else { continue };
        if f.score < least { continue }
        good.push(f);
    }
    good.sort_by(|a, b| b.score.total_cmp(&a.score));
    let mut out: Vec<Found> = vec![];
    for g in good { if !out.iter().any(|o| (o.x - g.x).hypot(o.y - g.y) < o.size.max(g.size) * 0.6) { out.push(g) } }
    out
}
/// Exact place and size of a roughly found icon, and which of the three it is.
fn polish(sums: &Sums, fine: &[Tpl; KINDS], f: Found) -> Option<Found> {
    let score = |k: usize, x: f32, y: f32, s: f32| {
        let c = s / 20.0;
        fit(&sums.cells(x - c * W as f32 / 2.0, y - c * H as f32 / 2.0, c, W, H), &fine[k], 0, 0)
    };
    let mut best = Found { score: 0.0, ..f };
    let (mut d, mut g) = (f.size / 20.0 * 1.2, 1.08f32);
    for round in 0..5 {
        let at = best;
        for k in 0..KINDS {
            if round > 1 && k != at.kind { continue }
            for z in [1.0 / g, 1.0, g] { for i in -1..=1 { for j in -1..=1 {
                let (x, y, s) = (at.x + i as f32 * d, at.y + j as f32 * d, at.size * z);
                let v = score(k, x, y, s);
                if v > best.score { best = Found { x, y, size: s, kind: k, score: v } }
            } } }
        }
        if best.score < 0.5 { return None }
        if (best.x, best.y, best.size) == (at.x, at.y, at.size) || round > 1 { d /= 2.0; g = 1.0 + (g - 1.0) / 2.0 }
    }
    Some(best)
}
/// For Python: out gets 5 numbers an icon (x, y, width, kind, score); returns how many icons.
pub extern "C" fn harvest_icons(px: *const u8, w: i32, h: i32, small: f32, big: f32, least: f32, out: *mut f32, max: i32) -> i32 {
    if px.is_null() || out.is_null() || w <= 0 || h <= 0 { return 0 }
    let px = unsafe { std::slice::from_raw_parts(px, w as usize * h as usize * 4) };
    let Ok(l) = std::panic::catch_unwind(|| icons(px, w as usize, h as usize, small, big, least)) else { return 0 };
    let n = l.len().min(max.max(0) as usize);
    for (i, f) in l[..n].iter().enumerate() { for (j, v) in [f.x, f.y, f.size, f.kind as f32, f.score].into_iter().enumerate() { unsafe { *out.add(i * 5 + j) = v } } }
    n as i32
}
