#!/usr/bin/env python3
"""Replay Table 1 using a hash-locked snapshot of the exact admitted windows.
No access to mixed historical volumes is needed. This is an alternative replay
from preserved stored arrays, not a fresh provider-download or physical calibration.
"""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
import pandas as pd
import strict_table1 as st
from build_capsule import sha

def load(root):
    receipt=json.loads((root/'CAPSULE_LOCK.json').read_text());p=root/'CAPSULE_RECORDS.json';assert sha(p)==receipt['register_sha256'];rows=json.loads(p.read_text());assert len(rows)==281 and sum(r['masks'] for r in rows)==18550
    for r in rows:
        p=root/r['file'];assert p.resolve().is_relative_to(root.resolve()) and sha(p)==r['file_sha256']
        with np.load(p,allow_pickle=False) as z:
            a={k:z[k] for k in ('x','f','indices','offsets')}
        assert all(hashlib.sha256(a[k].tobytes()).hexdigest()==r[k+'_sha256'] for k in a)
        x,f,M,off=[a[k] for k in ('x','f','indices','offsets')];assert len(x)==len(f)==r['n'] and np.isfinite(x).all() and np.isfinite(f).all();assert len(off)==r['masks']+1 and off[0]==0 and off[-1]==len(M)
        masks=[M[i:j].copy() for i,j in zip(off[:-1],off[1:])];assert all(len(m)==row['q'] and len(np.unique(m))==len(m) and (m>=0).all() and (m<len(x)).all() for row,m in zip(r['prior_rows'],masks))
        yield r['panel'],r['record'],r['group'],x,f,r['prior_rows'],masks,r['source_sha256'],r['source_locator']

def run(root,out,workers):
    out.mkdir(parents=True,exist_ok=True);tasks=list(load(root));rows=[];errors=[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs={pool.submit(st.work_record,t):t[:2] for t in tasks}
        for j in as_completed(jobs):
            try:rows.extend(j.result())
            except Exception as e:errors.append({'record':jobs[j],'error':repr(e)})
    (out/'errors.json').write_text(json.dumps(errors,indent=2)+'\n');assert not errors and len(rows)==18550
    pd.DataFrame(rows).sort_values(['panel','record','q','mask_id']).to_csv(out/'strict_masks.csv',index=False);st.summarize(out)
    subprocess.run([sys.executable,str(Path(__file__).resolve().parent/'verify_strict_ledger.py'),str(out)],check=True)
    expected=json.loads((root/'CAPSULE_LOCK.json').read_text())['expected_sha256'];parity={k:sha(out/k)==v for k,v in expected.items()};print('CAPSULE_PARITY',json.dumps(parity),flush=True)
    (out/'CAPSULE_REPLAY_PARITY.json').write_text(json.dumps({'parity':parity,'records':281,'masks':18550,'scope':'preserved native windows, not fresh source acquisition'},indent=2)+'\n');assert all(parity.values())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capsule',type=Path,default=Path(__file__).resolve().parent/'data');p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=3);a=p.parse_args();run(a.capsule,a.out,a.workers)
