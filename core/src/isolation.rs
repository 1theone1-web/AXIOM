use serde_json::{json, Value};
use std::{
    fs::OpenOptions,
    io::{Read, Write},
    os::unix::process::{CommandExt, ExitStatusExt},
    path::Path,
    process::{Command, ExitStatus, Stdio},
    time::{Duration, Instant},
};
pub trait IsolatedEngineWorker {
    fn request(&self, input: Value) -> Value;
}
pub struct Local<'a>(pub &'a Path);
impl IsolatedEngineWorker for Local<'_> {
    fn request(&self, input: Value) -> Value {
        let name = input["engine"].as_str().unwrap_or("");
        let mb = if name == "lean" || name == "lean_identity" {
            4096
        } else {
            1024
        };
        let timeout=if name=="lean" || name=="lean_identity" { 35000 } else { 12000 };
        let mut v = measure(&input, mb, timeout)
            .unwrap_or_else(|e| json!({"status":"INVALID_RUN","reason":e.to_string()}));
        v["engine"] = json!(name);
        v["request"] = input;
        v["address_space_mib"] = json!(mb);
        v["timeout_ms"] = json!(timeout);
        let line = format!("{v}\n");
        if OpenOptions::new()
            .create(true)
            .append(true)
            .open(self.0.join("workers.jsonl"))
            .and_then(|mut f| {
                f.write_all(line.as_bytes())?;
                f.sync_data()
            })
            .is_err()
        {
            return json!({"status":"INVALID_RUN","reason":"ledger unavailable"});
        }
        v
    }
}
fn measure(input: &Value, mb: u64, ms: u64) -> std::io::Result<Value> {
    let start = Instant::now();
    let mut c = Command::new("prlimit")
        .args(["--core=0", &format!("--as={}", mb * 1048576), "--"])
        .arg(std::env::current_exe()?)
        .arg("--worker")
        .process_group(0)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()?;
    let pid = c.id() as i32;
    let sent = c
        .stdin
        .take()
        .unwrap()
        .write_all(input.to_string().as_bytes());
    let mut pipe = c.stdout.take().unwrap();
    let reader = std::thread::spawn(move || {
        let mut b = Vec::new();
        let _ = pipe.read_to_end(&mut b);
        b
    });
    let mut usage: libc::rusage = unsafe { std::mem::zeroed() };
    let mut status = 0;
    let mut timed = false;
    loop {
        let r = unsafe { libc::wait4(pid, &mut status, libc::WNOHANG, &mut usage) };
        if r == pid {
            break;
        }
        if r < 0 {
            let e = std::io::Error::last_os_error();
            if e.kind() == std::io::ErrorKind::Interrupted {
                continue;
            }
            return Err(e);
        }
        if start.elapsed() >= Duration::from_millis(ms) {
            timed = true;
            unsafe {
                libc::kill(-pid, libc::SIGKILL);
            }
        }
        std::thread::sleep(Duration::from_millis(5));
    }
    let elapsed = start.elapsed().as_secs_f64() * 1000.;
    let st = ExitStatus::from_raw(status);
    if !st.success() {
        unsafe {
            libc::kill(-pid, libc::SIGKILL);
        }
    }
    let bytes = reader.join().unwrap_or_default();
    let mut v = serde_json::from_slice::<Value>(&bytes)
        .ok()
        .filter(|v| v.is_object() && st.success() && sent.is_ok() && !timed)
        .unwrap_or(json!({"status":"INVALID_RUN"}));
    let millis = |t: libc::timeval| t.tv_sec as f64 * 1000. + t.tv_usec as f64 / 1000.;
    let cpu = millis(usage.ru_utime) + millis(usage.ru_stime);
    v["metrics"] = json!({"wall_ms":elapsed,"cpu_ms":cpu,"cpu_percent":100.*cpu/elapsed,"peak_kib":usage.ru_maxrss,"exit_code":st.code(),"signal":st.signal(),"timed_out":timed});
    Ok(v)
}
pub fn worker() {
    let p: Value = serde_json::from_reader(std::io::stdin().lock()).unwrap();
    let name = p["engine"].as_str().unwrap();
    let v = match name {
        "lean_identity" => crate::proof::lean(p["query"].as_str().unwrap()),
        "bullet" => {
            let g = p["g"].as_f64().unwrap();
            let t = p["t"].as_f64().unwrap();
            let (a, b) = unsafe { (super::fall(g, t, 128), super::fall(g, t, 256)) };
            json!({"status":"OK","value":[a,b],"source_type":"numerical_simulation"})
        }
        "ginac" => {
            let a: Vec<i32> = serde_json::from_value(p["a"].clone()).unwrap();
            let b: Vec<i32> = serde_json::from_value(p["b"].clone()).unwrap();
            let x =
                unsafe { super::identity(a.as_ptr(), a.len() as i32, b.as_ptr(), b.len() as i32) };
            json!({"status":if x<0{"INVALID_RUN"}else{"OK"},"value":x,"source_type":"symbolic_exact"})
        }
        "z3" => {
            let mut z = Command::new("z3")
                .args(["-in", "-T:3"])
                .stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .spawn()
                .unwrap();
            let a: Vec<i32> = serde_json::from_value(p["a"].clone()).unwrap();
            let b: Vec<i32> = serde_json::from_value(p["b"].clone()).unwrap();
            let expr = |v: Vec<i32>| {
                v.iter().rev().fold("0".to_string(), |s, c| {
                    let n = if *c < 0 {
                        format!("(- {})", c.unsigned_abs())
                    } else {
                        c.to_string()
                    };
                    format!("(+ {n} (* x {s}))")
                })
            };
            write!(
                z.stdin.take().unwrap(),
                "(set-logic QF_NRA)(declare-const x Real)(assert (distinct {} {}))(check-sat)",
                expr(a),
                expr(b)
            )
            .unwrap();
            let o = z.wait_with_output().unwrap();
            let s = String::from_utf8_lossy(&o.stdout);
            json!({"status":if o.status.success()&&matches!(s.trim(),"unsat"|"sat"){"OK"}else{"INVALID_RUN"},"value":s.trim(),"native_exit":o.status.code(),"native_signal":o.status.signal(),"source_type":"symbolic_exact"})
        }
        _ => super::adapter::run(name, p["n"].as_u64().unwrap() as u32),
    };
    println!("{v}");
}
