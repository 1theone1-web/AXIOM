"""Synthetic stress benchmark. No real-world confidence calibration."""
from random import Random
from math import isqrt
from collections import Counter
import json
from critic import critique

def bench(seed):
    rng=Random(seed)
    counts=Counter()
    for j in range(100):
        a,b=rng.randint(1,12),rng.randint(1,50)
        v=[a*i*i+b for i in range(1,16)]
        if j%4==1:
            v=[isqrt((a*a+1)*i*i) for i in range(1,16)]
        if j%4==2:
            v=[rng.randint(-500,500) for _ in range(15)]
        if j%4==3:
            v[14]+=1
        r=critique(v[:12])
        counts['abstain' if r['prediction'] is None else
               'exact' if r['prediction']==v[12:] else 'wrong']+=1
    return dict(counts)

if __name__=='__main__':
    print(json.dumps({i:bench(i) for i in [4501,4502]}))
