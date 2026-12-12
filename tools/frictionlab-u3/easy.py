"""Beginner wrapper for the unchanged S20 archive engine.
Complete native records only. Numerical closed-polygon contract, not metrology.
"""
import csv, hashlib, io, json, math, platform, re, sys, zipfile
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
import archive69 as a69

BACKEND_SHA = {'archive69.py':'3048f696c58d93f53fd7f82ee9b460e98e08599874ce26bda06f20aa45761112', 'solver.py':'3eed9ce68198ed6e44749ed259a7ee6072f737956ff7bb80320e9ecb87c5c84a'}
MAX_EASY_N = 40000

def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(obj): return json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2).encode('utf8')+b'\n'
def require(v,s):
    if not v: raise ValueError(s)
def fraction_pair(x): return [str(x.numerator),str(x.denominator)]
def pct(x): return float(100*x)
def as_fraction(v): return Q(int(v[0]),int(v[1]))
def fmtq(q):
    try: return f'{float(q):.7g}'
    except OverflowError: return 'outside display range; see exact fraction in JSON'

def check_backend():
    root=Path(a69.__file__).resolve().parent
    for filename,digest in BACKEND_SHA.items():
        require(sha((root/filename).read_bytes())==digest,'S20 engine identity mismatch; do not issue a certificate.')

def demo_csv():
    # Constructed dense polygon with 600 native rows; no new measured experiment.
    # A parallelogram, sampled in original cyclic order without an extra closure row.
    vertices=np.array([[0.,0.],[3.,2.],[3.,5.],[0.,3.]])
    rows=np.vstack([vertices[i]+np.arange(150)[:,None]*(vertices[(i+1)%4]-vertices[i])/150 for i in range(4)])
    s=io.StringIO();np.savetxt(s,rows,delimiter=',',header='x,f',comments='',fmt='%.17g');return s.getvalue().encode('ascii')

def load_record(raw):
    require(isinstance(raw,bytes) and 0<len(raw)<=a69.MAX_CSV,'Upload one nonempty CSV of at most 16 MB.')
    try: reader=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
    except UnicodeError as e: raise ValueError('Save the CSV in UTF-8.') from e
    require(next(reader,None)==['x','f'],'Use exactly two columns with header x,f. Export one complete loop in native acquisition order.')
    rows=[]
    for rowno,row in enumerate(reader,start=2):
        require(len(row)==2,f'CSV row {rowno}: expected exactly two values.')
        require(len(rows)<MAX_EASY_N,f'Maximum {MAX_EASY_N} native rows per file.')
        require(all(v.strip() for v in row),f'CSV row {rowno}: missing coordinate or force. This route requires a complete record; do not interpolate or guess missing measurements.')
        try: xy=[float(v) for v in row]
        except (ValueError,OverflowError) as e: raise ValueError(f'CSV row {rowno}: expected finite decimal numbers.') from e
        require(all(math.isfinite(v) for v in xy),f'CSV row {rowno}: nonfinite number.')
        rows.append(xy)
    require(len(rows)>=3,'At least three native rows are required.')
    return a69.validate_input(rows)

