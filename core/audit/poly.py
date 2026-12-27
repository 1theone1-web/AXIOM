import ast,json,sys,re
zero=(0,)*4
def add(a,b,k=1):
 c=a.copy()
 for t,v in b.items(): c[t]=c.get(t,0)+k*v
 return {t:v for t,v in c.items() if v}
def mul(a,b):
 global budget
 budget-=len(a)*len(b)
 if budget<0: raise ValueError
 c={}
 for t,v in a.items():
  for u,w in b.items():
   e=tuple(i+j for i,j in zip(t,u))
   if sum(e)>32 or (v*w).bit_length()>4096: raise ValueError
   c[e]=c.get(e,0)+v*w
 return {t:v for t,v in c.items() if v}
def parse(n):
 if isinstance(n,ast.Constant) and type(n.value)==int and 0<=n.value<=10**9:return {zero:n.value} if n.value else {}
 if isinstance(n,ast.Name) and n.id in list('xyzt'):return {tuple(int(i==n.id) for i in 'xyzt'):1}
 if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):return add({},parse(n.operand),-1)
 if isinstance(n,ast.BinOp):
  a=parse(n.left)
  if isinstance(n.op,ast.Pow) and isinstance(n.right,ast.Constant) and type(n.right.value)==int and 0<=n.right.value<=32:
   c={zero:1}
   for _ in range(n.right.value):c=mul(c,a)
   return c
  b=parse(n.right)
  if isinstance(n.op,ast.Mult):return mul(a,b)
  if isinstance(n.op,(ast.Add,ast.Sub)):return add(a,b,1 if isinstance(n.op,ast.Add) else -1)
 raise ValueError
def solve(q):
 global budget
 budget=200000
 q=re.sub(r'^(?:prove|أثبت أن)\s+','',q.strip(),flags=re.I).translate(str.maketrans('سصع','xyz'))
 if not re.fullmatch(r'[xyzt0-9+*^() =-]+',q):raise ValueError
 a,b=[parse(ast.parse(s.strip().replace('^','**'),mode='eval').body) for s in q.split('=')]
 d=add(a,b,-1)
 result=dict(formal=q,engine='integer expansion',status='PROVED' if not d else 'REFUTED',lean=False)
 if d:
  point={}
  for i,name in enumerate('xyzt'):
   for x in range(33):
    c={}
    for t,v in d.items():
     k=t[1:]
     c[k]=c.get(k,0)+v*x**t[0]
    if any(c.values()):
     point[name]=x;d=c;break
  result.update(counterexample=point,difference=d[()])
 return result
if __name__=='__main__':
 try:print(json.dumps(dict(solve(sys.argv[1]),schema="axiom.expansion.v1",input=sys.argv[1])))
 except (ValueError,SyntaxError,RecursionError):print('{"status":"UNSUPPORTED"}')
