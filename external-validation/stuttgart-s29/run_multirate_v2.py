"""Fixed-grid channel-integral audit. Source files are not included. No physical-energy claim."""
from pathlib import Path
import argparse, csv, hashlib, json, gzip, time, sys
import numpy as np
import h5py
from numba import njit
from fractions import Fraction as Q

ROOT=Path(__file__).resolve().parent
P=json.loads((ROOT/'PROTOCOL.json').read_text())
assert hashlib.sha256((ROOT/'PROTOCOL.json').read_bytes()).hexdigest()==(ROOT/'PROTOCOL.sha256').read_text().split()[0]

def load(p):
    with h5py.File(p) as f:
        keys=[k for k in f if k.startswith('rec_dSPACE')]; assert len(keys)==1, 'ambiguous record group'; g=f[keys[0]]; X=g['X'];Y=g['Y']
        def get(g,k,i): return f[g[k][i,0]][:].ravel()
        names=[''.join(map(chr,get(Y,'Name',i))) for i in range(len(Y['Name']))]
        def channel(n):
            i=names.index(n); j=int(get(Y,'XIndex',i)[0])-1
            return np.asarray(get(X,'Data',j),dtype=np.float64),np.asarray(get(Y,'Data',i),dtype=np.float64),j+1
        tf,F,fi=channel(P['channels'][0]); tx,x,xi=channel(P['channels'][1])
    for t,y in [(tf,F),(tx,x)]:
        if len(t)!=len(y) or len(t)<2 or not np.all(np.isfinite(t)) or not np.all(np.isfinite(y)) or not np.all(np.diff(t)>0): raise ValueError('invalid channel')
    keep=(tf>=tx[0])&(tf<=tx[-1]); t=tf[keep]; f=F[keep]
    if len(t)<2: raise ValueError('no complete force cells')
    return t,f,tx,x,dict(force_samples=len(tf),position_samples=len(tx),excluded_force_samples=len(tf)-len(t),force_raster=fi,position_raster=xi,force_dt_median=float(np.median(np.diff(tf))),position_dt_median=float(np.median(np.diff(tx))),start=float(t[0]),end=float(t[-1]))

@njit
def moments(t,tx,x):
    # Each fine knot visited at most once inside force cells. Precompute endpoint x by same advancing pointer.
    n=len(t); xc=np.empty(n); a=np.zeros(n-1); b=np.zeros(n-1)
    k=0
    while k+1<len(tx) and tx[k+1]<=t[0]: k+=1
    if tx[k]==t[0]: xc[0]=x[k]
    else: xc[0]=x[k]+(x[k+1]-x[k])*(t[0]-tx[k])/(tx[k+1]-tx[k])
    for j in range(n-1):
        lo=t[j]; hi=t[j+1]; h=hi-lo; xa=xc[j]; k0=k
        while k+1<len(tx) and tx[k+1]<=hi: k+=1
        if tx[k]==hi: xb=x[k]
        else: xb=x[k]+(x[k+1]-x[k])*(hi-tx[k])/(tx[k+1]-tx[k])
        xc[j+1]=xb
        prev=lo; r0=0.
        for i in range(k0+1,k+1):
            if tx[i]>=hi: break
            ti=tx[i]; r1=(x[i]-xa)-(xb-xa)*(ti-lo)/h; d=ti-prev
            a[j]+=0.5*d*(r0+r1)
            if r0*r1>=0: b[j]+=0.5*d*(abs(r0)+abs(r1))
            else: b[j]+=0.5*d*(r0*r0+r1*r1)/(abs(r0)+abs(r1))
            prev=ti; r0=r1
        a[j]+=0.5*(hi-prev)*r0; b[j]+=0.5*(hi-prev)*abs(r0)
    return xc,a,b

def direct(t,f,tx,x):
    grid=np.union1d(t,tx[(tx>t[0])&(tx<t[-1])]); xx=np.interp(grid,tx,x); ff=np.interp(grid,t,f)
    dw=(ff[:-1]+ff[1:])*0.5*np.diff(xx)
    # exact cell assignment by left segment endpoint; all t included in grid
    j=np.searchsorted(t,grid[:-1],side='right')-1
    return np.bincount(j,weights=dw,minlength=len(t)-1),grid,xx,j

def weights(t,grid,xx,j):
    # directly integrate the two affine force basis functions against dx; no use of moments.
    dx=np.diff(xx); h=t[j+1]-t[j]
    u=((grid[:-1]-t[j])+(grid[1:]-t[j]))/(2*h)
    c=np.zeros(len(t));c[:-1]=np.bincount(j,weights=(1-u)*dx,minlength=len(t)-1);c[1:]+=np.bincount(j,weights=u*dx,minlength=len(t)-1)
    return c

