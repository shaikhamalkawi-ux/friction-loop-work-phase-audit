#!/usr/bin/env python3
"""Independent aggregation from saved exact endpoints; does not rederive them from raw data."""
import csv,json,sys
from pathlib import Path
from fractions import Fraction as Q
from collections import defaultdict
p=Path(sys.argv[1]);g=defaultdict(list);seen=set();counts={k:0 for k in ('obs','full','eligible')}
with (p/'strict_masks.csv').open() as f:
 for a in csv.DictReader(f):
  key=tuple(a[k] for k in ('panel','record','q','mask_id'));assert key not in seen;seen.add(key)
  for k in counts:assert a[k] in ('0','1') and a[k]==a['archived_'+k];counts[k]+=1
  v={k:Q(a[k]) for k in ('ell2_lo','ell2_hi','b2_lo','b2_hi','J_lo','J_hi','JF_lo','JF_hi','delta2_lo','delta2_hi','abs_m_lo','abs_m_hi','R2')}
  assert v['ell2_lo']<=v['ell2_hi'] and v['b2_lo']<=v['b2_hi'] and v['J_lo']<=v['J_hi'] and v['JF_lo']<=v['JF_hi'] and 0<v['delta2_lo']<=v['delta2_hi'] and 0<v['abs_m_lo']<=v['abs_m_hi'] and v['R2']>0
  assert v['ell2_lo']==v['JF_lo']/v['R2'] and v['ell2_hi']==v['JF_hi']/v['R2']
  assert v['b2_lo']==(v['J_lo']+v['abs_m_lo']**2/(400*v['delta2_hi']))/v['R2'] and v['b2_hi']==(v['J_hi']+v['abs_m_hi']**2/(400*v['delta2_lo']))/v['R2']
  def sign(lo,hi):return '1' if lo>=0 else '0' if hi<0 else '-1'
  r=v['R2']; assert a['obs']==sign(r-v['J_hi'],r-v['J_lo']);assert a['full']==sign(r-v['JF_hi'],r-v['JF_lo'])
  e='0' if a['obs']=='0' else sign(v['abs_m_lo']**2/400-v['delta2_hi']*max(Q(0),r-v['J_lo']),v['abs_m_hi']**2/400-v['delta2_lo']*max(Q(0),r-v['J_hi']))
  assert a['eligible']==e
  g[(a['panel'],a['q'])].append((a['group'],v))
assert len(seen)==18550 and len(g)==8
n=0
for rows in g.values():
 for drop in [None]+sorted({a[0] for a in rows}):
  sub=[v for k,v in rows if k!=drop];L=max(v['ell2_lo'] for v in sub);U=max(v['b2_hi'] for v in sub)
  assert L>U
  # Compare with exact rational percentages: no floating-point rounding of published lower floors.
  threshold=Q(1205,10000) if drop is None else Q(1151,10000)
  for v in sub:assert v['delta2_lo']*max(Q(0),L*v['R2']-v['J_hi'])>threshold**2*v['abs_m_hi']**2
  n+=drop is not None
assert n==130
print(json.dumps({'masks':len(seen),'exact_classifications':sum(counts.values()),'panels':len(g),'deletions':n,'strict_floors_pct':{'full':12.05,'deleted':11.51},'result':'PASS','scope':'Independent ledger-level rational arithmetic; source replay is a separate test.'},indent=2))
