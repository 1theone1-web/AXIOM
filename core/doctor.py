"""Read-only AXIOM local worker diagnostics, independent of the HTTP listener."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
CASES = {
    "bullet": {"g": 9.81, "t": 2},
    "ginac": {"a": [1, 2], "b": [1, 2, 0]},
    "z3": {"a": [1, 2], "b": [1, 2, 0]},
    "symengine": {"n": 4}, "mujoco": {"n": 100},
    "cantera": {"n": 300}, "rdkit": {"n": 6}, "lean": {"n": 0},
}
LABEL = {"OK":"يعمل", "MISSING":"ناقص", "FAILED":"فشل", "TIMEOUT":"انتهت المهلة",
         "WRONG_RESULT":"نتيجة غير متوقعة", "BLOCKED":"تعذّر الفحص"}


def prerequisites(root, engine):
    rt = root/'runtime'
    files = []
    bundled = platform.machine().lower() in ('aarch64','arm64') and Path('/etc/alpine-release').exists()
    if engine == 'z3' and not shutil.which('z3'):
        return ['z3']
    if engine == 'lean':
        files = ['lean', 'Check.lean']
        if not bundled or (rt/'lean-native/bin/lean').is_file():
            files.append('lean-native/bin/lean')
        else:
            files += ['lean-4.37.1-linux_aarch64/bin/lean',
                      'usr/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1']
    elif engine not in ('bullet', 'ginac', 'z3'):
        if (rt/'.venv/bin/python').is_file():
            files = ['native.py']
        elif not bundled or (rt/'.venv').exists():
            files = ['.venv/bin/python']
        else:
            files = ['run', 'atom' if engine == 'rdkit' else 'worker',
                     'usr/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1']
            if engine == 'cantera':
                files.append('air.yaml')
    return ['runtime/'+f for f in files if not (rt/f).is_file()]


def correct(engine, value):
    if engine == 'bullet':
        return isinstance(value,list) and len(value)==2 and all(abs(x+19.62)<1e-7 for x in value)
    if engine == 'ginac':
        return value == 1
    if engine == 'z3':
        return value == 'unsat'
    if engine == 'lean':
        return value is True
    if engine == 'symengine':
        return isinstance(value,str) and 'x' in value and ('x**4' in value or 'x^4' in value)
    ref = {'cantera':1.176819, 'mujoco':-0.981, 'rdkit':12.011}[engine]
    return abs(value-ref) < (0.01 if engine=='rdkit' else 1e-5)


def worker_path(root):
    profile = 'release' if os.environ.get('AXIOM_BUILD_PROFILE') == 'release' else 'debug'
    return root/'target'/profile/'axiom-core'

def probe(root, engine, timeout=None):
    binary = worker_path(root)
    missing = prerequisites(root, engine)
    if missing:
        return 'MISSING', ', '.join(missing)
    if not binary.is_file():
        return 'BLOCKED', str(binary.relative_to(root))
    if not shutil.which('prlimit'):
        return 'BLOCKED', 'prlimit'
    size = 4096 if engine=='lean' else 1024
    cmd = ['prlimit','--core=0',f'--as={size*1048576}','--',str(binary),'--worker']
    try:
        with subprocess.Popen(cmd,cwd=root,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,start_new_session=True,text=True,
                              errors='replace',env={**os.environ,'AXIOM_DOCTOR':'1','PYTHONDONTWRITEBYTECODE':'1'}) as proc:
            try:
                out,err=proc.communicate(json.dumps(dict(engine=engine,**CASES[engine])),
                                         timeout=timeout or (35 if engine=='lean' else 12))
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.communicate()
                return 'TIMEOUT','worker'
        if proc.returncode:
            return failure(err,proc.returncode)
        result=json.loads(out)
        if result.get('status')!='OK':
            return failure(result.get('diagnostic') or result.get('reason') or err,
                           result.get('native_exit'))
        if not correct(engine,result.get('value')):
            return 'WRONG_RESULT',str(result.get('value'))[:100]
        return 'OK',result.get('version','')
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        return 'FAILED',str(exc)[:160]


def failure(stderr,code):
    for pattern in [r"No module named ['\"]([\w.]+)",r'([\w+.-]+\.so[\w.-]*): (?:cannot open|No such file)',
                    r'Error loading shared library ([^: ]+)',r'error while loading shared libraries: ([^: ]+)']:
        match=re.search(pattern,stderr)
        if match:
            return 'MISSING',match.group(1)
    return 'FAILED',f'exit={code}'


def dependencies(root):
    # Probe the same interpreter and import paths used by the tools.
    checks={}
    for name,code in [('ucon',"""import sys
