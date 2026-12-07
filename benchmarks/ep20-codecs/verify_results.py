#!/usr/bin/env python3
"""Verify saved exact candidate predicates, selection, and pooled arithmetic."""
import csv,json
from fractions import Fraction as Q
from pathlib import Path
p=Path(__file__).with_name('results')
rows=list(csv.DictReader((p/'CANDIDATES.csv').open()))
selected=list(csv.DictReader((p/'SELECTED.csv').open()))
def need(c,s):
 if not c:raise ValueError(s)
need(len(rows)==1674 and len(selected)==155,'coverage mismatch')
for r in rows:
 if r['error']:continue
 good=(Q(r['work_relative'])<=Q(1,100) and Q(r['prefix_relative'])<=Q(1,100)
       and Q(r['x_shape_relative'])<=Q(1,20) and Q(r['f_shape_relative'])<=Q(1,20)
       and r['extrema_exact']=='True')
 need(good==(r['passed']=='True'),'wrong saved predicate')
for r in selected:
 pool=[q for q in rows if q['record_id']==r['record_id'] and q['method'] in ('full',r['method']) and q['passed']=='True']
 need(int(r['selected_bytes'])==min(int(q['archive_bytes']) for q in pool),'selection mismatch')
 need(int(r['selected_bytes'])<=int(r['full_bytes']),'size fallback failed')
for r in csv.DictReader((p/'SUMMARY.csv').open()):
 sub=[q for q in selected if q['method']==r['method'] and (r['group']=='ALL' or q['group']==r['group'])]
 need(len(sub)==int(r['records']),'group coverage mismatch')
 need(sum(int(q['selected_bytes']) for q in sub)==int(r['selected_bytes']),'pooled-byte mismatch')
 need(sum(int(q['full_bytes']) for q in sub)==int(r['full_bytes']),'baseline-byte mismatch')
print(json.dumps(dict(status='PASS',candidates=len(rows),selected=len(selected),scope='Derived-ledger verification; run_benchmark.py replays measurements and codecs'),indent=2))
