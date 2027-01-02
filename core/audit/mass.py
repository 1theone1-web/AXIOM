"""Offline OEIS prefix experiments. Predictions are saved before scoring."""
import gzip, hashlib, json, math, os, sqlite3, sys
from concurrent.futures import ThreadPoolExecutor
import subprocess
from pathlib import Path
from unified import judge
from adaptive import simple, step

VERSION='oeis-prefix-1'
def sha(data):
    return hashlib.sha256(data).hexdigest()


def sample(path):
    # Canonicalize shifts and scale, retain one representative per prefix shape.
    unique={}
    total=0
    with gzip.open(path,'rb') as src:
        for row in src:
            if not row.startswith(b'A'):continue
            total+=1
            fields=row.split(b',',16)
            if len(fields)<17 or any(len(x)>41 for x in fields[1:16]):continue
            try:v=list(map(int,fields[1:16]))
            except ValueError:continue
            if any(abs(x)>10**40 for x in v):continue
            diff=[b-a for a,b in zip(v,v[1:12])]
            scale=math.gcd(*diff)
            if not scale:continue
            if next(x for x in diff if x)<0:scale=-scale
            shape=tuple(x//scale for x in diff)
            key=hashlib.sha256(str(shape).encode()).digest()
            unique.setdefault(key,(row[:7].decode(),v))
    if len(unique)<10000:raise ValueError('not enough distinct prefixes')
    return total,len(unique),[unique[k] for k in sorted(unique)[:10000]]


def proposals(v):
    # Fit only on the prefix. Candidate generators receive no IDs or answers.
    r=judge(v)
    guesses={}
    if r['prediction'] is not None:
        kind=r['base']['rule'][0] if r['base'] else 'floor'
        guesses['v7/'+kind]=r['prediction']
    if r['reason']=='NO_FIT':
        for skip in (1,2,3):
            x=v[skip:]
            rule=simple(x)
            if rule:
                for _ in range(3):x.append(step(rule,x))
                guesses['trim'+str(skip)+'/'+rule[0]]=x[-3:]
        for p in range(1,5):
            if all(v[i]==v[i-p] for i in range(12-2*p,12)):
                guesses['period'+str(p)]=[v[-p+i%p] for i in range(3)]
        for order in (1,2):
            x=v[:]
            last=[]
            for _ in range(order):
                last.append(x[-1])
                x=[b-a for a,b in zip(x,x[1:])]
            for p in range(2,len(x)//3+1):
                if all(x[i]==x[i-p] for i in range(p,len(x))):
                    y=[]
                    for i in range(3):
                        t=x[-p+i%p]
                        for j in reversed(range(order)):
                            last[j]+=t
                            t=last[j]
                        y.append(t)
                    guesses[f'diff{order}/period{p}']=y
                    break
    return r['reason'],guesses


def batch(prefixes):
    p=subprocess.run([sys.executable,'-E','-s',str(Path(__file__).resolve()),'worker'],
                     input=json.dumps(prefixes),text=True,capture_output=True,timeout=120,check=True)
    return json.loads(p.stdout)


def build(folder,path,workers=3):
    folder.mkdir(parents=True,exist_ok=True)
    total,distinct,cases=sample(path)
    engine={f:sha(Path(__file__).with_name(f+'.py').read_bytes()) for f in
            ['mass','unified','adaptive','adversary','critic']}
    meta=dict(version=VERSION,source=sha(path.read_bytes()),engine=engine,
              total=total,distinct=distinct,count=len(cases))
    with sqlite3.connect(folder/'prefix.db') as db:
        db.execute('CREATE TABLE IF NOT EXISTS meta (data TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS forecasts (i INTEGER PRIMARY KEY, data TEXT)')
        old=db.execute('SELECT data FROM meta').fetchone()
        if old and json.loads(old[0])!=meta:raise ValueError('use a new run folder')
        if not old:db.execute('INSERT INTO meta VALUES (?)',(json.dumps(meta),))
        db.commit()
        done={r[0] for r in db.execute('SELECT i FROM forecasts')}
        left=[i for i in range(len(cases)) if i not in done]
        print(meta, 'remaining',len(left),flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for j in range(0,len(left),200):
                ids=left[j:j+200]
                prefixes=[cases[i][1][:12] for i in ids]
                parts=list(pool.map(batch,[prefixes[k::workers] for k in range(workers)]))
                preds=[parts[k%workers][k//workers] for k in range(len(ids))]
                db.executemany('INSERT INTO forecasts VALUES (?,?)',[(i,json.dumps(p)) for i,p in zip(ids,preds)])
                db.commit()
                if j%1000==0:print('checkpoint',len(done)+j+len(ids),flush=True)
        rows=[json.loads(s) for s, in db.execute('SELECT data FROM forecasts ORDER BY i')]
    if len(rows)!=10000:raise ValueError('incomplete')
    target=folder/'predictions.json'
    target.write_text(json.dumps(rows,separators=(',',':')))
    (folder/'meta.json').write_text(json.dumps(dict(meta,forecast_sha256=sha(target.read_bytes())),indent=2))
    (folder/'cases.json').write_text(json.dumps(cases))


if __name__=='__main__':
    if sys.argv[1]=='worker':
        print(json.dumps([proposals(v) for v in json.load(sys.stdin)]))
        sys.exit()
    build(Path(sys.argv[1]),Path(sys.argv[2]))
