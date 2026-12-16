"""Independent vectorized segment audit; does not import the generator."""
from pathlib import Path
import argparse, csv, hashlib, json, math
import h5py,numpy as np
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--results',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
rows=list(csv.DictReader((a.results/'record_results.csv').open()));checks=[]
for row in rows:
    file=a.source/(row['file']+'.bin');file=file if file.exists() else a.source/row['file'];raw=file.read_bytes(); assert hashlib.sha256(raw).hexdigest()==row['sha256']; assert hashlib.md5(raw).hexdigest()==row['md5']
    with h5py.File(file) as h:
        rec=next(h[k] for k in h if k.startswith('rec_dSPACE'));Y=rec['Y']; X=rec['X']; found={}
        for i in range(Y['Name'].shape[0]):
            name=''.join(chr(int(v)) for v in h[Y['Name'][i,0]][:].flat)
            if name in ('F_nut_sum','x_meas_table'):
                r=int(h[Y['XIndex'][i,0]][0,0])-1; found[name]=(h[X['Data'][r,0]][:].flatten(),h[Y['Data'][i,0]][:].flatten())
        t,F=found['F_nut_sum'];tx,x=found['x_meas_table']
    keep=(t>=tx[0])&(t<=tx[-1]);t=t[keep];F=F[keep];j=np.searchsorted(tx,t); assert len(t)-1==int(row['complete_cells'])
    # Direct cell integrations with explicit independent loops and stable sums, instead of global np.union1d/bincount.
    C=[];W=[];A=[];B=[]
    for k in range(len(t)-1):
        l,r=t[k:k+2];idx0=j[k];idx1=j[k+1];u=idx0 if idx0<len(tx) and tx[idx0]>l else idx0+1
        ts=np.concatenate(([l],tx[u:idx1],[r]));xs=np.interp(ts,tx,x);dx=np.diff(xs);delta=(ts-l)/(r-l);fs=F[k]+(F[k+1]-F[k])*delta; w=math.fsum((fs[:-1]+fs[1:])*dx/2);c=(F[k]+F[k+1])*(xs[-1]-xs[0])/2;rr=(xs-xs[0])-(xs[-1]-xs[0])*delta;dt=np.diff(ts);a0=math.fsum(dt*(rr[:-1]+rr[1:])/2)
        r0=rr[:-1];r1=rr[1:];parts=dt*(abs(r0)+abs(r1))/2;neg=r0*r1<0;parts[neg]=dt[neg]*(r0[neg]**2+r1[neg]**2)/(2*(abs(r0[neg])+abs(r1[neg])));bb=math.fsum(parts);alpha=(F[k+1]-F[k])/(r-l)
        C.append(c);W.append(w);A.append(-alpha*a0);B.append(abs(alpha)*bb)
    C=np.asarray(C);W=np.asarray(W);A=np.asarray(A);B=np.asarray(B);E=W-C; vals={'coarse':math.fsum(C),'merged':math.fsum(W),'corrected':math.fsum(C+A),'net_abs':abs(math.fsum(E)),'local_abs':math.fsum(abs(E)),'bound':math.fsum(B),'absolute_cell_work':math.fsum(abs(W)),'max_prefix_defect':float(np.max(np.abs(np.cumsum(E))))}; scale=max(1.,vals['absolute_cell_work']);maxerr=max(abs(vals[k]-float(row[k])) for k in vals);assert maxerr<1e-10*scale,(row['file'],maxerr);assert max(abs(E-A))<1e-10*scale;assert max(abs(E)-B)<1e-10*scale
    checks.append({'file':row['file'],'cells':len(E),'max_aggregate_difference':maxerr,'max_identity_error':float(max(abs(E-A))),'status':'PASS'});print(row['file'],'PASS',flush=True)
a.out.write_text(json.dumps({'records':len(checks),'cells':sum(x['cells'] for x in checks),'max_aggregate_difference':max(x['max_aggregate_difference'] for x in checks),'checks':checks},indent=2)+'\n')
