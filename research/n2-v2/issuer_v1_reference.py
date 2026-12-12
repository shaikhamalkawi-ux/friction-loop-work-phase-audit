#!/usr/bin/env python3
"""Experimental exact-enclosure issuer, native sparse recorded work only.
Input floats are explicit hexadecimal binary64 strings; radius squared and
relative tolerance are exact rational strings. No radius calibration is inferred.
Floating linear algebra proposes duals; all decisions are independently checkable
with integer/rational arithmetic. Supports 3 <= q < L <= 1024, q <= 128,
nonconstant observed displacement. Unsupported/uncertain cases fail closed.
"""
import argparse, hashlib, json, math
from fractions import Fraction as Q
from pathlib import Path

VERSION='56H2B-EP21-N1-v1'
SCOPE='Conditional recorded native polygon work; no physical or model-membership certificate.'
def canonical(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(obj): return hashlib.sha256(canonical(obj)).hexdigest()
def rat(s):
    if not isinstance(s,str) or len(s)>512: raise ValueError('Expected bounded rational string')
    return Q(s)
def number(s):
    if not isinstance(s,str) or len(s)>32 or not s.lower().lstrip('-+').startswith('0x'): raise ValueError('Expected hexadecimal binary64 string')
    f=float.fromhex(s)
    if not math.isfinite(f) or f.hex()!=s: raise ValueError('Nonfinite or noncanonical binary64 input')
    return Q.from_float(f)
def dot(a,b): return sum((x*y for x,y in zip(a,b)),Q(0))
def dyadic(values):
    d=max(t.denominator for t in values); return [t.numerator*(d//t.denominator) for t in values],d
def parse(data):
    if data.get('target')!='recorded_native_polygon_work': raise ValueError('Unsupported target')
    x=list(map(number,data['x_hex'])); obs=data['observations']; L=len(x); q=len(obs)
    if not (3<=q<L<=1024 and q<=128): raise ValueError('Unsupported native count or mask size')
    ids=[v['i'] for v in obs]
    if any(type(i)!=int or not 0<=i<L for i in ids) or ids!=sorted(set(ids)): raise ValueError('Indices must be distinct and sorted')
    y=[number(v['f_hex']) for v in obs]; xx=[x[i] for i in ids]
    if min(xx)==max(xx): raise ValueError('Degenerate observed displacement')
    R2=rat(data['radius_squared']); e=rat(data['tolerance'])
    if R2<0 or not 0<e<1: raise ValueError('Invalid radius or tolerance')
    return x,ids,y,R2,e

def kernel_int(d,L): return -30*d**4+60*L*d**3-30*L*L*d*d+L**4

def prepare(data):
    x,S,y,R2,e=parse(data);L=len(x);X,xd=dyadic(x);F,fd=dyadic(y)
    C=[X[(i+1)%L]-X[(i-1)%L] for i in range(L)]; cd=2*xd;kd=720*L**4
    # Integer cyclic convolution; evaluate all terms exactly, no floating rounding.
    # For the small supported size the O(L^2) direct version is explicit/auditable.
    weights=[kernel_int(i,L) for i in range(L)]
    G=[sum(weights[(i-j)%L]*c for j,c in enumerate(C)) for i in range(L)]
    gd=kd*cd;kw=Q(sum(a*b for a,b in zip(C,G)),cd*gd)
    xx=[X[i] for i in S]; gg=[G[i] for i in S]; K=[[weights[(i-j)%L] for j in S] for i in S]
    return L,S,xx,xd,F,fd,K,kd,gg,gd,kw,R2,e

def project(a,x):
    u,d=dyadic(a);i=min(range(len(x)),key=x.__getitem__);j=max(range(len(x)),key=x.__getitem__);z=x[j]-x[i]
    v=[a*z for a in u];s=sum(u);p=sum(a*b for a,b in zip(u,x));v[i]+=-s*x[j]+p;v[j]+=s*x[i]-p
    assert sum(v)==0 and sum(a*b for a,b in zip(v,x))==0
    return v,d*z

def proj2(v,x):
    n=len(x);s=sum(v);t=sum(x);D=n*sum(a*a for a in x)-t*t
    return Q(sum(a*a for a in v))-Q(s*s,n)-Q((n*sum(a*b for a,b in zip(v,x))-s*t)**2,n*D)
def bounds(K,kd,x,y,yd,a,L):
    u,ud=project(a,x);Ku=[sum(b*c for b,c in zip(row,u)) for row in K]
    lo=2*Q(sum(a*b for a,b in zip(y,u)),yd*ud)-Q(sum(a*b for a,b in zip(u,Ku)),ud*ud*kd)
    v=[a*(ud*kd)-b*yd for a,b in zip(y,Ku)];vd=yd*ud*kd
    gap=proj2(v,x)*Q(48*L**3,vd*vd);assert gap>=0 and lo+gap>=0
    return max(Q(0),lo),lo+gap,u,ud,Ku,gap

def sqrt_bounds(v):
    assert v>=0;D=10**40;a=math.isqrt(v.numerator*D*D//v.denominator);l=Q(a,D);return l,l if l*l==v else Q(a+1,D)
def absv(a,b):return (Q(0) if a<=0<=b else min(abs(a),abs(b)),max(abs(a),abs(b)))

def evaluate(data,witness):
    L,S,xx,xd,F,fd,K,kd,gg,gd,kw,R2,e=prepare(data)
    a=list(map(number,witness['a_hex']));b=list(map(number,witness['b_hex']))
    if len(a)!=len(S) or len(b)!=len(S):raise ValueError('Invalid witness length')
    jl,ju,A,ad,KA,ja=bounds(K,kd,xx,F,fd,a,L);gl,gu,B,bd,KB,gb=bounds(K,kd,xx,gg,gd,b,L)
    m0=Q(sum(a*b for a,b in zip(A,gg)),ad*gd)+Q(sum(a*b for a,b in zip(B,F)),bd*fd)-Q(sum(a*b for a,b in zip(A,KB)),ad*bd*kd)
    me=sqrt_bounds(ja*gb)[1];ml,mu=m0-me,m0+me;dl,du=max(Q(0),kw-gu),kw-gl
    if du<dl or jl>ju:raise ArithmeticError('Inconsistent enclosure')
    ans={'J':[str(jl),str(ju)],'m':[str(ml),str(mu)],'delta_squared':[str(dl),str(du)]}
    def finish(status,reason,**extra): return {'status':status,'reason':reason,**ans,**extra}
    if R2<jl:return finish('REJECT','EMPTY_SECTION_PROVED')
    if R2<ju:return finish('HOLD','OBSERVATION_FEASIBILITY_UNRESOLVED')
    if dl<=0:return finish('HOLD','JOINT_GRAM_POSITIVITY_NOT_PROVED')
    hlo,hhi=sqrt_bounds(dl*(R2-ju))[0],sqrt_bounds(du*(R2-jl))[1]
    al,au=absv(ml,mu);low,high=ml-hhi,mu+hhi
    ans.update({'halfwidth':[str(hlo),str(hhi)],'outer_work_interval':[str(low),str(high)]})
    # A lower bound on the sharp conditional minimax ratio can prove non-admission.
    if hlo>e*au or (au==0):return finish('REJECT','RELATIVE_TOLERANCE_IMPOSSIBLE_PROVED')
    # Issue an actual rational estimate, not merely a bound on the ideal estimator.
    if low*high>0:
        est=2*low*high/(low+high);err=max(abs(est-low)/abs(low),abs(est-high)/abs(high))
        if err<=e:return finish('ACCEPT','CONDITIONAL_NUMERICAL_WORK_CERTIFICATE',estimate=str(est),certified_relative_error=str(err))
    return finish('HOLD','TOLERANCE_OR_ESTIMATOR_ENCLOSURE_UNRESOLVED')

def propose(data):
    import numpy as np
    from scipy.linalg import cho_factor,cho_solve
    from threadpoolctl import threadpool_limits
    L,S,xx,xd,F,fd,K,kd,gg,gd,kw,R2,e=prepare(data)
    x=np.array([float(Q(v,xd)) for v in xx]);y=np.array([float(Q(v,fd)) for v in F]);g=np.array([float(Q(v,gd)) for v in gg]);K=np.array([[float(Q(v,kd)) for v in row] for row in K])
    with np.errstate(all='raise'),threadpool_limits(limits=1):
        U=np.linalg.qr(np.column_stack((np.ones(len(x)),x-x.mean())),mode='complete')[0][:,2:];M=U.T@K@U;chol=cho_factor((M+M.T)/2)
        a=U@cho_solve(chol,U.T@y);b=U@cho_solve(chol,U.T@g)
    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):raise ArithmeticError('Nonfinite proposed dual')
    return {'a_hex':[float(v).hex() for v in a],'b_hex':[float(v).hex() for v in b]}

def issue(data):
    base={'version':VERSION,'input_sha256':digest(data),'scope':SCOPE,'model_evidence':'NOT_VALIDATED_BY_ISSUER'}
    try:parse(data)
    except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError,AttributeError) as ex:return {**base,'decision':{'status':'HOLD','reason':'INVALID_OR_UNSUPPORTED_INPUT','detail':str(ex)}}
    try:
        w=propose(data);return {**base,'witness':w,'decision':evaluate(data,w)}
    except (ArithmeticError,ValueError,OverflowError,AssertionError,RuntimeError) as ex:return {**base,'decision':{'status':'HOLD','reason':'NUMERICAL_PROPOSAL_OR_ENCLOSURE_FAILED','detail':str(ex)}}

def verify(data,receipt):
    # Verification needs only the standard library; receipt's proposed duals are untrusted.
    if receipt.get('version')!=VERSION or receipt.get('input_sha256')!=digest(data) or receipt.get('scope')!=SCOPE or receipt.get('model_evidence')!='NOT_VALIDATED_BY_ISSUER':return False
    if 'witness' not in receipt:return receipt.get('decision',{}).get('status')=='HOLD' # no guarantee asserted
    try:return evaluate(data,receipt['witness'])==receipt['decision']
    except (ValueError,TypeError,KeyError,ArithmeticError,AssertionError,OverflowError,AttributeError):return False

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--verify',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();d=json.loads(a.input.read_text())
    if a.verify:print('VERIFIED' if verify(d,json.loads(a.verify.read_text())) else 'INVALID');raise SystemExit(0 if verify(d,json.loads(a.verify.read_text())) else 1)
    r=issue(d);txt=json.dumps(r,indent=2)+'\n';a.out.write_text(txt) if a.out else print(txt,end='')
