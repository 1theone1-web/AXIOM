use axiom_core::*;
fn study() -> Study {
    let path = std::env::temp_dir().join(format!(
        "axiom-{}-{}-{:?}",
        std::process::id(),
        std::thread::current().name().unwrap(),
        std::time::SystemTime::now()
    ));
    Study::new(
        &path,
        Policy {
            attempts: 5,
            retries: 1,
            revisions: 3,
            threshold: 0.8,
            tolerance: 0.1,
        },
        [99].into(),
        [1, 2].into(),
    )
    .unwrap()
}
fn sample() -> Evidence {
    Evidence {
        id: 1,
        origin: 7,
        source: Source::Simulation,
        value: 1.,
        uncertainty: None,
        units_ok: true,
        stable: true,
        invariants_ok: true,
    }
}
const BAD: [(u64, f64, f64); 2] = [(1, 0.99, 2.), (2, 0.01, 3.)];
const GOOD: [(u64, f64, f64); 2] = [(1, 0.99, 0.01), (2, 0.01, 3.)];
const TIE: [(u64, f64, f64); 2] = [(1, 0.5, 0.), (2, 0.5, 0.)];
#[test]
fn crash() {
    let mut s = study();
    assert_eq!(s.run(None, &[]).unwrap(), State::Plan);
    assert_eq!(s.run(None, &[]).unwrap(), State::Inconclusive);
    assert_eq!(s.updates(), 0)
}
#[test]
fn mismatch() {
    assert_eq!(
        study().run(Some(sample()), &BAD).unwrap(),
        State::ModelMismatch
    )
}
#[test]
fn tie() {
    assert_eq!(study().run(Some(sample()), &TIE).unwrap(), State::Plan)
}
#[test]
fn revision_limit() {
    let mut s = study();
    s.run(Some(sample()), &BAD).unwrap();
    for _ in 0..2 {
        assert_eq!(s.revise(1).unwrap(), State::ModelMismatch)
    }
    assert_eq!(s.revise(2).unwrap(), State::Inconclusive);
    assert!(s.revise(3).is_err())
}
#[test]
fn leak() {
    let mut s = study();
    assert_eq!(
        s.run(
            Some(Evidence {
                origin: 99,
                ..sample()
            }),
            &GOOD
        )
        .unwrap(),
        State::Inconclusive
    );
    assert_eq!(s.updates(), 0)
}
#[test]
fn accept() {
    let mut s = study();
    assert_eq!(s.run(Some(sample()), &GOOD).unwrap(), State::Blind);
    assert_eq!(s.finish(&[(99, 0.02)]).unwrap(), State::Accepted);
    assert!(s.finish(&[(99, 0.)]).is_err())
}
#[test]
fn duplicate() {
    let mut s = study();
    s.run(Some(sample()), &TIE).unwrap();
    for id in 2..=5 {
        s.run(Some(Evidence { id, ..sample() }), &GOOD).unwrap();
    }
    assert_eq!(s.updates(), 1);
    assert_eq!(s.state(), State::Inconclusive)
}
#[test]
fn invalid_units() {
    let mut s = study();
    s.run(
        Some(Evidence {
            units_ok: false,
            ..sample()
        }),
        &GOOD,
    )
    .unwrap();
    assert_eq!(s.updates(), 0)
}
#[test]
fn missing() {
    let mut s = study();
    s.run(Some(sample()), &GOOD).unwrap();
    assert_eq!(s.finish(&[]).unwrap(), State::Inconclusive)
}
#[test]
fn revision_success() {
    let mut s = study();
    s.run(Some(sample()), &BAD).unwrap();
    assert_eq!(s.revise(3).unwrap(), State::Plan);
    s.run(
        Some(Evidence {
            id: 2,
            origin: 8,
            ..sample()
        }),
        &[(1, 0.01, 2.), (2, 0.01, 3.), (3, 0.98, 0.)],
    )
    .unwrap();
    assert_eq!(s.winner(), Some(3));
    assert_eq!(s.finish(&[(99, 0.2)]).unwrap(), State::Inconclusive)
}
#[test]
fn malformed() {
    let mut s = study();
    assert_eq!(
        s.run(Some(sample()), &[(1, f64::NAN, 0.), (2, 0., 1.)])
            .unwrap(),
        State::Inconclusive
    );
    assert_eq!(s.updates(), 0)
}
#[test]
fn ledger() {
    let path =
        std::env::temp_dir().join(format!("axiom-ledger-{:?}", std::time::SystemTime::now()));
    let create = || {
        Study::new(
            &path,
            Policy {
                attempts: 3,
                retries: 1,
                revisions: 2,
                threshold: 0.9,
                tolerance: 0.1,
            },
            [99].into(),
            [1, 2].into(),
        )
    };
    let mut s = create().unwrap();
    s.run(None, &[]).unwrap();
    let prefix = std::fs::read_to_string(&path).unwrap();
    s.run(Some(sample()), &GOOD).unwrap();
    assert!(create().is_err());
    let log = std::fs::read_to_string(path).unwrap();
    assert!(log.starts_with(&prefix) && prefix.contains("INVALID_RUN") && log.contains("UPDATE"))
}
