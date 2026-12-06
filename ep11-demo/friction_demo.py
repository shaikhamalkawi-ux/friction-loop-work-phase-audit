"""Exact-rational small-record demonstration of EP11 Eqs. (1) and (3)--(5).
Not the full paper reproduction pipeline or an instrument calibration.
"""
from fractions import Fraction as Q
from math import sqrt
import csv

X = [-3,-2,-1,0,1,2,3,2,1,0,-1,-2]
F = [-1,1,2,3,3,2,1,-1,-2,-3,-3,-2]

def q(v):
    return v if isinstance(v,Q) else Q(str(v))

def dot(a,b):
    return sum((u*v for u,v in zip(a,b)),Q(0))

def solve(A,b):
    a=[list(row)+[v] for row,v in zip(A,b)]; n=len(a)
    for i in range(n):
        p=next((j for j in range(i,n) if a[j][i]),None)
        if p is None: raise ValueError('Degenerate Gram matrix')
        a[i],a[p]=a[p],a[i]; d=a[i][i]; a[i]=[v/d for v in a[i]]
        for j in range(n):
            if j!=i:
                t=a[j][i]; a[j]=[u-t*v for u,v in zip(a[j],a[i])]
    return [r[-1] for r in a]

def coefficients(x):
    n=len(x); return [(x[(i+1)%n]-x[(i-1)%n])/2 for i in range(n)]

def kernel(i,j,n):
    t=Q((i-j)%n,n); return -(t**4-2*t**3+t**2-Q(1,30))/24

def section(x,f,indices):
    x=list(map(q,x)); n=len(x); I=list(indices)
    if not 3<=n<=64 or len(I)<3 or len(I)!=len(set(I)) or any(i<0 or i>=n for i in I):
        raise ValueError('Need 3--64 native points and at least 3 distinct observed forces')
    if len(f)!=n or any(f[i] is None for i in I): raise ValueError('Missing selected force')
    p=I[0]; r=next((i for i in I if x[i]!=x[p]),None)
    if r is None: raise ValueError('Observed displacement must be nonconstant')
    B=[]
    for i in I:
        if i in (p,r): continue
        row=[Q(0)]*n; row[i]=Q(1); row[p]=(x[i]-x[r])/(x[r]-x[p]); row[r]=(x[p]-x[i])/(x[r]-x[p]); B.append(row)
    K=[[kernel(i,j,n) for j in range(n)] for i in range(n)]
    c=coefficients(x); kc=[dot(row,c) for row in K]
    BK=[[dot(row,col) for col in zip(*K)] for row in B]
    M=[[dot(row,b) for b in B] for row in BK]
    z=[dot(row,[q(v) if v is not None else Q(0) for v in f]) for row in B]
    g=[dot(row,kc) for row in B]
    a=solve(M,z); b=solve(M,g)
    J=dot(z,a); m=dot(g,a); d2=dot(c,kc)-dot(g,b)
    if J<0 or d2<0: raise ArithmeticError('Negative exact energy')
    return J,m,d2

def full_work(x,f):
    return dot(coefficients(list(map(q,x))),list(map(q,f)))

def certify(x,f,indices,R2,tol):
    R2=q(R2); tol=q(tol)
    if R2<0 or not 0<tol<1: raise ValueError('R squared >= 0, 0 < tolerance < 1 required')
    J,m,d2=section(x,f,indices); h2=d2*(R2-J)
    out={'J':J,'center':m,'delta2':d2,'R2':R2,'h2':h2}
    if R2<J: out['decision']='HOLD: observation incompatible'; return out
    if d2==0 and len(indices)<len(x): out['decision']='HOLD: degenerate work Gram outside demo scope'; return out
    h=sqrt(float(h2)); out['interval']=(float(m)-h,float(m)+h)
    if m==0 or h2>=m*m: out['decision']='HOLD: interval contains zero'; return out
    out['relative_bound_percent']=100*sqrt(float(h2/(m*m)))
    out['relative_minimax_estimate']=m-h2/m
    out['decision']='CERTIFY (conditional)' if h2<=tol*tol*m*m else 'HOLD: tolerance not met'
    return out

def synthetic_case(budget=8, radius_multiplier='1.00', tolerance_percent='5', offset=0):
    n=len(X); budget=int(budget)
    if not 3<=budget<n: raise ValueError('Budget must be 3--11')
    I=sorted({(k*n//budget+offset)%n for k in range(budget)})
    JF,mf,df=section(X,F,range(n)); W=full_work(X,F)
    assert mf==W and df==0
    R2=JF*q(radius_multiplier)**2
    obs=[v if i in I else None for i,v in enumerate(F)]
    out=certify(X,obs,I,R2,q(tolerance_percent)/100)
    out.update(indices=I,full_work=W,full_energy=JF,full_compatible=R2>=JF)
    return out

def refine(x,f,factor):
    x=list(map(q,x)); f=list(map(q,f)); n=len(x); u=[]; v=[]
    for i in range(n):
        for k in range(factor):
            t=Q(k,factor); u.append((1-t)*x[i]+t*x[(i+1)%n]); v.append((1-t)*f[i]+t*f[(i+1)%n])
    return u,v

def read_csv(path):
    with open(path,newline='',encoding='utf-8-sig') as handle:
        rows=list(csv.DictReader(handle)); x=[q(r['x']) for r in rows]; f=[q(r['f']) if r['f'].strip() else None for r in rows]
    return x,f

def mesh_energy(x,f):
    n=len(x); dx=[x[(i-1)%n]-2*x[i]+x[(i+1)%n] for i in range(n)]; df=[f[(i-1)%n]-2*f[i]+f[(i+1)%n] for i in range(n)]
    A=[[Q(4 if i==j else 1 if (i-j)%n in (1,n-1) else 0) for j in range(n)] for i in range(n)]
    ux=solve(A,dx); uf=solve(A,df); a=dot(dx,ux); b=dot(dx,uf); c=dot(df,uf)
    return 6*n**3*(c-b*b/a if a else c)

def self_test():
    W=full_work(X,F); assert W!=0
    for m in range(1,9): assert full_work(*refine(X,F,m))==W
    for k in range(3,len(X)):
        for off in range(len(X)):
            a=synthetic_case(k,'1','5',off)
            assert a['full_compatible'] and a['h2']>=0 and (W-a['center'])**2<=a['h2']
    a=synthetic_case(8,'1','5'); b=synthetic_case(8,'2','5')
    assert a['h2']<=b['h2']
    # Invariance under affine displacement nuisance.
    y=[v+7+2*x for x,v in zip(X,F)]
    assert full_work(X,y)==W and section(X,y,[0,3,6,9])==section(X,F,[0,3,6,9])
    assert mesh_energy(*refine(X,F,1))==section(X,F,range(len(X)))[0]
    return 'PASS: 108 masks; 8 refinement factors; affine nuisance, native energy and radius monotonicity'

if __name__=='__main__':
    print(self_test()); print(synthetic_case())
