#!/usr/bin/env python3
"""Table 1 strict audit: S24 rational residual bounds applied to original arrays.
No new model, selection, scale, observations or tolerance. Separate audit; no physical inference.
Run with --volumes pointing to private recovery ZIPs and --r43 pointing to extracted R43,
including R42, R41, R40 dirs (extract R42 from R43/prior_locked, then R40/R41 from R42/prior_locked).
All source members and mask registers are SHA256 checked. Floating solves propose duals only.
"""
import argparse,csv,hashlib,io,json,math,zipfile,os
from pathlib import Path
from fractions import Fraction as Q
from concurrent.futures import ProcessPoolExecutor,as_completed
import numpy as np
import pandas as pd
from scipy.io import loadmat
from scipy.linalg import cho_factor,cho_solve
from threadpoolctl import threadpool_limits
from strict75 import dyadic,project,proj2,bounds,sqrt_bounds,absiv,dot
T={32:Q('20186.867082'),128:Q('18870.931733')}
sha=lambda b:hashlib.sha256(b).hexdigest()
def int_convolve(v,L):
    # K_ij numerator is the degree-4 polynomial p((i-j) mod L).
    # Prefix moments evaluate the two polynomial segments exactly in O(L) integer operations.
    vals=[int(x) for x in v]; pref=[[0]* (L+1) for _ in range(5)]
    for j,u in enumerate(vals):
        w=u
        for k in range(5): pref[k][j+1]=pref[k][j]+w;w*=j
    def part(a,s):
        # s[k] = sum j^k * v[j] in the corresponding index range
        return (L**4*s[0]-30*L*L*(a*a*s[0]-2*a*s[1]+s[2])
            +60*L*(a**3*s[0]-3*a*a*s[1]+3*a*s[2]-s[3])
            -30*(a**4*s[0]-4*a**3*s[1]+6*a*a*s[2]-4*a*s[3]+s[4]))
    total=[p[-1] for p in pref];out=[]
    for i in range(L):
        a=[p[i+1] for p in pref];b=[t-s for t,s in zip(total,a)];out.append(part(i,a)+part(i+L,b))
    return np.array(out,dtype=object)
def native_bounds(X,F,fd,a,L,kd):
    u,ud=project(a,X);Ku=int_convolve(u,L)
    lo=2*Q(dot(F,u),fd*ud)-Q(dot(u,Ku),ud*ud*kd)
    v=F*(ud*kd)-Ku*fd;vd=fd*ud*kd;gap=proj2(v,X)*Q(48*L**3,vd*vd)
    assert gap>=0 and lo>=0
    return lo,lo+gap

