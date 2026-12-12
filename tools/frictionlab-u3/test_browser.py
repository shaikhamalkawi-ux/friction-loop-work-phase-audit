"""Automated actual Chromium scenarios and API controls, not human users."""
import base64,csv,io,json,subprocess,sys,tempfile,time,urllib.request,urllib.error,zipfile
from fractions import Fraction as Q
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import numpy as np
ROOT=Path(__file__).parent.resolve();sys.path.insert(0,str(ROOT/'tool'))
import easy,archive69 as a69
from app import SCENARIOS
from source_bundle import open_ucsd,OUTER_SHA,INNER_SHA
OUT=ROOT/'evidence';OUT.mkdir(exist_ok=True);qa=[];examples=[]
def check(name,value,**meta):
 qa.append(dict(test=name,status='PASS' if value else 'FAIL',**meta));assert value,name

def verify_zip(b,raw,name,n,k):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  check(name+' ZIP integrity',z.testzip() is None)
  r=json.loads(z.read('report.json'));ids=[l.split('  ',1) for l in z.read('SHA256SUMS.txt').decode().splitlines()]
  check(name+' manifest',all(easy.sha(z.read(p))==h for h,p in ids))
  a=easy.load_record(raw);h,idx,rr=a69.verify(a,z.read('record.fla.gz'),'extended','reference',easy.sha(raw),r['context'])
  check(name+' exact re-verification',rr==json.loads(z.read('unsigned_receipt.json')))
  def work(p):
   p=[(Q(float(x)),Q(float(f))) for x,f in p];return sum((p[(i+1)%len(p)][0]-x)*(p[(i+1)%len(p)][1]+f)/2 for i,(x,f) in enumerate(p))
  check(name+' independent direct polygon work',work(a)==easy.as_fraction(r['exact_original_work']) and work(a[idx])==easy.as_fraction(r['exact_reduced_polygon_work']))
  check(name+' contract',r['conservative_terminal_bound_percent']<=1 and r['conservative_prefix_bound_percent']<=1 and r['displacement_range_error_percent']<=5 and r['force_range_error_percent']<=5 and r['earliest_extrema_preserved'] and r['selected_archive_plus_receipt_bytes']<=r['full_archive_plus_receipt_bytes'])
  check(name+' native counts',len(a)==n and len(idx)==k,original=len(a),retained=len(idx))
  check(name+' plot present','loop_comparison.png' in z.namelist())
  examples.append(dict(name=name,**{k:r[k] for k in ('status','demo','original_pairs','retained_pairs','full_archive_plus_receipt_bytes','selected_archive_plus_receipt_bytes','byte_saving_percent','exact_original_work','exact_reduced_polygon_work','work_units','terminal_relative_error_percent','conservative_terminal_bound_percent','conservative_prefix_bound_percent','displacement_range_error_percent','force_range_error_percent','closure_diagnostics','parsed_binary64_sha256','original_csv_sha256')}));return r

