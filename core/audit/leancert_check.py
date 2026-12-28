"""Only reviewed, fixed Lean statements; no caller-provided source code."""
import json,os,re,signal,subprocess as sp,sys,tempfile
from pathlib import Path

CORE=Path(__file__).resolve().parents[1]
LC=CORE/'extensions/leancert'
REV='66fb266a9535758fc14217abc16933aceec08546'
GOALS={
    'log2':'Real.log 2 < 7 / 10',
    'root2':'∃! x, x ∈ Set.Icc (1 : ℝ) 2 ∧ x ^ 2 - 2 = 0',
    'interval':'∀ x ∈ Set.Icc (0 : ℝ) 1, Real.exp x * Real.cos x ≤ 3',
    'integral':'(∫ x in (0 : ℝ)..1, x ^ 2) = 1 / 3',
    'tail':'∃ N : Nat, ∀ n ≥ N, (3 : ℝ) / n ^ 2 ≤ 1 / 1000',
}


def audit(name,output):
    pattern=re.escape("'"+name+"' ")+r'(?:does not depend on any axioms|depends on axioms:\s*\[([^\]]*)\])'
    hits=list(re.finditer(pattern,output))
    if len(hits)!=1 or 'sorryAx' in output or 'uses `sorry`' in output:
        return None
    deps=sorted(x.strip() for x in (hits[0][1] or '').split(',') if x.strip())
    return deps if set(deps)<={'propext','Quot.sound','Classical.choice'} else None


def trust(deps=None):
    return dict(mode='kernel',verification='LOCAL_KERNEL' if deps is not None else 'UNVERIFIED',
                axioms=deps)


def table(key):
    import hashlib,math
    from li_mpfr import recompute,decimal,S,compare
    folder=CORE/'audit/runs'/key
    with (folder/'report.json').open('rb') as f:
        raw=f.read(100001)
    if len(raw)>100000 or hashlib.sha256(raw).hexdigest()!=key:
        return dict(status='INVALID_RUN',reason='DIGEST')
    rows=json.loads(raw)['rows']
    version,values=recompute()
    checks=compare(rows,values)
    base=dict(run=key,revision=REV,mpfr=version,
              replay=dict(tool='leancert_check',arguments=dict(query=key),schema='axiom.lab.v1'),
              scope='Finite positive rational bounds and containment only. Input derivation and RH are outside the proof.')
    data=[]
    for i,(row,(a,b),checkrow) in enumerate(zip(rows,values,checks),1):
        lo,hi=decimal(row['lower']),decimal(row['upper'])
        if lo<=0 or checkrow['status']!='CONTAINED':
            return dict(base,status='INCONCLUSIVE',row=i,reason='NOT_POSITIVE_OR_NOT_CONTAINED')
        d=math.lcm(S,lo.denominator,hi.denominator)
        data.append(f'⟨{i},{d},{int(lo*d)},{a*(d//S)},{b*(d//S)},{int(hi*d)}⟩')
    source=(CORE/'vendor/LeanCert/Engine/Table.lean').read_text()+"""
set_option maxRecDepth 8192
set_option maxHeartbeats 4000000
open LeanCert.Engine
structure LiRow where
  n : Nat
  den : Nat
  lo : Nat
  innerLo : Nat
  innerHi : Nat
  hi : Nat

def rowsLi : TableCert LiRow := ⟨#[
"""+',\n'.join(data)+"""
]⟩
def validLi (r : LiRow) : Prop :=
  0 < r.den ∧ 0 < r.lo ∧ r.lo ≤ r.innerLo ∧ r.innerLo ≤ r.innerHi ∧ r.innerHi ≤ r.hi
instance (r : LiRow) : Decidable (validLi r) := by unfold validLi; infer_instance
def testLi (r : LiRow) : Bool := decide (validLi r)
theorem axiom_li : ∀ row, row ∈ rowsLi.rows.toList → validLi row := by
  refine rowsLi.verify (Claim := validLi) (checker := testLi) ?_ ?_
  · intro row h
    exact of_decide_eq_true h
  · decide +kernel
#print axioms axiom_li
"""
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        path=Path(tmp)/'TableCert.lean'
        path.write_text(source)
        p=sp.run([str(CORE/'runtime/lean'),str(path)],stdout=sp.PIPE,stderr=sp.STDOUT,text=True,timeout=150)
        deps=audit('axiom_li',p.stdout)
        if p.returncode or deps is None:
            return dict(base,status='INCONCLUSIVE',reason='LEAN_CHECK_FAILED',detail=p.stdout[:500])
        path.replace(folder/path.name)
    return dict(base,status='PROVED',trust=trust(deps),count=len(data),certificate=f'audit/runs/{key}/TableCert.lean',
                sha256=hashlib.sha256(source.encode()).hexdigest(),axiom_check=p.stdout[-300:])