def work_record(task):
    panel,record,group,x,f,rows,masks,source_sha,source_locator=task
    L=len(x);X,xd=dyadic(x);F,fd=dyadic(f);C=np.roll(X,-1)-np.roll(X,1);cd=2*xd;W=Q(dot(C,F),cd*fd);kd=720*L**4
    G=int_convolve(C,L);gd=kd*cd;kw=Q(dot(C,G),cd*gd)
    i=np.arange(L);eig=np.zeros(L);v=4*np.sin(np.pi*i/L)**2;eig[1:]=6.*L**3*v[1:]**2/(4+2*np.cos(2*np.pi*i[1:]/L));inv=lambda a:np.fft.ifft(eig*np.fft.fft(a)).real
    with threadpool_limits(limits=1):
        ix=inv(x);iff=inv(f);a=iff-float(x@iff/(x@ix))*ix;JFl,JFu=native_bounds(X,F,fd,a,L,kd)
        out=[]
        for row,S in zip(rows,masks):
            q=int(row['q']);xx=X[S];ff=F[S];gg=G[S];d=(S[:,None]-S[None,:])%L
            KK=(-30*d**4+60*L*d**3-30*L*L*d*d+L**4).astype(object)
            U=np.linalg.qr(np.column_stack((np.ones(q),x[S]-x[S].mean())),mode='complete')[0][:,2:];M=U.T@(np.asarray(KK,dtype=float)/kd)@U;M=(M+M.T)/2;chol=cho_factor(M)
            a=U@cho_solve(chol,U.T@f[S]);b=U@cho_solve(chol,U.T@(np.asarray(gg,dtype=float)/gd))
            jl,ju,A,ad,KA,ja=bounds(KK,kd,xx,ff,fd,a,L);gl,gu,B,bd,KB,gb=bounds(KK,kd,xx,gg,gd,b,L)
            m0=Q(dot(A,gg),ad*gd)+Q(dot(B,ff),bd*fd)-Q(dot(A,KB),ad*bd*kd);me=sqrt_bounds(ja*gb)[1];ml,mu=m0-me,m0+me
            dl,du=kw-gu,kw-gl;assert dl>0,(panel,record,q,row['mask_id'],float(dl))
            al,au=absiv(ml,mu);assert al>0
            # R^2 computed exactly from binary64 stored observations. Use exact decimal T; for shared-multiplier comparison T cancels at fixed q.
            R2=T[q]**2*proj2(ff,xx)/Q(q*fd*fd);assert R2>0
            lo=JFl/R2;hi=JFu/R2;bl=(jl+al*al/(400*du))/R2;bu=(ju+au*au/(400*dl))/R2
            assert hi>=lo and bu>=bl
            # compare original labels only for strict decisions; no assumption that original float is interval-contained.
            def nonneg(l,u):
                return 1 if l>=0 else 0 if u<0 else -1
            full=nonneg(R2-JFu,R2-JFl);obs=nonneg(R2-ju,R2-jl)
            eligible=0 if obs==0 else nonneg(al*al/400-du*max(Q(0),R2-jl),au*au/400-dl*max(Q(0),R2-ju)) if obs==1 else -1
            assert abs(float(W)-float(row['Wref']))<=1e-10*max(1,abs(float(W)))
            out.append(dict(panel=panel,record=record,group=group,q=q,mask_id=row['mask_id'],source_sha256=source_sha,source_locator=source_locator,indices_sha256=sha(np.asarray(S,dtype='<i4').tobytes()),n=L,ell2_lo=str(lo),ell2_hi=str(hi),b2_lo=str(bl),b2_hi=str(bu),J_lo=str(jl),J_hi=str(ju),JF_lo=str(JFl),JF_hi=str(JFu),delta2_lo=str(dl),delta2_hi=str(du),abs_m_lo=str(al),abs_m_hi=str(au),R2=str(R2),full=full,obs=obs,eligible=eligible,archived_full=int(row['full_compatible']),archived_obs=int(row['accepted']),archived_eligible=int(row['eligible'])))
        return out

