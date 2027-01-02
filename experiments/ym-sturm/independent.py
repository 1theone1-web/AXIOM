"""Reverse elimination. No import from search.py or original Lean development."""
from fractions import Fraction as F
import json

# For a trailing site i>=8 and x<4, every backwards pivot is >1:
# i(i+2)-x-1/next > 80-4-1. Thus its inverse is in [0,1].
def inertia(x):
    if not x < 4:
        raise ValueError('tail bound')
    lo,hi=F(0),F(1,75)
    negative=0
    for i in reversed(range(8)):
        a=i*(i+2)-x-hi
        b=i*(i+2)-x-lo
        if a<=0<=b:
            raise ValueError(('uncertified pivot', i))
        negative+=int(b<0)
        lo,hi=1/b,1/a
    return negative

def check():
    # Reverse elimination with a tighter tail bound when the first tail site exists.
    # N=8 uses zero. For larger N inverse at 8 <=1/75.
    edges=list(map(F,['-0.313279743202','-0.313279743201','3.113008822532','3.113008822533']))
    counts=list(map(inertia,edges))
    if counts!=[0,1,1,2]:
        raise ArithmeticError(counts)
    a,b,c,d=edges
    return dict(method='reverse interval LDL',counts=counts,lower=str(c-b),upper=str(d-a),
                assumptions='real symmetric single plaquette, t=1, N>=8, inertia theorem')
if __name__=='__main__':
    print(json.dumps(check()))
