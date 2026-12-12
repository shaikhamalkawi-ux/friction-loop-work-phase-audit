import argparse,csv,json,hashlib,pathlib,sys,platform,importlib.util
from fractions import Fraction
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=pathlib.Path);p.add_argument('--h2a',required=True,type=pathlib.Path);p.add_argument('--old-tool',required=True,type=pathlib.Path);p.add_argument('--e7',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);a=p.parse_args()
import archive69 as ar
sp=importlib.util.spec_from_file_location('archive69_original',a.old_tool/'archive69.py');orig=importlib.util.module_from_spec(sp);sp.loader.exec_module(orig)
sys.path.insert(0,str(a.h2a/'code'));import run_stanford as old
out=a.out;out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def read(p):
 with p.open(newline='',encoding='utf8') as f:return list(csv.DictReader(f))
def write(p,rows):
 with p.open('w',newline='',encoding='utf8') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def chk(x,m):
 if not x:raise RuntimeError(m)
chk(sha(a.source)=='01c8c53b05b5785e241a7e6a8bf539d033e638864ef184731c0cd0130300d2f8','source SHA')
chk(sha(a.old_tool/'archive69.py')=='82d191ed84c82cbec28c7d0fa49c50e81da860967136bf79a25ec03b902153b2','old tool')
chk(sha(pathlib.Path(__file__).with_name('solver.py'))=='e43517504a9c6d6ffc3ba751c691bfd6f7857568bfc596783a8406b2a784a1fc','solver SHA')
chk((a.old_tool/'archive69.py').read_text().replace('MAX_N=40_000','MAX_N=50_000').replace('expected 3–40000 x,f pairs','expected 3–50000 x,f pairs')==pathlib.Path(__file__).with_name('archive69.py').read_text(),'scope of change')
checks=[]
for n in (2,3,40000,40001,50000,50001):
 for label,tool,cap in [('original',orig,40000),('research',ar,50000)]:
  try:tool.validate_input(np.zeros((n,2)));got=True
  except ValueError:got=False
  chk(got==(3<=n<=cap),'boundary check');checks.append(dict(tool=label,n=n,accepted=got))
write(out/'resource_controls.csv',checks)
led,cycles,cl,reject=old.load(a.source)
for name,actual,keys in [('source_ledger',led,['path','sha256','rows','phase','role','test_group']),('cycle_ledger',cl,['record','path','start','stop_exclusive','n','array_sha256','role']),('segmentation_exclusions',reject,['path','role','start','stop','reason'])]:
 prev=read(a.e7/f'{name}.csv');chk(len(prev)==len(actual) and all(all(str(x[k])==y[k] for k in keys) for x,y in zip(actual,prev)),name+' mismatch')
previous=read(a.e7/'stanford_h2b_results.csv');lookup={r['path']:r['sha256'] for r in led};long=[];controls=[];seen=set();cmap={c['record']:c for c in cycles if c['role']=='target'};chk(len(cmap)==len(previous)==377,'population')
for r in previous:
 c=cmap[r['record']];xy=np.asarray(c['y'],dtype='<f8',order='C');n=len(xy);chk(n==int(r['n']) and ar.sha(xy.tobytes())==r['array_sha256'] and lookup[c['path']]==r['source_sha256'],'identity')
 if r['status']!='HOLD' and c['group'] in seen:continue
 ctx=dict(record_id=c['record'],x_unit='mm',f_unit='kN',comparison_basis='Stanford Phase 2 recorded interface displacement and derived friction force; native index closed polygon',force_zero='provider-stored force',orientation='original row order')
 X,dx=ar.integer_grid(xy[:,0]);F,df=ar.integer_grid(xy[:,1]);W=Fraction(sum((X[(j+1)%n]-X[(j-1)%n])*F[j] for j in range(n)),2*dx*df);chk(W==Fraction(int(r['work_num']),int(r['work_den'])),'E7 exact work')
 blob,receipt,info=ar.issue(xy,'extended','reference',lookup[c['path']],ctx)
 h,idx,vr=ar.verify(xy,blob,'extended','reference',lookup[c['path']],ctx);chk(vr==receipt and ar.interval(h)==(W,Fraction(0)),'receipt/work mismatch');chk(info['archive_bytes']<=info['full_bytes'] and h['metrics']['extrema'],'contract/size')
 if r['status']!='HOLD':
  b0,r0,i0=orig.issue(xy,'extended','reference',lookup[c['path']],ctx);chk(b0==blob and r0==receipt and ar.sha(blob)==r['archive_sha256'] and i0==info,'eligible parity');controls.append(dict(record=r['record'],n=n,sha256=ar.sha(blob),status='PASS'));seen.add(c['group']);continue
 chk(r['reason']=='outside_40000_native_pair_limit' and 40000<n<=50000,'unexpected hold')
 try:orig.unpack(blob);raise RuntimeError('original should reject >40000')
 except ValueError:pass
 row=dict(r);row.update(status='REDUCED' if info['k']<n else 'FULL',reason=info['fallback'],k=info['k'],full_bytes_with_receipt=info['full_bytes']+info['receipt_bytes'],issued_bytes_with_receipt=info['archive_bytes']+info['receipt_bytes'],candidate_bytes=info['candidate_bytes'],archive_sha256=ar.sha(blob),prefix_pct=100*float(ar.fraction_field(h['metrics']['prefix'])),actual_prefix_pct=100*float(ar.fraction_field(h['metrics']['actual_prefix'])),x_pct=100*float(ar.fraction_field(h['metrics']['x'])),f_pct=100*float(ar.fraction_field(h['metrics']['f'])),extrema=h['metrics']['extrema']);long.append(row);write(out/'long_cycles.csv',long);print('long',r['record'],n,row['status'],row['k'],flush=True)
chk(len(long)==11 and len(controls)==3,'counts');write(out/'eligible_parity.csv',controls)
lmap={r['record']:r for r in long};combined=[lmap.get(r['record'],r) for r in previous];write(out/'all_phase2_results.csv',combined)
def agg(name,rs):
 full=sum(int(r['full_bytes_with_receipt']) for r in rs);issued=sum(int(r['issued_bytes_with_receipt']) for r in rs);return dict(group=name,cycles=len(rs),reduced=sum(r['status']=='REDUCED' for r in rs),full=sum(r['status']=='FULL' for r in rs),native_pairs=sum(int(r['n']) for r in rs),retained_pairs=sum(int(r['k']) for r in rs),full_bytes=full,issued_bytes=issued,saving_pct=100*(1-issued/full),max_conservative_prefix_pct=max(float(r['prefix_pct']) for r in rs),max_actual_prefix_pct=max(float(r['actual_prefix_pct']) for r in rs),max_x_pct=max(float(r['x_pct']) for r in rs),max_f_pct=max(float(r['f_pct']) for r in rs))
summary=[agg('All Phase 2 (E7 plus E8 research cap)',combined),agg('E8 11 long cycles',long)]+[agg(g,[r for r in combined if r['material']==g]) for g in sorted({r['material'] for r in combined})];write(out/'summary.csv',summary);qa=dict(status='PASS',original_max=40000,research_max=50000,long_cycles=len(long),resource_checks=len(checks),unchanged_eligible_controls=len(controls),source_csvs=len(led),source_rows=sum(x['rows'] for x in led),registered_cycles=len(cl),summary=summary,python=platform.python_version(),numpy=np.__version__,original_tool_sha256=sha(a.old_tool/'archive69.py'),research_tool_sha256=sha(pathlib.Path(__file__).with_name('archive69.py')));(out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