with tempfile.TemporaryDirectory() as tmp:
 log=open(Path(tmp)/'server.log','w+');proc=subprocess.Popen([sys.executable,str(ROOT/'app.py'),'--port','0','--no-browser'],cwd=ROOT,stdout=log,stderr=log)
 try:
  for _ in range(200):
   time.sleep(.1);log.seek(0);s=log.read()
   if 'Open http://' in s:break
   if proc.poll() is not None:raise RuntimeError(s)
  else:raise RuntimeError('server startup failed')
  url=s.split('Open ',1)[1].split(' — ',1)[0];print('Local server:',url,flush=True)
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'],headless=True)
   page=browser.new_page(accept_downloads=True,viewport={'width':1140,'height':900});page.set_default_timeout(90000)
   requests=[];errors=[];transport_calls=[];page.on('request',lambda r:requests.append(r.url));page.on('pageerror',lambda e:errors.append(str(e)))
   # Browser navigation to loopback is blocked by administrator in this environment.
   # Offline DOM test; local Python adapter forwards only fixed app routes to the actual HTTP server.
   # This deliberately does not exercise Chromium networking or production CSP.
   def transport(path,opts):
    if path not in ['/preview','/issue'] and path not in ['/scenario/'+k for k in SCENARIOS]:raise ValueError('Unexpected test route')
    transport_calls.append(path);opts=opts or {};data=opts.get('body');req=urllib.request.Request(url.rstrip('/')+path,data=None if data is None else data.encode(),headers=opts.get('headers',{}))
    try:
     with urllib.request.urlopen(req,timeout=90) as r:return {'status':r.status,'data':json.loads(r.read())}
    except urllib.error.HTTPError as e:return {'status':e.code,'data':json.loads(e.read())}
   page.expose_function('testTransport',transport)
   html=urllib.request.urlopen(url).read().decode().replace('<link rel="stylesheet" href="/style.css">','').replace('<script defer src="/ui.js"></script>','')
   page.set_content(html);page.add_style_tag(content=(ROOT/'style.css').read_text());page.evaluate("() => { window.fetch=async (path,opts)=>{const r=await window.testTransport(path,opts||{});return {ok:r.status>=200&&r.status<300,json:async()=>r.data}}; }");page.add_script_tag(content=(ROOT/'ui.js').read_text())
   check('initial units blank',page.locator('#xu').input_value()=='' and page.locator('#fu').input_value()=='')
   def load(name):
    page.locator('#scenario').select_option(name);page.locator('#load').click();expect(page.locator('#source')).to_have_text('Synthetic example loaded');expect(page.locator('#preview')).to_be_enabled()
   def prev():
    page.locator('#preview').click();expect(page.locator('#stage2')).to_be_visible();expect(page.locator('#run')).to_be_disabled()
   def run(name,raw,expected,n,k,save=False):
    page.locator('#confirm').check();page.locator('#run').click();expect(page.locator('#decision')).to_have_text(expected,timeout=90000);expect(page.locator('#download')).to_be_enabled()
    with page.expect_download() as dl:page.locator('#download').click()
    b=Path(dl.value.path()).read_bytes();r=verify_zip(b,raw,name,n,k)
    check(name+' work values and in-page plot visible','Original polygon work' in page.locator('#result').inner_text() and page.locator('#figure').is_visible())
    if save:(OUT/(name+'_result.zip')).write_bytes(b);page.screenshot(path=str(OUT/(name+'_screen.png')),full_page=True)
    return r
   load('training');prev();check('training preview shows closing edge','Closing-edge' in page.locator('#summary').inner_text());page.screenshot(path=str(OUT/'training_preview.png'),full_page=True)
   run('training',SCENARIOS['training'][0],'VERIFIED SMALLER ACCESS COPY',600,4,True);print('Training complete',flush=True)
   load('full');prev();run('small_full',SCENARIOS['full'][0],'KEEP FULL VERIFIED RECORD',4,4,True)
   load('missing');page.locator('#preview').click();expect(page.locator('#decision')).to_have_text('NO CERTIFICATE — keep original');check('missing force refuses without archive',page.locator('#download').is_disabled() and 'missing' in page.locator('#details').inner_text().lower());page.screenshot(path=str(OUT/'missing_force_screen.png'),full_page=True)
   load('zero');page.locator('#preview').click();expect(page.locator('#decision')).to_have_text('NO CERTIFICATE — keep original');check('zero work refused','zero work' in page.locator('#details').inner_text())
   load('open');prev();check('open-path warning before decision','exceeds 5%' in page.locator('#warning').inner_text());page.screenshot(path=str(OUT/'open_path_preview.png'),full_page=True);page.locator('#stop').click();expect(page.locator('#decision')).to_have_text('NO CERTIFICATE — keep original');check('user stop produces no archive',page.locator('#download').is_disabled())
   load('full');prev();page.locator('#confirm').check();page.locator('#xu').fill('m');check('changed units invalidate preview',page.locator('#stage2').is_hidden() and page.locator('#run').is_disabled())
   def upload(raw):
    page.locator('#file').set_input_files({'name':'my_record.csv','mimeType':'text/csv','buffer':raw});expect(page.locator('#source')).to_contain_text('my_record.csv');expect(page.locator('#preview')).to_be_enabled()
   upload(SCENARIOS['full'][0]);check('custom file resets units',all(page.locator('#'+i).input_value()=='' for i in ('record','xu','fu')))
   page.locator('#preview').click();expect(page.locator('#decision')).to_have_text('NO CERTIFICATE — keep original');check('missing units stop','both units' in page.locator('#details').inner_text())
   def fields(rid,xu,fu):
    for id,v in [('record',rid),('xu',xu),('fu',fu)]:page.locator('#'+id).fill(v)
   fields('my-record','mm','N');prev();r=run('custom_upload',SCENARIOS['full'][0],'KEEP FULL VERIFIED RECORD',4,4);check('custom upload not synthetic',r['demo'] is False);print('Synthetic browser paths complete',flush=True)
   e1=Path(sys.argv[1] if len(sys.argv)>1 else '56H2B_EP20_E1_External_Evidence_COMPLETE_PRIVATE.zip');check('E1 SHA',easy.sha(e1.read_bytes()) in (OUTER_SHA,INNER_SHA))
   with open_ucsd(e1) as z:
    rawzip=z.read('provider-source/archive.zip');check('UCSD provider SHA',easy.sha(rawzip)=='087fb4647344d07833f542475c71cb0c4d64b1f62b59cb44435cc1ad5cc99d46');m=list(csv.DictReader(io.StringIO(z.read('external-validation/ucsd-2026/WINDOW_REGISTER.csv').decode())));hist={r['record_id']:r for r in csv.DictReader(io.StringIO(z.read('external-validation/ucsd-2026/results/RESULTS.csv').decode()))}
    with zipfile.ZipFile(io.BytesIO(rawzip)) as pp:
     for w in [m[0],m[-1]]:
      rid=w['record_id'];src=pp.read(w['file']);check(rid+' source SHA',easy.sha(src)==w['source_sha256']);rd=csv.reader(io.StringIO(src.decode('utf-8-sig')));c=next(rd);a=np.array([[float(v) for v in row] for row in rd],dtype='<f8');a=np.ascontiguousarray(a[int(w['row_begin_0']):int(w['row_end_0'])+1,[c.index(w['x_column']),c.index(w['f_column'])]],dtype='<f8');check(rid+' reference SHA',easy.sha(a.tobytes())==w['reference_sha256']);f=io.StringIO();np.savetxt(f,a,delimiter=',',header='x,f',comments='',fmt='%.17g');raw=f.getvalue().encode('ascii');upload(raw);fields(rid,w['x_unit'],w['f_unit']);prev();n,k=int(hist[rid]['n']),int(hist[rid]['k']);r=run('UCSD_'+rid,raw,'VERIFIED SMALLER ACCESS COPY' if k<n else 'KEEP FULL VERIFIED RECORD',n,k);check(rid+' browser uploaded reference identity',r['parsed_binary64_sha256']==w['reference_sha256']);print('Historical',rid,n,k,flush=True)
   token=page.locator('meta[name=session-token]').get_attribute('content');body=dict(raw=base64.b64encode(SCENARIOS['full'][0]).decode(),record_id='api-test',x_unit='mm',f_unit='N',scenario='')
   def api(path,d,auth=True):
    headers={'Content-Type':'application/json'}
    if auth:headers['X-FrictionLab-Token']=token
    req=urllib.request.Request(url+path,data=json.dumps(d).encode(),headers=headers)
    try:
     with urllib.request.urlopen(req,timeout=30) as res:return res.status,json.loads(res.read())
    except urllib.error.HTTPError as e:return e.code,json.loads(e.read())
   code,pr=api('preview',body);check('API valid preview',code==200)
   check('API unconfirmed issue refused',api('issue',{**body,'preview_ticket':pr['preview_ticket'],'confirmed':False})[0]==400)
   check('API stale preview refused',api('issue',{**body,'x_unit':'m','preview_ticket':pr['preview_ticket'],'confirmed':True})[0]==400)
   check('API missing ticket refused',api('issue',{**body,'confirmed':True})[0]==400)
   check('API missing token refused',api('preview',body,False)[0]==403)
   page.set_viewport_size({'width':390,'height':844});load('training');prev();check('mobile page no horizontal overflow',page.evaluate('document.documentElement.scrollWidth <= innerWidth'));page.screenshot(path=str(OUT/'mobile_preview.png'),full_page=True)
   check('offline browser has no remote requests',all(x.startswith(('blob:','data:')) for x in requests),requests=len(requests),adapter_calls=len(transport_calls));check('no uncaught browser errors',not errors,errors=errors);browser.close()
 finally:
  proc.terminate();proc.wait(timeout=10);log.close()
(OUT/'BROWSER_QA.json').write_text(json.dumps(dict(test_count=len(qa),pass_count=sum(x['status']=='PASS' for x in qa),checks=qa,scope='Offline Chromium DOM tests with explicit simulated browser transport; real loopback HTTP API via Python adapter; no hosted deployment, production CSP test or human participants'),indent=2)+'\n');(OUT/'SCENARIO_RESULTS.json').write_text(json.dumps(examples,indent=2)+'\n');print('PASS',len(qa),'checks',len(examples),'archive results')
