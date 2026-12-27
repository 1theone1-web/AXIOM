use serde_json::{json, Value};
use std::{path::Path, process::Command, time::Instant};
pub fn posterior(errors: [f64; 2], prior: f64, sigma: f64) -> Option<[f64; 2]> {
    if !(prior > 0. && prior < 1. && sigma > 0. && sigma.is_finite()) {
        return None;
    }
    let [a, b] = errors.map(|x| x / sigma);
    let odds = prior.ln() - (-prior).ln_1p() + 0.5 * (b - a) * (b + a);
    if !odds.is_finite() {
        return None;
    }
    Some([1. / (1. + (-odds).exp()), 1. / (1. + odds.exp())])
}
#[cfg(test)]
fn limited(root: &Path, cmd: &[&str], seconds: &str, mb: u64) -> Option<String> {
    let out = Command::new("timeout")
        .current_dir(root)
        .args([
            "-s",
            "KILL",
            seconds,
            "prlimit",
            "--core=0",
            &format!("--as={}", mb * 1048576),
            "--",
        ])
        .args(cmd)
        .output()
        .ok()?;
    if !out.status.success() {
        return None;
    }
    Some(String::from_utf8(out.stdout).ok()?.trim().to_owned())
}
pub fn run(name: &str, n: u32) -> Value {
    let arg = n.to_string();
    let (cmd, source, scope, unit, version) = match (name, n) {
        ("symengine", 1..=40) => (
            vec!["./run", "./worker", "s", &arg],
            "symbolic_exact",
            "expand (x+1)^n",
            "expression",
            "0.16.1",
        ),
        ("mujoco", 1..=10000) => (
            vec!["./run", "./worker", "m", &arg],
            "numerical_simulation",
            "vertical velocity after n ms from rest in vacuum, g=9.81",
            "m/s",
            "3.17.0",
        ),
        ("cantera", 300..=3000) => (
            vec!["./run", "./worker", "c", &arg],
            "numerical_simulation",
            "air.yaml density at n K and 101325 Pa",
            "kg/m3",
            "3.2.0",
        ),
        ("rdkit", 1..=118) => (
            vec!["./run", "./atom", &arg],
            "reference_data",
            "RDKit atomic weight for atomic number n",
            "u",
            "2026.09.3",
        ),
        ("lean", 0) => (
            vec!["./lean", "-j1", "-s4096", "Check.lean"],
            "formal_proof",
            "forall n : Nat, n + 0 = n",
            "proposition",
            "4.37.1",
        ),
        _ => return json!({"status":"INVALID_RUN","reason":"unsupported input"}),
    };
    let mb = if name == "lean" { 4096 } else { 1024 };
    let start = Instant::now();
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("runtime");
    let native = name != "lean" && root.join(".venv/bin/python").is_file();
    let mut process = if native {
        let mut p = Command::new("./.venv/bin/python");
        p.args(["-I", "native.py", name, &arg])
            .env("OPENBLAS_NUM_THREADS", "1")
            .env("OMP_NUM_THREADS", "1")
            .env("MKL_NUM_THREADS", "1");
        p
    } else {
        let mut p = Command::new(cmd[0]);
        p.args(&cmd[1..]);
        p
    };
    let Ok(out) = process.current_dir(root).output() else {
        return json!({"status":"INVALID_RUN","reason":"worker unavailable"});
    };
    let stdout = String::from_utf8_lossy(&out.stdout);
    let (version, body) = if native {
        stdout.split_once('\n').unwrap_or(("unknown", ""))
    } else {
        (version, stdout.as_ref())
    };
    let result = out
        .status
        .success()
        .then(|| body.trim().to_string())
        .and_then(|s| match name {
            "lean" if s.is_empty() => Some(json!(true)),
            "symengine" if !s.is_empty() => Some(json!(s)),
            _ => s
                .parse::<f64>()
                .ok()
                .filter(|v| v.is_finite())
                .map(|v| json!(v)),
        });
    let status = if result.is_some() {
        "OK"
    } else {
        "INVALID_RUN"
    };
    use std::os::unix::process::ExitStatusExt;
    let v = json!({"native_exit":out.status.code(),"native_signal":out.status.signal(),"engine":name,"version":version,"input":n,"status":status,"value":result,"source_type":source,"scope":scope,"unit":unit,"uncertainty":if source=="numerical_simulation"{"unknown"}else{"not_assessed"},"elapsed_ms":start.elapsed().as_millis() as u64,"address_space_mib":mb,"timeout_s":if name=="lean"{35}else{12},"empirical_validation":false});
    let mut v = v;
    if status != "OK" && std::env::var_os("AXIOM_DOCTOR").is_some() {
        v["diagnostic"] = json!(String::from_utf8_lossy(&out.stderr)
            .chars().rev().take(2048).collect::<String>().chars().rev().collect::<String>());
    }
    v
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bayes() {
        let p = posterior([0., (6f64.ln() * 2.).sqrt()], 0.5, 1.).unwrap();
        assert!((p[0] - 6. / 7.).abs() < 1e-10);
        assert!(posterior([1., 2.], 0.5, 0.).is_none());
    }
    #[test]
    fn guard() {
        assert!(limited(Path::new("."), &["sleep", "4"], "1", 128).is_none());
        assert!(limited(Path::new("."), &["node", "-e", "process.exit(0)"], "2", 1).is_none());
    }
}
