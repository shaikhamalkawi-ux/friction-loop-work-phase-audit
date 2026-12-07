#!/usr/bin/env python3
"""Exact rational residual enclosures from original historical MAT arrays.
Floating solves propose dual vectors only. All bounds use rational arithmetic.
"""
import argparse,hashlib,io,json,math,zipfile
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
import pandas as pd
from scipy.io import loadmat
from scipy.linalg import cho_factor,cho_solve
from threadpoolctl import threadpool_limits
T={32:Q('20186.867082'),128:Q('18870.931733')}
def sha(b):return hashlib.sha256(b).hexdigest()
def dot(a,b):return int(np.dot(a,b))
def dyadic(v):
 a=[float(i).as_integer_ratio() for i in v];d=max(y for x,y in a);return np.array([x*(d//y) for x,y in a],dtype=object),d
def project(a,x):
 u,d=dyadic(a);i=int(np.argmin(x));j=int(np.argmax(x));z=int(x[j]-x[i]);s=int(sum(u));p=dot(u,x);assert z>0
 b=u*z;b[i]+=-s*int(x[j])+p;b[j]+=s*int(x[i])-p
 assert sum(b)==0 and dot(b,x)==0
 return b,d*z
def proj2(v,x):
 n=len(x);s=int(sum(v));t=int(sum(x));D=n*dot(x,x)-t*t;assert D>0
 return Q(dot(v,v))-Q(s*s,n)-Q((n*dot(v,x)-s*t)**2,n*D)
def bounds(K,kd,x,y,yd,a,L):
 u,ud=project(a,x);Ku=K@u;lo=2*Q(dot(y,u),yd*ud)-Q(dot(u,Ku),ud*ud*kd)
 v=y*(ud*kd)-Ku*yd;vd=yd*ud*kd;gap=proj2(v,x)*Q(48*L**3,vd*vd)
 assert gap>=0 and lo>=0
 return lo,lo+gap,u,ud,Ku,gap
def sqrt_bounds(v):
 assert v>=0;D=10**30;a=math.isqrt(v.numerator*D*D//v.denominator);l=Q(a,D);u=Q(a+1,D) if l*l!=v else l;assert l*l<=v<=u*u;return l,u
def decide(lo,hi):
 if lo>=0:return True
 if hi<0:return False
 raise ArithmeticError('unresolved classification')
def absiv(lo,hi):return (0 if lo<=0<=hi else min(abs(lo),abs(hi)),max(abs(lo),abs(hi)))
def run(root,src,old,out,binary64=False):
 out.mkdir(parents=True,exist_ok=True)
 admission=pd.read_csv(src/'source_admission.csv',dtype={'work_num':str,'work_den':str});oldM=pd.read_csv(src/'sparse_masks.csv').set_index(['case_id','q','phase']);oldP=pd.read_csv(old/'pair_offsets.csv')
 zpath=root/'56H2B_MEASUREMENT_FILES_037.zip';assert sha(zpath.read_bytes())=='54a499b675a26ec57c8fa586b1e98668299394cf72ac9302b3bdee0b86c2205e'
 z=zipfile.ZipFile(zpath);rows=[];cache={}
 with threadpool_limits(limits=1):
  for row in admission[admission.status=='ADMITTED_STORED_NUMERICAL_ONLY'].itertuples():
   raw=z.read(row.member);assert sha(raw)==row.source_sha256;h=np.asarray(loadmat(io.BytesIO(raw))['hyst'],dtype='<f8',order='C');assert sha(h.tobytes())==row.reference_sha256
   x,f=h.T;L=len(x);X,xd=dyadic(x);F,fd=dyadic(f);C=np.roll(X,-1)-np.roll(X,1);cd=2*xd;W=Q(dot(C,F),cd*fd);assert W==Q(int(row.work_num),int(row.work_den))
   i=np.arange(L,dtype=np.int64);d=(i[:,None]-i[None,:])%L;K=(-30*d**4+60*L*d**3-30*L*L*d*d+L**4).astype(object);kd=720*L**4
   G=K@C;gd=kd*cd;kw=Q(dot(C,G),cd*gd)
   eig=np.zeros(L);v=4*np.sin(np.pi*i/L)**2;eig[1:]=6.*L**3*v[1:]**2/(4+2*np.cos(2*np.pi*i[1:]/L));inv=lambda a:np.fft.ifft(eig*np.fft.fft(a)).real
   ix=inv(x);iff=inv(f);a=iff-float(x@iff/(x@ix))*ix;JFl, JFu,*_=bounds(K,kd,X,F,fd,a,L)
   for q,Tq in T.items():
    if binary64:Tq=Q.from_float(float(Tq))
    for phase in range(8):
     nums=L*(8*np.arange(q,dtype=np.int64)+phase);den=8*q;S=np.sort(((2*nums+den-1)//(2*den))%L);xx=X[S];ff=F[S];gg=G[S];KK=K[np.ix_(S,S)]
     U=np.linalg.qr(np.column_stack((np.ones(q),x[S]-x[S].mean())),mode='complete')[0][:,2:];M=U.T@(np.asarray(KK,dtype=float)/kd)@U;M=(M+M.T)/2;chol=cho_factor(M)
     a=U@cho_solve(chol,U.T@f[S]);b=U@cho_solve(chol,U.T@(np.asarray(gg,dtype=float)/gd))
     jl,ju,A,ad,KA,ja=bounds(KK,kd,xx,ff,fd,a,L);gl,gu,B,bd,KB,gb=bounds(KK,kd,xx,gg,gd,b,L)
     m0=Q(dot(A,gg),ad*gd)+Q(dot(B,ff),bd*fd)-Q(dot(A,KB),ad*bd*kd);me=sqrt_bounds(ja*gb)[1];ml,mu=m0-me,m0+me
     dl,du=kw-gu,kw-gl;assert dl>0;R2=Tq*Tq*proj2(ff,xx)/Q(q*fd*fd)
     obs=decide(R2-ju,R2-jl);full=decide(R2-JFu,R2-JFl);assert obs
     hl=sqrt_bounds(dl*(R2-ju))[0];hu=sqrt_bounds(du*(R2-jl))[1];al,au=absiv(ml,mu);p5=decide(al/20-hu,au/20-hl)
     inside=decide(min(W-(mu-hl),(ml+hl)-W),min(W-(ml-hu),(mu+hu)-W))
     ol=sqrt_bounds(dl*max(Q(0),JFl-ju))[0];ou=sqrt_bounds(du*max(Q(0),JFu-jl))[1]
     oracle5=decide(al/20-ou,au/20-ol)
     k=(row.path,q,phase);cache[k]=(ml,mu,hl,hu,ol,ou,full,W);prev=oldM.loc[k];assert (bool(prev.full_feasible),bool(prev.obs_feasible),bool(prev.eligible5),bool(prev.work_feasible),bool(prev.individual5))==(full,obs,p5,inside,oracle5)
     rows.append(dict(case_id=row.path,group=row.group,q=q,phase=phase,obs=obs,full=full,pass5=p5,joint5=full and p5,work_inside=inside,oracle5=oracle5,J_width=float(ju-jl),JF_width=float(JFu-JFl),m_width=float(mu-ml),delta2_width=float(du-dl),halfwidth_width=float(hu-hl),J_lo=str(jl),J_hi=str(ju),JF_lo=str(JFl),JF_hi=str(JFu),m_lo=str(ml),m_hi=str(mu),delta2_lo=str(dl),delta2_hi=str(du),R2=str(R2),h_lo=str(hl),h_hi=str(hu)))
   print(row.group,row.cycle,'16 masks verified',flush=True)
 D=pd.DataFrame(rows);assert len(D)==496;P=[]
 for r in oldP.itertuples(index=False):
  al,au,ahl,ahu,aol,aou,af,aw=cache[r.A,r.q,r.phase_A];bl,bu,bhl,bhu,bol,bou,bf,bw=cache[r.B,r.q,r.phase_B];dl,du=bl-au,bu-al;hl,hu=ahl+bhl,ahu+bhu
  def order(wl,wu):
   if dl>wu:return 1
   if du<-wu:return -1
   if dl>=-wl and du<=wl:return 0
   raise ArithmeticError('unresolved order boundary')
  pred=order(hl,hu);oracle=order(aol+bol,aou+bou);truth=int(bw>aw)-int(bw<aw);joint=af and bf
  assert (pred,oracle,joint,truth)==(r.frozen_sign,r.oracle_sign,r.joint_full,r.truth)
  P.append(dict(group=r.group,A=r.A,B=r.B,q=r.q,phase_A=r.phase_A,phase_B=r.phase_B,truth=truth,pred=pred,oracle=oracle,joint=joint,joint_resolved=bool(pred and joint),joint_wrong=bool(pred and joint and pred!=truth),decision_width=float(du-dl+hu-hl)))
 P=pd.DataFrame(P);assert len(P)==3584;D.to_csv(out/'strict_masks.csv',index=False);P.to_csv(out/'strict_pairs.csv',index=False)
 summary={'masks':len(D),'pairs':len(P),'unresolved':0,'mask_classification_mismatch':0,'pair_classification_mismatch':0,'joint_wrong':int(P.joint_wrong.sum()),'max_enclosure_widths':{c:float(D[c].max()) for c in ['J_width','JF_width','m_width','delta2_width','halfwidth_width']},'max_pair_decision_width':float(P.decision_width.max()),'by_q':{str(q):{'full':int(g.full.sum()),'joint5':int(g.joint5.sum()),'work_inside':int(g.work_inside.sum()),'oracle5':int(g.oracle5.sum()),'pair_joint':int(P[P.q==q].joint_resolved.sum())} for q,g in D.groupby('q')},'radius_constant_representation':'binary64' if binary64 else 'exact decimal','scope':'Exact rational residual enclosures for binary64 source values; no instrument uncertainty or validation of prospective R. No full historical replay.'}
 (out/'strict_summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--src',type=Path,required=True);p.add_argument('--old',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--binary64-T',action='store_true');a=p.parse_args();run(a.root,a.src,a.old,a.out,a.binary64_T)
