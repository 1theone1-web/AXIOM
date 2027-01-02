"""Frozen protocol: 6000 training, 2000 validation, 2000 evaluation."""
from collections import Counter,defaultdict
import sqlite3,os,sys,json
from pathlib import Path
from mass import proposals,sha

STATE=Path(os.environ.get('XDG_STATE_HOME') or Path.home()/'.local/state')/'axiom/oeis'
NOTICE='OEIS Foundation Inc., https://oeis.org/stripped.gz, CC BY-SA 4.0. Prefixes extracted and scored locally.'


def training(rows):
    metrics=defaultdict(Counter)
    for (_,v),(_,methods) in rows:
        for method,triple in methods.items():
            metrics[method]['exact' if triple==v[12:] else 'wrong']+=1
    return metrics


def gate(train,validation):
    # Thresholds are counts, never confidence estimates.
    return sorted(k for k,t in train.items() if t['exact']>=5 and t['exact']>=4*t['wrong']
                  and validation.get(k,{}).get('exact',0)>=2 and not validation[k]['wrong'])


def choose(methods,allowed):
    paths={tuple(x) for k,x in methods.items() if k in allowed}
    return list(next(iter(paths))) if len(paths)==1 else None


def verdict(p,truth):
    return 'abstain' if p is None else 'exact' if p==truth else 'wrong'


def score(folder):
    meta=json.loads((folder/'meta.json').read_text())
    data=(folder/'predictions.json').read_bytes()
    if sha(data)!=meta['forecast_sha256']:raise ValueError('prediction mismatch')
    cases=json.loads((folder/'cases.json').read_text())
    forecasts=json.loads(data)
    if len(cases)!=len(forecasts) or len(cases)!=10000:raise ValueError('invalid count')
    rows=list(zip(cases,forecasts))
    t=training(rows[:6000])
    v=training(rows[6000:8000])
    selected=gate(t,v)
    policy=dict(methods=selected,train=t,validation=v,meta=meta)
    frozen=json.dumps(policy,sort_keys=True).encode()
    lock=folder/'policy.json'
    if lock.exists() and lock.read_bytes()!=frozen:raise ValueError('policy changed')
    if not lock.exists():lock.write_bytes(frozen)
    report=dict(notice=NOTICE,policy_sha256=sha(frozen),methods=selected,meta=meta,scores={})
    records=[]
    for split,subset in [('train',rows[:6000]),('validation',rows[6000:8000]),('test',rows[8000:])]:
        counts={k:Counter() for k in ('v7','expanded','filtered')}
        for (name,values),(reason,methods) in subset:
            base=choose(methods,[k for k in methods if k.startswith('v7/')])
            preds=[base,choose(methods,methods),choose(methods,selected)]
            for key,p in zip(counts,preds):
                counts[key][verdict(p,values[12:])]+=1
            records.append((name,split,reason,json.dumps(methods),verdict(base,values[12:]),verdict(preds[-1],values[12:])))
        report['scores'][split]=counts
    STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with sqlite3.connect(STATE/'results.db') as db:
        db.execute('CREATE TABLE IF NOT EXISTS trials (id TEXT PRIMARY KEY, split TEXT, reason TEXT, methods TEXT, baseline TEXT, filtered TEXT)')
        db.execute('CREATE TABLE IF NOT EXISTS summary (key TEXT PRIMARY KEY, data TEXT)')
        db.execute('DELETE FROM trials')
        db.executemany('INSERT INTO trials VALUES (?,?,?,?,?,?)',records)
        db.execute('INSERT OR REPLACE INTO summary VALUES (?,?)',(meta['version'],json.dumps(report)))
    return report


def agent(args):
    with sqlite3.connect((STATE/'results.db').resolve().as_uri()+'?mode=ro',uri=True) as db:
        report=json.loads(db.execute("SELECT data FROM summary WHERE key='oeis-prefix-1'").fetchone()[0])
        if args=={}:return report
        if set(args)=={'id'} and isinstance(args['id'],str):
            row=db.execute('SELECT split,reason,methods,baseline,filtered FROM trials WHERE id=?',(args['id'],)).fetchone()
            if not row:return dict(status='NOT_IN_SAMPLE')
            return dict(id=args['id'],split=row[0],reason=row[1],proposals=json.loads(row[2]),baseline=row[3],filtered=row[4],notice=NOTICE)
        if set(args)!={'values'} or type(args['values'])!=list or len(args['values'])!=12:
            raise ValueError('supply exactly 12 integers')
        reason,methods=proposals(args['values'])
        baseline=choose(methods,[k for k in methods if k.startswith('v7/')])
        return dict(status='INCONCLUSIVE',primary=baseline,comparison=report['scores']['test'],scope='Empirical suggestions only',reason=reason,
                    methods=methods,filtered=choose(methods,report['methods']),policy=report['policy_sha256'])


if __name__=='__main__':
    try:
        if len(sys.argv)==3 and sys.argv[1]=='score':
            print(json.dumps(score(Path(sys.argv[2]))))
        else:
            print(json.dumps(agent(json.loads(sys.argv[1]) if len(sys.argv)>1 else {})))
    except (sqlite3.Error,ValueError,TypeError,KeyError) as e:
        print(json.dumps(dict(status='INVALID_RUN',reason=str(e))))
        sys.exit(1)
