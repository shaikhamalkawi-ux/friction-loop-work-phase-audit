"""Independent exact-rational finite controls for the retained R44 theorems.
Not a proof of the asymptotic theorem, physical evidence, or a raw-data replay.
Requires sympy. Run: python verify_core_exact.py output.json
"""
import json, sys
import sympy as S
Q=S.Rational

def dot(a,b):return sum(x*y for x,y in zip(a,b))
def work(x,f):
 n=len(x);return sum((f[i]+f[(i+1)%n])*(x[(i+1)%n]-x[i])/2 for i in range(n))
def interp(v,t):
 L=len(v);s=L*(t%1);j=int(S.floor(s));a=s-j
 return (1-a)*v[j]+a*v[(j+1)%L]
def jumps(v):
 L=len(v);return S.Matrix([L*(v[(i+1)%L]-2*v[i]+v[(i-1)%L]) for i in range(L)])
def min_quad(H,u,v):
 # H is positive definite; v is nonzero in these controls.
 a=(u.T*H*u)[0];b=(v.T*H*u)[0];c=(v.T*H*v)[0]
 return a-b*b/c if c else a

def direct_spline_energy(t,x,f):
 n=len(t);h=[(t[(i+1)%n]-t[i])%1 for i in range(n)]
 A=S.zeros(n)
 for i in range(n):
  A[i,i]=2*(h[i-1]+h[i]);A[i,(i+1)%n]=h[i];A[i,(i-1)%n]=h[i-1]
 def d(v):
  p=[(v[(i+1)%n]-v[i])/h[i] for i in range(n)]
  return S.Matrix([p[i]-p[i-1] for i in range(n)])
 u=d(f);v=d(x);return 6*min_quad(A.inv(),u,v)

def defect(t,x,f):
 L=len(x);px=[L*(x[(i+1)%L]-x[i]) for i in range(L)];pf=[L*(f[(i+1)%L]-f[i]) for i in range(L)];total=0
 for k in range(L):
  u=Q(k,L);a=min((u-v)%1 for v in t);b=min((v-u)%1 for v in t)
  total+=a*b*(pf[k-1]*px[k]-px[k-1]*pf[k])/2
 return total

cases=[([0,3,1,-2],[2,-1,4,0]),([1,0,4,-3,2],[0,1,1,2,-1]),([0,1,2,3],[4,7,10,13])]
counts={'shifted_uniform_exact_energy':0,'exact_work_defect':0,'aligned_work_invariance':0,'nonuniform_exact_lower_bound':0,'affine_zero_energy':0}
for x0,f0 in cases:
 x=list(map(Q,x0));f=list(map(Q,f0));L=len(x);jx=jumps(x);jf=jumps(f);C=min_quad(S.eye(L),jf,jx)
 W=work(x,f);assert C>=0 and (W==0 or C>0)
 for N in [2*L,3*L,3*L+1]:
  A=4*S.eye(N)
  for i in range(N):A[i,(i-1)%N]=1;A[i,(i+1)%N]=1
  inv=A.inv()
  for tau in [Q(0),Q(1,4),Q(1,2)]:
   t=[(Q(i)+tau)/N for i in range(N)];xx=[interp(x,z) for z in t];ff=[interp(f,z) for z in t]
   B=S.zeros(N,L)
   for k in range(L):
    pos=Q(N*k,L)-tau;i=int(S.floor(pos));a=pos-i
    B[i%N,k]+=1-a;B[(i+1)%N,k]+=a
   E=direct_spline_energy(t,xx,ff)
   E2=6*N*min_quad(B.T*inv*B,jf,jx)
   assert E==E2,(L,N,tau,E,E2)
   assert E>=N*C/2 and E<=3*N*C
   counts['shifted_uniform_exact_energy']+=1
   assert W-work(xx,ff)==defect(t,x,f);counts['exact_work_defect']+=1
   if N%L==0 and tau==0:assert W==work(xx,ff);counts['aligned_work_invariance']+=1
   if C==0:assert E==0;counts['affine_zero_energy']+=1
 # deliberately irregular exact mesh with maximum gap smaller than 1/(4L)
 N=6*L;t=sorted((Q(i,N)+Q((i%3)-1,12*N))%1 for i in range(N));h=max((t[(i+1)%N]-t[i])%1 for i in range(N));assert h<Q(1,4*L)
 xx=[interp(x,z) for z in t];ff=[interp(f,z) for z in t];E=direct_spline_energy(t,xx,ff);assert E>=C/(4*h);counts['nonuniform_exact_lower_bound']+=1
 assert W-work(xx,ff)==defect(t,x,f);counts['exact_work_defect']+=1
 if C==0:assert E==0;counts['affine_zero_energy']+=1
result={'status':'PASS','arithmetic':'exact rational (SymPy)','control_polygons':len(cases),'checks':counts,'scope':'Finite synthetic arithmetic controls only; no new empirical results, no interval validation of historical floating-point calculations.'}
open(sys.argv[1],'w').write(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
