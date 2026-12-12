"""Repeatable synthetic tests; optional private historical regression via --ucsd ZIP."""
import argparse,csv,io,json,sys,tempfile,zipfile
from pathlib import Path
from fractions import Fraction as Q
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/'tool'))
import easy,archive69 as a69
from source_bundle import open_ucsd

def run(source_zip=None):
 rows=[]
 def check(name,condition,**e):
  rows.append(dict(test=name,status='PASS' if condition else 'FAIL',**e));assert condition,name
 def csv_bytes(a):
  s=io.StringIO();np.savetxt(s,a,delimiter=',',header='x,f',comments='',fmt='%.17g');return s.getvalue().encode('ascii')
 def exact_work(a):
  x=[Q(float(v)) for v in a[:,0]]; f=[Q(float(v)) for v in a[:,1]]
  return sum((x[(i+1)%len(x)]-x[i])*(f[(i+1)%len(x)]+f[i])/2 for i in range(len(x)))
 with tempfile.TemporaryDirectory() as t:
  t=Path(t);raw=easy.demo_csv();out=t/'demo.zip'
  r=easy.make_package(raw,'demo','mm','N',True,out,demo=True,plot=True)
  check('demo reduces 600 to 4',r['status']=='VERIFIED_REDUCED_COPY' and r['original_pairs']==600 and r['retained_pairs']==4,retained=r['retained_pairs'],saving_percent=r['byte_saving_percent'])
  with zipfile.ZipFile(out) as z:
   check('demo ZIP CRC and plot',z.testzip() is None and 'loop_comparison.png' in z.namelist())
   check('manifest integrity',all(easy.sha(z.read(n))==digest for digest,n in (line.split('  ',1) for line in z.read('SHA256SUMS.txt').decode().splitlines())))
   b=z.read('record.fla.gz');receipt=json.loads(z.read('unsigned_receipt.json'));a=easy.load_record(raw);h,idx,vr=a69.verify(a,b,'extended','reference',easy.sha(raw),r['context'])
   check('receipt reverified against supplied original',receipt==vr)
   check('independent direct polygon work',easy.as_fraction(r['exact_original_work'])==exact_work(a) and easy.as_fraction(r['exact_reduced_polygon_work'])==exact_work(a[idx]))
   check('all extended bounds and earliest extrema',r['conservative_terminal_bound_percent']<=1 and r['conservative_prefix_bound_percent']<=1 and r['force_range_error_percent']<=5 and r['displacement_range_error_percent']<=5 and r['earliest_extrema_preserved'])
   check('retained CSV original native pairs',all(int(rr['native_index_0_based'])==i and float(rr['x'])==a[i,0] and float(rr['f'])==a[i,1] for rr,i in zip(csv.DictReader(io.StringIO(z.read('retained_original_pairs.csv').decode())),idx)))
   bad=a.copy();bad[0,0]+=1
   try: a69.verify(bad,b,'extended','reference',easy.sha(raw),r['context']);fail=False
   except ValueError:fail=True
   check('changed original refused',fail)
  small=csv_bytes([[0,0],[3,2],[3,5],[0,3]])
  rf=easy.make_package(small,'four_points','mm','N',True,t/'full.zip',plot=False)
  check('small record retains full without pretending saving',rf['status']=='KEEP_FULL_VERIFIED_RECORD' and rf['byte_saving_percent']==0,retained=rf['retained_pairs'])
  for k,raw_bad,confirmed,unit in [('missing',b'x,f\n0,0\n1,\n2,3\n',True,'N'),('nonfinite',b'x,f\n0,0\n1,nan\n2,3\n',True,'N'),('wrong header',b'force,disp\n0,0\n1,1\n2,2\n',True,'N'),('too few rows',b'x,f\n0,0\n1,1\n',True,'N'),('unconfirmed',raw,False,'N'),('zero signed work',b'x,f\n0,0\n1,1\n2,2\n',True,'N'),('constant displacement',b'x,f\n0,0\n0,1\n0,2\n',True,'N'),('undeclared units',raw,True,''),('extra column',b'x,f,t\n0,0,0\n1,1,1\n2,2,2\n',True,'N')]:
   o=t/(k.replace(' ','_')+'.zip');rr=easy.make_package(raw_bad,'invalid','mm',unit,confirmed,o,plot=False)
   with zipfile.ZipFile(o) as z:check(k+' stops without certificate',rr['status']=='NO_CERTIFICATE_ISSUED' and 'record.fla.gz' not in z.namelist(),reason=rr.get('reason'))
  # Exercise the long-record path independently of the small training loop.
  vertices=np.array([[0.,0.],[3.,2.],[3.,5.],[0.,3.]])
  a=np.vstack([vertices[i]+np.arange(1000)[:,None]*(vertices[(i+1)%4]-vertices[i])/1000 for i in range(4)])
  rl=easy.make_package(csv_bytes(a),'synthetic_4000','mm','N',True,t/'long.zip',demo=True,plot=False)
  check('4000-row long branch verifies',rl['status'] in ('KEEP_FULL_VERIFIED_RECORD','VERIFIED_REDUCED_COPY') and rl['proposal']=='bounded-edge-extended-proposal',retained=rl['retained_pairs'],saving_percent=rl['byte_saving_percent'])
  if source_zip:
   with open_ucsd(source_zip) as z:
    rawzip=z.read('provider-source/archive.zip');check('UCSD archived provider ZIP identity',easy.sha(rawzip)=='087fb4647344d07833f542475c71cb0c4d64b1f62b59cb44435cc1ad5cc99d46')
    members=list(csv.DictReader(io.StringIO(z.read('external-validation/ucsd-2026/WINDOW_REGISTER.csv').decode())));historical={m['record_id']:m for m in csv.DictReader(io.StringIO(z.read('external-validation/ucsd-2026/results/RESULTS.csv').decode()))}
    # Prespecified first and last registered windows: historical regression, not a new external experiment.
    with zipfile.ZipFile(io.BytesIO(rawzip)) as p:
     for m in [members[0],members[-1]]:
      b=p.read(m['file']);check(m['record_id']+' source identity',easy.sha(b)==m['source_sha256']);rd=csv.reader(io.StringIO(b.decode('utf-8-sig')));c=next(rd);aa=np.array([[float(v) for v in row] for row in rd],dtype='<f8');aa=np.ascontiguousarray(aa[int(m['row_begin_0']):int(m['row_end_0'])+1,[c.index(m['x_column']),c.index(m['f_column'])]],dtype='<f8');check(m['record_id']+' reference identity',easy.sha(aa.tobytes())==m['reference_sha256']);r=easy.make_package(csv_bytes(aa),m['record_id'],m['x_unit'],m['f_unit'],True,t/(m['record_id']+'.zip'),plot=False);hist=historical[m['record_id']];check(m['record_id']+' wrapper agrees with historical native selection count',r['retained_pairs']==int(hist['k']) and r['original_pairs']==int(hist['n']) and r['parsed_binary64_sha256']==m['reference_sha256'] and r['conservative_terminal_bound_percent']<=1 and r['conservative_prefix_bound_percent']<=1,original=r['original_pairs'],retained=r['retained_pairs'],saving_percent=r['byte_saving_percent'],historical_retained=int(hist['k']),note='wrapper context and CSV identity differ; byte sizes are not historical byte parity')
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--ucsd');p.add_argument('--output',default='QA.json');a=p.parse_args();r=run(a.ucsd);Path(a.output).write_text(json.dumps({'tests':len(r),'passed':sum(v['status']=='PASS' for v in r),'rows':r},indent=2)+'\n');print(json.dumps(r,indent=2))
