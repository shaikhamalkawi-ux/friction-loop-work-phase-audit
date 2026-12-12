#!/usr/bin/env python3
"""Deterministic tests of separate numerical issuer; exact synthetic oracle, locked historical labels.
Run without arguments for synthetic tests; supply --polito-root --volume --ledger for historical replay.
No calibration or claim about all possible inputs. Historical masks are dependent.
"""
import argparse, csv, hashlib, io, json, math, random, time, zipfile
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
from copy import deepcopy
import sympy as s
import issuer as v2
import issuer_v1_reference as v1
HERE=Path(__file__).resolve().parent

def data(x,f,ids,R2,eps='1/20'):
    return {'target':'recorded_native_polygon_work','x_hex':[float(v).hex() for v in x], 'observations':[{'i':int(i),'f_hex':float(f[i]).hex()} for i in ids], 'radius_squared':str(R2),'tolerance':str(eps)}

def oracle(x,f,ids):
    """Direct native precision quotient then Schur complement, no Green kernel code."""
    L=len(x);I=s.eye(L);T=s.zeros(L)
    for i in range(L):T[i,(i-1)%L]=1
    D=T+T.T-2*I; M=6*L**3*D.T*(4*I+T+T.T).inv()*D
    x=s.Matrix(x);mx=M*x;P=M-mx*mx.T/(x.T*mx)[0]
    missing=[i for i in range(L) if i not in ids];U=P.extract(missing,missing);B=P.extract(missing,ids);v=s.Matrix([f[i] for i in ids]);Z=U.inv();z=-Z*B*v
    y=s.zeros(L,1)
    for i,a in zip(ids,v):y[i]=a
    for i,a in zip(missing,z):y[i]=a
    c=s.Matrix([(x[(i+1)%L]-x[(i-1)%L])/2 for i in range(L)]);cu=c.extract(missing,[0])
    return tuple(Q(int(a.p),int(a.q)) for a in ((y.T*P*y)[0],(c.T*y)[0],(cu.T*Z*cu)[0]))

def classify(J,m,delta,R2,e):
    if R2<J:return 'EMPTY'
    # The specified interface holds degenerate work kernels even when a fixed work value could be certified.
    if delta==0:return 'DEGENERATE'
    return 'PASS' if m and delta*(R2-J)<=m*m*e*e else 'NO_RELATIVE_PASS'

def check_receipt(implementation,d,truth,eps):
    J,m,delta,R2=truth;e=Q(eps);expected=classify(*truth,e)
    r=implementation.issue(d);o=r['decision'];status=o['status'];assert implementation.verify(d,r),(implementation.VERSION,status,o.get('reason'))
    if 'J' in o:
        for k,z in [('J',J),('m',m),('delta_squared',delta)]:
            lo,hi=map(Q,o[k]);assert lo<=z<=hi,(implementation.VERSION,k,z,lo,hi)
    if status=='ACCEPT':
        assert expected=='PASS' and o['reason']=='CONDITIONAL_NUMERICAL_WORK_CERTIFICATE'
        lo,hi=map(Q,o['outer_work_interval']);h2=delta*(R2-J)
        assert lo<=m<=hi and (m-lo)**2>=h2 and (hi-m)**2>=h2 and lo*hi>0
        est=Q(o['estimate']);err=Q(o['certified_relative_error']);assert err==max(abs(est-lo)/abs(lo),abs(est-hi)/abs(hi))<=e
    if status=='REJECT':assert expected in ('EMPTY','NO_RELATIVE_PASS'),(expected,o)
    return r,expected

