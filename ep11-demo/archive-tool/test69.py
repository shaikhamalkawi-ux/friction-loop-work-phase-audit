"""Deterministic conformance controls, including CLI and fail-closed checks."""
import gzip, json, struct, subprocess, sys, tempfile, copy
from pathlib import Path
from fractions import Fraction as F
import numpy as np
import archive69 as t

def run():
    tests=[]
    def check(name,condition):
        assert condition,name;tests.append(dict(test=name,status='PASS'))
    def reject(name,fn):
        try:fn()
        except (ValueError,AssertionError,OverflowError,OSError,TypeError,IndexError,EOFError,struct.error):tests.append(dict(test=name,status='PASS'))
        else:raise AssertionError('accepted '+name)
    def make(a,ctx,policy='reference',profile='extended',idx=None):
        return t.issue(a,profile,policy,t.sha(a.tobytes()),ctx,I if idx is None else idx)
    corners=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    A=np.concatenate([p+(q-p)*np.arange(128)[:,None]/128 for p,q in zip(corners,np.roll(corners,-1,axis=0))]);I=np.arange(0,512,128)
    B=A.copy();B[:,1]*=2;C=A.copy();C[32,1]+=1/1024
    ca=dict(record_id='A',x_unit='mm',f_unit='N',comparison_basis='synthetic-control',force_zero='as-stored',orientation='native-row-order');cb=dict(ca,record_id='B');cc=dict(ca,record_id='C')
    ba,ra,sa=make(A,ca);bb,rb,sb=make(B,cb);h,idx,_=t.verify(A,ba,'extended','reference',t.sha(A.tobytes()),ca)
    check('exact vertices, retained original values',np.array_equal(idx,I) and h['k']==4)
    check('exact work for square',t.interval(h)==(F(-1),F(0)))
    check('matched-codec fallback',sa['archive_bytes']<sa['full_bytes'] and sb['archive_bytes']<sb['full_bytes'])
    check('receipt constant size',sa['receipt_bytes']==sb['receipt_bytes']==419)
    check('strict negative direction',t.compare(ba,ra,bb,rb)['status']=='B_LT_A')
    check('strict positive direction',t.compare(bb,rb,ba,ra)['status']=='B_GT_A')
    bt,rt,_=make(A,cb);check('exact tie',t.compare(ba,ra,bt,rt)['status']=='EXACT_TIE')
    for policy in t.POLICIES:
        z,r,_=make(C,cc,policy);hc,_,_=t.verify(C,z,'extended',policy,t.sha(C.tobytes()),cc);v,b=t.interval(hc);truth=F(t.prepare(C)[4][-1],t.prepare(C)[5]);check('admitted interval '+policy,abs(v-truth)<=b)
        if policy=='terminal':check('nonzero terminal bound',b>0);zt,rt,_=make(C,cb,policy);check('overlapping intervals abstain',t.compare(z,r,zt,rt)['status']=='UNRESOLVED')
    for field,val in [('x_unit','m'),('f_unit','kN'),('comparison_basis','other'),('force_zero','re-zeroed'),('orientation','reverse')]:
        z,r,_=make(B,dict(cb,**{field:val}));reject('mismatched '+field,lambda:t.compare(ba,ra,z,r))
    reject('same record identity',lambda:t.compare(ba,ra,ba,ra));reject('wrong receipt',lambda:t.compare(ba,rb,bb,rb));reject('modified receipt digest',lambda:t.compare(ba,dict(ra,archive_sha256='0'*64),bb,rb))
    reject('wrong expected source',lambda:t.verify(A,ba,'extended','reference','0'*64,ca));reject('wrong expected context',lambda:t.verify(A,ba,'extended','reference',t.sha(A.tobytes()),cb));reject('wrong expected profile',lambda:t.verify(A,ba,'compact','reference',t.sha(A.tobytes()),ca));reject('wrong expected policy',lambda:t.verify(A,ba,'extended','net',t.sha(A.tobytes()),ca))
    reject('modified original',lambda:t.verify(C,ba,'extended','reference',t.sha(A.tobytes()),ca));reject('invalid context',lambda:t.issue(A,'extended','reference',t.sha(A.tobytes()),dict(ca,x_unit=''),I))
    for label,idx in [('duplicate',[0,128,128,384]),('unordered',[0,256,128,384]),('negative',[0,-1,128]),('out-of-range',[0,128,512]),('floating',[0.,128.,256.,384.]),('missing anchor',[128,256,384]),('failed shape/energy',[0,128,256])]:reject('reject '+label,lambda idx=idx:make(A,ca,idx=idx))
    for label,a in [('constant range',np.ones((10,2))),('zero work',np.column_stack((np.arange(10),np.arange(10)))),('too short',A[:2]),('over limit',np.zeros((40001,2))),('NaN',np.array([[0.,0.],[1.,1.],[np.nan,2.]])),('Inf',np.array([[0.,0.],[1.,1.],[2.,np.inf]]))]:reject(label,lambda a=a:t.prepare(a))
    raw=gzip.decompress(ba);l=struct.unpack('<I',raw[:4])[0];hd=json.loads(raw[4:4+l]);payload=raw[4+l:]
    def rebuild(h,payload=payload):
        z=t.canonical(h);return gzip.compress(struct.pack('<I',len(z))+z+payload,mtime=0)
    reject('truncated gzip',lambda:t.unpack(ba[:-5]));reject('trailing payload',lambda:t.unpack(rebuild(hd,payload+b'X')));reject('wrong format',lambda:t.unpack(rebuild(dict(hd,format='other'))));reject('oversized decompression',lambda:t.unpack(gzip.compress(b'0'*(t.MAX_PAYLOAD+1))))
    reject('invalid declared length',lambda:t.unpack(rebuild(dict(hd,n=40001))));reject('boolean count',lambda:t.unpack(rebuild(dict(hd,n=True))))
    q=copy.deepcopy(hd);q['metrics']['w']='-2';reject('false metrics',lambda:t.verify(A,rebuild(q),'extended','reference',t.sha(A.tobytes()),ca))
    q=copy.deepcopy(hd);q['metrics']['den']='0';reject('zero denominator',lambda:t.unpack(rebuild(q)))
    q=copy.deepcopy(hd);q['metrics']['x']=['2','2'];reject('noncanonical ratio',lambda:t.unpack(rebuild(q)))
    q=copy.deepcopy(hd);q['metrics']['extrema']=False;reject('false extrema',lambda:t.unpack(rebuild(q)))
    z=t.canonical(hd);z=b'{"n":512,'+z[1:];reject('duplicate metadata field',lambda:t.unpack(gzip.compress(struct.pack('<I',len(z))+z+payload)))
    p=bytearray(payload);p[4:8]=p[0:4];reject('duplicate stored index',lambda:t.unpack(rebuild(hd,bytes(p))))
    p=bytearray(payload);p[-8:]=struct.pack('<d',1.125);bad=rebuild(hd,bytes(p));reject('changed retained value',lambda:t.verify(A,bad,'extended','reference',t.sha(A.tobytes()),ca));reject('old receipt with changed data',lambda:t.compare(bad,ra,bb,rb))
    bf,rf,sf=t.issue(A,'extended','reference',t.sha(A.tobytes()),ca,np.arange(len(A)));check('full identity fallback',sf['k']==len(A) and sf['archive_bytes']==sf['full_bytes'])
    # Actual CLI smoke test with original binary64 values converted to round-trippable CSV.
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);app=Path(t.__file__).resolve();np.savetxt(d/'A.csv',A,fmt='%.17g',delimiter=',',header='x,f',comments='');np.savetxt(d/'B.csv',B,fmt='%.17g',delimiter=',',header='x,f',comments='');(d/'A.json').write_bytes(t.canonical(ca));(d/'B.json').write_bytes(t.canonical(cb))
        def cli(*args,expect=0):
            c=subprocess.run([sys.executable,str(app),*map(str,args)],cwd=d,capture_output=True,text=True,timeout=120);assert c.returncode==expect,(args,c.stdout,c.stderr);return json.loads(c.stdout) if expect==0 else None
        for s in ('A','B'):
            x=cli('issue',s+'.csv',s+'.gz',s+'.receipt','--context',s+'.json','--profile','extended','--policy','reference');check('CLI issue '+s,x['archive_bytes']<=x['full_bytes'])
        check('CLI verify',cli('verify','A.csv','A.gz','new.receipt','--context','A.json','--profile','extended','--policy','reference')['status']=='EXACT_CONTRACT_RECOMPUTED')
        check('CLI compare trusted',cli('compare','A.gz','A.receipt','B.gz','B.receipt','--trust-issued-receipts')['status']=='B_LT_A')
        cli('compare','A.gz','A.receipt','B.gz','B.receipt',expect=2);check('CLI requires explicit receipt trust',True)
        check('CLI decode not verification',cli('decode','A.gz','display.csv')['status']=='DECODED_NOT_VERIFIED')
        header=(d/'display.csv').read_text().splitlines()[0];check('display labels interpolated rows',header=='native_index,x_display,f_display,retained_original')
        before=(d/'A.gz').read_bytes();cli('issue','A.csv','A.gz','other.receipt','--context','A.json','--profile','extended','--policy','reference',expect=1);check('CLI no overwrite',before==(d/'A.gz').read_bytes() and not (d/'other.receipt').exists())
    print(json.dumps(dict(controls=len(tests),passed=len(tests),tests=tests),indent=2))
if __name__=='__main__':run()