sys.path.insert(0,sys.argv[1])
from ucon import parse, constants
from importlib.metadata import version
print(version('ucon'))
"""),('numpy','import numpy; print(numpy.__version__)')]:
        try:
            r=subprocess.run([sys.executable,'-c',code,str(root/'extensions/python')],
                capture_output=True,text=True,timeout=15,cwd=root)
            version=r.stdout.strip()[:64]
            state='MISSING' if r.returncode else 'VERSION_MISMATCH' if name=='ucon' and version!='2.4.4' else 'OK'
            checks[name]=dict(status=state,version=version or None)
        except (OSError,subprocess.TimeoutExpired):
            checks[name]=dict(status='BLOCKED')
    return checks

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--json',action='store_true')
    ap.add_argument('--engine',choices=list(CASES),type=str.lower)
    ap.add_argument('--core',action='store_true',help='Bullet, GiNaC, Z3')
    a=ap.parse_args()
    if a.core and a.engine:
        ap.error('choose --core or --engine')
    names=[a.engine] if a.engine else list(CASES)[:3 if a.core else None]
    rows=[]
    for name in names:
        start=time.monotonic()
        status,detail=probe(ROOT,name)
        rows.append(dict(engine=name,status=status,detail=detail,ms=round((time.monotonic()-start)*1000)))
    count=sum(r['status']=='OK' for r in rows)
    exit_code = 0 if count == len(rows) else 1
    info=dict(exit_code=exit_code,cpu=platform.machine(),system=platform.system(),passed=count,total=len(rows),checks=rows)
    deps=dependencies(ROOT)
    info['python_dependencies']=deps
    hints=[]
    if deps['ucon']['status']!='OK':
        hints.append('ucon 2.4.4 unavailable. From core install the pinned ucon-requirements.txt into extensions/python.')
    if deps['numpy']['status']!='OK':
        hints.append('NumPy unavailable for lattice analysis. Check the system Python.')
    for r in rows:
        if r['status']=='BLOCKED':
            hints.append('Check prlimit and build core with cargo build --locked.')
        elif r['status']=='MISSING':
            if r['engine'] in ('bullet','ginac','z3'):
                hints.append('Check system libraries and z3. Run bash install.sh --core.')
            elif Path('/etc/alpine-release').exists() and platform.machine()=='x86_64':
                hints.append('Alpine x86_64 needs bash install.sh --docker for full engines.')
            else:
                hints.append('From the installation root run bash install.sh --full.')
        elif r['status']!='OK':
            hints.append('Inspect worker errors, version, memory and timeout. Missing dependencies are unconfirmed.')
    info['suggestions']=list(dict.fromkeys(hints))
    if a.json:
        print(json.dumps(info,ensure_ascii=False))
    else:
        print(f"AXIOM · {info['system']} {info['cpu']} · {count}/{len(rows)}")
        for r in rows:
            print(f"{r['engine']:10} {r['status']:13} {LABEL[r['status']]}  {r['ms']} ms  {r['detail']}")
        print(f"exit_code={exit_code}")
        for hint in info['suggestions']:
            print(hint)
    return exit_code


if __name__=='__main__':
    sys.exit(main())
