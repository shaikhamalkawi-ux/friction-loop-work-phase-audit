import json
from pathlib import Path
from friction_demo import *
from fractions import Fraction as Q
JF,_,_=section(X,F,range(len(X))); rows={}; mesh=[]
for k in range(3,12):
    for off in range(12):
        r=synthetic_case(k,'1','5',off)
        rows[f'{k}:{off}']={key:str(r[key]) for key in ['J','center','delta2']}; rows[f'{k}:{off}']['indices']=r['indices']
for m in range(1,6):
    x,f=refine(X,F,m); E=mesh_energy(x,f); w=full_work(x,f)
    assert w==full_work(X,F)
    mesh.append({'factor':m,'points':len(x),'work':str(w),'energy':str(E),'relative_energy':float(E/JF)})
assert Q(mesh[0]['energy'])==JF
DATA={'x':X,'f':F,'W':str(full_work(X,F)),'JF':str(JF),'masks':rows,'mesh':mesh}
path=Path(__file__).resolve().with_name('browser_data.json'); text=json.dumps(DATA,indent=2)+'\n'
assert path.read_text()==text, 'Browser data differs from regenerated data'
print('PASS: browser_data.json matches exact regenerated data')
