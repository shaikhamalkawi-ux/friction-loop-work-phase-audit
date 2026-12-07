#!/usr/bin/env python3
"""Matched, retrospective stored-polygon codec pilot; no physical-data guarantee.

Requires licensed local provider measurements. No measurements are downloaded,
uploaded or written to the output directory. All settings and failures are logged.
"""
from __future__ import annotations
import argparse, csv, gzip, hashlib, importlib.metadata, io, json, platform
import struct, sys, time, zipfile
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
from scipy.io import loadmat

VOLUME_SHA256 = '54a499b675a26ec57c8fa586b1e98668299394cf72ac9302b3bdee0b86c2205e'
FRACTIONS = [0.05 / (2**i) for i in range(13)]
METHODS = ['retention','zfp','sz3','zfp_extrema_repaired','sz3_extrema_repaired']
CONTRACT = dict(work='1/100', x_shape='1/20', f_shape='1/20', native_prefix='1/100',
                extrema='exact global minima/maxima and earliest indices; original pairs at these indices and zero')
def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
def fraction(q): return str(q.numerator)+'/'+str(q.denominator)
def integers(v):
    values = [float(x).as_integer_ratio() for x in v]
    d = max(q for p,q in values)
    return [p*(d//q) for p,q in values], d
def prepare(a):
    X, xd = integers(a[:,0]); F, fd = integers(a[:,1]); n=len(a)
    p=[0]
    for i in range(n):
        j=(i+1)%n; p.append(p[-1]+(X[j]-X[i])*(F[j]+F[i]))
    return X,xd,F,fd,p,2*xd*fd
def anchors(a):
    return np.unique([0, np.argmin(a[:,0]),np.argmax(a[:,0]),np.argmin(a[:,1]),np.argmax(a[:,1])]).astype('<u4')
def exact_metrics(a,b,prep):
    assert b.shape==a.shape and np.isfinite(b).all()
    X,xd,F,fd,P,pd=prep; Y,yd,G,gd,S,sd=prepare(b)
    d=max(pd,sd); dp=[u*(d//pd)-v*(d//sd) for u,v in zip(P,S)]
    W=abs(P[-1])*(d//pd); assert W>0
    work=Q(abs(dp[-1]),W); prefix=Q(max(map(abs,dp)),W)
    xe=max(abs(Q(u,xd)-Q(v,yd)) for u,v in zip(X,Y))/Q(max(X)-min(X),xd)
    fe=max(abs(Q(u,fd)-Q(v,gd)) for u,v in zip(F,G))/Q(max(F)-min(F),fd)
    ext=(a[anchors(a)].tobytes()==b[anchors(a)].tobytes()
         and np.array_equal(a.min(axis=0),b.min(axis=0))
         and np.array_equal(a.max(axis=0),b.max(axis=0))
         and np.array_equal(a.argmin(axis=0),b.argmin(axis=0))
         and np.array_equal(a.argmax(axis=0),b.argmax(axis=0)))
    passed=work<=Q(1,100) and prefix<=Q(1,100) and xe<=Q(1,20) and fe<=Q(1,20) and ext
    return dict(work_relative=fraction(work),prefix_relative=fraction(prefix),x_shape_relative=fraction(xe),
                f_shape_relative=fraction(fe),extrema_exact=ext,passed=passed)
def pack(a,meta,method,setting,data,idx=None):
    """Identical envelope and outer gzip-6 for every representation, including full.

    Decoder-required settings, shape, lengths, exact scalar, hashes and exact
    extrema-pair patches count in the measured compressed archive size.
    """
    mandatory=anchors(a); h=dict(meta,method=method,setting=setting,n=len(a),dtype='<f8',
        patch_count=len(mandatory),index_count=0 if idx is None else len(idx),
        stream_lengths=[len(v) for v in data],contract=CONTRACT)
    header=canonical(h)
    patch=mandatory.tobytes()+np.asarray(a[mandatory],dtype='<f8',order='C').tobytes()
    payload=struct.pack('<I',len(header))+header+patch
    if idx is not None: payload+=np.asarray(idx,dtype='<u4').tobytes()
    return gzip.compress(payload+b''.join(data),compresslevel=6,mtime=0)
def unpack(blob):
    raw=gzip.decompress(blob); hlen=struct.unpack('<I',raw[:4])[0]; h=json.loads(raw[4:4+hlen]); off=4+hlen
    k=h['patch_count']; ii=np.frombuffer(raw[off:off+4*k],dtype='<u4');off+=4*k
    patch=np.frombuffer(raw[off:off+16*k],dtype='<f8').reshape(k,2);off+=16*k
    k=h['index_count']; idx=None
    if k: idx=np.frombuffer(raw[off:off+4*k],dtype='<u4');off+=4*k
    data=[]
    for size in h['stream_lengths']:data.append(raw[off:off+size]);off+=size
    assert off==len(raw)
    n=h['n']; method=h['method']
    if method=='full': a=np.frombuffer(data[0],dtype='<f8').reshape(n,2).copy()
    elif method=='retention':
        pairs=np.frombuffer(data[0],dtype='<f8').reshape(k,2)
        a=np.column_stack([np.interp(np.arange(n),np.r_[idx,n],np.r_[pairs[:,j],pairs[0,j]]) for j in range(2)])
        a[idx]=pairs
    elif method.startswith('zfp'):
        import zfpy
        a=np.column_stack([zfpy.decompress_numpy(v) for v in data])
    elif method.startswith('sz3'):
        from pysz import sz
        a=np.column_stack([sz.decompress(np.frombuffer(v,dtype=np.uint8).copy(),np.float64,(n,))[0] for v in data])
    else: raise ValueError(method)
    a[ii]=patch
    if method.endswith('_extrema_repaired'):
        # Decode-only amendment: uses the already counted exact anchor patches,
        # not any unrecorded original values. All changes are rechecked exactly.
        positions=np.arange(n)
        for j in range(2):
            lo=float(patch[:,j].min()); hi=float(patch[:,j].max())
            if not lo<hi: raise ValueError('Nonpositive coordinate range')
            first_lo=int(ii[np.flatnonzero(patch[:,j]==lo)[0]])
            first_hi=int(ii[np.flatnonzero(patch[:,j]==hi)[0]])
            a[:,j]=np.clip(a[:,j],lo,hi)
            a[(positions<first_lo)&(a[:,j]<=lo),j]=np.nextafter(lo,hi)
            a[(positions<first_hi)&(a[:,j]>=hi),j]=np.nextafter(hi,lo)
            a[ii,j]=patch[:,j]
            if not (a[:,j].min()==lo and a[:,j].max()==hi
                    and a[:,j].argmin()==first_lo and a[:,j].argmax()==first_hi):
                raise ValueError('Extrema repair cannot preserve the declared earliest indices')
    return np.asarray(a,dtype='<f8',order='C')
def write_csv(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def run(args):
    import zfpy
    from pysz import sz,szConfig,szErrorBoundMode
    sys.path.insert(0,str(args.reference_tool.resolve()))
    import archive69
    manifest=list(csv.DictReader(args.manifest.open()))
    if len(manifest)!=31: raise ValueError('This pilot requires all 31 frozen admitted PoliTO records.')
    assert sha(args.volume.read_bytes())==VOLUME_SHA256,'Input volume SHA-256 mismatch'
    args.out.mkdir(parents=True,exist_ok=False)
    protocol=dict(status='AMENDED_AFTER_ANCHOR_ONLY_DIAGNOSTIC',records=31,groups=['AF10','AF19','AF36'],
        setting_grid=FRACTIONS,coordinate_handling='Both coordinates compressed as separate 1D binary64 streams',
        common_outer_codec='gzip level 6 mtime 0',contract=CONTRACT,
        selection='Minimum-byte admitted candidate per method, or identical full-envelope fallback',
        metric_arithmetic='Exact rational arithmetic on original and decoded binary64 values',
        raw_data_written=False,scope='Exploratory stored-record benchmark; no paper-baseline replacement')
    protocol['amendment']='Independent review required global extrema/earliest-index checks; then two explicitly named deterministic clipping/earliest-index repair wrappers were added after the anchor-only diagnostic. Same records, 13-setting grid and exact final fidelity checks; anchor-only rows retained as controls.'
    protocol['repair_rule']='clip each decoded coordinate to min/max in counted exact patches; before each earliest extremum, move a tied bound inward with nextafter; reapply patches; refuse any unresolved extremum/index mismatch; exactly recheck all task errors'
    (args.out/'PROTOCOL.json').write_bytes(canonical(protocol)+b'\n')
    rows=[]; selected=[]; started=time.time()
    with zipfile.ZipFile(args.volume) as z:
        for r in manifest:
            raw=z.read(r['member']); assert sha(raw)==r['source_sha256']
            a=np.asarray(loadmat(io.BytesIO(raw))['hyst'],dtype='<f8',order='C')
            assert sha(a.tobytes())==r['reference_sha256'] and a.shape==(571,2)
            prep=prepare(a); W=Q(prep[4][-1],prep[5]); assert W!=0
            meta=dict(format='56H2B-matched-codec-pilot-v1',record_id=r['record_id'],group=r['group'],
                reference_sha256=r['reference_sha256'],source_sha256=r['source_sha256'],reference_work=fraction(W),
                phase='native-row-index',closure='last-to-first',units='unchanged supplied coordinates',
                measured_rows='only losslessly stored native pairs',certificate='exact native-phase check')
            full=pack(a,meta,'full',None,[a.tobytes()]); assert unpack(full).tobytes()==a.tobytes()
            fullmetric=exact_metrics(a,unpack(full),prep); assert fullmetric['passed']
            candidates={method:[] for method in METHODS}
            rows.append(dict(record_id=r['record_id'],group=r['group'],method='full',setting='lossless',archive_bytes=len(full),
                stored_pairs=len(a),archive_sha256=sha(full),**fullmetric,error=''))
            # Original S20 selector and its stronger conservative exact admission stay unchanged.
            try:
                idx,selector=archive69.propose(a,'extended')
                original=archive69.exact(archive69.prepare(a),idx,'extended'); assert original['admitted']
                blob=pack(a,meta,'retention',selector,[a[idx].tobytes()],idx)
                quality=exact_metrics(a,unpack(blob),prep)
                row=dict(record_id=r['record_id'],group=r['group'],method='retention',setting=selector,
                    archive_bytes=len(blob),stored_pairs=len(idx),archive_sha256=sha(blob),**quality,error='')
                rows.append(row)
                if quality['passed']: candidates['retention'].append(row)
            except (ValueError,AssertionError,OverflowError,FloatingPointError,MemoryError) as e:
                rows.append(dict(record_id=r['record_id'],group=r['group'],method='retention',setting='proposal',archive_bytes='',
                    stored_pairs='',archive_sha256='',work_relative='',prefix_relative='',x_shape_relative='',f_shape_relative='',
                    extrema_exact=False,passed=False,error=type(e).__name__+': '+str(e)))
            for method in METHODS[1:]:
                for f in FRACTIONS:
                    try:
                        data=[]
                        for j in range(2):
                            v=np.ascontiguousarray(a[:,j]); tol=float(f*np.ptp(v))
                            if method.startswith('zfp'): data.append(zfpy.compress_numpy(v,tolerance=tol,write_header=True))
                            else:
                                c=szConfig();c.errorBoundMode=szErrorBoundMode.ABS;c.absErrorBound=tol
                                data.append(sz.compress(v,c)[0].tobytes())
                        blob=pack(a,meta,method,dict(range_fraction=f),data)
                        quality=exact_metrics(a,unpack(blob),prep)
                        row=dict(record_id=r['record_id'],group=r['group'],method=method,setting=repr(f),archive_bytes=len(blob),
                            stored_pairs=len(anchors(a)),archive_sha256=sha(blob),**quality,error='')
                        rows.append(row)
                        if quality['passed']:candidates[method].append(row)
                    except Exception as e:
                        rows.append(dict(record_id=r['record_id'],group=r['group'],method=method,setting=repr(f),archive_bytes='',
                            stored_pairs='',archive_sha256='',work_relative='',prefix_relative='',x_shape_relative='',f_shape_relative='',
                            extrema_exact=False,passed=False,error=type(e).__name__+': '+str(e)))
            for method,valid in candidates.items():
                best=min(valid,key=lambda row:(row['archive_bytes'],row['setting'])) if valid else None
                fallback=best is None or best['archive_bytes']>=len(full)
                selected.append(dict(record_id=r['record_id'],group=r['group'],method=method,full_bytes=len(full),
                    candidate_bytes=best['archive_bytes'] if best else '',selected_bytes=len(full) if fallback else best['archive_bytes'],
                    setting='full-fallback' if fallback else best['setting'],fallback=fallback,
                    admitted_candidates=len(valid),selected_pass=True))
            print(r['record_id'],'verified',flush=True)
    write_csv(args.out/'CANDIDATES.csv',rows);write_csv(args.out/'SELECTED.csv',selected)
    by=[]
    for group in ['ALL','AF10','AF19','AF36']:
        for method in METHODS:
            d=[r for r in selected if r['method']==method and (group=='ALL' or r['group']==group)]
            raw=sum(r['full_bytes'] for r in d);enc=sum(r['selected_bytes'] for r in d)
            by.append(dict(group=group,method=method,records=len(d),full_bytes=raw,selected_bytes=enc,
                pooled_savings_percent=100*(1-enc/raw),fallbacks=sum(r['fallback'] for r in d)))
    write_csv(args.out/'SUMMARY.csv',by)
    versions={p:importlib.metadata.version(p) for p in ['numpy','scipy','numba','zfpy','pysz']}
    qa=dict(status='PASS',records=len(manifest),candidates=len(rows),selected=len(selected),selected_pass=sum(r['selected_pass'] for r in selected),
        method_errors=sum(bool(r['error']) for r in rows),candidate_fidelity_rejections=sum(not r['passed'] and not r['error'] for r in rows),
        python=sys.version,platform=platform.platform(),versions=versions,elapsed_seconds=time.time()-started,
        source_manifest_sha256=sha(args.manifest.read_bytes()),volume_sha256=VOLUME_SHA256,
        reference_tool_sha256={p:sha((args.reference_tool/p).read_bytes()) for p in ['archive69.py','solver.py']},
        interpretation='31 dependent archived processed loops from three test groups; no prospective acquisition or physical guarantee; no QPET comparison',
        baseline_replaced=False)
    (args.out/'QA.json').write_text(json.dumps(qa,indent=2)+'\n')
    print(json.dumps(by,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--volume',type=Path,required=True)
    p.add_argument('--manifest',type=Path,default=Path(__file__).with_name('SOURCE_MANIFEST.csv'))
    p.add_argument('--reference-tool',type=Path,default=Path(__file__).resolve().parents[2]/'ep11-demo'/'archive-tool')
    p.add_argument('--out',type=Path,required=True)
    run(p.parse_args())
