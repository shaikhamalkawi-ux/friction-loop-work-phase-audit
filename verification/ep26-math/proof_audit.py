#!/usr/bin/env python3
"""Deterministic synthetic rational controls of published Theorems 2–3 and radius premise.
No historical measurement arrays. A numerical/algebraic check, not a human review or proof of priority.
"""
from fractions import Fraction as F
import sympy as sp
import numpy as np
import math,json,csv,bisect
from pathlib import Path
out=Path(__file__).resolve().parent/'qa';out.mkdir(exist_ok=True)
Q=sp.Rational
def vec(v):return sp.Matrix([Q(x.numerator,x.denominator) if isinstance(x,F) else Q(x) for x in v])
def jumps(v):n=len(v);return vec([n*(v[(i+1)%n]-2*v[i]+v[(i-1)%n]) for i in range(n)])
def interp(v,ts):
 L=len(v);ans=[]
 for t in ts:
  p=t*L;i=int(p);a=p-i;ans.append((1-a)*v[i%L]+a*v[(i+1)%L])
 return ans
def work(x,f):return sum((f[j]+f[(j+1)%len(x)])*(x[(j+1)%len(x)]-x[j])/2 for j in range(len(x)))
def minquad(ff,xx,xf):return sp.factor(ff-xf**2/xx) if xx else sp.factor(ff)
def exact_spline_min(x,f,ts):
 # Independently assemble nonuniform cubic-spline equations and integrate linear second derivatives.
 n=len(ts); h=[(ts[(i+1)%n]-ts[i])%1 for i in range(n)]; xx=interp(x,ts);ff=interp(f,ts)
 A=sp.zeros(n); Y=sp.zeros(n,2)
 for i in range(n):
  prev=(i-1)%n;nxt=(i+1)%n;p=Q(h[prev]);q=Q(h[i]);A[i,i]=2*(p+q);A[i,prev]+=p;A[i,nxt]+=q
  for j,v in enumerate((ff,xx)):
   Y[i,j]=6*((Q(v[nxt])-Q(v[i]))/q-(Q(v[i])-Q(v[prev]))/p)
 S=A.inv(method='DM')*Y
 def integrate(a,b):
  return sum(Q(h[i])/6*(2*S[i,a]*S[i,b]+S[i,a]*S[(i+1)%n,b]+S[(i+1)%n,a]*S[i,b]+2*S[(i+1)%n,a]*S[(i+1)%n,b]) for i in range(n))
 return minquad(integrate(0,0),integrate(1,1),integrate(0,1)),h,xx,ff

def uniform_formula(x,f,N,tau):
 L=len(x); A=4*sp.eye(N);B=sp.zeros(N,L)
 for i in range(N):A[i,(i+1)%N]+=1;A[i,(i-1)%N]+=1
 for k in range(L):
  t=F(N*k,L)-tau;a=math.floor(t);theta=t-a;B[a%N,k]+=Q(1-theta);B[(a+1)%N,k]+=Q(theta)
 M=6*N*B.T*A.inv(method='DM')*B;jf=jumps(f);jx=jumps(x)
 return minquad((jf.T*M*jf)[0],(jx.T*M*jx)[0],(jx.T*M*jf)[0]), B, A

def defect(x,f,ts):
 L=len(x);px=[L*(x[(i+1)%L]-x[i]) for i in range(L)];pf=[L*(f[(i+1)%L]-f[i]) for i in range(L)];d=F(0)
 for k in range(L):
  t=F(k,L)
  if t in ts:continue
  i=bisect.bisect_right(ts,t);a=(t-ts[(i-1)%len(ts)])%1;b=(ts[i%len(ts)]-t)%1
  d+=a*b*(pf[(k-1)%L]*px[k]-px[(k-1)%L]*pf[k])/2
 return d
