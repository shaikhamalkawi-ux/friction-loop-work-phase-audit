#!/usr/bin/env python3
"""Experimental exact-enclosure issuer, native sparse recorded work only.
Input floats are explicit hexadecimal binary64 strings; radius squared and
relative tolerance are exact rational strings. No radius calibration is inferred.
Floating linear algebra proposes duals; all decisions are independently checkable
with integer/rational arithmetic. Supports 3 <= q < L <= 1024, q <= 128,
nonconstant observed displacement. Unsupported/uncertain cases fail closed.
"""
import argparse, hashlib, json, math, re
from fractions import Fraction as Q
from pathlib import Path

VERSION='56H2B-EP22-N2-v2'
SCOPE='Conditional recorded native polygon work; no physical or model-membership certificate.'
def canonical(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(obj): return hashlib.sha256(canonical(obj)).hexdigest()
def rat(s):
    if not isinstance(s,str) or len(s)>512: raise ValueError('Expected bounded rational string')
    # Restrict syntax before Fraction to avoid an unbounded exponent allocation.
    # Exact fractions and plain decimals (including integers) suffice for the stated interface.
    if not re.fullmatch(r'[+-]?\d+(?:/\d+|\.\d+)?',s,flags=re.ASCII): raise ValueError('Expected integer, fraction or plain decimal; no exponent')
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
    if not isinstance(data,dict) or data.get('target')!='recorded_native_polygon_work': raise ValueError('Unsupported target')
    xs=data['x_hex']; obs=data['observations']
    if not isinstance(xs,list) or not isinstance(obs,list) or not all(isinstance(v,dict) for v in obs): raise ValueError('Expected explicit lists of values and observation objects')
    L=len(xs); q=len(obs)
    if not (3<=q<L<=1024 and q<=128): raise ValueError('Unsupported native count or mask size')
    x=list(map(number,xs))
    ids=[v['i'] for v in obs]
    if any(type(i)!=int or not 0<=i<L for i in ids) or ids!=sorted(set(ids)): raise ValueError('Indices must be distinct and sorted')
    y=[number(v['f_hex']) for v in obs]; xx=[x[i] for i in ids]
    if min(xx)==max(xx): raise ValueError('Degenerate observed displacement')
    R2=rat(data['radius_squared']); e=rat(data['tolerance'])
    if R2<0 or not 0<e<1: raise ValueError('Invalid radius or tolerance')
    return x,ids,y,R2,e

def kernel_int(d,L): return -30*d**4+60*L*d**3-30*L*L*d*d+L**4

def int_convolve(v,L):
    # Exact cyclic convolution by a degree-four polynomial using five prefix moments.
    # This is the same integer kernel as the explicit direct sum, not an approximation.
    pref=[[0]*(L+1) for _ in range(5)]
    for j,c in enumerate(v):
        w=c
        for k in range(5):
            pref[k][j+1]=pref[k][j]+w
            w*=j
    def part(a,s):
        return (L**4*s[0]-30*L*L*(a*a*s[0]-2*a*s[1]+s[2])
            +60*L*(a**3*s[0]-3*a*a*s[1]+3*a*s[2]-s[3])
            -30*(a**4*s[0]-4*a**3*s[1]+6*a*a*s[2]-4*a*s[3]+s[4]))
    total=[p[-1] for p in pref]
    out=[]
    for i in range(L):
        left=[p[i+1] for p in pref];right=[t-u for t,u in zip(total,left)]
        out.append(part(i,left)+part(i+L,right))
    return out

def prepare(data):
    x,S,y,R2,e=parse(data);L=len(x);X,xd=dyadic(x);F,fd=dyadic(y)
    C=[X[(i+1)%L]-X[(i-1)%L] for i in range(L)]; cd=2*xd;kd=720*L**4
    # Prefix-moment evaluation is O(L); exact integer arithmetic.
    weights=[kernel_int(i,L) for i in range(L)]
    G=int_convolve(C,L)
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
    if v<0: raise ArithmeticError('negative square-root argument')
    if v==0:return Q(0),Q(0)
    n,d=v.numerator,v.denominator
    a,b=math.isqrt(n),math.isqrt(d)
    if a*a==n and b*b==d:return Q(a,b),Q(a,b)
    # Adapt the dyadic grid to the magnitude of the rational radicand.
    # k differs from floor(log2(v)) by at most one. All final endpoints are exact.
    k=n.bit_length()-d.bit_length();step=Q(2)**(k//2-128)
    scaled=v/(step*step);a=math.isqrt(scaled.numerator//scaled.denominator)
    lo=a*step;hi=(a+1)*step
    if not lo*lo<=v<=hi*hi:raise ArithmeticError('invalid sqrt enclosure')
    return lo,hi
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
    # Normalize only floating proposals: exact observations, energy and decisions stay unchanged.
    xmin=min(xx);xr=max(xx)-xmin
    x=np.array([float(Q(v-xmin,xr)) for v in xx]);K=np.array([[float(Q(v,kd)) for v in row] for row in K])
    def normalized(v,d):
        z=max(map(abs,v))
        if not z:return np.zeros(len(v)),Q(0)
        return np.array([float(Q(t,z)) for t in v]),Q(z,d)
    y,ys=normalized(F,fd);g,gs=normalized(gg,gd)
    with np.errstate(all='raise'),threadpool_limits(limits=1):
        U=np.linalg.qr(np.column_stack((np.ones(len(x)),x-x.mean())),mode='complete')[0][:,2:];M=U.T@K@U;chol=cho_factor((M+M.T)/2)
        a=U@cho_solve(chol,U.T@y);b=U@cho_solve(chol,U.T@g)
    def hex_scaled(v,scale):
        out=[float(Q.from_float(float(t))*scale) for t in v]
        if not all(map(math.isfinite,out)):raise ArithmeticError('Nonfinite proposed dual')
        return [t.hex() for t in out]
    return {'a_hex':hex_scaled(a,ys),'b_hex':hex_scaled(b,gs)}

def issue(data):
    try: binding=digest(data)
    except (ValueError,TypeError,OverflowError,RecursionError):
        return {'version':VERSION,'input_sha256':None,'scope':SCOPE,'model_evidence':'NOT_VALIDATED_BY_ISSUER','decision':{'status':'HOLD','reason':'INVALID_JSON_UNBOUND'}}
    base={'version':VERSION,'input_sha256':binding,'scope':SCOPE,'model_evidence':'NOT_VALIDATED_BY_ISSUER'}
    try:parse(data)
    except (ValueError,TypeError,KeyError,OverflowError,ZeroDivisionError,AttributeError) as ex:return {**base,'decision':{'status':'HOLD','reason':'INVALID_OR_UNSUPPORTED_INPUT','detail':str(ex)}}
    try:
        w=propose(data);return {**base,'witness':w,'decision':evaluate(data,w)}
    except (ArithmeticError,ValueError,OverflowError,AssertionError,RuntimeError) as ex:return {**base,'decision':{'status':'HOLD','reason':'NUMERICAL_PROPOSAL_OR_ENCLOSURE_FAILED','detail':str(ex)}}

def verify(data,receipt):
    # Verification needs only the standard library; receipt's proposed duals are untrusted.
    try:
        if not isinstance(receipt,dict) or receipt.get('version')!=VERSION or receipt.get('input_sha256')!=digest(data) or receipt.get('scope')!=SCOPE or receipt.get('model_evidence')!='NOT_VALIDATED_BY_ISSUER':return False
        if not isinstance(receipt.get('decision'),dict):return False
        if 'witness' not in receipt:return receipt['decision'].get('status')=='HOLD' # no guarantee asserted
        return evaluate(data,receipt['witness'])==receipt['decision']
    except (ValueError,TypeError,KeyError,ArithmeticError,AssertionError,OverflowError,AttributeError,RecursionError):return False

def strict_loads(text):
    def pairs(seq):
        d={}
        for k,v in seq:
            if k in d:raise ValueError('Duplicate JSON key')
            d[k]=v
        return d
    def invalid_constant(v):raise ValueError('Nonfinite JSON constant: '+v)
    return json.loads(text,object_pairs_hook=pairs,parse_constant=invalid_constant)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--verify',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
    try:
        d=strict_loads(a.input.read_text())
        if a.verify:
            ok=verify(d,strict_loads(a.verify.read_text()));print('VERIFIED' if ok else 'INVALID');raise SystemExit(0 if ok else 1)
    except (ValueError,OSError,UnicodeError,RecursionError) as e:
        print(json.dumps({'status':'HOLD','reason':'INVALID_JSON_UNBOUND','detail':str(e)}));raise SystemExit(2)
    r=issue(d);txt=json.dumps(r,indent=2)+'\n';a.out.write_text(txt) if a.out else print(txt,end='')