def load_tasks(root,base):
    # Input archives and manifest are not redistributed; verify exact source members using frozen ledgers.
    zips=[zipfile.ZipFile(f) for f in sorted(root.glob('56H2B_MEASUREMENT_FILES_*.zip'))+sorted(root.glob('56H2B_HANNOVER_ORIGINALS_*.zip'))+sorted(root.glob('56H2B_RESEARCH_FILES_006.zip'))]
    index={}
    for z in zips:
        for n in z.namelist():
            if n.startswith('payload/') and len(n.split('/'))>2:index.setdefault(n.split('/')[1],[]).append((z,n))
    def payload(h):
        for z,n in index.get(h[:16],[]):
            b=z.read(n)
            if sha(b)==h:return b,Path(z.filename).name+'::'+n
        raise FileNotFoundError(h)
    ir=pd.read_csv(io.BytesIO(payload('a0f6b2f47754861ab1c7b9bc7ba1779d0d6b87c402a65fc3536c6ec60184b008')[0]));im=pd.read_csv(io.BytesIO(payload('5f2ecc1166f6edeefc0f8da9745d8dbfc4a2b6eca7e33155b64e56cff18f8ab5')[0]));imd={(int(r.q),int(r.mask_id)):np.array(r.indices.split(','),dtype=np.int64) for r in im.itertuples()}
    I=pd.read_csv(base/'R40/imperial_certificates.csv');I['record']=I.IC.astype(str);I['panel']='Imperial late';I['group']=I.record
    F=pd.read_csv(base/'R41/results/certificate_ledger.csv').query("source=='EUCENTRE'").copy();F['panel']='EUCENTRE '+F.representation
    H=pd.read_csv(base/'R42/results/certificate_ledger.csv');H['panel']='Hannover'
    fs=pd.read_csv(base/'R41/results/source_windows.csv').query("source=='EUCENTRE'").set_index('record');hs=pd.read_csv(base/'R42/results/source_windows.csv').set_index('record');hlock={r['texture']:r for r in json.load(open(base/'R42/SOURCE_INPUTS.json'))['mat_payloads']}
    # Exact rounded-uniform register order: same half-open phase cells as frozen source helper.
    def felt_masks(L,q):
        borders=sorted(set(Q((2*j+1)*q,2*L)%1 for j in range(L)));a=[]
        for i,l in enumerate(borders):
            r=borders[i+1] if i+1<len(borders) else borders[0]+1;t=(l+r)/2%1
            a.append(np.sort(np.array([int(Q(L)*(k+t)/q+Q(1,2))%L for k in range(q)],dtype=np.int64)))
        return a
    def han_masks(L,q):
        return [np.sort(np.floor(L*(np.arange(q)+p/16)/q+.5-1e-11).astype(np.int64)%L) for p in range(16)]
    d=pd.concat([I,F,H],ignore_index=True);assert len(d)==18550 and not d.duplicated(['panel','record','q','mask_id']).any();hc={};tasks=[];missing=[]
    for (panel,record),g in d.groupby(['panel','record'],sort=False):
        group=str(g.group.iloc[0]); rows=g.to_dict('records')
        try:
            if panel=='Imperial late':
                r=ir.loc[ir.IC==int(record)].iloc[0];b,loc=payload(r.sha256);assert len(b)==r['size'];x,f=np.asarray(loadmat(io.BytesIO(b))['hyst'],dtype=np.float64).T;h=r.sha256;m=[imd[int(a['q']),int(a['mask_id'])] for a in rows]
            elif panel.startswith('EUCENTRE'):
                r=fs.loc[record];b,loc=payload(r.sha256);x,f=np.loadtxt(io.BytesIO(b))[int(r.start):int(r.stop)].T;h=r.sha256;cache={q:felt_masks(len(x),q) for q in [32,128]};m=[cache[int(a['q'])][int(a['mask_id'])] for a in rows]
            else:
                r=hs.loc[record];grp=str(r.group)
                if grp not in hc:
                    try:b,loc=payload(r.sha256)
                    except FileNotFoundError:
                        lk=hlock[grp];z=zipfile.ZipFile(root/lk['volume']);v=z.read(lk['volume_entry']);assert sha(v)==lk['entry_sha256'];b=zipfile.ZipFile(io.BytesIO(v)).read(lk['inner_member']) if lk['inner_member'] else v;assert sha(b)==r.sha256;loc=lk['volume']+'::'+lk['volume_entry']+'::'+lk['inner_member']
                    a=loadmat(io.BytesIO(b));hc[grp]=(a['Displacement'].ravel(),a['Force_tang'].ravel(),loc)
                xx,ff,loc=hc[grp];x,f=xx[int(r.start):int(r.stop)],ff[int(r.start):int(r.stop)];h=r.sha256;cache={q:han_masks(len(x),q) for q in [32,128]};m=[cache[int(a['q'])][int(a['mask_id'])] for a in rows]
            assert len(x)==len(f) and np.isfinite(x).all() and np.isfinite(f).all()
            for a,s in zip(rows,m):
                assert len(s)==a['q'] and len(np.unique(s))==len(s)
                if panel!='Imperial late':assert sha(np.asarray(s,dtype='<i4').tobytes())==a['indices_sha256']
            tasks.append((panel,record,group,np.array(x,dtype=np.float64,copy=True),np.array(f,dtype=np.float64,copy=True),rows,m,h,loc))
        except FileNotFoundError as e:missing.append({'panel':panel,'record':record,'reason':str(e),'masks':len(rows)})
    return tasks,missing