import hashlib,platform
from artifacts import sha,canonical
MATH_REV='58f6e1abecd1dd1ec62c854c5c1d0aa266502bcf'
def digest(path):
    with path.open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
        return h.hexdigest()

def revision(path):
    return sp.check_output(['git','rev-parse','HEAD'],cwd=path,text=True,timeout=10).strip()

def metadata(full):
    rt=CORE/'runtime'
    lean=rt/'lean-native/bin/lean'
    if not lean.exists(): lean=rt/'lean-4.37.1-linux_aarch64/bin/lean'
    info=dict(arch=platform.machine(),lean=sp.check_output([str(rt/'lean'),'--version'],text=True,timeout=30).strip(),
              lean_sha256=digest(lean),checker_sha256=digest(Path(__file__)),
              startup='fresh process; OS page cache uncontrolled',threads=os.getenv('LEAN_NUM_THREADS','auto'),
              timeout_seconds=260 if full else 150)
    if full:
        math=LC/'.lake/packages/mathlib'
        init=math/'.lake/build/lib/lean/Mathlib/Init.olean'
        if not init.is_file(): raise ValueError('MATHLIB_MISSING')
        if revision(math)!=MATH_REV or revision(LC)!=REV: raise ValueError('REVISION_MISMATCH')
        info.update(mathlib_revision=MATH_REV,manifest_sha256=digest(LC/'lake-manifest.json'),
                    mathlib_init_sha256=digest(init),tactic_sha256=digest(LC/'.lake/build/lib/lean/LeanCert/Tactic.olean'))
    else:
        info.update(mathlib_revision=None,table_sha256=digest(CORE/'vendor/LeanCert/Engine/Table.lean'))
        info['mpfr_driver_sha256']=digest(CORE/'audit/li_mpfr.py')
        info['mpfr_constants_sha256']=digest(CORE/'audit/mpfr_constants.c')
    if full:
        manifest=CORE/'extensions/lean-artifacts.json'
        if not manifest.exists(): raise ValueError('ARTIFACT_MANIFEST_MISSING')
        info['artifact_manifest_sha256']=digest(manifest)
        info['artifact_policy']='recorded at build; run audit/artifacts.py for full live verification'
        info['mathlib_version']='v4.37.1'
    paths=[rt/'lean',lean,Path(__file__),CORE/'audit/artifacts.py']
    if full:
        paths.extend([init,manifest,LC/'lake-manifest.json',lean.parent/'lake',LC/'.lake/build/lib/lean/LeanCert/Tactic.olean'])
        records=json.loads(manifest.read_bytes())
        for item in [init,lean,lean.parent/'lake',paths[-1]]:
            if records.get(item.relative_to(CORE).as_posix())!=digest(item):
                raise ValueError('ARTIFACT_MISMATCH')
    else:
        paths.append(CORE/'vendor/LeanCert/Engine/Table.lean')
    info['selected']={p.relative_to(CORE).as_posix():[str(p.resolve().relative_to(CORE)),digest(p)] for p in paths}
    return info

import fcntl,resource,time
SCHEMA='axiom.lean.v2'