cases=[('triangle',[0,2,-1],[0,1,3]),('square',[0,3,3,0],[0,1,4,2]),('pentagon',[2,-1,1,3,0],[1,-2,4,0,3]),('affine',[0,2,-1,3],[3,7,1,9]),('constant_x',[1,1,1,1],[0,2,1,-1]),('zero_work_nonaffine',[0,1,2,1],[0,1,4,1])]
rows=[]; kernel_checks=0;phase_checks=0; radius_checks=0; max_phase_diff=0.; max_row_ratio=0.
for name,xi,fi in cases:
 x=list(map(F,xi));f=list(map(F,fi));L=len(x); jf=jumps(f);jx=jumps(x); C=minquad((jf.T*jf)[0],(jx.T*jx)[0],(jf.T*jx)[0]); W=work(x,f)
 assert (C==0)==(name=='affine');assert W==0 if name in ('affine','constant_x','zero_work_nonaffine') else W!=0
 for N,tau in [(L,F(0))]+[(N,tau) for N in (2*L,3*L,2*L+1) for tau in (F(0),F(1,2),F(1,3))]:
  ts=[F(i,N)+tau/N for i in range(N)];E,h,xx,ff=exact_spline_min(x,f,ts);E2,B,A=uniform_formula(x,f,N,tau)
  assert E==E2,(name,N,tau,E,E2)
  if N%L==0 and tau==0:assert work(xx,ff)==W
  if max(h)<F(1,L):assert W-work(xx,ff)==defect(x,f,ts)
  # Independently check the periodized inverse formula on this rational matrix, using the exact quadratic field Q(sqrt(3)).
  field=sp.QQ.algebraic_field(sp.sqrt(3));rho=field.from_sympy(sp.sqrt(3)-2); two_sqrt=field.from_sympy(2*sp.sqrt(3));one=field.one
  inv=A.inv(method='DM')
  for k in range(N):
   pred=(rho**k+rho**(N-k))/((one-rho**N)*two_sqrt)
   assert pred==field.from_sympy(inv[0,k]),(N,k)
   kernel_checks+=1
  rows.append(dict(case=name,kind='uniform',N=N,shift=str(tau),energy=str(E),C=str(C),work=str(W),identity='PASS'))
 for jitter_mode in (0,1):
  N=5*L; ts=sorted([(F(i,N)+F(((i*7+jitter_mode)%3)-1,10*N))%1 for i in range(N)])
  E,h,xx,ff=exact_spline_min(x,f,ts);hm=max(h);assert hm<F(1,4*L);assert E>=C/(4*Q(hm));assert W-work(xx,ff)==defect(x,f,ts)
  rows.append(dict(case=name,kind='irregular',N=N,shift=str(jitter_mode),energy=str(E),C=str(C),work=str(W),identity='PASS'))
 # numerical controls of the analytical phase-row bound and asymptotic endpoints
 if C:
  rho=math.sqrt(3)-2;r0=abs(rho);qstar=(math.sqrt(3)-1)/2; jf_np=np.asarray(jf,float).ravel(); jx_np=np.asarray(jx,float).ravel()
  for N in (2*L,2*L+1,4*L+1,8*L+1,16*L,32*L):
   for tau in (0.,0.25,.5,.75):
    a=np.floor(np.arange(L)*N/L-tau).astype(int);theta=np.arange(L)*N/L-tau-a
    B=np.zeros((N,L))
    for k in range(L):B[a[k]%N,k]=1-theta[k];B[(a[k]+1)%N,k]=theta[k]
    dif=(np.arange(N)[:,None]-np.arange(N)[None,:])%N
    invscaled=(rho**dif+rho**(N-dif))/(1-rho**N);G=B.T@invscaled@B;D=np.diag((1-theta)**2+theta**2+2*rho*theta*(1-theta));g=N//L;eta=2*r0**(g-1)/(1-r0**g)
    err=np.max(np.abs(G-D).sum(1));assert err<=eta+5e-14
    if eta>1e-12:max_row_ratio=max(max_row_ratio,err/eta)
    jfjf=jf_np@G@jf_np;jxjx=jx_np@G@jx_np;cross=jf_np@G@jx_np;M=jfjf-cross*cross/jxjx if jxjx>0 else jfjf;ratio=M/float(C)
    assert qstar-eta-1e-12<=ratio<=1+eta+1e-12
    if N==32*L and tau in (0.,.5):max_phase_diff=max(max_phase_diff,abs(ratio-(1 if tau==0 else qstar)))
    phase_checks+=1
 # exact positive precision coefficient, for native nonconstant x only
 if len(set(x))>1:
  X=sp.Matrix([[1,Q(a)] for a in x]);K=sp.Matrix(L,L,lambda i,j: -(Q((i-j)%L,L)**4-2*Q((i-j)%L,L)**3+Q((i-j)%L,L)**2-Q(1,30))/24)
  Ki=K.inv(method='DM');A=Ki-Ki*X*(X.T*Ki*X).inv()*X.T*Ki;fv=vec(f)
  for j in range(L):
   if A[j,j]<=0:continue
   for t in (-3,2,7):
    pert=fv.copy();pert[j]+=t;actual=(pert.T*A*pert)[0];pred=(fv.T*A*fv)[0]+2*t*(A*fv)[j]+t*t*A[j,j];assert sp.factor(actual-pred)==0;radius_checks+=1
with (out/'synthetic_proof_controls.csv').open('w') as f: w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
result={'status':'PASS','scope':'Synthetic algebraic controls; not physical measurements, proof of priority, or a substitute for human review','polygons':len(cases),'exact_uniform_energy_controls':sum(r['kind']=='uniform' for r in rows),'exact_irregular_energy_and_bound_controls':sum(r['kind']=='irregular' for r in rows),'exact_periodic_inverse_entries':kernel_checks,'numerical_phase_row_bound_controls':phase_checks,'max_endpoint_difference_at_m32':max_phase_diff,'max_row_bound_ratio_for_eta_gt_1e-12':max_row_ratio,'exact_seed_perturbation_expansion_controls':radius_checks}
(out/'synthetic_proof_qa.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
