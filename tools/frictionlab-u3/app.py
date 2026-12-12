"""Local-only engineering walkthrough. No remote service, no change to S20/U1."""
from pathlib import Path
import argparse, base64, hashlib, hmac, io, json, secrets, sys, tempfile, zipfile, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from fractions import Fraction as Q
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tool'))
import easy
import excel_input
import archive69 as a69

SCENARIOS={
 'training':(easy.demo_csv(),'training-600','mm','N','Synthetic training example: dense closed polygon. Expect a smaller access copy.'),
 'full':(b'x,f\n0,0\n3,2\n3,5\n0,3\n','full-four','mm','N','Synthetic small record. Expect full retention, not a forced saving.'),
 'missing':(b'x,f\n0,0\n1,\n2,5\n0,3\n','missing-force','mm','N','Synthetic incomplete record. Expect refusal: this route requires all coordinates.'),
 'open':(b'x,f\n0,0\n1,4\n3,2\n4,5\n','open-path','mm','N','Synthetic nonclosed path. Inspect the numerical closing edge before deciding whether this target is meaningful.'),
 'zero':(b'x,f\n0,0\n1,1\n2,2\n','zero-work','mm','N','Synthetic zero signed work. Relative work contract is undefined.'),
}
KEY=secrets.token_bytes(32)
CSRF=secrets.token_urlsafe(32)
MAX_REQ=23_000_000
TEMPLATES={'blank':'FrictionLab_Blank_Template.xlsx','example':'FrictionLab_Training_Example_600.xlsx'}
XLSX_MIME='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def scenario(name):
 if name not in SCENARIOS: raise ValueError('Unknown example')
 raw,rid,xu,fu,desc=SCENARIOS[name]
 return dict(raw=base64.b64encode(raw).decode('ascii'),record_id=rid,x_unit=xu,f_unit=fu,description=desc,scenario=name)

def inputs(d):
 if not isinstance(d,dict):raise ValueError('Invalid request')
 uploaded=base64.b64decode(d.get('raw',''),validate=True)
 fmt=d.get('file_format','csv')
 if fmt not in ('csv','xlsx'):raise ValueError('Choose CSV or XLSX.')
 raw=excel_input.normalize(uploaded) if fmt=='xlsx' else uploaded
 provenance=dict(format=fmt,original_file_sha256=easy.sha(uploaded),normalized_csv_sha256=easy.sha(raw))
 if fmt=='xlsx':provenance.update(sheet='Data',cell_columns='A:B',note='Stored decimal tokens are parsed as binary64; original workbook retained by user. Normalized CSV is included for re-verification and is not counted in archive byte savings.')
 rid,xu,fu=[d.get(k,'').strip() for k in ('record_id','x_unit','f_unit')]
 ctx=a69.validate_context(dict(record_id=rid,x_unit=xu,f_unit=fu,comparison_basis='complete native-index recorded closed polygon',force_zero='as supplied; no zero adjustment',orientation='original row order; numerical last-to-first closing edge'))
 demo=(fmt=='csv' and d.get('scenario') in SCENARIOS and raw==SCENARIOS[d['scenario']][0]) or (fmt=='xlsx' and uploaded==(ROOT/'templates'/TEMPLATES['example']).read_bytes())
 # identity includes every field relevant to the preview, and never labels a user upload synthetic by accident.
 key=easy.canonical(dict(source=easy.sha(raw),provenance=provenance,context=ctx,demo=demo))
 ticket=hmac.new(KEY,key,hashlib.sha256).hexdigest()
 return raw,rid,xu,fu,ctx,demo,ticket,provenance

def preview(d):
 easy.check_backend()
 raw,rid,xu,fu,ctx,demo,ticket,provenance=inputs(d)
 data=easy.load_record(raw)
 X,F,xr,fr,cp,den,_=a69.prepare(data)
 w=Q(cp[-1],den);closing=Q((X[0]-X[-2])*(F[0]+F[-2]),den)
 ratio=abs(closing/w)*100
 # The warning is a UI screening choice, not an admission threshold.
 warning=('Closing-edge work exceeds 5% of the magnitude of closed-polygon work. Review whether closing the record is appropriate. This is a screening warning, not a physical-cycle test.' if ratio>5 else 'The closing-edge check does not establish a physical cycle. Confirm that the numerical last-to-first edge is intended.')
 return dict(status='READY_FOR_CONFIRMATION',rows=len(data),record_id=rid,x_unit=xu,f_unit=fu,work_units=f'{fu}*{xu}',work=easy.fmtq(w),exact_work=easy.fraction_pair(w),closing=easy.fmtq(closing),closing_ratio=easy.fmtq(ratio),warning=warning,endpoints_identical=bool(X[0]==X[-2] and F[0]==F[-2]),source_sha256=easy.sha(raw),preview_ticket=ticket,synthetic=demo,input_source=provenance)

