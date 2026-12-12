#!/usr/bin/env python3
"""Build a PRIVATE portable exact replay subset from frozen original inputs.
Never publish this subset automatically. Verify historical archives and source locks first.
The original source extraction is unchanged. The capsule contains exact admitted native
arrays and observed-mask registers, not a substitute for fresh acquisition from providers.
"""
import argparse,csv,hashlib,json,sys
from pathlib import Path
import numpy as np
import strict_table1 as st

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def build(volumes,r43,locks,out):
    out.mkdir(parents=True,exist_ok=True);rec=out/'records';rec.mkdir(exist_ok=True)
    vols=list(csv.DictReader(locks.open()));assert len(vols)==16
    for v in vols:
        p=volumes/v['filename'];assert p.stat().st_size==int(v['bytes']) and sha(p)==v['sha256']
    tasks,missing=st.load_tasks(volumes,r43);assert not missing and len(tasks)==281 and sum(len(t[5]) for t in tasks)==18550
    rows=[]
    for k,task in enumerate(tasks):
        panel,record,group,x,f,prior,masks,source_sha,source_locator=task
        # The original computation accepts x,f as float64 and mask indices as int64.
        # Capture exact bytes and original reference row fields; no source value rounded.
        x=np.asarray(x,dtype='<f8');f=np.asarray(f,dtype='<f8');M=np.concatenate(masks).astype('<i8');off=np.array([0]+list(np.cumsum([len(m) for m in masks])),dtype='<i8')
        p=rec/f'{k:03d}.npz';np.savez_compressed(p,x=x,f=f,indices=M,offsets=off)
        original_rows=[{'q':int(r['q']),'mask_id':int(r['mask_id']),'Wref':float(r['Wref']),'full_compatible':int(r['full_compatible']),'accepted':int(r['accepted']),'eligible':int(r['eligible'])} for r in prior]
        # Keep record/group as strings to exactly match the historical serialization.
        rows.append({'id':k,'panel':panel,'record':record,'group':group,'source_sha256':source_sha,'source_locator':source_locator,'file':'records/'+p.name,'file_sha256':sha(p),'x_sha256':hashlib.sha256(x.tobytes()).hexdigest(),'f_sha256':hashlib.sha256(f.tobytes()).hexdigest(),'indices_sha256':hashlib.sha256(M.tobytes()).hexdigest(),'offsets_sha256':hashlib.sha256(off.tobytes()).hexdigest(),'n':len(x),'masks':len(masks),'prior_rows':original_rows})
    (out/'CAPSULE_RECORDS.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
    p=out/'CAPSULE_RECORDS.json';print(json.dumps({'records':len(rows),'masks':sum(r['masks'] for r in rows),'source_members':len({r['source_sha256'] for r in rows}),'record_bytes':sum((out/r['file']).stat().st_size for r in rows),'register_bytes':p.stat().st_size,'register_sha256':sha(p)},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--volumes',type=Path,required=True);p.add_argument('--r43',type=Path,required=True);p.add_argument('--locks',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.volumes,a.r43,a.locks,a.out)
