from leancert_check import audit, trust
assert audit('t',"'t' does not depend on any axioms")==[]
line="'t' depends on axioms: [propext, Quot.sound]"
assert audit('t',line)==['Quot.sound','propext']
for out in ['',line+line,line+' sorryAx',line.replace('propext','Lean.ofReduceBool'),line.replace('propext','unknown'),line.replace("'t'","'other'")]:
    assert audit('t',out) is None
assert trust()['verification']=='UNVERIFIED'
assert trust([])['verification']=='LOCAL_KERNEL'
print('10 trust checks passed')