def analyze(raw,record_id,x_unit,f_unit,confirmed,*,demo=False):
    """Return report, archive, unsigned receipt, selected native coordinates; fail closed."""
    check_backend()
    require(confirmed is True,'Confirm the original native row order and the numerical last-to-first closing edge.')
    record_id,x_unit,f_unit=[v.strip() for v in (record_id,x_unit,f_unit)]
    ctx=a69.validate_context(dict(record_id=record_id,x_unit=x_unit,f_unit=f_unit,
        comparison_basis='complete native-index recorded closed polygon',force_zero='as supplied; no zero adjustment',orientation='original row order; numerical last-to-first closing edge'))
    data=load_record(raw);src=sha(raw)
    # Check whether relative profile is defined. Do not manufacture a zero-work certificate.
    p=a69.prepare(data)
    X,F,xr,fr,cp,den,mandatory=p
    fullwork=Q(cp[-1],den);closing=Q((X[0]-X[-2])*(F[0]+F[-2]),den)
    # S20 extended reference profile: fixed limits and policy, no radius or optimization tuning.
    blob,receipt,stats=a69.issue(data,'extended','reference',src,ctx)
    h,idx,verified=a69.verify(data,blob,'extended','reference',src,ctx)
    require(receipt==verified,'Receipt verification mismatch.')
    q=a69.exact(p,idx,'extended')
    require(q['admitted'] and q['extrema'],'Exact extended profile not admitted.')
    receipt_bytes=a69.canonical(receipt)+b'\n'
    full=a69.pack(data,np.arange(len(data)),p,'extended','reference',src,ctx)
    hf,_,rf=a69.verify(data,full,'extended','reference',src,ctx)
    full_receipt=a69.canonical(rf)+b'\n'
    fullbytes=len(full)+len(full_receipt);selectedbytes=len(blob)+len(receipt_bytes)
    require(selectedbytes<=fullbytes,'Combined archive and receipt larger than full comparison envelope.')
    n,k=len(data),len(idx)
    decision='VERIFIED_REDUCED_COPY' if k<n else 'KEEP_FULL_VERIFIED_RECORD'
    W=Q(q['W'],q['den']);Wr=Q(q['Wr'],q['den']);B=Q(q['B'],abs(q['W']))
    report=dict(status=decision, demo=demo, record_id=record_id, context=ctx,
        contract={'profile':'extended','policy':'reference','work_bound_percent':1,'conservative_prefix_bound_percent':1,'coordinate_range_error_percent':5,'earliest_global_extrema':'required','initial_index':'required','phase':'native index; no time conversion','closure':'numerical last-to-first edge; does not establish a physically closed cycle'},
        original_csv_sha256=src, parsed_binary64_sha256=sha(data.tobytes()), archive_sha256=sha(blob),
        original_pairs=n, retained_pairs=k, retained_fraction=k/n,
        full_archive_plus_receipt_bytes=fullbytes, selected_archive_plus_receipt_bytes=selectedbytes,
        byte_saving_percent=100*(fullbytes-selectedbytes)/fullbytes, fallback=stats['fallback'],proposal=stats['proposal'],
        exact_original_work=fraction_pair(W), exact_reduced_polygon_work=fraction_pair(Wr), work_units=f'{f_unit}*{x_unit}',
        terminal_relative_error_percent=pct(abs(W-Wr)/abs(W)), conservative_terminal_bound_percent=pct(B),
        conservative_prefix_bound_percent=pct(q['prefix']),actual_native_prefix_error_percent=pct(q['actual']),
        displacement_range_error_percent=pct(q['x']),force_range_error_percent=pct(q['f']),earliest_extrema_preserved=bool(q['extrema']),
        exact_metrics=h['metrics'], closure_diagnostics={'exact_closing_edge_work':fraction_pair(closing),'closing_abs_over_abs_closed_work_percent':pct(abs(closing/W)),
          'endpoints_identical':bool(X[0]==X[-2] and F[0]==F[-2]),'endpoint_x_gap_percent_of_range':pct(Q(abs(X[0]-X[-2]),xr)), 'endpoint_f_gap_percent_of_range':pct(Q(abs(F[0]-F[-2]),fr))},
        evidence='S20 issued and separately reverified against the same supplied binary64 full record; unsigned receipt; no independent physical calibration',
        limits=['No physical energy or calibration certificate.','No prospective acquisition-saving claim.','This is a verified access copy. Keep the original if required by retention policy.','Exact reference work is stored metadata from the known full record; it is not inferred from missing forces.','Byte saving compares compressed S20 archive plus its receipt, not raw CSV and not the total storage if the original is also retained.','Display interpolation is not a measurement.','Input decimals are parsed as IEEE binary64; exact verification refers to those parsed coordinates.'],
        backend_sha256=BACKEND_SHA)
    return report,blob,receipt_bytes,data,idx

