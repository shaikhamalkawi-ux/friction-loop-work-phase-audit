from pathlib import Path
import argparse,csv,hashlib,math,json
root=Path(__file__).resolve().parent
for line in (root/'SHA256SUMS.txt').read_text().splitlines():
    sha,path=line.split('  ',1); assert hashlib.sha256((root/path).read_bytes()).hexdigest()==sha,path
print('Package integrity PASS')
p=argparse.ArgumentParser();p.add_argument('--results',type=Path);a=p.parse_args()
if a.results:
    ex=list(csv.DictReader((root/'expected/record_results.csv').open())); got=list(csv.DictReader((a.results/'record_results.csv').open())); assert len(ex)==len(got)==1
    for key,val in ex[0].items():
        other=got[0][key]
        if key in ('file','sha256','md5','provenance') or key.endswith('_gzip') or key in ('bytes','force_samples','position_samples','excluded_force_samples','force_raster','position_raster','complete_cells','merged_knots'):
            assert other==val,(key,val,other)
        elif val:
            assert math.isclose(float(other),float(val),rel_tol=1e-8,abs_tol=1e-12),(key,val,other)
        else: assert not other,key
    v=json.loads((a.results/'independent_verification.json').read_text()); assert v['records']==1 and v['cells']==21623 and all(c['status']=='PASS' for c in v['checks'])
    s=json.loads((a.results/'summary.json').read_text()); assert s['records']==1 and s['excluded']==0 and len(s['exact_controls'])==8 and s['queries']==8
    print('S29 expected results and independent check PASS')
