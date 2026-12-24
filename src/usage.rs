//! How much of the PC the program takes: itself, the macro's process and its window (nothing else is ever opened).
//! CPU is a share of the whole processor, as in Task Manager; RAM is the memory only these processes use.
use crate::util::*;
use std::{collections::{HashMap, HashSet}, time::Instant};
use windows::Win32::{Foundation::*, System::{Diagnostics::ToolHelp::*, ProcessStatus::*, SystemInformation::*, Threading::*}};

pub struct Usage { total: f64, cores: f64, pids: Vec<u32>, pids_at: Option<Instant>, last: HashMap<u32, u64>, at: Instant, /// since average() was last asked: CPU, RAM, how many times
    sum: [f64; 3], /// since the start
    all: [f64; 3] }
struct Handle(HANDLE);
impl Drop for Handle { fn drop(&mut self) { unsafe { let _ = CloseHandle(self.0); } } }
fn round(v: f64, n: i32) -> f64 { let k = 10f64.powi(n); (v * k).round() / k }

impl Usage {
    pub fn new() -> Usage {
        let mut ms = MEMORYSTATUSEX { dwLength: size_of::<MEMORYSTATUSEX>() as u32, ..Default::default() };
        let total = if unsafe { GlobalMemoryStatusEx(&mut ms) }.is_ok() { ms.ullTotalPhys as f64 / 1048576.0 } else { 1.0 };
        Usage { total, cores: std::thread::available_parallelism().map_or(1, |n| n.get()) as f64, pids: vec![], pids_at: None, last: HashMap::new(), at: Instant::now(), sum: [0.0; 3], all: [0.0; 3] }
    }
    /// core: the macro's process, window: the process of the window. [CPU, RAM, average CPU, average RAM, average RAM %]
    pub fn sample(&mut self, core: u32, window: u32) -> Option<J> {
        if self.pids_at.is_none_or(|t| t.elapsed().as_secs() > 30) || [core, window].iter().any(|p| *p != 0 && !self.pids.contains(p)) {
            (self.pids, self.pids_at) = (family(core, window), Some(Instant::now()));
        }
        let (mut cur, mut ram, wall) = (HashMap::new(), 0.0, self.at.elapsed().as_secs_f64().max(0.1));
        for p in &self.pids { if let Some((t, m)) = measure(*p) { cur.insert(*p, t); ram += m as f64 / 1048576.0 } }
        let spent: u64 = cur.iter().filter_map(|(p, t)| Some(t.saturating_sub(*self.last.get(p)?))).sum();
        let first = self.last.is_empty();
        (self.last, self.at) = (cur, Instant::now());
        if first { return None }
        let cpu = 100.0 * spent as f64 / 1e7 / wall / self.cores;
        for s in [&mut self.sum, &mut self.all] { s[0] += cpu; s[1] += ram; s[2] += 1.0 }
        let a = self.all;
        Some(json!([round(cpu, 2), ram as i64, round(a[0] / a[2], 2), (a[1] / a[2]) as i64, round(100.0 * a[1] / a[2] / self.total, 1)]))
    }
    /// The average since the last question: CPU %, RAM MB, RAM %.
    pub fn average(&mut self) -> (f64, i64, f64) {
        let [c, m, n] = std::mem::take(&mut self.sum);
        if n == 0.0 { (0.0, 0, 0.0) } else { (round(c / n, 2), (m / n) as i64, round(100.0 * m / n / self.total, 2)) }
    }
}
fn family(core: u32, window: u32) -> Vec<u32> {
    let me = std::process::id();
    let mut out: HashSet<u32> = [me, core, window].into_iter().filter(|p| *p != 0).collect();
    let mut parent = vec![];
    if window != 0 {
        unsafe {
            if let Ok(s) = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0) {
                let s = Handle(s);
                let mut e = PROCESSENTRY32W { dwSize: size_of::<PROCESSENTRY32W>() as u32, ..Default::default() };
                let mut more = Process32FirstW(s.0, &mut e).is_ok();
                while more { parent.push((e.th32ProcessID, e.th32ParentProcessID)); more = Process32NextW(s.0, &mut e).is_ok() }
            }
        }
        for _ in 0..3 { let more: Vec<u32> = parent.iter().filter(|(_, up)| *up == window || out.contains(up) && *up != me && *up != core).map(|x| x.0).collect(); out.extend(more) }
    }
    let mut v: Vec<u32> = out.into_iter().collect();
    v.sort();
    v
}
/// CPU time (in 100 ns) and private memory (in bytes) of a process.
fn measure(pid: u32) -> Option<(u64, u64)> {
    unsafe {
        let h = Handle(OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid).ok()?);
        let mut t = [FILETIME::default(); 4];
        let [c, x, k, u] = &mut t;
        GetProcessTimes(h.0, c, x, k, u).ok()?;
        let mut m = PROCESS_MEMORY_COUNTERS_EX2 { cb: size_of::<PROCESS_MEMORY_COUNTERS_EX2>() as u32, ..Default::default() };
        let p = &mut m as *mut _ as *mut PROCESS_MEMORY_COUNTERS;
        let mut ram = 0;
        if K32GetProcessMemoryInfo(h.0, p, m.cb).as_bool() { ram = if m.PrivateWorkingSetSize > 0 { m.PrivateWorkingSetSize } else { m.PrivateUsage } }
        else { // an older Windows knows the shorter form
            let n = size_of::<PROCESS_MEMORY_COUNTERS_EX>() as u32;
            m.cb = n;
            if K32GetProcessMemoryInfo(h.0, p, n).as_bool() { ram = m.PrivateUsage }
        }
        let ft = |f: &FILETIME| (f.dwHighDateTime as u64) << 32 | f.dwLowDateTime as u64;
        Some((ft(&t[2]) + ft(&t[3]), ram as u64))
    }
}
