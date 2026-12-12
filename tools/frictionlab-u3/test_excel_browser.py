"""Exercise actual Chromium UI with a test proxy to the real local HTTP API.
Uses a fixed virtual origin if loopback navigation is unavailable. Not a human study.
"""
from pathlib import Path
import subprocess,sys,tempfile,time,urllib.request,urllib.error,json,io,zipfile,base64
from playwright.sync_api import sync_playwright,expect
import app,easy
ROOT=Path(__file__).resolve().parent;E=ROOT/'evidence';Q=[]
def check(name,val,**kw):Q.append(dict(test=name,status='PASS' if val else 'FAIL',**kw));assert val,name
with tempfile.TemporaryDirectory() as td:
 with open(Path(td)/'server.log','w+') as log:
  proc=subprocess.Popen([sys.executable,str(ROOT/'app.py'),'--port','0','--no-browser'],cwd=ROOT,stdout=log,stderr=log)
  try:
   for _ in range(200):
    time.sleep(.1);log.seek(0);s=log.read()
    if 'Open http://' in s:break
    if proc.poll() is not None:raise RuntimeError(s)
   else:raise RuntimeError('server did not start')
   local=s.split('Open ',1)[1].split(' — ',1)[0];print(local,flush=True)
   with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage']);page=br.new_page(accept_downloads=True,viewport={'width':1140,'height':900});page.set_default_timeout(90000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    mode='Offline Chromium DOM + real Python loopback HTTP through explicit test adapter'
    def transport(path,opts):
     allow=['/preview','/issue','/template/blank','/template/example']+['/scenario/'+k for k in app.SCENARIOS]
     if path not in allow:raise ValueError('Unexpected path')
     opts=opts or {};data=opts.get('body');req=urllib.request.Request(local.rstrip('/')+path,data=None if data is None else data.encode(),headers=opts.get('headers',{}))
     try:r=urllib.request.urlopen(req,timeout=90)
     except urllib.error.HTTPError as e:r=e
     with r:
      body=r.read();return {'status':r.code,'base64':base64.b64encode(body).decode()} if path.startswith('/template/') else {'status':r.code,'data':json.loads(body)}
    page.expose_function('testTransport',transport)
    html=urllib.request.urlopen(local).read().decode().replace('<link rel="stylesheet" href="/style.css">','').replace('<script defer src="/ui.js"></script>','')
    page.set_content(html);page.add_style_tag(content=(ROOT/'style.css').read_text());page.evaluate("""() => { window.fetch=async(path,opts)=>{const r=await window.testTransport(path,opts||{});return {ok:r.status>=200&&r.status<300,json:async()=>r.data};}; for (const a of document.querySelectorAll('a.template')) { const path=a.getAttribute('href'); a.addEventListener('click',async e=>{ e.preventDefault();const r=await window.testTransport(path,{}); if(r.status!==200)throw Error('Template response failed');const bytes=Uint8Array.from(atob(r.base64),c=>c.charCodeAt(0));const b=document.createElement('a');b.href=URL.createObjectURL(new Blob([bytes],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}));b.download=a.download;document.body.append(b);b.click();b.remove();}); } }""");page.add_script_tag(content=(ROOT/'ui.js').read_text())
    print(mode,flush=True);check('Excel download buttons visible',page.get_by_text('Blank Excel template',exact=True).is_visible() and page.get_by_text('Excel example (600 pairs)',exact=True).is_visible())
    files={}
    for link,key in [('Blank Excel template','blank'),('Excel example (600 pairs)','example')]:
     with page.expect_download() as dl:page.get_by_text(link,exact=True).click()
     data=Path(dl.value.path()).read_bytes();files[key]=data;check(key+' actual download matches supplied file',data==(ROOT/'templates'/app.TEMPLATES[key]).read_bytes(),filename=dl.value.suggested_filename)
    def upload(data,key):
     page.locator('#file').set_input_files({'name':app.TEMPLATES[key],'mimeType':app.XLSX_MIME,'buffer':data});expect(page.locator('#source')).to_contain_text(app.TEMPLATES[key]);expect(page.locator('#preview')).to_be_enabled();check(key+' requires explicit context',all(page.locator('#'+i).input_value()=='' for i in ('record','xu','fu')))
     for i,v in [('record','training-600'),('xu','mm'),('fu','N')]:page.locator('#'+i).fill(v)
     page.locator('#preview').click()
    upload(files['blank'],'blank');expect(page.locator('#decision')).to_have_text('NO CERTIFICATE — keep original');check('blank upload refusal visible','three native' in page.locator('#details').inner_text() and page.locator('#download').is_disabled())
    upload(files['example'],'example');expect(page.locator('#stage2')).to_be_visible();check('preview shows XLSX and 600 rows','XLSX' in page.locator('#summary').inner_text() and '600' in page.locator('#summary').inner_text());check('confirm required',page.locator('#run').is_disabled());page.screenshot(path=str(E/'u3_excel_preview.png'),full_page=True)
    page.locator('#confirm').check();page.locator('#run').click();expect(page.locator('#decision')).to_have_text('VERIFIED SMALLER ACCESS COPY',timeout=90000);check('600 to 4 decision visible','600 → 4' in page.locator('#result').inner_text());check('original workbook provenance disclosed','workbook hash' in page.locator('#details').inner_text());page.screenshot(path=str(E/'u3_excel_result.png'),full_page=True)
    with page.expect_download() as dl:page.locator('#download').click()
    with zipfile.ZipFile(dl.value.path()) as z:
     r=json.loads(z.read('report.json'));check('downloaded result has normalized input',z.read('normalized_input.csv')==app.easy.demo_csv());check('downloaded result binds workbook hash',r['input_source']['original_file_sha256']==easy.sha(files['example']));check('downloaded result includes exact receipt and 4 retained rows',r['retained_pairs']==4 and 'unsigned_receipt.json' in z.namelist());check('downloaded result manifest',all(easy.sha(z.read(n))==h for h,n in [l.split('  ',1) for l in z.read('SHA256SUMS.txt').decode().splitlines()]))
    page.locator('#again').click();page.locator('#load').click();expect(page.locator('#source')).to_have_text('Synthetic example loaded');page.locator('#preview').click();expect(page.locator('#stage2')).to_be_visible();check('built-in CSV example still works','CSV' in page.locator('#summary').inner_text())
    page.set_viewport_size({'width':390,'height':844});check('mobile no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=innerWidth'));check('no page errors',not errors,errors=errors);br.close()
  finally:proc.terminate();proc.wait(timeout=10)
(E/'U3_BROWSER_QA.json').write_text(json.dumps(dict(mode=mode,checks=Q,count=len(Q),pass_count=sum(x['status']=='PASS' for x in Q)),indent=2)+'\n');print('PASS',len(Q),mode)
