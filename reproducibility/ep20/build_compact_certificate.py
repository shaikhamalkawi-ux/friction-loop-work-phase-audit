#!/usr/bin/env python3
"""Outward-round the original exact endpoint ledger into normalized certificates.

This transformation does not recompute endpoints from measurements. Positive R²
is divided out. Every saved interval is enlarged outward to denominator 10^12.
"""
import argparse,csv,gzip,hashlib,json
from fractions import Fraction as Q
from pathlib import Path
S=10**12
def down(x):return x.numerator*S//x.denominator
def up(x):return -((-x.numerator*S)//x.denominator)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 fields=['panel','record','group','q','mask_id','obs','full','eligible','j_lo','j_hi','ell_lo','ell_hi','v_lo','v_hi']
 rows=[]
 with a.input.open() as f:
  for r in csv.DictReader(f):
   v={k:Q(r[k]) for k in ['J_lo','J_hi','JF_lo','JF_hi','delta2_lo','delta2_hi','abs_m_lo','abs_m_hi','R2']}
   R=v['R2'];assert R>0 and v['delta2_lo']>0 and v['abs_m_lo']>0
   out={k:r[k] for k in fields[:8]}
   for name,lo,hi in [('j',v['J_lo']/R,v['J_hi']/R),('ell',v['JF_lo']/R,v['JF_hi']/R),
       ('v',v['abs_m_lo']**2/(v['delta2_hi']*R),v['abs_m_hi']**2/(v['delta2_lo']*R))]:
    l,h=down(lo),up(hi);assert Q(l,S)<=lo<=hi<=Q(h,S)
    out[name+'_lo']=l;out[name+'_hi']=h
   rows.append(out)
 with a.output.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 report=dict(rows=len(rows),denominator=S,rounding='outward, exact integer division',
    original_ledger_sha256=hashlib.sha256(a.input.read_bytes()).hexdigest(),
    certificate_sha256=hashlib.sha256(a.output.read_bytes()).hexdigest(),
    definitions={'j':'J/R2','ell':'JF/R2','v':'abs(m)^2/(delta2*R2)'},
    scope='Ledger-level enclosure transformation, not source-array replay')
 a.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
