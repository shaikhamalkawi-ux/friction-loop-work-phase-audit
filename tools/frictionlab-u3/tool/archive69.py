"""Reference archive writer and exact verifier, for trusted full binary64 x,f records.
Numerical polygon contract only. Verification requires original data and expected context.
Receipts are unsigned; later comparisons require independently trusted receipts.
"""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, re, struct, sys
from pathlib import Path
from fractions import Fraction
import numpy as np

MAX_N=40_000
MAX_HEADER=16_384
MAX_PAYLOAD=4+MAX_HEADER+20*MAX_N
MAX_BLOB=MAX_PAYLOAD+65_536
MAX_CSV=16_000_000
FORMAT='FLA-research-3'
TARGET='closed-native-polygon-trapezoidal-work'
POLICIES=('terminal','net','reference')
PROFILES=('compact','extended')
CONTEXT_KEYS={'record_id','x_unit','f_unit','comparison_basis','force_zero','orientation'}

def need(condition,reason):
    if not condition: raise ValueError(reason)

def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(v): return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True).encode('ascii')
def strict_json(b):
    def object_pairs(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'duplicate JSON field'); d[k]=v
        return d
    def invalid(x): raise ValueError('nonfinite JSON constant')
    return json.loads(b,object_pairs_hook=object_pairs,parse_constant=invalid)
def digest_ok(s): return isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s) is not None

def validate_context(c):
    need(isinstance(c,dict) and set(c)==CONTEXT_KEYS,'exact declared context required')
    for k,v in c.items():
        need(isinstance(v,str) and 0<len(v)<=160 and v.strip()==v and all(32<=ord(t)<127 for t in v),'invalid context: '+k)
    return dict(c)
def validate_input(a):
    a=np.asarray(a,dtype='<f8',order='C')
    need(a.ndim==2 and a.shape[1]==2 and 3<=len(a)<=MAX_N,'expected 3–40000 x,f pairs')
    need(np.isfinite(a).all(),'nonfinite coordinates')
    return a

def validate_indices(idx,n):
    raw=np.asarray(idx)
    need(raw.ndim==1 and raw.dtype.kind in 'iu' and 3<=len(raw)<=n,'invalid retained indices')
    need(np.all(raw>=0) and np.all(raw<n),'index out of range')
    idx=raw.astype(np.int64)
    need(idx[0]==0 and np.all(np.diff(idx)>0),'indices must start at zero and increase strictly')
    return idx

