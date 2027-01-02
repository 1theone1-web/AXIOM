"""Exact integer bisection for N=8. Check a sufficient invariant for all larger N."""
Q=10**12
def trace(p,n):
    a,b,count=0,1,0
    for i in range(n):
        a,b=b,(i*(i+2)*Q-p)*b-Q*Q*a
        if not b: raise ValueError('zero pivot')
        count+=a*b<0
    return a,b,count

def bracket(k):
    lo,hi=-2*Q+1,5*Q-1
    while hi-lo>1:
        mid=(lo+hi)//2
        if trace(mid,8)[2]<=k:lo=mid
        else:hi=mid
    for p,c in [(lo,k),(hi,k+1)]:
        a,b,count=trace(p,8)
        assert count==c and a*b>0 and abs(b)>=Q*abs(a) and p<=4*Q
        for n in [9,16,64,256]:
            assert trace(p,n)[2]==c
    return lo,hi
if __name__=='__main__':
    a,b=bracket(0)
    c,d=bracket(1)
    print(a,b,c,d,c-b,d-a)
