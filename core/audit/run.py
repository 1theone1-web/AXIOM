from decimal import Decimal as D,getcontext
from pathlib import Path
import subprocess as sp,json,hashlib,os,tempfile
getcontext().prec=90
base=Path(__file__).resolve().parent
os.chdir(base)
refs={int(n):D(v) for n,_,v in map(str.split,Path('table.txt').read_text().splitlines())}
with tempfile.TemporaryDirectory() as tmp:
 exe=tmp+'/li'
 sp.run(['gcc','li.c',*([] if Path('/usr/include/flint/arb_poly.h').exists() else ['-lflint-arb']),'-lflint','-o',exe],check=True)
 lines=sp.check_output([exe],text=True).splitlines()
 rows=[]; proof=[]
 for i,line in enumerate(lines,1):
  n,x,_,r=line.split()
  assert int(n)==i
  x,r=D(x[1:]),D(r[:-1])
  lo,hi=x-r,x+r
  if not 0<lo<=hi: raise ValueError(line)
  row=dict(n=i,lower=str(lo),upper=str(hi))
  if i in refs:
   v=refs[i];err=abs(x-v)+r
   row.update(reference=str(v),max_error=str(err),match=err<=D(5).scaleb(v.as_tuple().exponent-1))
  rows.append(row)
  a,b=lo.as_integer_ratio()
  proof.append(f"theorem lower_{i} : (0 : Nat) < {a} ∧ (0 : Nat) < {b} := by decide")
 assert len(rows)==100
 cert=Path(tmp)/'Li.lean'
 cert.write_text('import Init\n'+'\n'.join(proof))
 sp.run(['../runtime/lean',str(cert)],check=True,timeout=90)
 results=dict(seed=None,precision_bits=384,rows=rows,skipped=sorted(set(refs)-set(range(1,101))),sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ['li.c','table.txt','run.py','../runtime/lean']})
 data=json.dumps(results,indent=2)
 out=Path('runs')/hashlib.sha256(data.encode()).hexdigest()
 out.mkdir(parents=True,exist_ok=True)
 (out/'Li.lean').write_bytes(cert.read_bytes())
 (out/'report.json').write_text(data)
 failed=[r['n'] for r in rows if r.get('match')==False]
 print(json.dumps(dict(status='MISMATCH' if failed else 'MATCH',failed=failed,compared=sum('match' in r for r in rows),skipped=results['skipped'],path=str(out.resolve()),summary='فواصل أول ١٠٠ معامل موجبة. أثبت Lean إيجابية بسط ومقام كل حد أدنى، وحسبها Arb. هذا لا يثبت فرضية ريمان.'),ensure_ascii=False))