def summarize(out):
    d=pd.read_csv(out/'strict_masks.csv',dtype=str);s=[];drops=[]
    for (p,q),g in d.groupby(['panel','q']):
        def calc(a):
            lows=list(map(Q,a.ell2_lo));ups=list(map(Q,a.b2_hi));L=max(lows);U=max(ups)
            ix=lows.index(L);iy=ups.index(U);ratio=[]
            for r in a.itertuples():
                res=L*Q(r.R2)-Q(r.J_hi);ratio.append(Q(r.delta2_lo)*max(Q(0),res)/Q(r.abs_m_hi)**2)
            gamma2=min(ratio)
            return dict(masks=len(a),groups=a.group.nunique(),lambda_lower=float(sqrt_bounds(L)[0]),upper_for_any_5pct=float(sqrt_bounds(U)[1]),gamma_lower_pct=100*float(sqrt_bounds(gamma2)[0]),strict_separation=L>U,strict_gamma_above_5=gamma2>Q(1,400),lower_witness=a.iloc[ix].record,lower_mask=a.iloc[ix].mask_id,upper_witness=a.iloc[iy].record,upper_mask=a.iloc[iy].mask_id,strict_squared_margin=str(L-U))
        s.append(dict(panel=p,q=q,**calc(g)))
        for grp in g.group.unique():drops.append(dict(panel=p,q=q,removed_group=grp,**calc(g[g.group!=grp])))
    a=pd.DataFrame(s);b=pd.DataFrame(drops);a.to_csv(out/'strict_panel_summary.csv',index=False);b.to_csv(out/'strict_group_deletions.csv',index=False)
    labels={}
    for name in ['full','obs','eligible']:
        labels[name]={'unresolved':int((d[name]=='-1').sum()),'resolved_mismatch':int(((d[name]!='-1')&(d[name]!=d['archived_'+name])).sum())}
    j={'masks':len(d),'panels':len(a),'groups_deleted':len(b),'all_8_panels_strict':len(d)==18550 and bool(a.strict_separation.all()) and bool(a.strict_gamma_above_5.all()),'all_130_deletions_strict':len(d)==18550 and len(b)==130 and bool(b.strict_separation.all()) and bool(b.strict_gamma_above_5.all()),'labels':labels,'scope':'S24 rational enclosures from binary64 stored arrays; exact decimal frozen T. Neither calibration validity nor physical work inferred. Strict aggregate inequalities computed on verified rows only; incomplete panels not certified.'};(out/'strict_table1_summary.json').write_text(json.dumps(j,indent=2)+'\n');print(a.drop(columns='strict_squared_margin').to_string(index=False));print(json.dumps(j,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--volumes',type=Path,required=True);p.add_argument('--r43',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=3);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    tasks,missing=load_tasks(a.volumes,a.r43);(a.out/'missing.json').write_text(json.dumps(missing,indent=2));print('tasks',len(tasks),'masks',sum(len(t[5]) for t in tasks),'missing',missing,flush=True)
    # Save one exact result file per record so partial or interrupted runs are transparent.
    rd=a.out/'records';rd.mkdir(exist_ok=True);allrows=[]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        fs={ex.submit(work_record,t):t[:2] for t in tasks};errors=[]
        for f in as_completed(fs):
            k=fs[f]
            try:
                r=f.result();allrows.extend(r);pd.DataFrame(r).to_csv(rd/('%s_%s.csv'%(k[0].replace(' ','_'),k[1])),index=False);print(k,len(r),'PASS',flush=True)
            except Exception as e:errors.append({'panel':k[0],'record':k[1],'error':repr(e)});print(k,'FAIL',repr(e),flush=True)
    (a.out/'errors.json').write_text(json.dumps(errors,indent=2));assert allrows
    pd.DataFrame(allrows).sort_values(['panel','record','q','mask_id']).to_csv(a.out/'strict_masks.csv',index=False);summarize(a.out)