def report_text(r):
    if r.get('status') not in ('VERIFIED_REDUCED_COPY','KEEP_FULL_VERIFIED_RECORD'):
        return 'NO CERTIFICATE ISSUED. '+r.get('reason','')+'\nKeep the supplied original.\n'
    w=as_fraction(r['exact_original_work']);wr=as_fraction(r['exact_reduced_polygon_work']);
    title='Use the verified smaller access copy' if r['status']=='VERIFIED_REDUCED_COPY' else 'Keep the full record: no smaller verified copy selected'
    return f"""{title}
{'SYNTHETIC TRAINING EXAMPLE' if r['demo'] else 'USER-SUPPLIED RECORD'}

Original -> retained: {r['original_pairs']} -> {r['retained_pairs']} native pairs
Same-format archive + receipt: {r['full_archive_plus_receipt_bytes']:,} -> {r['selected_archive_plus_receipt_bytes']:,} bytes ({r['byte_saving_percent']:.2f}% saving)
Signed original polygon work: {fmtq(w)} {r['work_units']}
Signed reduced polygon work: {fmtq(wr)} {r['work_units']}
Terminal work bound: {r['conservative_terminal_bound_percent']:.5g}% (limit 1%)
Conservative cumulative work bound: {r['conservative_prefix_bound_percent']:.5g}% (limit 1%)
Displacement / force range errors: {r['displacement_range_error_percent']:.5g}% / {r['force_range_error_percent']:.5g}% (limit 5% each)
Earliest extrema and first native row: retained
Closing edge |work| / |closed work|: {r['closure_diagnostics']['closing_abs_over_abs_closed_work_percent']:.5g}%

Decision is numerical, not a measurement-accuracy or physical dissipation guarantee.
The record is closed numerically by joining its last point to its first. Check this matches the intended engineering question.
Keep the original as required by laboratory policy. The JSON contains exact fractions and the receipt is unsigned.
"""

def make_package(raw,record_id,x_unit,f_unit,confirmed,destination,*,demo=False,plot=True):
    """Produce one ZIP, including reasons for a refusal, never overwrite user input."""
    path=Path(destination)
    require(not path.exists(),'Choose a new output filename; no overwriting.')
    try:
        r,b,receipt,data,idx=analyze(raw,record_id,x_unit,f_unit,confirmed,demo=demo)
    except (ValueError,TypeError,OverflowError,AssertionError,MemoryError,FloatingPointError,ZeroDivisionError,UnicodeError,csv.Error) as e:
        r={'status':'NO_CERTIFICATE_ISSUED','reason':str(e),'original_csv_sha256':sha(raw),'demo':demo,'action':'Keep original; correct input or use a different validated analysis.'}
        with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
            z.writestr('decision.txt',report_text(r));z.writestr('report.json',canonical(r))
        return r
    out=io.StringIO();wr=csv.writer(out,lineterminator='\n');wr.writerow(['native_index_0_based','x','f']);wr.writerows((int(i),format(data[i,0],'.17g'),format(data[i,1],'.17g')) for i in idx)
    # Two panels: path in original order and the retained exact original points. Display only.
    picture=None
    if plot:
        try:
            import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
            fig,axs=plt.subplots(1,2,figsize=(11,4.6),layout='constrained')
            ids=np.r_[np.arange(len(data)),0];kept=np.r_[idx,0]
            for ax in axs:
                ax.plot(data[ids,0],data[ids,1],color='#8899aa',lw=1.1,label='Original polygon');ax.set_xlabel(f'Displacement ({x_unit})');ax.set_ylabel(f'Force ({f_unit})');ax.grid(alpha=.22)
            axs[0].set_title(f'Original: {len(data)} native pairs')
            axs[1].plot(data[kept,0],data[kept,1],color='#087e80',lw=1.4,marker='o',ms=2.5,label='Verified retained pairs');axs[1].set_title(f'Selected: {len(idx)} native pairs');axs[1].legend(loc='best',fontsize=9)
            fig.suptitle('Recorded polygon — display only, not physical metrology',fontsize=12);buf=io.BytesIO();fig.savefig(buf,format='png',dpi=140);picture=buf.getvalue();plt.close(fig)
        except Exception as e: r['display_plot_note']='Plot unavailable: '+type(e).__name__+'; numerical result unchanged.'
    files={'decision.txt':report_text(r).encode('utf8'),'report.json':canonical(r),'record.fla.gz':b,'unsigned_receipt.json':receipt,'retained_original_pairs.csv':out.getvalue().encode('ascii')}
    if picture: files['loop_comparison.png']=picture
    # Full input is intentionally not bundled. A user must retain it to reverify.
    files['SHA256SUMS.txt']=''.join(f'{sha(v)}  {k}\n' for k,v in sorted(files.items())).encode('ascii')
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for name,payload in files.items():z.writestr(name,payload)
    return r
