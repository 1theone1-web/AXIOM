use maryada::{EnclosureOps, Interval, IntervalOps};
use serde_json::{json, Value};
use std::process::Command;

fn invalid() -> Value {
    json!({"status":"INVALID_RUN","reason":"Use ordered finite endpoints and the correct number of operands"})
}

fn arb(op: &str, a: [f64; 2], b: [f64; 2]) -> Result<Vec<[f64; 2]>, &'static str> {
    let path = option_env!("AXIOM_ARB_PATH").ok_or("ARB_NOT_BUILT")?;
    let out = Command::new(path)
        .arg(op)
        .args(a.into_iter().chain(b).map(|x| format!("{x:e}")))
        .output()
        .map_err(|_| "ARB_UNAVAILABLE")?;
    if !out.status.success() {
        return Err("ARB_FAILED");
    }
    let text = std::str::from_utf8(&out.stdout).map_err(|_| "ARB_OUTPUT")?;
    let mut pairs = Vec::new();
    for line in text.lines() {
        let parts: Vec<f64> = line
            .split_whitespace()
            .map(str::parse)
            .collect::<Result<_, _>>()
            .map_err(|_| "ARB_OUTPUT")?;
        if parts.len() != 2 || parts[0] > parts[1] || parts.iter().any(|x| !x.is_finite()) {
            return Err("ARB_RANGE");
        }
        pairs.push([parts[0], parts[1]]);
    }
    if pairs.len()
        != if op == "sqr" && a[0] < 0. && a[1] > 0. {
            6
        } else {
            4
        }
    {
        return Err("ARB_OUTPUT");
    }
    Ok(pairs)
}

fn compare(m: [f64; 2], pairs: &[[f64; 2]]) -> (&'static str, [f64; 2]) {
    let lo = pairs.iter().map(|v| v[0]).fold(f64::INFINITY, f64::min);
    let hi = pairs.iter().map(|v| v[1]).fold(f64::NEG_INFINITY, f64::max);
    let status = if pairs.iter().any(|v| v[1] < m[0] || v[0] > m[1]) {
        "CONFLICT"
    } else if m == [lo, hi] {
        "MATCH"
    } else if m[0] <= lo && m[1] >= hi {
        "WIDER"
    } else {
        "INCONCLUSIVE"
    };
    (status, [lo, hi])
}

fn number(x: f64) -> Value {
    if x.is_finite() {
        json!(x)
    } else if x.is_sign_positive() {
        json!("+inf")
    } else {
        json!("-inf")
    }
}

pub fn verify(op: &str, a: [f64; 2], b: Option<[f64; 2]>) -> Value {
    let valid = |v: [f64; 2]| v[0].is_finite() && v[1].is_finite() && v[0] <= v[1];
    if !valid(a) || b.is_some_and(|v| !valid(v)) || matches!(op, "sqr" | "sqrt") == b.is_some() {
        return invalid();
    }
    let x = Interval::new(a[0], a[1]);
    let rhs = b.unwrap_or([0., 0.]);
    let y = Interval::new(rhs[0], rhs[1]);
    let val = match op {
        "add" => x + y,
        "sub" => x - y,
        "mul" => x * y,
        "div" => x / y,
        "sqr" => x.sqr(),
        "sqrt" => x.sqrt(),
        _ => return invalid(),
    };
    let mut r = json!({"status":"INCONCLUSIVE","maryada_version":"0.3.1","arb":null,"arb_bits":256,
 "scope":"binary64 inputs; agreement is not a formal proof",
 "replay":{"tool":"interval_verify","schema":"axiom.lab.v1","arguments":{"op":op,"a":a,"b":b}}});
    if val.is_empty() {
        r["maryada"] = json!({"kind":"EMPTY"});
        r["reason"] = json!("EMPTY_DOMAIN");
        return r;
    }
    let (lo, hi) = val.bounds();
    r["maryada"] = json!({"kind":if val.is_entire(){"ENTIRE"}else if lo.is_finite()&&hi.is_finite(){"BOUNDED"}else{"UNBOUNDED"},"bounds":[number(lo),number(hi)]});
    if op == "div" && rhs[0] <= 0. && rhs[1] >= 0. {
        r["reason"] = json!("DIVISOR_CONTAINS_ZERO");
        return r;
    }
    if op == "sqrt" && a[0] < 0. {
        r["reason"] = json!("PARTIAL_DOMAIN");
        return r;
    }
    if !lo.is_finite() || !hi.is_finite() {
        r["reason"] = json!("BINARY64_OVERFLOW");
        return r;
    }
    match arb(op, a, rhs) {
        Ok(points) => {
            let (status, outer) = compare([lo, hi], &points);
            r["status"] = json!(status);
            r["arb"] = json!({"bounds":outer,"endpoint_enclosures":points});
            if status == "INCONCLUSIVE" {
                r["reason"] = json!("ENDPOINT_UNCERTAINTY")
            }
        }
        Err(e) => r["reason"] = json!(e),
    }
    r
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn partial_overlap_is_not_agreement() {
        assert_eq!(compare([0., 2.], &[[0., 0.], [3., 3.]]).0, "CONFLICT");
        assert_eq!(compare([0., 2.], &[[0., 0.], [2., 3.]]).0, "INCONCLUSIVE");
        assert_eq!(compare([0., 4.], &[[1., 1.], [3., 3.]]).0, "WIDER");
    }
    #[test]
    fn domain() {
        assert_eq!(
            verify("div", [1., 2.], Some([-1., 1.]))["maryada"]["kind"],
            "ENTIRE"
        );
        assert_eq!(
            verify("div", [1., 2.], Some([0., 0.]))["maryada"]["kind"],
            "EMPTY"
        );
        assert_eq!(verify("sqrt", [-4., -1.], None)["status"], "INCONCLUSIVE");
        assert_eq!(verify("mul", [2., 1.], None)["status"], "INVALID_RUN");
    }
}
