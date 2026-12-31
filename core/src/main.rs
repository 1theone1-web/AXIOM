mod intervals;
mod evidence;
mod isolation;
mod proof;
use isolation::{IsolatedEngineWorker, Local};
mod adapter;
use axiom_core::*;
use rmcp::{
    handler::server::{router::tool::ToolRouter, wrapper::Parameters},
    tool, tool_handler, tool_router, ServerHandler, ServiceExt,
};
use serde_json::{json, Value};
use std::{
    fs::OpenOptions,
    io::Write,
    sync::{Arc, Mutex},
};
extern "C" {
    fn fall(g: f64, t: f64, n: i32) -> f64;
    fn identity(a: *const i32, n: i32, b: *const i32, m: i32) -> i32;
}
macro_rules! input{($name:ident,$($f:ident:$ty:ty),+)=>{#[derive(serde::Deserialize,schemars::JsonSchema)]
#[serde(deny_unknown_fields)]struct $name{$($f:$ty),+}}}
input!(World, gravity_m_s2:f64);
input!(Run,world_id:usize,time_s:f64);
input!(Id,run_id:usize);
input!(Chem,total_mol:f64,k_eq:f64);
input!(Math,left:Vec<i32>,right:Vec<i32>);
input!(Test,run_id:usize,predictions:[f64;2],tolerance:f64,sigma:Option<f64>,prior_h1:Option<f64>);
input!(Claims,identities:Vec<String>);
input!(Bounds,op:String,a:[f64;2],b:Option<[f64;2]>);
input!(Gauge,space:u32,time:u32,beta:f64,seed:u32,warmup:u32,samples:u32,stride:u32,hot:bool);
input!(Series,steps:Vec<f64>,values:Vec<f64>,errors:Option<Vec<f64>>,tolerance:f64,target:Option<f64>);
input!(Scan,model:String,x:f64,y:f64,delta_x:f64,delta_y:f64,tolerance:Option<f64>);
input!(Chart,kind:String,x:Vec<f64>,series:Vec<Vec<f64>>,labels:Vec<String>,x_label:String,y_label:String);
input!(Units,op:String,a:String,b:Option<String>);
input!(Formula,equation:String,bindings:std::collections::BTreeMap<String,String>);
input!(Question,query:String);
input!(Replay,certificate:String);
input!(Engine,engine:String,n:u32);
#[derive(Default)]
struct Data {
    worlds: Vec<f64>,
    runs: Vec<Value>,
}
#[derive(Clone)]
struct Lab {
    tool_router: ToolRouter<Self>,
    data: Arc<Mutex<Data>>,
    dir: std::path::PathBuf,
}
fn err() -> String {
    json!({"status":"INVALID_RUN"}).to_string()
}
impl Lab {
    fn save(&self, mut v: Value) -> String {
        let mut d = self.data.lock().unwrap();
        if let Some(old) = d.runs.iter().find(|r| {
            v.as_object().unwrap().iter().all(|(k, x)| {
                k == "metrics"
                    || k == "world_id"
                    || k == "elapsed_ms"
                    || k == "uncertainty"
                    || r.get(k) == Some(x)
            })
        }) {
            return old.to_string();
        }
        if d.runs.len() >= 10000 {
            return err();
        }
        v["run_id"] = json!(d.runs.len());
        v["source_type"] = json!("numerical_simulation");
        v["uncertainty"] = json!({"status":"unknown"});
        v["validation"] = json!("not_empirically_tested");
        v=evidence::record(&self.dir, v);
        d.runs.push(v.clone());
        v.to_string()
    }
    fn get(&self, i: usize) -> Option<Value> {
        self.data.lock().unwrap().runs.get(i).cloned()
    }
}
fn audit_script(script: &str, args: &[&str]) -> String {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("audit").join(script);
    match std::process::Command::new("python3").arg(path).args(args).output() {
        Ok(o) if o.status.success() => String::from_utf8_lossy(&o.stdout).into_owned(),
        _ => json!({"status":"INVALID_RUN","reason":"تعذر تشغيل التدقيق أو التحقق من الشهادة"}).to_string()
    }
}
#[tool_router]
impl Lab {
    #[tool(description = "Start here before choosing an engine. A missing worker limits that path only. Probe eight isolated workers with Doctor, wall time, peak RSS and an Arb arithmetic check. Inspect python_dependencies for ucon and NumPy. DEGRADED does not disable healthy workers.")]
    fn health_check(&self) -> String {
        let raw=audit_script("research.py",&["health_check","{}"]);
        let Ok(mut v)=serde_json::from_str::<Value>(&raw) else {return err()};
        let arb=intervals::verify("sqr",[2.,2.],None);
        v["arb_probe"]=arb;
        v.to_string()
    }
    #[tool(description = "Use for local parameter ranking, not global sensitivity. Central differences ranked by impact for specified absolute perturbations. fall: x gravity m/s², y seconds. equilibrium: x total mol, y K. delta_x and delta_y positive absolute steps.")]
    fn sensitivity_scan(&self, Parameters(p): Parameters<Scan>) -> String {
        let input=json!({"model":p.model,"x":p.x,"y":p.y,"delta_x":p.delta_x,"delta_y":p.delta_y,"tolerance":p.tolerance}).to_string();
        if input.len()>64000{return err()}
        audit_script("research.py",&["sensitivity_scan",&input])
    }
    #[tool(description = "Use for sampled stability, not a continuous bound. Check nine grid points against decimal reference and absolute output tolerance (required). fall: x gravity m/s², y seconds. equilibrium: x total mol, y K. delta_x and delta_y positive absolute steps.")]
    fn robustness_check(&self, Parameters(p): Parameters<Scan>) -> String {
        let input=json!({"model":p.model,"x":p.x,"y":p.y,"delta_x":p.delta_x,"delta_y":p.delta_y,"tolerance":p.tolerance}).to_string();
        if input.len()>64000{return err()}
        audit_script("research.py",&["robustness_check",&input])
    }
    #[tool(description = "Use for display only, never as proof. JSON line, scatter or heatmap. x coordinates, series rows, labels per row, x_label and y_label including units.")]
    fn plot_spec(&self, Parameters(p): Parameters<Chart>) -> String {
        let input=json!({"kind":p.kind,"x":p.x,"series":p.series,"labels":p.labels,"x_label":p.x_label,"y_label":p.y_label}).to_string();
        if input.len()>64000{return err()}
        audit_script("research.py",&["plot_spec",&input])
    }
    #[tool(description = "Use for physical units. Measurement uncertainty is not an interval guarantee. ucon physical quantities. op parse or constant needs a only, e.g. G. add/sub/mul/div/convert/compatible need a and b, e.g. 100 m and 10 s. For convert give target unit in b.")]
    fn quantity(&self, Parameters(p): Parameters<Units>) -> String {
        let input=json!({"op":p.op,"a":p.a,"b":p.b}).to_string();
        if input.len()>512{return err()}
        audit_script("units.py",&["quantity",&input])
    }
    #[tool(description = "Check before physics calculations. Consistency cannot validate a law. Check dimensions only, e.g. equation F=m*a with bindings F:N, m:kg, a:m/s^2. Operators + - * / ^ and integer exponents. No physical proof.")]
    fn check_dimensions(&self, Parameters(p): Parameters<Formula>) -> String {
        let input=json!({"equation":p.equation,"bindings":p.bindings}).to_string();
        if input.len()>4096{return err()}
        audit_script("units.py",&["check_dimensions",&input])
    }
    #[tool(description = "Require LOCAL_KERNEL for proof. Allow 260 s and roughly 5 GiB child RSS for fixed goals. PROOF_TIMEOUT is inconclusive. Do not retry automatically. Run installed LeanCert on a Li run ID or fixed query: log2, root2, integral, interval, tail. Returns proof text and axiom audit. No arbitrary source.")]
    fn leancert_check(&self, Parameters(p): Parameters<Question>) -> String {
        if !matches!(p.query.as_str(),"log2"|"root2"|"integral"|"interval"|"tail") && !(p.query.len()==64 && p.query.bytes().all(|c| c.is_ascii_hexdigit())){return err()}
        audit_script("leancert_check.py",&[&p.query])
    }
    #[tool(description = "Check supported interval operations. MATCH is endpoint agreement only. Compare maryada binary64 interval bounds against 256-bit Arb. op add/sub/mul/div requires a and b; sqr/sqrt requires a only. Each interval is [lower,upper].")]
    fn interval_verify(&self, Parameters(p): Parameters<Bounds>) -> String {
        let mut result=intervals::verify(&p.op,p.a,p.b);
        result["summary_ar"]=json!(match result["status"].as_str(){
            Some("MATCH")=>"تطابق الحدّان بعد التقريب الخارجي إلى binary64. لا يمثّل التطابق برهاناً رسمياً.",
            Some("WIDER")=>"فاصل ماريادا يشمل حدود Arb لكنه أوسع.",
            Some("CONFLICT")=>"استبعد فاصل ماريادا قيمة أكدها فحص Arb. راجع المدخلات والمحركين.",
            Some("INVALID_RUN")=>"تحقق من ترتيب الحدود وعدد المعاملات واسم العملية.",
            _=>match result["reason"].as_str(){
                Some("EMPTY_DOMAIN")=>"لا توجد قيم معرّفة ضمن المجال.",
                Some("PARTIAL_DOMAIN")=>"الجذر معرّف على الجزء غير السالب فقط.",
                Some("DIVISOR_CONTAINS_ZERO")=>"المقام يشمل الصفر. الفاصل الناتج غلاف للقيم المعرّفة فقط.",
                Some("BINARY64_OVERFLOW")=>"تجاوز الناتج نطاق الأعداد المحدودة للمحرك.",
                _=>"تعذّر تأكيد الحدود بالمحرك الثاني. راجع حقل السبب."
            }
        });
        result.to_string()
    }
    #[tool(description = "Use for finite lattice studies, not a continuum mass gap. Periodic Wilson SU(2) pilot in 3+1 Euclidean dimensions. space 4 or 6, time 8 or 12, beta 0..3, seed u32, warmup 0..400, samples 32..256 multiple of 8, stride 1..4, hot boolean. Exploratory correlators only.")]
    fn su2_lattice(&self, Parameters(p): Parameters<Gauge>) -> String {
        let input=json!({"space":p.space,"time":p.time,"beta":p.beta,"seed":p.seed,"warmup":p.warmup,
                         "samples":p.samples,"stride":p.stride,"hot":p.hot}).to_string();
        audit_script("su2.py",&[&input])
    }
    #[tool(description = "Compare operators, not independent samples. Paired SU(2) signal study: unsmeared vs four spatial APE steps on identical configurations, autocorrelation and plateau diagnostics. Same inputs as su2_lattice.")]
    fn su2_signal(&self, Parameters(p): Parameters<Gauge>) -> String {
        let input=json!({"space":p.space,"time":p.time,"beta":p.beta,"seed":p.seed,"warmup":p.warmup,
                         "samples":p.samples,"stride":p.stride,"hot":p.hot}).to_string();
        audit_script("su2_signal.py",&[&input])
    }
    #[tool(description = "Use after su2_signal. A plateau is a candidate. Two-operator SU(2) GEVP with block jackknife. query is a local su2_signal raw_sha256 or followup. No continuum claim.")]
    fn su2_gevp(&self, Parameters(p): Parameters<Question>) -> String {
        if p.query!="followup" && (p.query.len()!=64 || !p.query.bytes().all(|c|c.is_ascii_hexdigit())) {return err();}
        audit_script("gevp.py",&[&p.query])
    }
    #[tool(description = "Use for saved lab reports including quantity, dimensions, scans, plot_spec and LeanCert. Check trust separately. Repeat interval_verify, su2_gevp, su2_signal, su2_lattice, audit_identities or analyze_convergence from the complete original JSON result as certificate. Inspect V3 trust separately. MATCH alone cannot validate a claim.")]
    fn replay_lab(&self, Parameters(p): Parameters<Replay>) -> String {
        if p.certificate.len()>512000 {return err();}
        let Ok(old)=serde_json::from_str::<Value>(&p.certificate) else {return err()};
        let request=&old["replay"];
        if request["schema"]!="axiom.lab.v1" {return err();}
        let args=request["arguments"].clone();
        let output=match request["tool"].as_str(){
            Some("sensitivity_scan")=>{
                let Ok(x)=serde_json::from_value::<Scan>(args) else {return err()};
                self.sensitivity_scan(Parameters(x))
            }
            Some("robustness_check")=>{
                let Ok(x)=serde_json::from_value::<Scan>(args) else {return err()};
                self.robustness_check(Parameters(x))
            }
            Some("plot_spec")=>{
                let Ok(x)=serde_json::from_value::<Chart>(args) else {return err()};
                self.plot_spec(Parameters(x))
            }
            Some("quantity")=>{
                let Ok(x)=serde_json::from_value::<Units>(args) else {return err()};
                self.quantity(Parameters(x))
            }
            Some("check_dimensions")=>{
                let Ok(x)=serde_json::from_value::<Formula>(args) else {return err()};
                self.check_dimensions(Parameters(x))
            }
            Some("leancert_check")=>{
                if p.certificate.len()>32768 {return err()}
                return audit_script("leancert_check.py",&["--replay",&p.certificate])
            }
            Some("interval_verify")=>{
                let Ok(x)=serde_json::from_value::<Bounds>(args) else {return err()};
                self.interval_verify(Parameters(x))
            }
            Some("su2_gevp")=>{
                let Ok(x)=serde_json::from_value::<Question>(args) else {return err()};
                self.su2_gevp(Parameters(x))
            }
            Some("su2_signal")=>{
                let Ok(x)=serde_json::from_value::<Gauge>(args) else {return err()};
                self.su2_signal(Parameters(x))
            }
            Some("su2_lattice")=>{
                let Ok(x)=serde_json::from_value::<Gauge>(args) else {return err()};
                self.su2_lattice(Parameters(x))
            }
            Some("audit_identities")=>{
                let Ok(x)=serde_json::from_value::<Claims>(args) else {return err()};
                self.audit_identities(Parameters(x))
            }
            Some("analyze_convergence")=>{
                let Ok(x)=serde_json::from_value::<Series>(args) else {return err()};
                self.analyze_convergence(Parameters(x))
            }
            _=>return err()
        };
        let Ok(actual)=serde_json::from_str::<Value>(&output) else {return err()};
        if actual["replay"].is_null(){return err();}
        let same=evidence::equivalent(&old,&actual);
        json!({"status":if same{"MATCH"}else{"MISMATCH"},"matches":same,"scope":"recomputed report only"}).to_string()
    }
    #[tool(description = "Use for batches. Expansion does not prove arbitrary analytic identities. Check 1..24 explicit integer polynomial equalities in x,y,z,t by exact expansion. Cross-check counterexamples by direct substitution. No Lean or paper-wide verdict.")]
    fn audit_identities(&self, Parameters(p): Parameters<Claims>) -> String {
        if !(1..=24).contains(&p.identities.len()) || p.identities.iter().any(|q|q.len()>256) {return err();}
        let input=json!({"identities":p.identities}).to_string();
        audit_script("lab.py", &["audit_identities",&input])
    }
    #[tool(description = "Use for refinement data, not a rigorous error certificate. Diagnose finite refinement trends. Supply 4..128 positive strictly decreasing step sizes, values, absolute tolerance, optional absolute error bounds and optional target. Never proves a limit.")]
    fn analyze_convergence(&self, Parameters(p): Parameters<Series>) -> String {
        if !(4..=128).contains(&p.steps.len()) || p.values.len()!=p.steps.len() ||
           p.errors.as_ref().is_some_and(|e|e.len()!=p.steps.len()) {return err();}
        let input=json!({"steps":p.steps,"values":p.values,"errors":p.errors,"tolerance":p.tolerance,"target":p.target}).to_string();
        audit_script("lab.py", &["analyze_convergence",&input])
    }
    #[tool(description = "Use for independent numeric containment, not proof of RH. Independently recompute Li 1..100 with directed MPFR constants and integer interval arithmetic. query = audit_li directory ID. Verifies containment only, not Lean or provenance.")]
    fn verify_li_mpfr(&self, Parameters(p): Parameters<Question>) -> String {
        if p.query.len()!=64 || !p.query.bytes().all(|c| c.is_ascii_hexdigit()) {
            return json!({"status":"INVALID_ID"}).to_string();
        }
        audit_script("li_mpfr.py", &[&p.query])
    }
    #[tool(description = "Use for a local audit only. Requires Lean. Independently verify Li intervals and Lean. query is the 64 digit hex audit run ID")]
    fn verify_li(&self, Parameters(p): Parameters<Question>) -> String {
        if p.query.len() != 64 || !p.query.bytes().all(|c| c.is_ascii_hexdigit()) {
            return json!({"status":"INVALID_ID"}).to_string();
        }
        audit_script("verify.py", &[&p.query])
    }
    #[tool(description = "Use for finite Li tables only. Never infer RH. Compute Li 1..100 with Arb and compare Maslanka")]
    fn audit_li(&self) -> String {
        audit_script("run.py", &[])
    }
    #[tool(
        description = "Check the reported method before naming Lean. Prove or refute a polynomial identity over integers, degree <=32, up to 4 variables, extended mode uses exact expansion. Example: Prove (x+1)^2=x^2+2x+1. Arabic supported."
    )]
    fn prove_identity(&self, Parameters(p): Parameters<Question>) -> String {
        let result = proof::solve(&self.dir, &p.query);
        if result["status"] == "UNSUPPORTED" && p.query.len() <= 256 && !p.query.contains('\0') {
            return audit_script("poly.py", &[&p.query]);
        }
        result.to_string()
    }
    #[tool(
        description = "Use the entire original report. Never treat a mismatch as a refutation. Recheck the complete JSON certificate from prove_identity as a string. Never executes supplied code."
    )]
    fn replay_certificate(&self, Parameters(p): Parameters<Replay>) -> String {
        let Ok(v) = serde_json::from_str::<Value>(&p.certificate) else {
            return err();
        };
        let Some(q) = v["input"].as_str() else {
            return err();
        };
        if v["schema"]=="axiom.expansion.v1" && q.len()<=256 && !q.contains('\0') {
            let actual:Value=serde_json::from_str(&self.prove_identity(Parameters(Question{query:q.into()}))).unwrap_or(Value::Null);
            let same=actual==v;
            return json!({"verified":same,"status":if same{"VERIFIED"}else if actual["status"]=="INVALID_RUN"{"INCONCLUSIVE"}else{"REJECTED"},"method":"integer expansion","lean":false}).to_string();
        }
        let actual = proof::solve(&self.dir, q);
        let verified = actual == v && actual["schema"] == "axiom.identity.v1";
        json!({"verified":verified,"status":if verified{"VERIFIED"}else if actual["status"]=="INCONCLUSIVE"{"INCONCLUSIVE"}else{"REJECTED"}}).to_string()
    }
    #[tool(
        description = "Fixed probes only. Lean worker: 35 s, 4096 MiB address space. Other workers: 12 s, 1024 MiB. Isolated engine: symengine n=1..40 expand (x+1)^n, mujoco n=1..10000 ms fall, cantera n=300..3000 K air density, rdkit n=1..118 atomic weight, lean n=0 proof n+0=n"
    )]
    fn scientific_engine(&self, Parameters(p): Parameters<Engine>) -> String {
        if !matches!(p.engine.as_str(),"lean"|"rdkit"|"symengine"|"cantera"|"mujoco"){return err()}
        let v = Local(&self.dir).request(json!({"engine":p.engine,"n":p.n}));
        if v["status"] == "OK" && v["source_type"] == "numerical_simulation" {
            self.save(v)
        } else {
            evidence::record(&self.dir, v).to_string()
        }
    }
    #[tool(description = "Use saved evidence, not a session run ID. Recompute a saved evidence object from scientific_engine, equilibrium or run_experiment. Pass evidence as a JSON string. MATCH means reproducible only.")]
    fn replay_run(&self, Parameters(p): Parameters<Replay>) -> String {
        evidence::replay(self,&p.certificate).map(|v|v.to_string()).unwrap_or_else(err)
    }
    #[tool(description = "Call before run_experiment; keep the same MCP session. Create free fall world in vacuum, gravity 0 to 100 m/s²")]
    fn create_world(&self, Parameters(p): Parameters<World>) -> String {
        let mut d = self.data.lock().unwrap();
        if !(0.0..=100.).contains(&p.gravity_m_s2) || d.worlds.len() >= 1000 {
            return err();
        }
        let i = d.worlds.len();
        d.worlds.push(p.gravity_m_s2);
        json!({"world_id":i}).to_string()
    }
    #[tool(
        description = "Return simulated velocity, not an observation of nature. Bullet free fall from rest for 0.001 to 60 seconds. Returns vertical velocity."
    )]
    fn run_experiment(&self, Parameters(p): Parameters<Run>) -> String {
        let Some(g) = self.data.lock().unwrap().worlds.get(p.world_id).copied() else {
            return err();
        };
        let t = p.time_s;
        if !(0.001..=60.).contains(&t) {
            return err();
        }
        let r = Local(&self.dir).request(json!({"engine":"bullet","g":g,"t":t}));
        let (Some(a), Some(b)) = (r["value"][0].as_f64(), r["value"][1].as_f64()) else {
            return r.to_string();
        };
        let tol = 0.0001 * (1. + g * t);
        if !a.is_finite() || !b.is_finite() || (a - b).abs() > tol || (b + g * t).abs() > tol {
            return err();
        }
        self.save(json!({"engine":"Bullet","world_id":p.world_id,"gravity_m_s2":g,"time_s":t,"value":b,"unit":"m/s","assumptions":["vacuum","rest","constant gravity"],"step_delta":(a-b).abs(),"analytic_error":(b+g*t).abs()}))
    }
    #[tool(
        description = "Use for ideal isomer mixtures, not general reactions. Ideal isomer equilibrium A to B, K=B/A, constant temperature. Returns B in mol."
    )]
    fn equilibrium(&self, Parameters(p): Parameters<Chem>) -> String {
        let (n, k) = (p.total_mol, p.k_eq);
        if !(1e-12..=1e9).contains(&n) || !(1e-12..=1e12).contains(&k) {
            return err();
        }
        let a = n / (1. + k);
        let b = a * k;
        if (a + b - n).abs() > 1e-12 * n {
            return err();
        }
        self.save(json!({"engine":"ideal_AB","total_mol":n,"k_eq":k,"a_mol":a,"value":b,"unit":"mol","quantity":"B","assumptions":["ideal","closed","1:1","fixed temperature"],"balance_error":(a+b-n).abs()}))
    }
    #[tool(description = "Use within the originating session only. Read a simulation result by session run_id")]
    fn observe_state(&self, Parameters(p): Parameters<Id>) -> String {
        self.get(p.run_id)
            .map(|v| v.to_string())
            .unwrap_or_else(err)
    }
    #[tool(
        description = "Use for coefficient arrays. For text use prove_identity. Check polynomial identity with GiNaC and Z3. Integer coefficient arrays low degree first, max 9 each."
    )]
    fn verify_equation(&self, Parameters(p): Parameters<Math>) -> String {
        let (a, b) = (p.left, p.right);
        if [&a, &b].iter().any(|v| !(1..=9).contains(&v.len())) {
            return err();
        }
        let l = Local(&self.dir);
        let x = l.request(json!({"engine":"ginac","a":a,"b":b}));
        let y = l.request(json!({"engine":"z3","a":a,"b":b}));
        let Some(exact) = x["value"].as_i64() else {
            return err();
        };
        if y["status"] != "OK"
            || !matches!(
                (exact, y["value"].as_str()),
                (1, Some("unsat")) | (0, Some("sat"))
            )
        {
            return err();
        }
        json!({"source_type":"symbolic_exact","engines":["GiNaC","Z3"],"identity":exact==1,"domain":"real"}).to_string()
    }
    #[tool(
        description = "Use simulated evidence once. ModelMismatch challenges both predictions. Screen two predictions in result units against one simulated run. Optional Gaussian sigma and prior_h1 enable Bayes. No blind acceptance."
    )]
    fn test_hypothesis(&self, Parameters(p): Parameters<Test>) -> String {
        let Some(v) = self.get(p.run_id) else {
            return err();
        };
        let x = v["value"].as_f64().unwrap();
        let errors = p.predictions.map(|y| (x - y).abs());
        if errors.iter().any(|e| !e.is_finite()) {
            return err();
        }
        let posterior = match (p.sigma, p.prior_h1) {
            (Some(s), prior) => match adapter::posterior(errors, prior.unwrap_or(0.5), s) {
                Some(v) => Some(v),
                None => return err(),
            },
            (None, None) => None,
            _ => return err(),
        };
        let weights = posterior.unwrap_or([0.5, 0.5]);
        let path = self.dir.join(format!("study-{}.log", p.run_id));
        let Ok(mut s) = Study::new(
            &path,
            Policy {
                attempts: 2,
                retries: 0,
                revisions: 1,
                threshold: 0.95,
                tolerance: p.tolerance,
            },
            Default::default(),
            [1, 2].into(),
        ) else {
            return json!({"status":"INVALID_RUN","reason":"invalid policy or run already screened or ledger unavailable"}).to_string();
        };
        let e = Evidence {
            id: p.run_id as u64,
            origin: p.run_id as u64,
            value: x,
            source: Source::Simulation,
            uncertainty: None,
            stable: true,
            invariants_ok: true,
            units_ok: true,
        };
        let Ok(state) = s.run(
            Some(e),
            &[(1, weights[0], errors[0]), (2, weights[1], errors[1])],
        ) else {
            return err();
        };
        json!({"posterior":posterior,"sigma":p.sigma,"prior_h1":p.prior_h1.unwrap_or(0.5),"state":format!("{state:?}"),"errors":errors,"within_tolerance":errors.map(|e|e<=p.tolerance),"source_type":"numerical_simulation","accepted":false}).to_string()
    }
    #[tool(description = "Writes locally. Only use when persistence is requested. Save one simulation as a candidate only, never an empirical discovery")]
    fn save_discovery(&self, Parameters(p): Parameters<Id>) -> String {
        let Some(v) = self.get(p.run_id) else {
            return err();
        };
        let path = self.dir.join(format!("candidate-{}.json", p.run_id));
        let Ok(mut f) = OpenOptions::new().create_new(true).write(true).open(&path) else {
            return err();
        };
        if writeln!(f, "{}", json!({"status":"candidate","result":v}))
            .and_then(|_| f.sync_all())
            .is_err()
        {
            return err();
        }
        json!({"status":"candidate","path":path}).to_string()
    }
}
#[tool_handler(router=self.tool_router)]
impl ServerHandler for Lab {
    fn get_info(&self) -> rmcp::model::ServerConfig {
        rmcp::model::ServerConfig::new(
            rmcp::model::ServerCapabilities::builder()
                .enable_tools()
                .build(),
        )
    }
}
#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    if std::env::args().nth(1).as_deref() == Some("--worker") {
        isolation::worker();
        return Ok(());
    }
    let dir = std::env::current_dir()?.join(format!(
        "axiom-{}-{}",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)?
            .as_nanos()
    ));
    std::fs::create_dir(&dir)?;
    Lab {
        tool_router: Lab::tool_router(),
        data: Default::default(),
        dir,
    }
    .serve(rmcp::transport::stdio())
    .await?
    .waiting()
    .await?;
    Ok(())
}