def integer_grid(v):
    parts=[float(x).as_integer_ratio() for x in v];d=max(q for _,q in parts)
    return [p*(d//q) for p,q in parts],d

def prepare(a):
    a=validate_input(a);X,dx=integer_grid(a[:,0]);F,df=integer_grid(a[:,1]);n=len(a)
    xr=max(X)-min(X);fr=max(F)-min(F)
    mandatory={0,X.index(min(X)),X.index(max(X)),F.index(min(F)),F.index(max(F))}
    X.append(X[0]);F.append(F[0]);p=[0]
    for i in range(n):p.append(p[-1]+(X[i+1]-X[i])*(F[i+1]+F[i]))
    need(xr>0 and fr>0 and p[-1]!=0,'zero work or coordinate range: no relative-profile archive issued')
    return X,F,xr,fr,p,2*dx*df,mandatory

def exact(prep,idx,profile):
    """Exact integer/rational verifier; independent of the floating-point candidate search."""
    need(profile in PROFILES,'invalid profile')
    X,F,xr,fr,p,den,mandatory=prep;n=len(X)-1
    ids=validate_indices(idx,n).tolist();full=len(ids)==n
    if full:return dict(W=p[-1],Wr=p[-1],B=0,den=den,x=Fraction(0),f=Fraction(0),prefix=Fraction(0),actual=Fraction(0),extrema=True,admitted=True)
    W=0;B=0;off=0;P=Fraction(0);actual=Fraction(0);ex=Fraction(0);ef=Fraction(0)
    for i,j in zip(ids,ids[1:]+[n]):
        m=j-i;dx=X[j]-X[i];df=F[j]-F[i];d2=m*m
        w=dx*(F[i]+F[j]);diff=p[j]-p[i]-w;W+=w;B+=abs(diff);peak=abs(diff)*d2
        for k in range(i+1,j):
            t=k-i
            ex=max(ex,Fraction(abs(m*(X[k]-X[i])-t*dx),m*xr))
            ef=max(ef,Fraction(abs(m*(F[k]-F[i])-t*df),m*fr))
            e=(p[k]-p[i])*d2-dx*t*(2*F[i]*m+df*t)
            peak=max(peak,abs(e));actual=max(actual,Fraction(abs(off*d2+e),d2))
        P+=Fraction(peak,d2);off+=diff;actual=max(actual,Fraction(abs(off)))
    need(off==p[-1]-W and abs(off)<=B<=P and actual<=P,'exact internal identity failed')
    extrema=mandatory.issubset(ids);scale=abs(p[-1]);admit=(100*B<=scale and ex<=Fraction(1,20) and ef<=Fraction(1,20))
    if profile=='extended':admit=admit and extrema and 100*P<=scale
    return dict(W=p[-1],Wr=W,B=B,den=den,x=ex,f=ef,prefix=P/scale,actual=actual/scale,extrema=extrema,admitted=bool(admit))

def fracstr(f):return [str(f.numerator),str(f.denominator)]
def metric(q,policy,full):
    m=dict(w=str(q['Wr']),b=str(q['B']),den=str(q['den']),x=fracstr(q['x']),f=fracstr(q['f']),prefix=fracstr(q['prefix']),actual_prefix=fracstr(q['actual']),extrema=q['extrema'])
    if not full:
        if policy=='net':m['net_abs']=str(abs(q['W']-q['Wr']))
        elif policy=='reference':m['reference_work']=str(q['W'])
    return m

def header(a,idx,prep,profile,policy,source,context):
    need(profile in PROFILES and policy in POLICIES,'unknown profile or policy');need(digest_ok(source),'invalid source digest')
    ctx=validate_context(context);q=exact(prep,idx,profile);need(q['admitted'],'candidate fails exact contract')
    n=len(a);k=len(idx);return dict(format=FORMAT,target=TARGET,phase='native-index',closure='cyclic-closing-edge',eps='1/100',tau='1/20',profile=profile,policy=policy,context=ctx,source_sha256=source,reference_sha256=sha(a.tobytes()),n=n,k=k,implicit_indices=k==n,metrics=metric(q,policy,k==n))

def pack(a,idx,prep,profile,policy,source,context):
    a=validate_input(a);idx=validate_indices(idx,len(a));h=header(a,idx,prep,profile,policy,source,context)
    z=canonical(h);need(len(z)<=MAX_HEADER,'header exceeds resource limit')
    payload=struct.pack('<I',len(z))+z+(b'' if h['implicit_indices'] else idx.astype('<u4').tobytes())+a[idx].tobytes()
    need(len(payload)<=MAX_PAYLOAD,'payload exceeds resource limit')
    return gzip.compress(payload,compresslevel=6,mtime=0)

def int_field(v,positive=False):
    need(isinstance(v,str) and len(v)<=4096 and re.fullmatch(r'0|-?[1-9][0-9]*',v) is not None,'invalid integer field')
    x=int(v);need(not positive or x>0,'nonpositive denominator');return x

def fraction_field(v):
    need(isinstance(v,list) and len(v)==2,'invalid rational field');a=int_field(v[0]);b=int_field(v[1],True);r=Fraction(a,b);need(v==fracstr(r),'noncanonical rational field');return r

def unpack(blob):
    need(isinstance(blob,bytes) and 0<len(blob)<=MAX_BLOB,'invalid compressed size')
    with gzip.GzipFile(fileobj=io.BytesIO(blob),mode='rb') as g:b=g.read(MAX_PAYLOAD+1)
    need(4<=len(b)<=MAX_PAYLOAD,'payload outside resource limit')
    size=struct.unpack('<I',b[:4])[0];need(0<size<=MAX_HEADER and 4+size<=len(b),'invalid header length')
    raw=b[4:4+size];h=strict_json(raw);need(isinstance(h,dict) and raw==canonical(h),'noncanonical header')
    keys={'format','target','phase','closure','eps','tau','profile','policy','context','source_sha256','reference_sha256','n','k','implicit_indices','metrics'}
    need(set(h)==keys,'header fields mismatch')
    need(h['format']==FORMAT and h['target']==TARGET and h['phase']=='native-index' and h['closure']=='cyclic-closing-edge' and h['eps']=='1/100' and h['tau']=='1/20','unknown target or contract')
    need(h['profile'] in PROFILES and h['policy'] in POLICIES,'unknown profile or policy');validate_context(h['context']);need(digest_ok(h['source_sha256']) and digest_ok(h['reference_sha256']),'invalid digest')
    n,k=h['n'],h['k'];need(type(n)==int and type(k)==int and 3<=k<=n<=MAX_N and type(h['implicit_indices'])==bool and h['implicit_indices']==(k==n),'invalid size/index mode')
    m=h['metrics'];mk={'w','b','den','x','f','prefix','actual_prefix','extrema'}
    if k<n and h['policy']!='terminal':mk.add('net_abs' if h['policy']=='net' else 'reference_work')
    need(isinstance(m,dict) and set(m)==mk,'unknown metric fields')
    w=int_field(m['w']);B=int_field(m['b']);d=int_field(m['den'],True);need(B>=0 and d&(d-1)==0,'invalid work bound or dyadic denominator')
    for key in ('x','f','prefix','actual_prefix'):need(fraction_field(m[key])>=0,'negative error')
    need(fraction_field(m['x'])<=Fraction(1,20) and fraction_field(m['f'])<=Fraction(1,20),'shape contract metadata fails')
    need(fraction_field(m['actual_prefix'])<=fraction_field(m['prefix']),'prefix metadata inconsistent')
    need(type(m['extrema'])==bool,'invalid extrema flag')
    if h['profile']=='extended':need(m['extrema'] and fraction_field(m['prefix'])<=Fraction(1,100),'extended contract metadata fails')
    if 'net_abs' in m:need(0<=int_field(m['net_abs'])<=B,'invalid net bound')
    if 'reference_work' in m:
        W=int_field(m['reference_work']);need(W!=0 and abs(W-w)<=B and 100*B<=abs(W),'invalid reference metadata')
    if k==n:need(B==0 and w!=0 and m['extrema'] and all(fraction_field(m[key])==0 for key in ('x','f','prefix','actual_prefix')),'inconsistent full metadata')
    data=b[4+size:];off=0 if k==n else 4*k;need(len(data)==off+16*k,'wrong payload length')
    idx=np.arange(n) if k==n else np.frombuffer(data[:off],dtype='<u4').astype(np.int64)
    idx=validate_indices(idx,n);a=np.frombuffer(data[off:],dtype='<f8').reshape(k,2);need(np.isfinite(a).all(),'nonfinite retained pairs')
    if k==n:need(sha(a.tobytes())==h['reference_sha256'],'full reference digest mismatch')
    return h,idx,a

def receipt(blob,h):return dict(format='FLA-research-3-unsigned-receipt',status='EXACT_CONTRACT_RECOMPUTED',archive_sha256=sha(blob),reference_sha256=h['reference_sha256'],source_sha256=h['source_sha256'],context_sha256=sha(canonical(h['context'])))

def verify(a,blob,profile,policy,source,context):
    a=validate_input(a);h,idx,pairs=unpack(blob)
    need(h['profile']==profile and h['policy']==policy and h['context']==validate_context(context),'profile/policy/context mismatch')
    need(h['source_sha256']==source and h['reference_sha256']==sha(a.tobytes()) and h['n']==len(a),'original identity mismatch')
    need(pairs.tobytes()==a[idx].tobytes(),'retained data differ from original')
    expected=header(a,idx,prepare(a),profile,policy,source,context)
    need(canonical(h)==canonical(expected),'exact metric mismatch')
    return h,idx,receipt(blob,h)

def propose(a,profile):
    # Exactly the archived proposal algorithms; long compact uses a stronger extended proposal.
    from solver import optimize,extended_graph,required,first_opt,sparse_edges,heuristic
    x,f=a.T;n=len(a)
    with np.errstate(over='raise',invalid='raise',divide='raise'):
        xr=np.ptp(x);fr=np.ptp(f)
        need(np.isfinite(xr) and np.isfinite(fr) and xr>0 and fr>0,'numerical normalization unavailable')
        need(np.isfinite((x-x[0])/xr).all() and np.isfinite(f/fr).all(),'numerical normalization unavailable')
        if n<=3000:
            if profile=='compact':return optimize(x,f,.01,.05),'dense-compact'
            xx=np.r_[(x-x[0])/np.ptp(x),0.];ff=np.r_[f/np.ptp(f),f[0]/np.ptp(f)]
            d,ok,w=extended_graph(xx,ff,required(x,f));need(np.isfinite(w) and abs(w)>1e-14,'numerical proposal unavailable')
            counts,paths=first_opt(d,ok,2,w);need(counts[0]>=3,'no numerical proposal');return paths[0,:counts[0]],'dense-extended'
        off,js,ds=sparse_edges(x,f);need(np.isfinite(ds).all(),'nonfinite graph cost')
        idx,_,_=heuristic(off,js,ds);return idx,'bounded-edge-extended-proposal'

def issue(a,profile,policy,source,context,indices=None):
    a=validate_input(a);p=prepare(a);full=pack(a,np.arange(len(a)),p,profile,policy,source,context)
    reason='full-candidate';method='supplied-indices';candidate=None
    try:
        if indices is None:indices,method=propose(a,profile)
        indices=validate_indices(indices,len(a));candidate=pack(a,indices,p,profile,policy,source,context)
        if len(candidate)<len(full):blob=candidate;reason='reduced-smaller'
        else:blob=full;reason='full-smaller-or-equal'
    except (ValueError,AssertionError,OverflowError,FloatingPointError,ZeroDivisionError,MemoryError):
        if method=='supplied-indices' and indices is not None:raise
        blob=full;reason='proposal-failed-exact-admission-or-numerical-check'
    h,idx,r=verify(a,blob,profile,policy,source,context)
    need(len(blob)<=len(full),'size fallback failed')
    return blob,r,dict(n=len(a),k=len(idx),archive_bytes=len(blob),full_bytes=len(full),candidate_bytes=None if candidate is None else len(candidate),fallback=reason,proposal=method,receipt_bytes=len(canonical(r))+1)

def interval(h):
    m=h['metrics'];v=Fraction(int_field(m['w']),int_field(m['den'],True));b=Fraction(int_field(m['b']),int_field(m['den'],True))
    if h['policy']=='reference':return Fraction(int_field(m.get('reference_work',m['w'])),int_field(m['den'],True)),Fraction(0)
    if h['policy']=='net':b=Fraction(int_field(m.get('net_abs',m['b'])),int_field(m['den'],True))
    return v,b

def compare(blob_a,receipt_a,blob_b,receipt_b):
    a,_,_=unpack(blob_a);b,_,_=unpack(blob_b)
    need(receipt_a==receipt(blob_a,a) and receipt_b==receipt(blob_b,b),'trusted receipt does not match archive')
    ca,cb=a['context'].copy(),b['context'].copy();id_a=ca.pop('record_id');id_b=cb.pop('record_id')
    need(ca==cb,'comparison context mismatch; no automatic unit conversion or basis inference')
    need(id_a!=id_b,'distinct record identities required')
    va,ba=interval(a);vb,bb=interval(b);lo=vb-bb-va-ba;hi=vb+bb-va+ba
    status='B_GT_A' if lo>0 else 'B_LT_A' if hi<0 else 'EXACT_TIE' if lo==hi==0 else 'UNRESOLVED'
    return dict(status=status,A=id_a,B=id_b,difference_interval=[fracstr(lo),fracstr(hi)],evidence='trusted unsigned issuance receipts; not independent re-verification')

def bounded_read(path,limit):
    with open(path,'rb') as f:b=f.read(limit+1)
    need(len(b)<=limit,'file exceeds resource limit');return b

def load_csv(path):
    b=bounded_read(path,MAX_CSV);r=csv.reader(io.StringIO(b.decode('utf-8-sig'),newline=''));need(next(r,None)==['x','f'],'expected CSV header x,f');rows=[]
    for line in r:
        need(len(rows)<MAX_N and len(line)==2,'bad row or record exceeds limit');rows.append([float(v) for v in line])
    return validate_input(rows),sha(b)

def load_json(path):return strict_json(bounded_read(path,MAX_HEADER))
def write_new(path,b):
    with open(path,'xb') as f:f.write(b)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('issue','verify'):
        t=s.add_parser(cmd);t.add_argument('csv');t.add_argument('archive');t.add_argument('receipt');t.add_argument('--context',required=True);t.add_argument('--profile',choices=PROFILES,required=True);t.add_argument('--policy',choices=POLICIES,required=True)
    t=s.add_parser('compare');t.add_argument('archive_a');t.add_argument('receipt_a');t.add_argument('archive_b');t.add_argument('receipt_b');t.add_argument('--trust-issued-receipts',action='store_true',required=True)
    t=s.add_parser('decode');t.add_argument('archive');t.add_argument('csv')
    args=p.parse_args()
    if args.cmd=='compare':result=compare(bounded_read(args.archive_a,MAX_BLOB),load_json(args.receipt_a),bounded_read(args.archive_b,MAX_BLOB),load_json(args.receipt_b))
    elif args.cmd=='decode':
        h,idx,xy=unpack(bounded_read(args.archive,MAX_BLOB));n=h['n'];i=np.r_[idx,n];phase=np.arange(n);a=np.column_stack([np.interp(phase,i,np.r_[xy[:,j],xy[0,j]]) for j in range(2)]);a[idx]=xy;need(np.isfinite(a).all(),'nonfinite display interpolation; keep original record')
        with open(args.csv,'x') as f:np.savetxt(f,np.column_stack([phase,a,np.isin(phase,idx)]),fmt=['%d','%.17g','%.17g','%d'],delimiter=',',header='native_index,x_display,f_display,retained_original',comments='')
        result={'status':'DECODED_NOT_VERIFIED','note':'Interpolated rows are not original measurements.'}
    else:
        a,source=load_csv(args.csv);ctx=load_json(args.context)
        if args.cmd=='issue':
            need(not Path(args.archive).exists() and not Path(args.receipt).exists() and Path(args.archive).resolve()!=Path(args.receipt).resolve(),'distinct new output paths required')
            blob,r,result=issue(a,args.profile,args.policy,source,ctx);write_new(args.archive,blob);write_new(args.receipt,canonical(r)+b'\n')
        else:
            h,idx,r=verify(a,bounded_read(args.archive,MAX_BLOB),args.profile,args.policy,source,ctx);write_new(args.receipt,canonical(r)+b'\n');result=dict(status='EXACT_CONTRACT_RECOMPUTED',n=len(a),k=len(idx))
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    try:main()
    except (ValueError,AssertionError,OverflowError,FloatingPointError,OSError,KeyError,TypeError,IndexError,struct.error,EOFError,RecursionError) as e:
        print('FAIL:',e,file=sys.stderr);sys.exit(1)

