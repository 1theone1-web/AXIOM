use std::{
    collections::HashSet,
    fs::{File, OpenOptions},
    io::{self, Write},
    path::Path,
};
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum State {
    Plan,
    ModelMismatch,
    Blind,
    Accepted,
    Inconclusive,
}
#[derive(Debug, Clone, Copy)]
pub enum Source {
    Simulation,
    Empirical,
}
#[derive(Debug, Clone, Copy)]
pub struct Evidence {
    pub id: u64,
    pub origin: u64,
    pub source: Source,
    pub value: f64,
    pub uncertainty: Option<f64>,
    pub units_ok: bool,
    pub stable: bool,
    pub invariants_ok: bool,
}
#[derive(Debug, Clone, Copy)]
pub struct Policy {
    pub attempts: u32,
    pub retries: u32,
    pub revisions: u32,
    pub threshold: f64,
    pub tolerance: f64,
}
pub struct Study {
    policy: Policy,
    state: State,
    log: File,
    blind: HashSet<u64>,
    ids: HashSet<u64>,
    origins: HashSet<u64>,
    hypotheses: HashSet<u64>,
    attempts: u32,
    failures: u32,
    revisions: u32,
    winner: Option<u64>,
}
impl Study {
    pub fn new(
        path: &Path,
        policy: Policy,
        blind: HashSet<u64>,
        hypotheses: HashSet<u64>,
    ) -> io::Result<Self> {
        if policy.attempts == 0
            || !(0.5..=1.).contains(&policy.threshold)
            || policy.threshold == 0.5
            || !policy.tolerance.is_finite()
            || policy.tolerance < 0.
            || hypotheses.is_empty()
        {
            return Err(io::ErrorKind::InvalidInput.into());
        }
        let mut log = OpenOptions::new()
            .create_new(true)
            .append(true)
            .open(path)?;
        writeln!(log, "START {policy:?} {hypotheses:?}")?;
        Ok(Self {
            policy,
            state: State::Plan,
            log,
            blind,
            ids: HashSet::new(),
            origins: HashSet::new(),
            hypotheses,
            attempts: 0,
            failures: 0,
            revisions: 0,
            winner: None,
        })
    }
    pub fn state(&self) -> State {
        self.state
    }
    pub fn updates(&self) -> usize {
        self.origins.len()
    }
    pub fn winner(&self) -> Option<u64> {
        self.winner
    }
    fn record(&mut self, next: State, msg: String) -> io::Result<State> {
        self.state = State::Inconclusive;
        writeln!(self.log, "{next:?} {msg}")?;
        self.log.sync_data()?;
        self.state = next;
        Ok(next)
    }
    fn stop(&mut self, reason: &str) -> io::Result<State> {
        self.record(State::Inconclusive, reason.into())
    }
    fn require(&self, s: State) -> io::Result<()> {
        if self.state != s {
            Err(io::ErrorKind::InvalidInput.into())
        } else {
            Ok(())
        }
    }
    /// Scores supplied by evaluator: (hypothesis, normalized posterior, absolute prediction error).
    pub fn run(&mut self, e: Option<Evidence>, scores: &[(u64, f64, f64)]) -> io::Result<State> {
        self.require(State::Plan)?;
        self.attempts += 1;
        let exhausted = self.attempts >= self.policy.attempts;
        if e.is_some_and(|v| self.blind.contains(&v.origin)) {
            return self.stop("HOLDOUT_LEAK");
        }
        let Some(v) = e.filter(|x| {
            x.units_ok
                && x.stable
                && x.invariants_ok
                && x.value.is_finite()
                && x.uncertainty.map_or(true, |u| u.is_finite() && u >= 0.)
        }) else {
            self.failures += 1;
            return self.record(
                if exhausted || self.failures > self.policy.retries {
                    State::Inconclusive
                } else {
                    State::Plan
                },
                format!("INVALID_RUN {e:?}"),
            );
        };
        if self.ids.contains(&v.id) || self.origins.contains(&v.origin) {
            return self.record(
                if exhausted {
                    State::Inconclusive
                } else {
                    State::Plan
                },
                format!("DUPLICATE {v:?}"),
            );
        }
        if scores.len() != self.hypotheses.len()
            || scores.iter().map(|s| s.0).collect::<HashSet<_>>() != self.hypotheses
            || scores
                .iter()
                .any(|&(_, p, r)| !(0.0..=1.).contains(&p) || !r.is_finite() || r < 0.)
            || (scores.iter().map(|s| s.1).sum::<f64>() - 1.).abs() > 1e-8
        {
            return self.stop("INVALID_SCORES");
        }
        self.ids.insert(v.id);
        self.origins.insert(v.origin);
        self.failures = 0;
        let mut next = State::Plan;
        if scores.iter().all(|s| s.2 > self.policy.tolerance) {
            next = State::ModelMismatch
        } else if let Some(s) = scores
            .iter()
            .find(|s| s.1 >= self.policy.threshold && s.2 <= self.policy.tolerance)
        {
            self.winner = Some(s.0);
            next = State::Blind
        }
        self.record(next, format!("UPDATE {v:?} {scores:?}"))?;
        if next == State::ModelMismatch && self.revisions >= self.policy.revisions {
            return self.stop("REVISION_LIMIT");
        }
        if exhausted && next != State::Blind {
            return self.stop("ATTEMPT_LIMIT");
        }
        Ok(next)
    }
    pub fn revise(&mut self, canonical_id: u64) -> io::Result<State> {
        self.require(State::ModelMismatch)?;
        self.revisions += 1;
        let novel = self.hypotheses.insert(canonical_id);
        let next = if novel {
            State::Plan
        } else if self.revisions >= self.policy.revisions {
            State::Inconclusive
        } else {
            State::ModelMismatch
        };
        self.record(
            next,
            format!("REVISION {} {canonical_id} novel={novel}", self.revisions),
        )
    }
    pub fn finish(&mut self, errors: &[(u64, f64)]) -> io::Result<State> {
        self.require(State::Blind)?;
        if self.blind.is_empty()
            || errors.len() != self.blind.len()
            || errors.iter().map(|s| s.0).collect::<HashSet<_>>() != self.blind
            || errors
                .iter()
                .any(|s| !s.1.is_finite() || s.1 < 0. || s.1 > self.policy.tolerance)
        {
            return self.stop("BLIND_FAILED_OR_MISSING");
        }
        self.record(State::Accepted, format!("BLIND_PASS {:?}", self.winner))
    }
}
