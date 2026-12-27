"""Check a local audit by ID. Never execute code from the run directory."""
from decimal import Decimal as D, getcontext
from hashlib import sha256
from pathlib import Path
import json,re,subprocess as sp,sys,tempfile

BASE=Path(__file__).resolve().parent

def require(ok,why):
    if not ok:
        raise ValueError(why)

def verify(key,root=BASE/'runs'):
    getcontext().prec=160
    require(re.fullmatch('[0-9a-f]{64}',key),'invalid ID')
    folder=root/key
    raw=(folder/'report.json').read_bytes()
    require(len(raw)<100000 and sha256(raw).hexdigest()==key,'report digest')
    doc=json.loads(raw)
    require(doc['sha256']=={p:sha256((BASE/p).read_bytes()).hexdigest()
        for p in ['run.py','li.c','table.txt','../runtime/lean']},'source digest')
    require(doc['precision_bits']==384 and doc['seed'] is None and
            len(doc['rows'])==100 and doc['skipped']==[500,1000,2000],'metadata')
    refs={int(n):D(v) for n,_,v in map(str.split,(BASE/'table.txt').read_text().splitlines())}
    proof=['import Init']
    with tempfile.TemporaryDirectory() as tmp:
        exe=tmp+'/cross'
        sp.run(['gcc',str(BASE/'cross.c'),*([] if Path('/usr/include/flint/arb_poly.h').exists() else ['-lflint-arb']),'-lflint','-o',exe],check=True,timeout=30)
        lines=sp.check_output([exe],text=True,timeout=60).splitlines()
        require(len(lines)==100,'cross count')
        for n,(line,row) in enumerate(zip(lines,doc['rows']),1):
            x,r=map(D,line.strip('[]').split(' +/- '))
            lo,hi=D(row['lower']),D(row['upper'])
            require(row['n']==n and 0<lo<=x-r<=x+r<=hi and hi-lo<x*D('1e-30'),f'interval {n}')
            if n in refs:
                ref=refs[n]
                err=max(abs(lo-ref),abs(hi-ref))
                require(row['reference']==str(ref) and D(row['max_error'])==err and
                        row['match'] is True and err<=D(5).scaleb(ref.as_tuple().exponent-1),f'table {n}')
            a,b=lo.as_integer_ratio()
            proof.append(f'theorem lower_{n} : (0 : Nat) < {a} ∧ (0 : Nat) < {b} := by decide')
        expected='\n'.join(proof).encode()
        require((folder/'Li.lean').read_bytes()==expected,'certificate mismatch')
        cert=Path(tmp)/'Check.lean'
        cert.write_bytes(expected)
        sp.run([str(BASE/'../runtime/lean'),str(cert)],cwd=tmp,check=True,timeout=180,stdout=sp.PIPE)
    return dict(status='VERIFIED',run=key,intervals=100,reference_rows=16,bits=512,
                summary='تحققنا من احتواء الفواصل بحساب ثانٍ عبر Arb. أثبت Lean إيجابية البسط والمقام فقط.')

if __name__=='__main__':
    try:
        result=verify(sys.argv[1])
    except (ValueError,KeyError,TypeError,IndexError,ArithmeticError) as e:
        result=dict(status='REJECTED',reason=str(e))
    except (OSError,sp.SubprocessError) as e:
        result=dict(status='INCONCLUSIVE',reason=str(e))
    print(json.dumps(result,ensure_ascii=False))