def issue(d):
 raw,rid,xu,fu,ctx,demo,ticket,provenance=inputs(d)
 if d.get('confirmed') is not True: raise ValueError('Confirm native order, units and numerical closing edge after reviewing the preview.')
 if not hmac.compare_digest(str(d.get('preview_ticket','')),ticket):raise ValueError('Preview missing or out of date. Preview the current file and units again.')
 # Independently recompute preview from the same submitted bytes before invoking the unchanged U1 engine.
 preview(d)
 with tempfile.TemporaryDirectory(prefix='frictionlab-local-') as t:
  p=Path(t)/'result.zip';r=easy.make_package(raw,rid,xu,fu,True,p,demo=demo,plot=True);b=p.read_bytes()
  if provenance['format']=='xlsx':
   # Extend the wrapper receipt only; do not modify S20 archive or unsigned receipt.
   with zipfile.ZipFile(io.BytesIO(b)) as z: files={name:z.read(name) for name in z.namelist() if name!='SHA256SUMS.txt'}
   r['input_source']=provenance
   files['report.json']=easy.canonical(r)
   files['input_provenance.json']=easy.canonical(provenance)
   if r['status']!='NO_CERTIFICATE_ISSUED':
    files['normalized_input.csv']=raw
    files['decision.txt']+=b'\nExcel input: retain the original workbook. The normalized CSV is included for exact re-verification; it is not part of the reported archive-size saving.\n'
   files['SHA256SUMS.txt']=''.join(f'{easy.sha(v)}  {k}\n' for k,v in sorted(files.items())).encode('ascii')
   buf=io.BytesIO()
   with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
    for name,payload in files.items():z.writestr(name,payload)
   b=buf.getvalue()
  return r,b

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass # no raw data or paths in logs
 def allowed(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
 def send(self,status,payload,mime):
  self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(payload)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data: blob:; form-action 'none'; frame-ancestors 'none'");self.end_headers();self.wfile.write(payload)
 def j(self,d,status=200):self.send(status,easy.canonical(d),'application/json; charset=utf-8')
 def do_GET(self):
  if not self.allowed():return self.j({'reason':'Local host only'},403)
  p=urlparse(self.path).path
  if p=='/':return self.send(200,(ROOT/'index.html').read_text().replace('%%TOKEN%%',CSRF).encode(),'text/html; charset=utf-8')
  if p in ('/ui.js','/style.css'):return self.send(200,(ROOT/p[1:]).read_bytes(),'text/javascript; charset=utf-8' if p.endswith('.js') else 'text/css; charset=utf-8')
  if p.startswith('/template/'):
   name=TEMPLATES.get(p.rsplit('/',1)[-1])
   if not name:return self.j({'reason':'Unknown template'},404)
   return self.send(200,(ROOT/'templates'/name).read_bytes(),XLSX_MIME)
  if p.startswith('/scenario/'):
   try:return self.j(scenario(p.rsplit('/',1)[-1]))
   except ValueError as e:return self.j({'reason':str(e)},404)
  return self.j({'reason':'Not found'},404)
 def do_POST(self):
  if not self.allowed() or self.headers.get('X-FrictionLab-Token')!=CSRF or self.headers.get('Origin',f'http://127.0.0.1:{self.server.server_port}')!=f'http://127.0.0.1:{self.server.server_port}':return self.j({'reason':'Local session only'},403)
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=MAX_REQ:raise ValueError('Request too large or empty; CSV/XLSX limit 16 MB.')
   if self.headers.get('Content-Type')!='application/json':raise ValueError('Expected JSON')
   d=json.loads(self.rfile.read(n))
   if self.path=='/preview':return self.j(preview(d))
   if self.path=='/issue':
    r,b=issue(d);display={};image=''
    if r['status']!='NO_CERTIFICATE_ISSUED':
     display={'original_work':easy.fmtq(easy.as_fraction(r['exact_original_work'])),'retained_work':easy.fmtq(easy.as_fraction(r['exact_reduced_polygon_work']))}
     with zipfile.ZipFile(io.BytesIO(b)) as z:
      if 'loop_comparison.png' in z.namelist():image=base64.b64encode(z.read('loop_comparison.png')).decode('ascii')
    return self.j(dict(report=r,display=display,image=image,zip=base64.b64encode(b).decode('ascii')))
   return self.j({'reason':'Not found'},404)
  except (ValueError,TypeError,KeyError,AttributeError,OverflowError,ZeroDivisionError,UnicodeError,AssertionError,MemoryError,FloatingPointError) as e:return self.j({'status':'NO_CERTIFICATE_ISSUED','reason':str(e),'action':'Keep the original record.'},400)
  except Exception as e:return self.j({'status':'NO_CERTIFICATE_ISSUED','reason':'Local processing stopped: '+type(e).__name__,'action':'Keep the original record.'},500)

def main():
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8765);p.add_argument('--no-browser',action='store_true');args=p.parse_args()
 easy.check_backend();s=HTTPServer(('127.0.0.1',args.port),Handler);url=f'http://127.0.0.1:{s.server_port}/'
 print('Open '+url+' — local processing only. Ctrl+C closes the app.',flush=True)
 if not args.no_browser:webbrowser.open(url)
 try:s.serve_forever()
 except KeyboardInterrupt:pass
 finally:s.server_close()
if __name__=='__main__':main()
