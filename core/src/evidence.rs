use super::*;

// Only stable scientific fields enter the replay comparison.
pub(super) fn envelope(mut result: Value) -> Value {
    if result.get("value").is_none()
        || result["value"].is_null()
        || result.get("status").is_some() && result["status"] != "OK"
    {
        return result;
    }
    let mut payload = result.clone();
    for field in [
        "metrics",
        "world_id",
        "run_id",
        "elapsed_ms",
        "timeout_ms",
        "address_space_mib",
        "native_exit",
        "native_signal",
    ] {
        payload.as_object_mut().unwrap().remove(field);
    }
    let (kind, summary) = match result["engine"].as_str() {
        Some("lean") => (
            "FORMAL_PROOF",
            "أثبت Lean قاعدة إضافة الصفر للأعداد الطبيعية فقط.",
        ),
        Some("rdkit") => ("REFERENCE", "قيمة مرجعية من جدول العناصر."),
        Some("symengine") => ("SYMBOLIC", "توسعة رمزية للمقدار المحدد."),
        _ => (
            "SIMULATION",
            "حساب ضمن افتراضات النموذج. لم يخضع للتحقق التجريبي.",
        ),
    };
    result["evidence"] = json!({"schema":"axiom.run.v1","seed":null,"deterministic":true,
        "core_version":env!("CARGO_PKG_VERSION"),"kind":kind,"summary_ar":summary,"payload":payload});
    result
}
pub(super) fn replay(lab: &Lab, certificate: &str) -> Option<Value> {
    if certificate.len() > 65536 {
        return None;
    }
    let doc: Value = serde_json::from_str(certificate).ok()?;
    if doc["schema"] != "axiom.run.v1" {
        return None;
    }
    let x = &doc["payload"];
    let fresh = Lab {
        tool_router: Lab::tool_router(),
        data: Default::default(),
        dir: lab.dir.clone(),
    };
    let text = match x["engine"].as_str()? {
        "Bullet" => {
            let gravity_m_s2 = x["gravity_m_s2"].as_f64()?;
            let w: Value =
                serde_json::from_str(&fresh.create_world(Parameters(World { gravity_m_s2 })))
                    .ok()?;
            w["world_id"].as_u64()?;
            fresh.run_experiment(Parameters(Run {
                world_id: 0,
                time_s: x["time_s"].as_f64()?,
            }))
        }
        "ideal_AB" => fresh.equilibrium(Parameters(Chem {
            total_mol: x["total_mol"].as_f64()?,
            k_eq: x["k_eq"].as_f64()?,
        })),
        engine => fresh.scientific_engine(Parameters(Engine {
            engine: engine.into(),
            n: x["request"]["n"].as_u64()?.try_into().ok()?,
        })),
    };
    let actual: Value = serde_json::from_str(&text).ok()?;
    if !actual["evidence"].is_object() {
        return None;
    }
    let same = equivalent(&doc, &actual["evidence"]);
    Some(
        json!({"status":if same{"MATCH"}else{"MISMATCH"},"matches":same,
        "scope":"exact replay of stable fields","summary_ar":if same{"تطابقت إعادة التشغيل. هذا لا يثبت صحة النموذج."}else{"اختلفت البيانات أو النتيجة. راجع الإعدادات والإصدارات."},
        "actual":actual["evidence"]}),
    )
}

// JSON clients may erase the fractional separator of integral floats.
pub(super) fn equivalent(a: &Value, b: &Value) -> bool {
    match (a, b) {
        (Value::Number(x), Value::Number(y)) if x.is_f64() != y.is_f64() => {
            let (float, int) = if x.is_f64() { (x, y) } else { (y, x) };
            int.as_i64().is_some_and(|n| {
                n.unsigned_abs() <= 9007199254740991 && float.as_f64() == Some(n as f64)
            })
        }
        (Value::Object(x), Value::Object(y)) => {
            x.len() == y.len()
                && x.iter()
                    .all(|(k, v)| y.get(k).is_some_and(|w| equivalent(v, w)))
        }
        (Value::Array(x), Value::Array(y)) => {
            x.len() == y.len() && x.iter().zip(y).all(|(v, w)| equivalent(v, w))
        }
        _ => a == b,
    }
}
#[test]
fn json_numeric_equivalence() {
    assert!(equivalent(&json!({"a":[0,2]}), &json!({"a":[-0.0,2.0]})));
    assert!(!equivalent(&json!(1), &json!(1.0000000000000002)));
    assert!(!equivalent(
        &json!(9007199254740993_u64),
        &json!(9007199254740992.0)
    ));
    assert!(!equivalent(&json!({"a":null}), &json!({"b":null})));
}

pub(super) fn record(dir: &std::path::Path, result: Value) -> Value {
    let mut result = envelope(result);
    if let Some(doc) = result.get("evidence") {
        let path = dir.join("evidence.jsonl");
        let line = format!("{doc}\n");
        let written = OpenOptions::new()
            .create(true)
            .append(true)
            .open(&path)
            .and_then(|mut f| {
                f.write_all(line.as_bytes())?;
                f.sync_data()
            });
        result["evidence_saved"] = json!(written.is_ok());
    }
    result
}