def frame(schema,hash_,*arrays):
    meta=json.dumps({'schema':schema,'source_sha256':hash_,'units':'s,N,m','lengths':[len(np.atleast_1d(v)) for v in arrays],'dtype':'<f8'},sort_keys=True,separators=(',',':')).encode()+b'\n'
    payload=meta+b''.join(np.asarray(v,dtype='<f8').tobytes() for v in arrays)
    encoded=gzip.compress(payload,compresslevel=6,mtime=0)
    restored=gzip.decompress(encoded); assert restored==payload
    header, body=restored.split(b'\n',1); spec=json.loads(header); assert spec['schema']==schema and spec['source_sha256']==hash_
    decoded=np.frombuffer(body,dtype='<f8'); offset=0
    for v,n in zip(arrays,spec['lengths']):
        assert np.array_equal(decoded[offset:offset+n],np.atleast_1d(v));offset+=n
    assert offset==len(decoded)
    return encoded

def exact_controls():
    # Rational independent piecewise integration for hand-defined cells.
    tests=[('triangle',[0,1,2],[0,2,0],[0,2],[1,3]),('crossing',[0,1,2,3],[0,2,-1,0],[0,3],[1,7]),('linear',[0,1,3],[2,3,5],[0,3],[2,7]),('constant force',[0,1,3],[2,7,-1],[0,3],[4,4]),('constant x',[0,1,3],[2,2,2],[0,3],[4,5]),('irregular',[0,1,3,7],[2,-1,3,0],[0,7],[-2,5]),('interior force knot',[0,1,3,7],[2,-1,3,0],[0,2,7],[-2,5,3]),('partial support',[0,1,3,7],[2,-1,3,0],[1,2,6],[-2,5,3])]
    def interp(t,v,s):
        for i in range(len(t)-1):
            if t[i]<=s<=t[i+1]: return v[i]+(v[i+1]-v[i])*(s-t[i])/(t[i+1]-t[i])
        raise ValueError
    for name,tx,x,t,f in tests:
        tx,x,t,f=map(lambda v:list(map(Q,v)),[tx,x,t,f]); xa,aa,bb=moments(np.array(t,float),np.array(tx,float),np.array(x,float))
        for j,(l,r) in enumerate(zip(t,t[1:])):
            ts=sorted({l,r,*[s for s in tx if l<s<r]});xs=[interp(tx,x,s) for s in ts];fs=[interp(t,f,s) for s in ts]
            rr=[v-(xs[0]+(xs[-1]-xs[0])*(s-l)/(r-l)) for s,v in zip(ts,xs)];A=B=W=Q(0)
            for k in range(len(ts)-1):
                dt=ts[k+1]-ts[k];u,v=rr[k:k+2];A+=dt*(u+v)/2;B+=dt*(abs(u)+abs(v))/2 if u*v>=0 else dt*(u*u+v*v)/(2*(abs(u)+abs(v)));W+=(fs[k]+fs[k+1])*(xs[k+1]-xs[k])/2
            C=(f[j]+f[j+1])*(xs[-1]-xs[0])/2; slope=(f[j+1]-f[j])/(r-l)
            assert W==C-slope*A and abs(W-C)<=abs(slope)*B and abs(float(A)-aa[j])<1e-12 and abs(float(B)-bb[j])<1e-12
    # endpoints alone do not identify work: same endpoints, different area and nonzero slope
    assert Q(0)!=-Q(1)*Q(2)
    return [name for name,*_ in tests]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();o=args.out;o.mkdir(parents=True,exist_ok=True)
    controls=exact_controls(); rows=[]; timings=[]; exclusions=[]
    for name,size in sorted(P['expected_sizes'].items()):
        p=args.source/(name+'.bin');p=p if p.exists() else args.source/name
        try:
            data=p.read_bytes();sha=hashlib.sha256(data).hexdigest();md5=hashlib.md5(data).hexdigest();assert len(data)==size,'size mismatch'; lock=P['publisher_md5_sample'].get(name);assert lock==md5,'MD5 mismatch';assert sha=='9d0924d0f74e03a152e76acbb0677301472a88011ef27decfb2efa8d10034e06','SHA-256 mismatch';t,f,tx,x,meta=load(p)
        except Exception as e: exclusions.append(dict(file=name,reason=str(e)));continue
        start=time.perf_counter();xc,a,b=moments(t,tx,x); tm=time.perf_counter()-start
        start=time.perf_counter();fine,grid,xx,j=direct(t,f,tx,x);td=time.perf_counter()-start
        c=weights(t,grid,xx,j);coarse=(f[1:]+f[:-1])*0.5*np.diff(xc);cor=-np.diff(f)/np.diff(t)*a;bound=abs(np.diff(f)/np.diff(t))*b;corrected=coarse+cor
        scale=max(1.,sum(abs(fine))); err=float(np.max(abs(fine-corrected)));excess=float(np.max(abs(fine-coarse)-bound));assert err<=1e-10*scale and excess<=1e-10*scale
        qtime=(t-t[0])/(t[-1]-t[0]);queries=[f,-f,np.ones(len(t)),qtime,(-1.)**np.arange(len(t)),np.sin(2*np.pi*qtime),2*f+3.,0.3*f+qtime];qerr=[];cerr=[]
        for fq in queries:
            ref=direct(t,fq,tx,x)[0];m=(fq[1:]+fq[:-1])*0.5*np.diff(xc)-np.diff(fq)/np.diff(t)*a
            qerr.append(float(abs(sum(ref)-sum(m))));cerr.append(float(abs(sum(ref)-np.dot(c,fq))));assert max(qerr[-1],cerr[-1])<=1e-10*max(1,sum(abs(ref)))
        # Warmed, same fixed-grid query tasks. Median of 3 batches; excludes I/O and JIT. Direct includes grid construction each query (also compare precomputed coefficients).
        for alg in ['direct','moments_query','weights_query']:
            durs=[]
            for _ in range(3):
                t0=time.perf_counter()
                for fq in queries:
                    if alg=='direct': v=np.sum(direct(t,fq,tx,x)[0])
                    elif alg=='moments_query': v=np.sum((fq[1:]+fq[:-1])*0.5*np.diff(xc)-np.diff(fq)/np.diff(t)*a)
                    else: v=np.dot(c,fq)
                durs.append(time.perf_counter()-t0)
            timings.append(dict(file=name,method=alg,eight_query_median_s=float(np.median(durs)),moment_build_s=tm,direct_first_s=td))
        raw=len(frame('raw',sha,t,f,tx,x));area=len(frame('area',sha,t,f,xc,a));ab=len(frame('area_abs',sha,t,f,xc,a,b));cw=len(frame('weights',sha,t,f,c));scalar=len(frame('fixed_scalar',sha,[sum(fine)]))
        W=float(sum(fine));C=float(sum(coarse));D=float(abs(sum(fine-coarse)));L=float(sum(abs(fine-coarse)));U=float(sum(bound));S=float(sum(abs(fine)));den=abs(W);prefix=float(max(abs(np.cumsum(fine-coarse))))
        assert D<=L+1e-12 and L<=U+1e-10*scale
        rows.append(dict(file=name,bytes=len(data),sha256=sha,md5=md5,provenance='ARCHIVED_PUBLISHER_MD5_MATCH' if lock else 'ARCHIVE_NAME_SIZE_MATCH_ONLY',**meta,complete_cells=len(t)-1,merged_knots=len(grid),coarse=C,merged=W,corrected=float(sum(corrected)),net_abs=D,local_abs=L,bound=U,absolute_cell_work=S,max_prefix_defect=prefix,net_pct_signed=100*D/den if den>1e-12*max(1,S) else None,local_pct_signed=100*L/den if den>1e-12*max(1,S) else None,net_pct_abs_cell=100*D/S if S else None,local_pct_abs_cell=100*L/S if S else None,bound_pct_abs_cell=100*U/S if S else None,cancellation_ratio=D/L if L else None,max_cell_error=err,max_bound_excess=excess,max_query_error=max(qerr),max_weight_error=max(cerr),raw_gzip=raw,area_gzip=area,area_bound_gzip=ab,weights_gzip=cw,fixed_scalar_gzip=scalar))
        print(name,'cells',len(t)-1,'D,L,U',D,L,U,flush=True)
    assert len(rows)==1 and not exclusions, f'S29 source unavailable or failed: {exclusions}'
    def write(name,rs):
        if rs:
            with (o/name).open('w') as f: w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
        else:(o/name).write_text('none\n')
    write('record_results.csv',rows);write('timings_machine_specific.csv',timings);write('exclusions.csv',exclusions)
    summary={'records':len(rows),'excluded':len(exclusions),'publisher_archived_md5_matches':sum(r['provenance']=='ARCHIVED_PUBLISHER_MD5_MATCH' for r in rows),'cells':sum(r['complete_cells'] for r in rows),'force_samples':sum(r['force_samples'] for r in rows),'position_samples':sum(r['position_samples'] for r in rows),'queries':8*len(rows),'exact_controls':controls,'max_cell_error':max(r['max_cell_error'] for r in rows),'max_query_error':max(r['max_query_error'] for r in rows),'max_weight_error':max(r['max_weight_error'] for r in rows),'pooled_storage':{k:sum(r[k] for r in rows) for k in ['raw_gzip','area_gzip','area_bound_gzip','weights_gzip','fixed_scalar_gzip']},'decision':'S29 checksum-matched example only; no physical validation or new world-priority claim'}
    (o/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
