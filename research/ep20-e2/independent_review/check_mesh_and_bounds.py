"""Independent numerical checks of EP20 mesh identities and amplitude bound.
No project scientific implementation is imported. SciPy polynomial coefficients
are integrated directly as an independent route. These are floating checks,
not interval-arithmetic proofs or new experimental data.
"""
import json, math
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline

OUT=Path(__file__).resolve().parent
rho=math.sqrt(3)-2
qstar=(math.sqrt(3)-1)/2

def pl(v,t):
    L=len(v); u=(np.asarray(t)%1)*L
    k=np.floor(u).astype(int); a=u-k
    return (1-a)*v[k%L]+a*v[(k+1)%L]

def work(x,f):
    return float(np.dot(.5*(np.roll(x,-1)-np.roll(x,1)),f))

def second_inner(p,q,dt):
    # CubicSpline coefficients represent a*t^3+b*t^2+c*t+d per interval.
    u,v=6*p[0],2*p[1]; a,b=6*q[0],2*q[1]
    return float(np.sum(u*a*dt**3/3+(u*b+v*a)*dt**2/2+v*b*dt))

def independent_energy(x,f,s):
    s=np.sort(np.asarray(s)%1)
    knots=np.r_[s,s[0]+1]
    xs=pl(x,knots); fs=pl(f,knots)
    xs[-1]=xs[0];fs[-1]=fs[0]
    cx=CubicSpline(knots,xs,bc_type="periodic").c
    cf=CubicSpline(knots,fs,bc_type="periodic").c
    dt=np.diff(knots)
    xx=second_inner(cx,cx,dt); ff=second_inner(cf,cf,dt); xf=second_inner(cx,cf,dt)
    return max(0.,ff-xf*xf/xx) if xx>1e-20 else ff

def minquad(jx,jf,G):
    xx=float(jx@G@jx); ff=float(jf@G@jf); xf=float(jx@G@jf)
    return ff-xf*xf/xx if xx>1e-20 else ff

def shift_formula(x,f,N,tau):
    L=len(x)
    dx=L*(np.roll(x,1)-2*x+np.roll(x,-1))
    df=L*(np.roll(f,1)-2*f+np.roll(f,-1))
    u=N*np.arange(L)/L-tau; a=np.floor(u).astype(int); theta=u-a
    B=np.zeros((N,L))
    for k in range(L):
        B[a[k]%N,k]+=1-theta[k]
        B[(a[k]+1)%N,k]+=theta[k]
    A=4*np.eye(N)+np.roll(np.eye(N),1,axis=1)+np.roll(np.eye(N),-1,axis=1)
    G=2*math.sqrt(3)*(B.T@np.linalg.solve(A,B))
    return math.sqrt(3)*N*minquad(dx,df,G)

def native_C(x,f):
    L=len(x)
    dx=L*(np.roll(x,1)-2*x+np.roll(x,-1))
    df=L*(np.roll(f,1)-2*f+np.roll(f,-1))
    return minquad(dx,df,np.eye(L))

def expected_work_defect(x,f,s):
    L=len(x); s=np.sort(np.asarray(s)%1)
    s_ext=np.r_[s[-1]-1,s,s[0]+1]
    px=L*(np.roll(x,-1)-x); pf=L*(np.roll(f,-1)-f)
    total=0.
    for k in range(L):
        t=k/L
        i=np.searchsorted(s_ext,t,side="right")-1
        left=t-s_ext[i]; right=s_ext[i+1]-t
        total+=.5*left*right*(pf[(k-1)%L]*px[k]-px[(k-1)%L]*pf[k])
    return total

x=np.array([0.,1.,2.,1.5,-.5,-1.,-.2])
f=np.array([1.,3.,1.,-2.,-1.,2.,.5])
L=len(x);C=native_C(x,f)
uniform=[]
for N in [14,15,17,21,28,31,49,84,112]:
    for tau in [0.,.125,.5,.9]:
        s=(np.arange(N)+tau)/N
        direct=independent_energy(x,f,s)
        formula=shift_formula(x,f,N,tau)
        defect=work(x,f)-work(pl(x,s),pl(f,s))
        expected=expected_work_defect(x,f,s)
        uniform.append(dict(N=N,tau=tau,energy=direct,
            relative_identity_error=abs(direct-formula)/max(1,direct),
            work_defect_error=abs(defect-expected),
            energy_scaled=direct/(math.sqrt(3)*N*C)))
irregular=[]
for N in [8*L,12*L]:
    for seed in [31,71,117]:
        rng=np.random.default_rng(seed)
        s=(np.arange(N)+rng.uniform(-.2,.2,N))/N%1;s.sort()
        maxgap=float(np.max(np.diff(np.r_[s,s[0]+1])))
        E=independent_energy(x,f,s)
        assert maxgap<1/(4*L)
        defect=work(x,f)-work(pl(x,s),pl(f,s))
        expected=expected_work_defect(x,f,s)
        irregular.append(dict(N=N,seed=seed,max_gap=maxgap,
            energy_to_lower_bound=E/(C/(4*maxgap)),
            work_defect_error=abs(defect-expected)))

# Explicit finite-grid example: qstar is asymptotic, not universal finite-grid bound.
finite_example=None
for LL in [3,4,5,6,7]:
    ff=np.cos(2*np.pi*np.arange(LL)/LL); xx=np.zeros(LL)
    cc=native_C(xx,ff)
    for NN in range(2*LL,4*LL+1):
        for tau in [.1,.25,.5,.75,.9]:
            val=shift_formula(xx,ff,NN,tau)/(math.sqrt(3)*NN*cc)
            if val<qstar-1e-5:
                finite_example=dict(L=LL,N=NN,tau=tau,f=ff.tolist(),x=xx.tolist(),
                    scaled_energy=val,asymptotic_lower=qstar)
                break
        if finite_example:break
    if finite_example:break

amplitude=[]
for LL in [8,16,32]:
    tt=np.arange(LL)/LL
    xx=np.sin(2*np.pi*tt); ff=(-1.)**np.arange(LL)
    E=independent_energy(xx,ff,tt)
    amplitude.append(dict(L=LL,energy=E,bound=48*LL**4,ratio=E/(48*LL**4)))

result={
    "date":"2026-12-08",
    "method":"Independent SciPy CubicSpline coefficient integration; no project modules",
    "status":"PASS",
    "limitations":"Floating-point consistency checks, not proofs or new laboratory evidence",
    "uniform_cases":len(uniform),"irregular_cases":len(irregular),
    "max_shift_energy_relative_error":max(r["relative_identity_error"] for r in uniform),
    "max_work_defect_absolute_error":max(r["work_defect_error"] for r in uniform+irregular),
    "min_irregular_energy_lower_bound_ratio":min(r["energy_to_lower_bound"] for r in irregular),
    "uniform":uniform,"irregular":irregular,"finite_grid_counterexample":finite_example,
    "sharp_amplitude_examples":amplitude,
    "phase_weight_minimum":qstar,
}
assert result["max_shift_energy_relative_error"]<1e-11
assert result["max_work_defect_absolute_error"]<1e-10
assert result["min_irregular_energy_lower_bound_ratio"]>=1
assert all(abs(r["ratio"]-1)<1e-12 for r in amplitude)
(OUT/"INDEPENDENT_MATH_CHECKS.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({k:v for k,v in result.items() if k not in ["uniform","irregular"]},indent=2))

