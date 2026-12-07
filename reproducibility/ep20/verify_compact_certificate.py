#!/usr/bin/env python3
"""Verify all primary classifications and shared-radius separation with integers.

The normalized intervals are deliberately wider than the archived exact ones.
Passing proves the listed inequalities of these certificates; their relation to
source measurements additionally requires the source replay.
"""
import argparse,csv,gzip,json
from collections import defaultdict
from pathlib import Path
S=10**12
def need(v,message):
 if not v:raise ValueError(message)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('ledger',nargs='?',type=Path,default=Path(__file__).with_name('NORMALIZED_CERTIFICATES.csv.gz'))
 a=p.parse_args();opener=gzip.open if a.ledger.suffix=='.gz' else open
 groups=defaultdict(list);seen=set();masks=0
 with opener(a.ledger,'rt',newline='') as f:
  for r in csv.DictReader(f):
   key=tuple(r[k] for k in ['panel','record','q','mask_id']);need(key not in seen,'duplicate mask');seen.add(key)
   v={k:int(r[k]) for k in ['j_lo','j_hi','ell_lo','ell_hi','v_lo','v_hi']}
   need(0<=v['j_lo']<=v['j_hi'] and 0<=v['ell_lo']<=v['ell_hi'] and 0<v['v_lo']<=v['v_hi'],'invalid bounds')
   def classify(lo,hi):
    if lo>=0:return '1'
    if hi<0:return '0'
    raise ValueError('unresolved rounded interval')
   obs=classify(S-v['j_hi'],S-v['j_lo'])
   full=classify(S-v['ell_hi'],S-v['ell_lo'])
   eligible='0' if obs=='0' else classify(400*v['j_lo']+v['v_lo']-400*S,400*v['j_hi']+v['v_hi']-400*S)
   need((obs,full,eligible)==(r['obs'],r['full'],r['eligible']),'classification mismatch')
   groups[(r['panel'],r['q'])].append((r['group'],v));masks+=1
 need(masks==18550 and len(groups)==8,'unexpected panel coverage')
 deletions=0
 for rows in groups.values():
  for drop in [None]+sorted({g for g,v in rows}):
   kept=[v for g,v in rows if g!=drop]
   L=max(v['ell_lo'] for v in kept)
   U400=max(400*v['j_hi']+v['v_hi'] for v in kept)
   need(400*L>U400,'no strict shared-radius separation')
   numerator=1205 if drop is None else 1151
   for v in kept:need((L-v['j_hi'])*10000**2>numerator**2*v['v_hi'],'strict lower floor failed')
   deletions+=drop is not None
 need(deletions==130,'unexpected deletion count')
 print(json.dumps(dict(status='PASS',masks=masks,classifications=3*masks,panels=len(groups),group_deletions=deletions,
   normalized_denominator=S,strict_floor_percent=dict(full=12.05,deleted=11.51),
   scope='Exact integer verification of outward-rounded historical endpoint certificates; not raw-source replay'),indent=2))
if __name__=='__main__':main()
