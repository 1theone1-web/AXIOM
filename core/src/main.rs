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
        d.runs.push(v.clone());
        v.to_string()
    }
    fn get(&self, i: usize) -> Option<Value> {
        self.data.lock().unwrap().runs.get(i).cloned()
    }
}
#[tool_router]
impl Lab {
    #[tool(
        description = "Prove or refute a polynomial identity over integers, degree <=8. Example: Prove (x+1)^2=x^2+2x+1. Arabic supported."
    )]
    fn prove_identity(&self, Parameters(p): Parameters<Question>) -> String {
        proof::solve(&self.dir, &p.query).to_string()
    }
    #[tool(
        description = "Recheck the complete JSON certificate from prove_identity as a string. Never executes supplied code."
    )]
    fn replay_certificate(&self, Parameters(p): Parameters<Replay>) -> String {
        let Ok(v) = serde_json::from_str::<Value>(&p.certificate) else {
            return err();
        };
        let Some(q) = v["input"].as_str() else {
            return err();
        };
        let actual = proof::solve(&self.dir, q);
        let verified = actual == v && actual["schema"] == "axiom.identity.v1";
        json!({"verified":verified,"status":if verified{"VERIFIED"}else if actual["status"]=="INCONCLUSIVE"{"INCONCLUSIVE"}else{"REJECTED"}}).to_string()
    }
    #[tool(
        description = "Isolated engine: symengine n=1..40 expand (x+1)^n, mujoco n=1..10000 ms fall, cantera n=300..3000 K air density, rdkit n=1..118 atomic weight, lean n=0 proof n+0=n"
    )]
    fn scientific_engine(&self, Parameters(p): Parameters<Engine>) -> String {
        let v = Local(&self.dir).request(json!({"engine":p.engine,"n":p.n}));
        if v["status"] == "OK" && v["source_type"] == "numerical_simulation" {
            self.save(v)
        } else {
            v.to_string()
        }
    }
    #[tool(description = "Create free fall world in vacuum, gravity 0 to 100 m/s²")]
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
        description = "Bullet free fall from rest for 0.001 to 60 seconds. Returns vertical velocity."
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
        description = "Ideal isomer equilibrium A to B, K=B/A, constant temperature. Returns B in mol."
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
    #[tool(description = "Read a simulation result by session run_id")]
    fn observe_state(&self, Parameters(p): Parameters<Id>) -> String {
        self.get(p.run_id)
            .map(|v| v.to_string())
            .unwrap_or_else(err)
    }
    #[tool(
        description = "Check polynomial identity with GiNaC and Z3. Integer coefficient arrays low degree first, max 9 each."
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
        description = "Screen two predictions in result units against one simulated run. Optional Gaussian sigma and prior_h1 enable Bayes. No blind acceptance."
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
    #[tool(description = "Save one simulation as a candidate only, never an empirical discovery")]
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
