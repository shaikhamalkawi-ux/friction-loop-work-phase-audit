#!/usr/bin/env python3
"""Independent read-only source/registration/ledger audit, without proposal reruns.

Does not import the study registration, runner, verifier, or S20 archive code.
Portable CLI: prints an audit receipt by default. Optional report output must be new.
The independent selection and arithmetic checks are unchanged.
"""
from pathlib import Path
import argparse
from collections import Counter
from fractions import Fraction
from statistics import median
import csv
import hashlib
import json
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--study', type=Path, default=Path(__file__).parent)
parser.add_argument('--source-dir', type=Path, required=True)
parser.add_argument('--tool-dir', type=Path, required=True)
parser.add_argument('--write-report', type=Path)
args = parser.parse_args()
STUDY = args.study.resolve()
SOURCE = args.source_dir.resolve()
TOOL = args.tool_dir.resolve()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_csv(path):
    with path.open(newline='', encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))

def canon(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')

def frac(pair):
    return Fraction(int(pair[0]),int(pair[1]))

protocol = json.loads((STUDY/'PROTOCOL.json').read_text())
summary = json.loads((STUDY/'results/SUMMARY.json').read_text())
members = read_csv(STUDY/'WINDOW_REGISTER.csv')
specimens = read_csv(STUDY/'SPECIMEN_REGISTER.csv')
exclusions = read_csv(STUDY/'EXCLUSIONS.csv')
rows = [json.loads(line) for line in (STUDY/'results/RESULTS.jsonl').read_text().splitlines()]
csvrows = read_csv(STUDY/'results/RESULTS.csv')
assert sha(STUDY/'PROTOCOL.json') == summary['protocol_sha256'] == 'c3898366959a0441a204e81b1e08cf6bbf1632002bf735c51fd7af24f1317204'
assert sha(STUDY/'results/RESULTS.jsonl') == summary['result_ledger_sha256']
assert sha(STUDY/'register_ucsd.py') == protocol['registration_script_sha256']
for name, expected in protocol['register_sha256'].items():
    assert sha(STUDY/name) == expected
for name, expected in protocol['method']['tool_sha256'].items():
    assert sha(TOOL/name) == expected
assert len(members)==len(rows)==len(csvrows)==178
assert len(specimens)==18
assert len({m['record_id'] for m in members})==178
assert [r['record_id'] for r in rows] == [m['record_id'] for m in members] == [r['record_id'] for r in csvrows]
assert Counter(s['specimen_type'] for s in specimens)=={'BB':4,'CNS':10,'GP':4}
whole = [e for e in exclusions if e['scope']=='whole-file']
assert len(whole)==37
assert Counter(e['reason'] for e in whole)=={
    'stress-strain target; no force-displacement conversion':32,
    'single ramp r=0; no paired-ramp window':5}
assert Counter(e['scope'] for e in exclusions)=={'whole-file':37,'startup-rows':18,'terminal-rows':18}
source_paths=sorted((SOURCE/'experimental/data').glob('*/*/*.csv'))
assert len(source_paths)==55
assert set(p.relative_to(SOURCE).as_posix() for p in source_paths)==set(s['file'] for s in specimens)|set(e['file'] for e in whole)
arrays={}
expected_ids=[]
unique_rows=0
overlapping_rows=0
for path in source_paths:
    rel=path.relative_to(SOURCE).as_posix()
    rawrows=read_csv(path)
    columns=list(rawrows[0])
    data=np.asarray([[float(row[key]) for key in columns] for row in rawrows],dtype='<f8')
    assert np.isfinite(data).all()
    ramp=data[:,columns.index('r')]
    assert np.equal(ramp,np.floor(ramp)).all() and min(ramp)>=0
    starts=np.r_[0,np.flatnonzero(ramp[1:]!=ramp[:-1])+1]
    assert np.array_equal(ramp[starts],np.arange(len(starts)))
    kind=path.parts[-3]
    if kind not in {'BB','CNS','GP'} or len(starts)==1:
        erows=[e for e in whole if e['file']==rel]
        assert len(erows)==1
        e=erows[0]
        assert e['source_sha256']==sha(path)
        assert int(e['row_begin_0'])==0 and int(e['row_end_0'])==len(data)-1 and int(e['rows'])==len(data)
        continue
    srows=[s for s in specimens if s['file']==rel]
    assert len(srows)==1
    s=srows[0]
    assert s['source_sha256']==sha(path) and int(s['native_rows'])==len(data)
    assert int(s['last_ramp'])==len(starts)-1
    windows=[m for m in members if m['file']==rel]
    expected_first=list(range(1,len(starts)-2,2))
    assert [int(m['ramp_first']) for m in windows]==expected_first
    assert len(windows)==int(s['windows'])
    prior_end=None
    for m in windows:
        first=int(m['ramp_first']);begin=int(m['row_begin_0']);end=int(m['row_end_0'])
        assert int(m['ramp_second'])==first+1 and int(m['boundary_ramp'])==first+2
        assert begin==starts[first] and end==starts[first+2]
        assert int(m['csv_line_begin_1'])==begin+2 and int(m['csv_line_end_1'])==end+2
        assert int(m['n'])==end-begin+1
        if prior_end is not None:
            assert begin==prior_end
            overlapping_rows+=1
        prior_end=end
        a=np.asarray(data[begin:end+1,[columns.index(m['x_column']),columns.index(m['f_column'])]],dtype='<f8',order='C')
        assert hashlib.sha256(a.tobytes()).hexdigest()==m['reference_sha256']
        assert m['source_sha256']==s['source_sha256']
        arrays[m['record_id']]=a
        expected_ids.append(m['record_id'])
    begin=int(windows[0]['row_begin_0']);end=int(windows[-1]['row_end_0'])
    assert int(s['selected_unique_rows'])==end-begin+1
    unique_rows+=end-begin+1
    e0=[e for e in exclusions if e['file']==rel and e['scope']=='startup-rows'][0]
    e1=[e for e in exclusions if e['file']==rel and e['scope']=='terminal-rows'][0]
    assert int(e0['row_begin_0'])==0 and int(e0['row_end_0'])==begin-1 and int(e0['rows'])==begin
    assert int(e1['row_begin_0'])==end+1 and int(e1['row_end_0'])==len(data)-1 and int(e1['rows'])==len(data)-end-1
assert expected_ids==[m['record_id'] for m in members]
assert sum(int(m['n']) for m in members)==262809
assert unique_rows==262649 and overlapping_rows==160
assert min(int(m['n']) for m in members)==140 and max(int(m['n']) for m in members)==14396

closures=[]
gapsx=[]
gapsf=[]
closedcount=0
maximums={key:Fraction(0) for key in ('x','f','prefix','actual_prefix','terminal')}
for m,r,c in zip(members,rows,csvrows):
    assert r['status']==c['status']=='EXACT_CONTRACT_RECOMPUTED'
    h=r['header'];stats=r['stats'];q=h['metrics'];idx=r['retained_indices'];receipt=r['receipt'];d=r['diagnostics']
    n=int(m['n']);k=len(idx)
    assert n==r['registered_n']==h['n']==stats['n']==int(c['n'])
    assert k==h['k']==stats['k']==int(c['k'])
    assert idx[0]==0 and all(i<j for i,j in zip(idx,idx[1:])) and idx[-1]<n
    assert h['implicit_indices']==(k==n)
    assert h['profile']=='extended' and h['policy']=='reference' and h['eps']=='1/100' and h['tau']=='1/20'
    assert h['target']=='closed-native-polygon-trapezoidal-work' and h['phase']=='native-index' and h['closure']=='cyclic-closing-edge'
    assert h['context']['x_unit']=='inch' and h['context']['f_unit']=='kip'
    assert h['context']['record_id']==m['record_id']
    for key in ('source_sha256','reference_sha256'):
        assert r[key]==h[key]==receipt[key]==m[key]
    assert hashlib.sha256(canon(h['context'])).hexdigest()==receipt['context_sha256']
    assert receipt['format']=='FLA-research-3-unsigned-receipt' and receipt['status']==r['status']
    assert len(canon(receipt))+1==stats['receipt_bytes']==r['full_receipt_bytes']==419
    assert receipt['archive_sha256']==r['archive_sha256']
    assert stats['full_bytes']==r['full_archive_bytes']
    assert stats['archive_bytes']+stats['receipt_bytes']==int(c['archive_plus_receipt_bytes'])
    assert r['full_archive_bytes']+r['full_receipt_bytes']==int(c['full_archive_plus_receipt_bytes'])
    assert int(c['archive_plus_receipt_bytes'])<=int(c['full_archive_plus_receipt_bytes'])
    assert c['proposal']==stats['proposal'] and c['fallback']==stats['fallback']
    assert stats['proposal']==('dense-extended' if n<=3000 else 'bounded-edge-extended-proposal')
    if k==n:
        assert idx==list(range(n)) and stats['fallback']=='full-smaller-or-equal'
        assert stats['candidate_bytes']>=stats['full_bytes']
        assert r['archive_sha256']==r['full_archive_sha256'] and stats['archive_bytes']==r['full_archive_bytes']
    else:
        assert stats['fallback']=='reduced-smaller' and stats['archive_bytes']==stats['candidate_bytes']<stats['full_bytes']
    a=arrays[m['record_id']]
    # Independent exact original and retained polygon integration on a common dyadic grid.
    partsx=[float(v).as_integer_ratio() for v in a[:,0]]
    partsf=[float(v).as_integer_ratio() for v in a[:,1]]
    dx=max(b for _,b in partsx);df=max(b for _,b in partsf)
    X=[p*(dx//b) for p,b in partsx];F=[p*(df//b) for p,b in partsf]
    den=2*dx*df
    W=sum((X[(i+1)%n]-X[i])*(F[(i+1)%n]+F[i]) for i in range(n))
    Wr=sum((X[j]-X[i])*(F[j]+F[i]) for i,j in zip(idx,idx[1:]+[0]))
    assert W!=0 and W==int(q.get('reference_work',q['w'])) and Wr==int(q['w']) and den==int(q['den'])
    mandatory={0,X.index(min(X)),X.index(max(X)),F.index(min(F)),F.index(max(F))}
    assert mandatory.issubset(idx) and q['extrema'] is True
    B=int(q['b'])
    assert 0<=abs(W-Wr)<=B and 100*B<=abs(W)
    for key in ('x','f','prefix','actual_prefix'):
        z=frac(q[key]);assert z>=0
        assert z<=Fraction(1,20) if key in ('x','f') else z<=Fraction(1,100)
        maximums[key]=max(maximums[key],z)
    assert frac(q['actual_prefix'])<=frac(q['prefix'])
    assert Fraction(B,abs(W))<=frac(q['prefix'])
    err=Fraction(abs(W-Wr),abs(W))
    assert err==frac(r['exact_terminal_relative_error']) and float(err)==r['terminal_relative_error']==float(c['terminal_relative_error'])
    maximums['terminal']=max(maximums['terminal'],err)
    if k==n:
        assert B==0 and all(frac(q[key])==0 for key in ('x','f','prefix','actual_prefix'))
    closing=Fraction((X[0]-X[-1])*(F[0]+F[-1]),den)
    work=Fraction(W,den)
    gapx=Fraction(X[-1]-X[0],dx);gapf=Fraction(F[-1]-F[0],df)
    assert frac(d['exact_original_closed_work'])==work
    assert frac(d['exact_closing_edge_work'])==closing
    assert frac(d['exact_open_path_work'])==work-closing
    assert frac(d['closing_abs_over_abs_closed_work'])==abs(closing/work)
    assert frac(d['endpoint_displacement_gap'])==gapx and frac(d['endpoint_force_gap'])==gapf
    assert frac(d['endpoint_displacement_gap_over_range'])==Fraction(abs(X[-1]-X[0]),max(X)-min(X))
    assert frac(d['endpoint_force_gap_over_range'])==Fraction(abs(F[-1]-F[0]),max(F)-min(F))
    assert d['exactly_returns_in_both_coordinates']==(gapx==gapf==0)
    closures.append(abs(closing/work));gapsx.append(abs(gapx));gapsf.append(abs(gapf));closedcount+=int(gapx==gapf==0)

def total(group):
    actual=sum(r['stats']['archive_bytes']+r['stats']['receipt_bytes'] for r in group)
    full=sum(r['full_archive_bytes']+r['full_receipt_bytes'] for r in group)
    return dict(windows=len(group),issued=len(group),failed=0,
        reduced=sum(r['stats']['k']<r['stats']['n'] for r in group),
        full_retention=sum(r['stats']['k']==r['stats']['n'] for r in group),
        input_pairs=sum(r['stats']['n'] for r in group),retained_pairs=sum(r['stats']['k'] for r in group),
        archive_plus_receipt_bytes=actual,full_archive_plus_receipt_bytes=full,
        byte_saving_fraction=1-actual/full,
        proposal_counts=dict(Counter(r['stats']['proposal'] for r in group)),
        fallback_counts=dict(Counter(r['stats']['fallback'] for r in group)))

assert total(rows)==summary['total']
for kind in ('BB','CNS','GP'):
    assert total([r for r in rows if r['specimen_type']==kind])==summary['by_type'][kind]
assert all(r['specimen_type']=='BB' for r in rows if r['stats']['k']==r['stats']['n'])
cd=summary['closure_diagnostics']
assert cd['exactly_closed_windows']==closedcount==0
assert cd['maximum_absolute_displacement_gap_inches']==float(max(gapsx))
assert cd['maximum_absolute_force_gap_kips']==float(max(gapsf))
assert cd['maximum_closing_abs_over_abs_closed_work']==float(max(closures))
assert cd['median_closing_abs_over_abs_closed_work']==median(float(z) for z in closures)
for short,long in [('x','coordinate_x_over_range'),('f','coordinate_force_over_range'),('prefix','conservative_prefix_over_abs_work'),('actual_prefix','actual_prefix_over_abs_work'),('terminal','terminal_work_over_abs_work')]:
    assert float(maximums[short])==summary['maximum_admitted_errors'][long]

report=dict(status='PASS_WITH_DECLARED_SCOPE',independent_audit='Separate AI workstream; not external human validation',
    method='Independent original-source metadata and exact original/retained polygon calculations, ledger inequalities and reaggregation; no scientific proposal reruns or production-code imports',
    protocol_sha256=sha(STUDY/'PROTOCOL.json'),result_ledger_sha256=sha(STUDY/'results/RESULTS.jsonl'),
    source_files=55,included_specimens=18,whole_file_exclusions=37,stress_strain_exclusions=32,monotonic_exclusions=5,
    included_windows=178,selected_rows=262809,unique_selected_rows=262649,shared_boundary_rows=160,
    minimum_window_n=140,maximum_window_n=14396,
    total=summary['total'],by_type=summary['by_type'],closure_diagnostics=summary['closure_diagnostics'],
    maximum_admitted_errors=summary['maximum_admitted_errors'],
    closure_counts_above_ratio={str(t):sum(z>t for z in closures) for t in (Fraction(1,20),Fraction(1),Fraction(10))},
    limitations=['No newly conducted laboratory experiment or independent physical curvature calibration.',
        '178 windows are dependent within 18 specimens; adjacent windows share a source boundary row.',
        'Every window has a nonzero endpoint gap in at least one coordinate; numerical closing-edge work is not measured cycle dissipation.',
        'Public ledger excludes coordinate arrays; reproducibility requires the pinned provider data.',
        'Unsigned receipts bind bytes and declared context, not physical authenticity.',
        'Byte accounting includes archive headers, retained pairs/indices and receipts, excludes common software and acquisition CSV/ZIP packaging.'])
if args.write_report:
    with args.write_report.open('x') as stream:
        stream.write(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
