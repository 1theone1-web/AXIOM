from collections import Counter
from mass import proposals,batch
from mass_agent import choose,gate,verdict
positive=Counter(exact=5,wrong=1)
assert gate({'x':positive},{'x':Counter(exact=2)})==['x']
assert gate({'x':positive},{'x':Counter(exact=2,wrong=1)})==[]
assert gate({'x':positive},{})==[]
assert choose({'x':[1],'y':[2]},['x','y']) is None
assert verdict([1,2,3],[1,2,4])=='wrong'
inputs=[[i*i for i in range(12)],[2**i for i in range(12)]]
assert batch(inputs)==[list(proposals(v)) for v in inputs]
assert [144,169,196] in proposals(inputs[0])[1].values()
print('PASS isolated workers, triple scoring, validation gate and disagreement')
