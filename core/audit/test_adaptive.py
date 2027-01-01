from adaptive import adaptive

def paths(v):
    return {tuple(x['prediction']) for x in adaptive(v)['forecasts']}

assert paths([1,2,4,8,16])=={(31,57,99),(32,64,128)}
assert paths([1,1,2,5,14,42,132])=={(429,1430,4862)}
assert paths([0,1,1,2,4,7,13,24,44,81,149])=={(274,504,927)}
assert paths([1,1,2,3,4,9,8,27,16,81,32,243])=={(64,729,128)}
assert paths([1,5,7,11,13,17,19,23,25,29,31,35])=={(37,41,43)}
assert adaptive([3,7,15,31,63,127,255])['forecasts'][0]['rule']==['affine',2,1]
for idx in range(10):
    v=[x*x for x in range(10)]
    v[idx]+=1
    a=adaptive(v)
    assert a['reason']=='POSSIBLE_OUTLIER' and a['anomalies'][0]['index']==idx
assert adaptive([14,3,29,8,41,19,7,33,12])['reason']=='NO_FIT'
for v in ([False]*10,[1]*129,[0]*4):
    try:adaptive(v)
    except ValueError:continue
    raise AssertionError
print('PASS V4')
