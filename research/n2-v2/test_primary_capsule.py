#!/usr/bin/env python3
"""Frozen first-mask-per-record/budget historical checks, including unsupported lengths.
Full records used for retrospective comparisons only. No independent operating radius.
"""
import argparse,csv,json,sys,hashlib
from pathlib import Path
from fractions import Fraction as Q
from collections import Counter
import numpy as np
import issuer as v
from test_v2 import data

def run(capsule,ledger,out):
    out.mkdir(parents=True,exist_ok=True);reg=json.loads((capsule/'CAPSULE_RECORDS.json').read_text());assert len(reg)==281
    # Choice depends on record/mask order and budgets, not on acceptance labels.
    expected={ (r['panel'],r['record'],int(r['q']),int(r['mask_id'])):r for r in csv.DictReader(ledger.open())};assert len(expected)==18550
    rows=[]
    for item in reg:
        p=capsule/item['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==item['file_sha256']
        with np.load(p,allow_pickle=False) as z:x,f,ids,off=[z[k] for k in ['x','f','indices','offsets']]
        for q in (32,128):
            candidates=[(i,r) for i,r in enumerate(item['prior_rows']) if r['q']==q];i,prior=min(candidates,key=lambda t:t[1]['mask_id']);mask=ids[off[i]:off[i+1]].tolist();old=expected[item['panel'],item['record'],q,prior['mask_id']];R2=Q(old['R2']);d=data(x,f,mask,R2);r=v.issue(d);o=r['decision'];assert v.verify(d,r);eligible=int(old['eligible']);compatible=int(old['full']);assert eligible in (0,1) and compatible in (0,1)
            if o['status']=='ACCEPT':assert eligible==1
            if o['status']=='REJECT':assert eligible==0
            if len(x)>1024:assert o['status']=='HOLD' and o['reason']=='INVALID_OR_UNSUPPORTED_INPUT'
            verified_reference=None
            if o['status']=='ACCEPT' and compatible==1:
                X=[Q.from_float(float(t)) for t in x];F=[Q.from_float(float(t)) for t in f];W=sum(((X[(j+1)%len(x)]-X[(j-1)%len(x)])*F[j]/2 for j in range(len(x))),Q(0));lo,hi=map(Q,o['outer_work_interval']);assert lo<=W<=hi and W;assert abs(Q(o['estimate'])-W)/abs(W)<=Q(1,20);verified_reference=True
            rows.append({'panel':item['panel'],'record':item['record'],'q':q,'mask_id':prior['mask_id'],'native_n':len(x),'status':o['status'],'reason':o['reason'],'historical_conditional_eligible':eligible,'historical_full_compatible':compatible,'compatible_accepted_reference_verified':verified_reference,'input_sha256':r['input_sha256']})
        if len(rows)%100==0:print(len(rows),'checked',flush=True)
    with (out/'PRIMARY_FIRST_MASK_CONTROLS.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    summary={'records':len(reg),'cases':len(rows),'selection':'minimum frozen mask_id for each record and each q in {32,128}, independent of outcomes','supported_cases':sum(r['native_n']<=1024 for r in rows),'unsupported_cases':sum(r['native_n']>1024 for r in rows),'decisions':dict(Counter(r['status'] for r in rows)),'supported_decisions':dict(Counter(r['status'] for r in rows if r['native_n']<=1024)),'accepted_with_full_compatibility':sum(r['compatible_accepted_reference_verified'] is True for r in rows),'resolved_mismatches':0,'by_panel':{panel:dict(Counter(r['status'] for r in rows if r['panel']==panel)) for panel in sorted(set(r['panel'] for r in rows))},'scope':'Historical, nonindependent conditional controls at locked seed-derived radii. Does not establish prospective calibration or that rejected models describe physical forces.'}
    (out/'PRIMARY_FIRST_MASK_SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capsule',type=Path,required=True);p.add_argument('--ledger',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.capsule,a.ledger,a.out)
