"""Offline fixed-goal evidence exchange. Imported source and logs are data only."""
import argparse,json,os,sys
from pathlib import Path
import leancert_check as lc
from artifacts import sha,canonical

SCHEMA='axiom.external.v3'

def load(path):
    with Path(path).open('rb') as f:
        data=f.read(1048577)
    if len(data)>1048576: raise ValueError('size')
    return json.loads(data,object_pairs_hook=lc.unique)

def goal(cert):
    if not lc.valid_certificate(cert) or cert['status']!='PROVED':
        raise ValueError('certificate')
    q=cert['replay']['arguments']['query']
    if q not in lc.GOALS: raise ValueError('unsupported')
    return q

def export(reference,reviewer):
    q=goal(reference)
    if not reviewer.strip() or len(reviewer)>120: raise ValueError('identity')
    lc.LAST_LOG=None
    local=lc.check(q)
    if local['status']!='PROVED' or lc.LAST_LOG is None:
        return dict(status='INCONCLUSIVE',reason=local.get('reason','NO_LOG'))
    log=lc.LAST_LOG
    data=dict(schema=SCHEMA,reviewer=reviewer,reference_sha256=sha(canonical(reference)),
              certificate=local,lean_output=log,lean_output_sha256=sha(log.encode()))
    return dict(data,bundle_sha256=sha(canonical(data)))

def inspect(reference,bundle):
    q=goal(reference)
    if bundle['schema']!=SCHEMA or set(bundle)!={'schema','reviewer','reference_sha256','certificate','lean_output','lean_output_sha256','bundle_sha256'}:
        raise ValueError('schema')
    person=bundle['reviewer']
    if not isinstance(person,str) or not person.strip() or len(person)>120: raise ValueError('identity')
    if sha(canonical({k:v for k,v in bundle.items() if k!='bundle_sha256'}))!=bundle['bundle_sha256']:
        raise ValueError('bundle digest')
    if sha(canonical(reference))!=bundle['reference_sha256']: raise ValueError('reference')
    log=bundle['lean_output']
    other=bundle['certificate']
    if sha(log.encode())!=bundle['lean_output_sha256'] or goal(other)!=q:
        raise ValueError('log or goal')
    deps=lc.audit('axiom_'+q,log)
    if deps is None or deps!=other['trust']['axioms'] or log.strip()[-512:]!=other['axiom_check']:
        raise ValueError('axiom log')
    return dict(schema=SCHEMA,status='REPORTED_EXTERNAL',reviewer_claim=person,
                verification='UNVERIFIED',identity_authenticated=False,raw_log_digest_match=True,
                comparisons={k:v==other['fingerprints'][k] for k,v in reference['fingerprints'].items()})

if __name__=='__main__':
    for k in ('LEAN_PATH','LEAN_SRC_PATH','LEAN_SYSROOT','LAKE_HOME','LAKE_PACKAGES_DIR','LD_LIBRARY_PATH','LD_PRELOAD'):
        os.environ.pop(k,None)
    os.environ.setdefault('LEAN_NUM_THREADS','1')
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['export','inspect','reverify'])
    parser.add_argument('reference')
    parser.add_argument('reviewer_or_bundle')
    args=parser.parse_args()
    try:
        ref=load(args.reference)
        if args.action=='export':
            result=export(ref,args.reviewer_or_bundle)
        else:
            bundle=load(args.reviewer_or_bundle)
            result=inspect(ref,bundle)
            if args.action=='reverify':
                result['local_replay']=lc.replay(canonical(bundle['certificate']).decode())
        print(json.dumps(result,ensure_ascii=False))
    except (ValueError,TypeError,KeyError,AttributeError,OSError,RecursionError):
        print(json.dumps(dict(status='INVALID_EVIDENCE',verification='UNVERIFIED')))
        sys.exit(1)
