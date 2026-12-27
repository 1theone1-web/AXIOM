from poly import solve
for q in ['0=0','(x+y)^2=x^2+2*x*y+y^2','x^32=x^16*x^16','(x-y)*(x+y)=x^2-y^2']:
 assert solve(q)['status']=='PROVED'
for q in ['x*y=0','0=1','x^32=x','x+y=y']:
 assert solve(q)['difference']
for q in ['inf=x','0/0=x','x^33=x','x^-1=x','x=','x=x; sorry','x=nan','x^999999=1']:
 try: solve(q)
 except (SyntaxError,ValueError):continue
 raise AssertionError(q)
print('16 passed')
