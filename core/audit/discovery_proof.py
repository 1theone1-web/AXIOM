"""Fixed Lean templates for integer recurrences. No raw Lean from callers."""
import fcntl
import hashlib
import math
from pathlib import Path
import subprocess
import tempfile
from critic import critique
from leancert_check import audit, trust

ROOT=Path(__file__).resolve().parents[1]


def render(initial,multiplier,delta,rule):
    terms=['('+str(c)+')'+' * (n : Int)'*i for i,c in enumerate(delta) if c]
    step=' + '.join(terms) or '0'
    if rule[0]=='poly':
        scale=math.factorial(len(rule)-2)
        terms=[]
        for k,c in enumerate(rule[1:]):
            if c:
                factors=[f'((n : Int) - {j})' for j in range(k)]
                terms.append(' * '.join([f'({c*scale//math.factorial(k)})']+factors))
        rhs=' + '.join(terms) or '0'
        shift=', Int.natCast_succ'
    elif rule[0]=='rec' and len(rule)==2:
        scale=1
        rhs=f'({initial}) * ({rule[1]} : Int) ^ n'
        shift=', Int.pow_succ'
    else:
        return None
    return f"""def source : Nat → Int
  | 0 => {initial}
  | n+1 => ({multiplier}) * source n + ({step})

def scaledModel (n : Nat) : Int := {rhs}

theorem discovery (n : Nat) : {scale} * source n = scaledModel n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [source]
    simp only [scaledModel{shift}] at *
    grind

#print axioms discovery
"""


def verify(text):
    lean=ROOT/'runtime/lean'
    env=dict(PATH='/usr/bin:/bin',LEAN_NUM_THREADS='1')
    with (ROOT/'audit/.lean-proof.lock').open('a') as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            return dict(reason='PROOF_BUSY')
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'Discovery.lean'
            path.write_text(text)
            version=subprocess.run([str(lean),'--version'],env=env,cwd=folder,
                                   capture_output=True,text=True,timeout=10,check=True)
            p=subprocess.run([str(lean),str(path)],env=env,cwd=folder,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60)
            deps=audit('discovery',p.stdout)
            if p.returncode or deps is None or path.read_text()!=text:
                return dict(reason='PROOF_UNVERIFIED',diagnostic=p.stdout[:500])
            return dict(status='PROVED',reason='INDUCTION',trust=trust(deps),
                        lean=version.stdout.strip())


def prove(initial,delta,multiplier=1,*,unified_mode=False):
    if (type(delta)!=list or not 1<=len(delta)<=4 or
        any(type(x)!=int or abs(x)>1000 for x in [initial,*delta]) or
        type(multiplier)!=int or abs(multiplier)>10):
        raise ValueError('integer recurrence outside supported bounds')
    v=[initial]
    for n in range(11):
        v.append(multiplier*v[-1]+sum(c*n**i for i,c in enumerate(delta)))
    if unified_mode:
        from unified import judge
        decision=judge(v)
        result=decision['critic']
    else:
        result=critique(v)
    out=dict(policy='sequence-v5',status='INCONCLUSIVE',reason=result['reason'],
             replay=dict(mode='prove',initial=initial,delta=delta,multiplier=multiplier),
             scope='Only the displayed integer recurrence for n >= 0',trust=trust(),
             samples=v,critic_digest=result['digest'])
    if unified_mode:
        out.update(policy='sequence-v7',decision=decision,reason=decision['reason'])
        out['replay']['mode']='unified'
    prediction=decision['prediction'] if unified_mode else result['prediction']
    if prediction is None:
        return out
    for item in result['original']['forecasts']:
        if item['prediction']!=prediction:
            continue
        rule=item['rule']
        text=render(initial,multiplier,delta,rule)
        if text:
            break
    else:
        return dict(out,reason='UNSUPPORTED_TEMPLATE')
    from adversary import challenge
    check=challenge(initial=initial,delta=delta,multiplier=multiplier,rule=rule)
    out.update(adversary=check,rule=rule)
    if check['status']=='REFUTED':
        return dict(out,status='REFUTED',reason='DEFINITION_MISMATCH',witness=check['witness'])
    out.update(certificate=text,sha256=hashlib.sha256(text.encode()).hexdigest())
    try:
        out.update(verify(text))
    except subprocess.TimeoutExpired:
        out.update(reason='PROOF_TIMEOUT')
    except (OSError,subprocess.SubprocessError):
        out.update(reason='LEAN_UNAVAILABLE')
    return out
