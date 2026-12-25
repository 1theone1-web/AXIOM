use crate::isolation::{IsolatedEngineWorker, Local};
use serde_json::{json, Value};
use std::{
    io::Write,
    path::Path,
    process::{Command, Stdio},
};
type Poly = [i32; 9];
#[derive(Clone)]
struct Expr {
    p: Poly,
    s: String,
}
fn mul(a: Poly, b: Poly) -> Option<Poly> {
    let mut c = [0i32; 9];
    for (i, x) in a.iter().enumerate() {
        for (j, y) in b.iter().enumerate() {
            if *x != 0 && *y != 0 {
                let v = c.get_mut(i + j)?;
                *v = v.checked_add(x.checked_mul(*y)?)?;
            }
        }
    }
    Some(c)
}
struct Parser {
    b: Vec<u8>,
    i: usize,
}
impl Parser {
    fn peek(&self) -> u8 {
        self.b.get(self.i).copied().unwrap_or(0)
    }
    fn eat(&mut self, c: u8) -> bool {
        if self.peek() == c {
            self.i += 1;
            true
        } else {
            false
        }
    }
    fn number(&mut self) -> Option<i32> {
        let start = self.i;
        while self.peek().is_ascii_digit() {
            self.i += 1
        }
        std::str::from_utf8(&self.b[start..self.i])
            .ok()?
            .parse()
            .ok()
    }
    fn factor(&mut self) -> Option<Expr> {
        let neg = self.eat(b'-');
        let mut e = if self.eat(b'(') {
            let x = self.sum()?;
            if !self.eat(b')') {
                return None;
            }
            x
        } else {
            let mut p = [0; 9];
            let s = if self.eat(b'x') {
                p[1] = 1;
                "x".into()
            } else {
                p[0] = self.number()?;
                p[0].to_string()
            };
            Expr { p, s }
        };
        if self.eat(b'^') {
            let n = self.number()?;
            if n > 8 {
                return None;
            }
            let mut p = [0; 9];
            p[0] = 1;
            for _ in 0..n {
                p = mul(p, e.p)?
            }
            e = Expr {
                p,
                s: format!("({} ^ {n})", e.s),
            }
        }
        if neg {
            for v in &mut e.p {
                *v = v.checked_neg()?
            }
            e.s = format!("(-{})", e.s)
        }
        Some(e)
    }
    fn product(&mut self) -> Option<Expr> {
        let mut a = self.factor()?;
        while self.eat(b'*') || matches!(self.peek(), b'x' | b'(') {
            let b = self.factor()?;
            a = Expr {
                p: mul(a.p, b.p)?,
                s: format!("({} * {})", a.s, b.s),
            }
        }
        Some(a)
    }
    fn sum(&mut self) -> Option<Expr> {
        let mut a = self.product()?;
        while matches!(self.peek(), b'+' | b'-') {
            let op = self.peek();
            self.i += 1;
            let b = self.product()?;
            for (i, x) in a.p.iter_mut().enumerate() {
                *x = if op == b'+' {
                    x.checked_add(b.p[i])?
                } else {
                    x.checked_sub(b.p[i])?
                }
            }
            a.s = format!("({} {} {})", a.s, op as char, b.s)
        }
        Some(a)
    }
}
fn parse(t: &str) -> Option<(Expr, Expr)> {
    if t.len() > 384 {
        return None;
    }
    let mut q = t.trim().to_lowercase();
    for prefix in [
        "prove that ",
        "prove ",
        "verify ",
        "أثبت أن ",
        "اثبت ان ",
        "أثبت ",
        "اثبت ",
        "تحقق من ",
        "هل ",
    ] {
        if let Some(rest) = q.strip_prefix(prefix) {
            q = rest.to_string();
            break;
        }
    }
    q = q
        .trim_end_matches(['?', '؟'])
        .replace("يساوي", "=")
        .replace("equals", "=")
        .replace("تربيع", "^2")
        .replace("مربع س", "(س^2)")
        .replace("²", "^2")
        .replace("³", "^3")
        .replace('س', "x")
        .replace('×', "*")
        .replace('−', "-");
    for (i, d) in "٠١٢٣٤٥٦٧٨٩".chars().enumerate() {
        q = q.replace(d, &i.to_string())
    }
    if !q.is_ascii()
        || q.len() > 128
        || q.split_whitespace()
            .collect::<Vec<_>>()
            .windows(2)
            .any(|w| {
                w[0].as_bytes().last().unwrap().is_ascii_digit()
                    && w[1].as_bytes()[0].is_ascii_digit()
            })
    {
        return None;
    }
    let mut r = Parser {
        b: q.bytes().filter(|b| !b.is_ascii_whitespace()).collect(),
        i: 0,
    };
    let a = r.sum()?;
    if !r.eat(b'=') {
        return None;
    }
    let b = r.sum()?;
    if r.i != r.b.len() {
        return None;
    }
    Some((a, b))
}
fn eval(p: Poly, x: i64) -> i64 {
    p.iter().rev().fold(0, |v, c| v * x + i64::from(*c))
}
fn theorem(a: &Expr, b: &Expr) -> String {
    format!(
        "theorem axiom_identity (x : Int) : {} = {} := by grind\n",
        a.s, b.s
    )
}
pub fn lean(q: &str) -> Value {
    let Some((a, b)) = parse(q) else {
        return json!({"status":"INVALID_RUN"});
    };
    let mut z = Command::new("./lean")
        .current_dir(Path::new(env!("CARGO_MANIFEST_DIR")).join("runtime"))
        .args(["-j1", "-s4096", "--stdin"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    z.stdin
        .take()
        .unwrap()
        .write_all(theorem(&a, &b).as_bytes())
        .unwrap();
    let out = z.wait_with_output().unwrap();
    json!({"status":if out.status.success()&&out.stdout.is_empty(){"OK"}else{"INVALID_RUN"},"native_exit":out.status.code()})
}
pub fn solve(dir: &Path, q: &str) -> Value {
    let Some((a, b)) = parse(q) else {
        return json!({"status":"UNSUPPORTED","example":"أثبت أن (س+١)^٢ = س^٢ + ٢س + ١","domain":"Int","max_degree":8});
    };
    let l = Local(dir);
    let g = l.request(json!({"engine":"ginac","a":a.p,"b":b.p}));
    let z = l.request(json!({"engine":"z3","a":a.p,"b":b.p}));
    let same = a.p == b.p;
    if g["status"] != "OK"
        || z["status"] != "OK"
        || g["value"] != json!(same as i32)
        || z["value"] != if same { "unsat" } else { "sat" }
    {
        return json!({"status":"INCONCLUSIVE","reason":"engine failure or disagreement"});
    }
    let mut cert = json!({"schema":"axiom.identity.v1","domain":"Int","input":q,"formal":format!("{} = {}",a.s,b.s),"coefficients":[a.p,b.p],"z3_real_negation":z["value"],"ginac_identity":same});
    if same {
        let r = l.request(json!({"engine":"lean_identity","query":q}));
        if r["status"] != "OK" {
            return json!({"status":"INCONCLUSIVE","reason":"Lean verification failed"});
        }
        cert["lean_source"] = json!(theorem(&a, &b));
        cert["status"] = json!("PROVED");
    } else {
        let Some(x) = (0..=8).find(|x| eval(a.p, *x) != eval(b.p, *x)) else {
            return json!({"status":"INCONCLUSIVE"});
        };
        cert["counterexample"] = json!({"x":x,"left":eval(a.p,x),"right":eval(b.p,x)});
        cert["status"] = json!("REFUTED");
    }
    cert
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bilingual() {
        for q in [
            "أثبت أن (س+١)² يساوي س²+٢س+١",
            "prove that (x-2)^3=x^3-6x^2+12x-8",
            "-x^2=0-x*x",
        ] {
            let (a, b) = parse(q).unwrap();
            assert_eq!(a.p, b.p)
        }
    }
    #[test]
    fn reject() {
        for q in [
            "x=x; sorry",
            "x^9=x",
            "1/0=0",
            "x=x=x",
            "1 2=12",
            "2147483647+1=0",
            "(x^8)^8=0",
        ] {
            assert!(parse(q).is_none())
        }
    }
}