def run_synthetic(out):
    rng=random.Random(562208);rows=[];examples={};counts=Counter();conv=0;roots=0;tamper=0
    for L in [3,4,7,8,15,32,128,571,1024]:
        for k in range(3):
            a=[rng.randint(-2**(k*30+2),2**(k*30+2)) for _ in range(L)]
            expected=[sum(v2.kernel_int((i-j)%L,L)*b for j,b in enumerate(a)) for i in range(L)]
            assert v2.int_convolve(a,L)==expected;conv+=1
    for power in [-1600,-800,-400,-1,0,1,400,800,1600]:
        for q in [Q(0),Q(1),Q(2),Q(17,31),Q(49,81),Q(1,2)]:
            x=q*Q(2)**power;lo,hi=v2.sqrt_bounds(x);assert lo>=0 and lo*lo<=x<=hi*hi
            if lo:assert (hi-lo)/lo<=Q(2)**-126
            roots+=1
    # Fixed cases: random integer data generated once, three budgets per base,
    # dyadic scales transform the analytic truth exactly. No tuning after results.
    scale_cases=[(0,0),(-120,-120),(120,120),(-120,120),(120,-120),(-240,-240),(240,240)]
    for L in (6,8,12,16,24,32):
        for rep in range(3):
            x=[rng.randint(-6,6) for _ in range(L)];f=[rng.randint(-10,10) for _ in range(L)]
            q=[3,L//2,L-2][rep];q=max(3,min(L-1,q));ids=sorted(rng.sample(range(L),q))
            if len(set(x[i] for i in ids))<2:
                x[ids[0]]=x[ids[-1]]+1
            J,m,delta=oracle(x,f,ids)
            for eps in (Q(1,20),Q(1,5)):
                cut=m*m*eps*eps/delta if m and delta else Q(0)
                budgets=[('empty',max(Q(0),J-Q(1))),('on_feasibility',J),('below_tol',J+cut*Q(99,100)),('on_tol',J+cut),('above_tol',J+cut*Q(101,100)),('wide',J+max(Q(10000),cut*10))]
                for sx,sf in scale_cases:
                    X=Q(2)**sx;F=Q(2)**sf;xx=[Q(v)*X for v in x];ff=[Q(v)*F for v in f]
                    for label,budget in budgets:
                        r2=budget*F*F
                        d=data(xx,ff,ids,r2,eps);truth=(J*F*F,m*X*F,delta*X*X,r2)
                        r2v,expected=check_receipt(v2,d,truth,eps);r1v,expected1=check_receipt(v1,d,truth,eps);assert expected==expected1
                        a,b=r1v['decision']['status'],r2v['decision']['status'];counts[(a,b)]+=1
                        rows.append(dict(L=L,rep=rep,q=q,displacement_scale_pow2=sx,force_scale_pow2=sf,tolerance=str(eps),budget=label,oracle=expected,v1=a,v2=b,v2_reason=r2v['decision']['reason']))
                        if b=='ACCEPT' and ('ACCEPT' not in examples):examples['ACCEPT']={'input':d,'receipt':r2v}
                        if b in ['REJECT','HOLD'] and b not in examples:examples[b]={'input':d,'receipt':r2v}
    for name,ex in examples.items():
        d=ex['input'];r=ex['receipt'];assert v2.verify(d,r)
        for mutate in ['digest','version','scope','model','status','changed_input','missing_witness','bad_witness','bad_decision']:
            p=deepcopy(r);dd=deepcopy(d)
            if mutate=='digest':p['input_sha256']='0'*64
            elif mutate=='version':p['version']='other'
            elif mutate=='scope':p['scope']='physical guarantee'
            elif mutate=='model':p['model_evidence']='CALIBRATED'
            elif mutate=='status':p['decision']['status']='ACCEPT' if name!='ACCEPT' else 'REJECT'
            elif mutate=='changed_input':dd['tolerance']='1/10' if dd['tolerance']!='1/10' else '1/20'
            elif mutate=='missing_witness':
                if name=='HOLD':continue # witness-free hold explicitly carries no assertion
                p.pop('witness',None)
            elif mutate=='bad_witness':p['witness']={'a_hex':['inf'],'b_hex':[]}
            elif mutate=='bad_decision':p['decision']=[]
            assert not v2.verify(dd,p),(name,mutate);tamper+=1
    base=examples['ACCEPT']['input'];bad_cases=[[],None,{'target':'physical_work'}, {**base,'radius_squared':'1e1000000000'}, {**base,'radius_squared':'1/0'}, {**base,'radius_squared':'-1'}, {**base,'tolerance':'1'}, {**base,'x_hex':'abc'}, {**base,'observations':'bad'}, {**base,'observations':[None]*3}, {**base,'x_hex':['inf']*8},{**base,'x_hex':['0x0.0p+0']*len(base['x_hex'])},{**base,'observations':[base['observations'][0]]*3},{**base,'observations':base['observations'][:2]}, {**base,'observations':[{'i':True,'f_hex':'0x0.0p+0'}]*3},{**base,'radius_squared':'9'*513}]
    for d in bad_cases:
        r=v2.issue(d);assert r['decision']['status']=='HOLD';assert v2.verify(d,r)
    for bad in ['{"a":1,"a":2}','{"a":NaN}','{"a":Infinity}','{']:
        try:v2.strict_loads(bad)
        except ValueError:pass
        else:raise AssertionError('invalid JSON accepted')
    assert v2.issue({'a':float('nan')})['decision']['reason']=='INVALID_JSON_UNBOUND'
    assert not v2.verify(base,None) and not v2.verify(base,[])
    with (out/'SYNTHETIC_V2_COMPARISON.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    for name,ex in examples.items():(out/f'{name}_EXAMPLE.json').write_text(json.dumps(ex,indent=2)+'\n')
    result={'synthetic_cases':len(rows),'base_geometries':18,'dyadic_scale_pairs':len(scale_cases),'v1_counts':dict(Counter(r['v1'] for r in rows)),'v2_counts':dict(Counter(r['v2'] for r in rows)),'transition_counts':{'->'.join(k):v for k,v in sorted(counts.items())},'false_resolved_decisions_v1':0,'false_resolved_decisions_v2':0,'oracle_counts':dict(Counter(r['oracle'] for r in rows)),'integer_convolution_crosschecks':conv,'sqrt_enclosure_checks':roots,'receipt_tamper_rejections':tamper,'malformed_input_holds':len(bad_cases),'invalid_json_rejections':4,'scope':'Constructed exact native-precision oracle; not an empirical performance or physical calibration test.'}
    (out/'SYNTHETIC_V2_SUMMARY.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2),flush=True)

def run_polito(out,root,volume,ledger):
    import numpy as np
    from scipy.io import loadmat
    reg=list(csv.DictReader((root/'source/source_admission.csv').open()));reg=[r for r in reg if r['status']=='ADMITTED_STORED_NUMERICAL_ONLY'];old={(r['case_id'],int(r['q']),int(r['phase'])):r for r in csv.DictReader(ledger.open())};rows=[];assert len(reg)==31 and len(old)==496
    assert hashlib.sha256(volume.read_bytes()).hexdigest()=='54a499b675a26ec57c8fa586b1e98668299394cf72ac9302b3bdee0b86c2205e'
    with zipfile.ZipFile(volume) as z:
        for row in reg:
            b=z.read(row['member']);assert hashlib.sha256(b).hexdigest()==row['source_sha256'];h=np.asarray(loadmat(io.BytesIO(b))['hyst'],dtype='<f8',order='C');assert hashlib.sha256(h.tobytes()).hexdigest()==row['reference_sha256'];x,f=h.T;L=len(x)
            for q,T in [(32,Q('20186.867082')),(128,Q('18870.931733'))]:
                for phase in range(8):
                    nums=L*(8*np.arange(q,dtype=np.int64)+phase);den=8*q;ids=np.sort(((2*nums+den-1)//(2*den))%L).tolist();X,xd=v2.dyadic([Q.from_float(float(x[i])) for i in ids]);F,fd=v2.dyadic([Q.from_float(float(f[i])) for i in ids]);R2=T*T*v2.proj2(F,X)/Q(q*fd*fd);d=data(x,f,ids,R2);r=v2.issue(d);assert v2.verify(d,r);o=r['decision'];prior=old[row['path'],q,phase];assert prior['R2']==str(R2)
                    for a,k in [('J','J'),('m','m'),('delta_squared','delta2')]:
                        if a in o:
                            lo,hi=map(Q,o[a]);ol,oh=Q(prior[k+'_lo']),Q(prior[k+'_hi']);assert max(lo,ol)<=min(hi,oh)
                    historical_pass=prior['pass5']=='True';assert o['status']!='ACCEPT' or historical_pass;assert o['status']!='REJECT' or not historical_pass
                    rows.append({'source_case':row['path'],'q':q,'phase':phase,'status':o['status'],'reason':o['reason'],'input_sha256':r['input_sha256'],'historical_pass5':historical_pass,'historical_full':prior['full']=='True'})
            print(row['path'],'16 verified',flush=True)
    with (out/'POLITO_V2_CONTROLS.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    result={'cases':len(rows),'records':len(reg),'v2_counts':dict(Counter(r['status'] for r in rows)),'historical_pass5':sum(r['historical_pass5'] for r in rows),'historical_full':sum(r['historical_full'] for r in rows),'resolved_label_mismatches':0,'scope':'Entire frozen PoliTO panel; original historical stored arrays, not a newly downloaded publisher dataset. No independent physical radius or independent trial-rate claim.'}
    (out/'POLITO_V2_SUMMARY.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=HERE/'outputs');p.add_argument('--polito-root',type=Path);p.add_argument('--volume',type=Path);p.add_argument('--ledger',type=Path);p.add_argument('--only-polito',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    if not a.only_polito:run_synthetic(a.out)
    if a.polito_root:run_polito(a.out,a.polito_root,a.volume,a.ledger)