def memory():
    m={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        k,_,v=line.partition(':')
        if k in ('MemTotal','MemAvailable','SwapTotal','SwapFree'):
            m[k]=int(v.split()[0])
    try:
        m['zram_active']='zram' in Path('/proc/swaps').read_text()
    except OSError:
        m['zram_active']=None
    m['rlimit_as_bytes']=resource.getrlimit(resource.RLIMIT_AS)[0]
    return m

def fingerprints(r):
    sem={k:r.get(k) for k in ('statement','sha256','trust','run','scope','count')}
    env=dict(r['environment'])
    settings={k:env.pop(k,None) for k in ('threads','startup','timeout_seconds')}
    def tag(domain,obj):
        return sha(canonical([SCHEMA,domain,obj]))
    a=tag('claim-and-source',sem)
    b=tag('platform',[env,r.get('revision'),r.get('mpfr')])
    c=tag('execution',[a,b,settings,{k:v for k,v in r.items() if k!='fingerprints'}])
    return dict(semantic=a,platform=b,execution=c)

def unique(items):
    obj=dict(items)
    if len(items)!=len(obj): raise ValueError('duplicate keys')
    return obj

LAST_LOG=None
REPLAY_SCHEMA='axiom.replay.v3'

def valid_certificate(old):
    q=old['replay']['arguments']['query']
    if not isinstance(q,str) or old['schema']!=SCHEMA or old['fingerprints']!=fingerprints(old):
        return False
    if old['replay']!=dict(schema='axiom.lab.v1',tool='leancert_check',arguments=dict(query=q)):
        return False
    if q in GOALS:
        return sha(old['lean_source'].encode())==old['sha256']
    return bool(re.fullmatch('[0-9a-f]{64}',q)) and old.get('run')==q

def compare(old,local):
    base=dict(schema=REPLAY_SCHEMA,origin='EXTERNAL_INPUT',matches=False,
              verification='UNVERIFIED',local_trust=local.get('trust',trust()),
              execution_completed=local.get('status')=='PROVED',
              local_fingerprints=local.get('fingerprints'),external_history_verified=False)
    if not base['execution_completed'] or local['trust']['verification']!='LOCAL_KERNEL':
        return dict(base,status='INCONCLUSIVE',reason=local.get('reason','NO_LOCAL_PROOF'),retry_automatically=False)
    a,b=old['environment'],local['environment']
    same=lambda keys: all(canonical(old.get(k))==canonical(local.get(k)) for k in keys)
    fp=local['fingerprints']
    flags=dict(semantic=old['fingerprints']['semantic']==fp['semantic'],
               platform=old['fingerprints']['platform']==fp['platform'],
               execution_record_identical=old['fingerprints']['execution']==fp['execution'],
               measurements_identical=old.get('execution')==local.get('execution'),
               statement=same(['statement','scope','count','run']),source=same(['sha256','lean_source']),
               axioms=same(['trust']),architecture=a.get('arch')==b.get('arch'),
               settings=all(a.get(k)==b.get(k) for k in ('threads','startup','timeout_seconds')))
    stable=lambda r:{k:v for k,v in r.items() if k not in ('execution','fingerprints','environment')}
    if old['status']!='PROVED': status='EXTERNAL_NOT_PROVED'
    elif not flags['statement']: status='SEMANTIC_MISMATCH'
    elif not flags['source']: status='PROOF_SOURCE_DIFF'
    elif not flags['axioms'] or not flags['semantic']: status='TRUST_DIFF'
    elif stable(old)!=stable(local): status='REPORT_DIFF'
    elif not flags['architecture'] and a.get('arch') and not flags['platform']: status='CROSS_PLATFORM_REVERIFIED'
    elif not flags['platform']: status='ENVIRONMENT_DIFF'
    elif not flags['settings']: status='SETTINGS_DIFF'
    else: status='EXACT_MATCH'
    ok=status in ('EXACT_MATCH','CROSS_PLATFORM_REVERIFIED')
    return dict(base,status=status,matches=ok,comparisons=flags,
                local_arch=b.get('arch'),reported_arch=a.get('arch'),
                verification='LOCALLY_REVERIFIED' if ok else 'UNVERIFIED')

def replay(raw):
    fail=dict(schema=REPLAY_SCHEMA,status='INVALID_CERTIFICATE',matches=False,
              verification='UNVERIFIED',origin='EXTERNAL_INPUT',execution_completed=False)
    try:
        old=json.loads(raw,object_pairs_hook=unique)
        if not valid_certificate(old) or not isinstance(old['environment'].get('arch'),str): return fail
        q=old['replay']['arguments']['query']
        if old.get('status')!='PROVED': return dict(fail,status='EXTERNAL_NOT_PROVED')
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
        return fail
    return compare(old,check(q))

def incomplete(reason):
    return dict(status='INCONCLUSIVE',reason=reason,trust=trust())

def check(query):
    start=time.monotonic()
    try:
        with (CORE/'audit/.lean-proof.lock').open('a') as lock:
            try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: return incomplete('PROOF_BUSY')
            return locked(query,start)
    except (OSError,sp.SubprocessError,ValueError) as e:
        return incomplete(type(e).__name__)

def locked(query,start):
    full=query in GOALS
    if full and not (LC/'.lake/build/lib/lean/LeanCert/Tactic.olean').is_file():
        return checked(query)
    if not full and not re.fullmatch('[0-9a-f]{64}',query): return checked(query)
    try:
        before=memory()
        env=metadata(full)
        result=checked(query)
        if metadata(full)!=env: return incomplete('ENVIRONMENT_CHANGED')
    except (OSError,sp.SubprocessError,ValueError) as e:
        return incomplete(str(e) if isinstance(e,ValueError) else 'ENVIRONMENT_UNAVAILABLE')
    result.update(schema=SCHEMA,environment=env,execution=dict(memory_kib=before,
                  elapsed_ms=round((time.monotonic()-start)*1000),
                  peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss))
    if 'lean_source' in result:
        result['sha256']=sha(result['lean_source'].encode())
    result['fingerprints']=fingerprints(result)
    return result

def checked(query):
    result=_check(query)
    result.setdefault("trust",trust())
    return result


def _check(query):
    if re.fullmatch('[0-9a-f]{64}',query):
        try:
            return table(query)
        except sp.TimeoutExpired:
            return dict(status='INCONCLUSIVE',reason='PROOF_TIMEOUT',execution_completed=False,retry_automatically=False,timeout_seconds=150)
        except (OSError,ValueError,KeyError,TypeError,RuntimeError) as e:
            return dict(status='INVALID_RUN',reason=type(e).__name__)
    if query not in GOALS:
        return dict(status='UNSUPPORTED')
    name='axiom_'+query
    source=f'import LeanCert.Tactic\nset_option leancert.trust "kernel"\n\ntheorem {name} : {GOALS[query]} := by\n  leancert\n\n#print axioms {name}\n'
    base=dict(statement=GOALS[query],lean_source=source,revision=REV,
              replay=dict(tool='leancert_check',arguments=dict(query=query),schema='axiom.lab.v1'))
    if not (LC/'.lake/build/lib/lean/LeanCert/Tactic.olean').is_file():
        return dict(base,status='INCONCLUSIVE',reason='LEAN_CERT_NOT_BUILT',
                    setup='bash setup-leancert.sh')
    if sp.check_output(['git','rev-parse','HEAD'],cwd=LC,text=True).strip()!=REV:
        return dict(base,status='INCONCLUSIVE',reason='REVISION_MISMATCH')
    lean=CORE/'runtime/lean-native/bin'
    if not lean.is_dir():
        lean=CORE/'runtime/lean-4.37.1-linux_aarch64/bin'
    env=dict(os.environ,PATH=str(lean)+os.pathsep+os.environ['PATH'])
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'Check.lean'
        path.write_text(source)
        p=sp.Popen([str(lean/'lake'),'env','lean',str(path)],cwd=LC,env=env,
                   stdout=sp.PIPE,stderr=sp.STDOUT,text=True,start_new_session=True)
        def terminate(*_):
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            p.wait()
            raise SystemExit(143)
        if __name__=='__main__': signal.signal(signal.SIGTERM,terminate)
        try:
            out,_=p.communicate(timeout=260)
        except sp.TimeoutExpired:
            os.killpg(p.pid,signal.SIGKILL)
            p.communicate()
            return dict(base,status='INCONCLUSIVE',reason='PROOF_TIMEOUT',execution_completed=False,retry_automatically=False,timeout_seconds=260)
    global LAST_LOG
    LAST_LOG=out
    if p.returncode:
        return dict(base,status='INCONCLUSIVE',reason='LEAN_CHECK_FAILED')
    deps=audit(name,out)
    status="PROVED" if deps is not None else "INCONCLUSIVE"
    return dict(base,status=status,trust=trust(deps),axiom_check=out.strip()[-512:])


if __name__=='__main__':
    for k in ('LEAN_PATH','LEAN_SRC_PATH','LEAN_SYSROOT','LAKE_HOME','LAKE_PACKAGES_DIR','LD_LIBRARY_PATH','LD_PRELOAD'):
        os.environ.pop(k,None)
    os.environ.setdefault('LEAN_NUM_THREADS','1')
    print(json.dumps(replay(sys.argv[2]) if sys.argv[1]=='--replay' else check(sys.argv[1]),ensure_ascii=False))
