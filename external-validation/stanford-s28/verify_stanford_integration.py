#!/usr/bin/env python3
'''Rebuild source registers, independently verify exact work and reaggregate E7/E8.
Public packaging adaptation: extracted shared-source reader identity and curated manifests.
No proposal optimizer rerun; no new selection, calibration, or source-byte claim.'''
import argparse,csv,hashlib,json,sys,zipfile
from pathlib import Path
from fractions import Fraction
from collections import defaultdict
import numpy as np

def need(b,s):
    if not b: raise ValueError(s)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
    with p.open(newline='',encoding='utf8') as f: return list(csv.DictReader(f))
def write(p,data):
    with p.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
def check_manifest(path):
    entries=path.joinpath('SHA256SUMS.txt').read_text().splitlines()
    for e in entries:
        h,n=e.split(maxsplit=1);need(sha(path/n.strip().lstrip('*'))==h,'manifest '+n)
    return len(entries)
def grid(a):
    r=[float(v).as_integer_ratio() for v in a];D=max(d for n,d in r)
    return [n*(D//d) for n,d in r],D
def work(xy):
    x,dx=grid(xy[:,0]); f,df=grid(xy[:,1]);L=len(x)
    z=[(x[(i+1)%L]-x[i])*(f[i]+f[(i+1)%L]) for i in range(L)]
    return Fraction(sum(z),2*dx*df),Fraction(z[-1],2*dx*df)
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--h2a',type=Path,required=True);p.add_argument('--e7',type=Path,required=True);p.add_argument('--e8',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    need(sha(a.source)=='01c8c53b05b5785e241a7e6a8bf539d033e638864ef184731c0cd0130300d2f8','source archive')
    need(sha(a.h2a/'code/run_stanford.py')=='a2ed355847071cf4b34831ccf4642d25f71f950a7b4b72349d01034eabfec860','loader identity')
    manifests={k:check_manifest(v) for k,v in [('shared_source_reader',a.h2a),('E7',a.e7),('E8',a.e8)]}
    sys.path.insert(0,str(a.h2a/'code'));import run_stanford as old
    led,cycles,cl,reject=old.load(a.source)
    for file,current,keys in [('source_ledger',led,['path','sha256','rows','phase','role','test_group']),('cycle_ledger',cl,['record','path','start','stop_exclusive','n','array_sha256','role']),('segmentation_exclusions',reject,['path','role','start','stop','reason'])]:
        for origin in [a.h2a/'results',a.e7]:
            previous=rows(origin/(file+'.csv'));need(len(previous)==len(current) and all(all(str(x[k])==y[k] for k in keys) for x,y in zip(current,previous)),file)
    oldr={r['record']:r for r in rows(a.e7/'stanford_h2b_results.csv')};long={r['record']:r for r in rows(a.e8/'results/long_cycles.csv')};allr=rows(a.e8/'results/all_phase2_results.csv');lookup={r['path']:r['sha256'] for r in led};cmap={c['record']:c for c in cycles if c['role']=='target'}
    need(len(allr)==len(oldr)==len(cmap)==377 and len(long)==11 and {r['record'] for r in allr}==set(oldr)==set(cmap),'coverage')
    need(set(long)=={k for k,r in oldr.items() if r['status']=='HOLD'},'hold population')
    audit=[];gr=defaultdict(list)
    for r in allr:
        key=r['record'];prior=oldr[key];c=cmap[key];xy=np.asarray(c['y'],dtype='<f8',order='C');L=len(xy)
        need(r==long.get(key,prior),'E7/E8 row merge')
        need(all(r[k]==prior[k] for k in ['record','source_path','source_sha256','array_sha256','n','work_num','work_den','start','stop_exclusive']),'identity change')
        need(r['source_path']==c['path'] and lookup[c['path']]==r['source_sha256'] and hashlib.sha256(xy.tobytes()).hexdigest()==r['array_sha256'] and int(r['n'])==L,'source match')
        need(r['status']=='REDUCED' and r['extrema']=='True' and 3<=int(r['k'])<L<=50000 and int(r['issued_bytes_with_receipt'])<int(r['full_bytes_with_receipt']) and 0<=float(r['actual_prefix_pct'])<=float(r['prefix_pct'])<=1 and max(float(r['x_pct']),float(r['f_pct']))<=5,'retained ledger checks')
        W,closing=work(xy);need(W==Fraction(int(r['work_num']),int(r['work_den'])) and W!=0,'independent exact work')
        audit.append(dict(record=key,source_sha256=r['source_sha256'],array_sha256=r['array_sha256'],n=L,exact_work_match=True,closing_edge_pct=100*float(abs(closing/W))))
        gr[r['test_group']].append(r)
    def aggregate(group,rs):
        full=sum(int(r['full_bytes_with_receipt']) for r in rs);issued=sum(int(r['issued_bytes_with_receipt']) for r in rs)
        return dict(group=group,cycles=len(rs),reduced=len(rs),full=0,native_pairs=sum(int(r['n']) for r in rs),retained_pairs=sum(int(r['k']) for r in rs),full_bytes=full,issued_bytes=issued,saving_pct=100*(1-issued/full),max_conservative_prefix_pct=max(float(r['prefix_pct']) for r in rs),max_actual_prefix_pct=max(float(r['actual_prefix_pct']) for r in rs),max_x_pct=max(float(r['x_pct']) for r in rs),max_f_pct=max(float(r['f_pct']) for r in rs))
    s=[aggregate('All Phase 2 (E7 plus E8 research cap)',allr),aggregate('E8 11 long cycles',list(long.values()))]+[aggregate(m,[r for r in allr if r['material']==m]) for m in sorted({r['material'] for r in allr})]
    expected=rows(a.e8/'results/summary.csv');need(len(s)==len(expected) and all(all(str(x[k])==y[k] for k in x) for x,y in zip(s,expected)),'all summary fields match')
    gs=[aggregate(g,gr[g]) for g in sorted(gr)];need(len(gs)==54,'group count');need(all(g['saving_pct']>0 for g in gs),'group saving')
    clp=[r['closing_edge_pct'] for r in audit]
    out=dict(status='PASS',source_csvs=len(led),source_rows=sum(x['rows'] for x in led),registered_cycles=len(cl),segmentation_exclusions=len(reject),phase2_cycles=len(allr),phase2_source_files=len({r['source_path'] for r in allr}),phase2_groups=len(gs),source_array_and_exact_work_matches=len(audit),unchanged_e7_rows=366,new_e8_rows=11,matched_summary_fields=sum(len(r) for r in s),manifests=manifests,min_native_pairs=min(int(r['n']) for r in allr),max_native_pairs=max(int(r['n']) for r in allr),group_saving_range=[min(r['saving_pct'] for r in gs),max(r['saving_pct'] for r in gs)],group_saving_median=float(np.median([r['saving_pct'] for r in gs])),closing_edge_pct_median=float(np.median(clp)),closing_edge_pct_max=max(clp),scope='Independent dyadic work and ledger reaggregation. Exact archive admissions and proposal search are the E7/E8 verified results, not rerun here.')
    write(a.out/'source_work_and_closure.csv',audit);write(a.out/'test_group_summary.csv',gs);write(a.out/'summary.csv',s);(a.out/'QA.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
