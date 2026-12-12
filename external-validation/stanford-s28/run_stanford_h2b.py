import argparse,csv,hashlib,json,pathlib,sys,collections,platform,importlib.metadata as im
from fractions import Fraction
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=pathlib.Path);p.add_argument('--h2a',required=True,type=pathlib.Path);p.add_argument('--tool',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);a=p.parse_args()
sys.path[:0]=[str(a.h2a/'code'),str(a.tool)]
import run_stanford as old
import archive69 as ar
out=a.out;out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def read(p):
 with p.open(newline='',encoding='utf8') as f:return list(csv.DictReader(f))
def write(p,rows):
 with p.open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def chk(x,m):
 if not x:raise RuntimeError(m)
chk(sha(a.source)=='01c8c53b05b5785e241a7e6a8bf539d033e638864ef184731c0cd0130300d2f8','source SHA')
led,cycles,cl,reject=old.load(a.source)
for name,actual,keys in [('source_ledger',led,['path','sha256','rows','phase','role','test_group']),('cycle_ledger',cl,['record','path','start','stop_exclusive','n','array_sha256','role']),('segmentation_exclusions',reject,['path','role','start','stop','reason'])]:
 prev=read(a.h2a/'results'/f'{name}.csv');chk(len(prev)==len(actual),name+' len');chk(all(all(str(x[k])==y[k] for k in keys) for x,y in zip(actual,prev)),name+' mismatch');write(out/f'{name}.csv',actual)
print('SOURCE PASS',len(led),sum(x['rows'] for x in led),len(cl),len(reject),flush=True)
lookup={r['path']:r['sha256'] for r in led};results=[]
for i,c in enumerate(x for x in cycles if x['role']=='target'):
 xy=np.asarray(c['y'],dtype='<f8',order='C');n=len(xy);base=dict(record=c['record'],material=c['group'],test_group=c['test_group'],source_path=c['path'],source_sha256=lookup[c['path']],start=c['start'],stop_exclusive=c['stop'],array_sha256=ar.sha(xy.tobytes()),n=n)
 row={**base,'status':'','reason':'','k':'','full_bytes_with_receipt':'','issued_bytes_with_receipt':'','candidate_bytes':'','archive_sha256':'','work_num':'','work_den':'','prefix_pct':'','actual_prefix_pct':'','x_pct':'','f_pct':'','extrema':''}
 X,dx=ar.integer_grid(xy[:,0]);F,df=ar.integer_grid(xy[:,1]);W=Fraction(sum((X[(j+1)%n]-X[(j-1)%n])*F[j] for j in range(n)),2*dx*df);row.update(work_num=str(W.numerator),work_den=str(W.denominator))
 if not 3<=n<=ar.MAX_N:row.update(status='HOLD',reason='outside_40000_native_pair_limit')
 elif W==0 or max(X)==min(X) or max(F)==min(F):row.update(status='HOLD',reason='degenerate_relative_profile')
 else:
  ctx=dict(record_id=c['record'],x_unit='mm',f_unit='kN',comparison_basis='Stanford Phase 2 recorded interface displacement and derived friction force; native index closed polygon',force_zero='provider-stored force',orientation='original row order')
  blob,receipt,info=ar.issue(xy,'extended','reference',lookup[c['path']],ctx)
  h,idx,vr=ar.verify(xy,blob,'extended','reference',lookup[c['path']],ctx)
  chk(vr==receipt and ar.interval(h)==(W,Fraction(0)), 'receipt/work discrepancy');chk(info['archive_bytes']<=info['full_bytes'] and h['metrics']['extrema'],'contract/size discrepancy')
  row.update(status='REDUCED' if info['k']<n else 'FULL',reason=info['fallback'],k=info['k'],full_bytes_with_receipt=info['full_bytes']+info['receipt_bytes'],issued_bytes_with_receipt=info['archive_bytes']+info['receipt_bytes'],candidate_bytes=info['candidate_bytes'],archive_sha256=ar.sha(blob),prefix_pct=100*float(ar.fraction_field(h['metrics']['prefix'])),actual_prefix_pct=100*float(ar.fraction_field(h['metrics']['actual_prefix'])),x_pct=100*float(ar.fraction_field(h['metrics']['x'])),f_pct=100*float(ar.fraction_field(h['metrics']['f'])),extrema=h['metrics']['extrema'])
 results.append(row)
 if (i+1)%10==0 or i==376:write(out/'stanford_h2b_results.csv',results);print('processed',i+1,flush=True)
chk(len(results)==377,'population')
def aggregate(group,rs):
 t=[x for x in rs if x['status']!='HOLD'];full=sum(x['full_bytes_with_receipt'] for x in t);issued=sum(x['issued_bytes_with_receipt'] for x in t);return dict(group=group,cycles=len(rs),tested=len(t),hold=len(rs)-len(t),reduced=sum(x['status']=='REDUCED' for x in t),full=sum(x['status']=='FULL' for x in t),native_pairs=sum(x['n'] for x in t),retained_pairs=sum(x['k'] for x in t),matched_full_bytes=full,issued_bytes=issued,saving_pct=100*(1-issued/full) if full else None,max_prefix_pct=max((x['prefix_pct'] for x in t),default=None),max_actual_prefix_pct=max((x['actual_prefix_pct'] for x in t),default=None))
s=[aggregate('ALL',results)]+[aggregate(g,[x for x in results if x['material']==g]) for g in sorted({x['material'] for x in results})];write(out/'material_summary.csv',s);write(out/'test_group_summary.csv',[aggregate(g,[x for x in results if x['test_group']==g]) for g in sorted({x['test_group'] for x in results})]);qa=dict(status='PASS',archive_sha256=sha(a.source),source_csvs=len(led),source_rows=sum(x['rows'] for x in led),all_array_hashes_matched=len(cl),segmentation_exclusions=len(reject),phase2_files=sum(x['phase']=='Phase 2' for x in led),phase2_test_groups=len({x['test_group'] for x in results}),phase2_pairs=sum(x['n'] for x in results),hold_reasons=dict(collections.Counter(x['reason'] for x in results if x['status']=='HOLD')),summary=s,environment={k:im.version(k) for k in ['numpy','scipy','pandas','numba']},python=platform.python_version(),archive69_sha256=sha(a.tool/'archive69.py'),solver_sha256=sha(a.tool/'solver.py'),source_reader_sha256=sha(a.h2a/'code/run_stanford.py'));(out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
