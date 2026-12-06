"""Verify released hashes and displayed-precision agreement with saved reaggregated values. Not raw replay."""
from pathlib import Path
from decimal import Decimal
import csv, hashlib, json
root=Path(__file__).resolve().parent
for line in (root/'SHA256SUMS.txt').read_text().splitlines():
    h,n=line.split('  ',1); p=root/n
    assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==h,n
actual={}
for fn,field,n,eps in [('MAIN_TABLE_CELLS.csv','computed',147,'1e-9'),('SUPPLEMENT_CELL_AUDIT.csv','recomputed',799,'1e-12')]:
    rows=list(csv.DictReader((root/fn).open())); assert len(rows)==n
    for row in rows:
        p=row['printed']; a=row[field]
        if p=='--': assert a=='',row
        else:
            v=Decimal(p.replace(',','')); d=Decimal(a)
            tol=Decimal(0) if v.as_tuple().exponent>=0 else Decimal('0.5')*Decimal(10)**v.as_tuple().exponent
            assert abs(d-v)<=tol+(Decimal(eps) if tol else 0),row
        assert row['status']=='PASS',row
    actual[fn]=len(rows)
print(json.dumps({'status':'PASS','displayed_values_and_components':sum(actual.values()),'counts':actual,'scope':'Released-value precision agreement and integrity only; no raw replay or proof of empirical validity.'},indent=2))
