"""U3 intake regression and transport-independent S20 verification."""
import base64,io,zipfile,json,re,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from fractions import Fraction as Q
import app,easy,excel_input,archive69 as a69
ROOT=Path(__file__).resolve().parent;T=ROOT/'templates';NS=excel_input.NS
raw=(T/app.TEMPLATES['example']).read_bytes();blank=(T/app.TEMPLATES['blank']).read_bytes();csv=app.SCENARIOS['training'][0]
checks=[]
def check(name,val,**kw):
 checks.append(dict(name=name,status='PASS' if val else 'FAIL',**kw));assert val,name

def patch(data,fn,target='xl/worksheets/sheet1.xml'):
 with zipfile.ZipFile(io.BytesIO(data)) as z: files={n:z.read(n) for n in z.namelist()}
 doc=ET.fromstring(files[target]);fn(doc);files[target]=ET.tostring(doc,encoding='utf-8',xml_declaration=True)
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
  for k,v in files.items():z.writestr(k,v)
 return b.getvalue()
def cells(d):return list(d.iter(NS+'c'))
def reject(name,data,part):
 try:excel_input.normalize(data);check(name,False)
 except ValueError as e:check(name,part.lower() in str(e).lower(),reason=str(e))
def body(data,fmt='xlsx',scenario=''):
 return dict(raw=base64.b64encode(data).decode(),file_format=fmt,scenario=scenario,record_id='training-600',x_unit='mm',f_unit='N')
def run(d):
 p=app.preview(d);r,b=app.issue({**d,'confirmed':True,'preview_ticket':p['preview_ticket']});return p,r,b
check('Engine SHA lock',not easy.check_backend())
check('Sample workbook equals frozen CSV bytes',excel_input.normalize(raw)==csv)
check('Parsed binary64 identity',easy.load_record(excel_input.normalize(raw)).tobytes()==easy.load_record(csv).tobytes())
reject('Blank workbook stops',blank,'three native')
reject('Bad ZIP stops',b'bad','invalid')
reject('Formula rejected',patch(raw,lambda d:ET.SubElement(cells(d)[2],NS+'f').__setattr__('text','1+1')),'formula')
reject('Missing coordinate rejected',patch(raw,lambda d:cells(d)[3].find(NS+'v').__setattr__('text','')),'missing')
reject('Hidden row rejected',patch(raw,lambda d:d.find(NS+'sheetData').findall(NS+'row')[1].set('hidden','1')),'hidden')
reject('Hidden x column rejected',patch(raw,lambda d:d.find(NS+'cols').find(NS+'col').set('hidden','1')),'unhide')
reject('Merged data rejected',patch(raw,lambda d:ET.SubElement(d,NS+'mergeCells')),'merge')
reject('Internal empty row rejected',patch(raw,lambda d:d.find(NS+'sheetData').remove(d.find(NS+'sheetData').findall(NS+'row')[3])),'blank row')
reject('Wrong header rejected',patch(raw,lambda d:cells(d)[0].find(NS+'v').__setattr__('text','time')),'exactly x,f')
def extra(d):
 c=ET.SubElement(d.find(NS+'sheetData').findall(NS+'row')[1],NS+'c',r='C2',t='n');ET.SubElement(c,NS+'v').text='2'
reject('Extra column rejected',patch(raw,extra),'only x and f')
reject('NaN text rejected',patch(raw,lambda d:cells(d)[2].find(NS+'v').__setattr__('text','NaN')),'decimal')
reject('Comma decimal rejected',patch(raw,lambda d:cells(d)[2].find(NS+'v').__setattr__('text','0,1')),'decimal')
reject('Date typed value rejected',patch(raw,lambda d:cells(d)[2].set('t','d')),'date')
reject('Boolean rejected',patch(raw,lambda d:cells(d)[2].set('t','b')),'boolean')
reject('Hidden Data sheet rejected',patch(raw,lambda d:d.find(NS+'sheets').find(NS+'sheet').set('state','hidden'),'xl/workbook.xml'),'visible')
reject('Wrong sheet name rejected',patch(raw,lambda d:d.find(NS+'sheets').find(NS+'sheet').set('name','Other'),'xl/workbook.xml'),'named Data')
# In-memory numeric-cell variant tests ordinary spreadsheet entry, without editing delivered workbook.
def numeric(d):
 for c in cells(d)[2:]:c.set('t','n');c.set('s','0')
number=patch(raw,numeric);check('Numeric XML cell variant reads same stored decimal values',excel_input.normalize(number)==csv)
def shared(d):
 c=cells(d)[2];c.set('t','inlineStr');c.remove(c.find(NS+'v'));ET.SubElement(ET.SubElement(c,NS+'is'),NS+'t').text='0'
check('Inline text reads same values',excel_input.normalize(patch(raw,shared))==csv)
p1,r1,z1=run(body(csv,'csv','training'));p2,r2,z2=run(body(raw));check('Preview exact work parity',p1['exact_work']==p2['exact_work'] and p2['rows']==600)
check('Sample synthetic flag',p2['synthetic'] and r2['demo'])
check('Selection and report exact parity',r1=={k:v for k,v in r2.items() if k!='input_source'},original=r2['original_pairs'],retained=r2['retained_pairs'],saving_percent=r2['byte_saving_percent'])
with zipfile.ZipFile(io.BytesIO(z1)) as c,zipfile.ZipFile(io.BytesIO(z2)) as x:
 check('S20 archive identical',c.read('record.fla.gz')==x.read('record.fla.gz'))
 check('S20 unsigned receipt identical',c.read('unsigned_receipt.json')==x.read('unsigned_receipt.json'))
 check('Native selected rows identical',c.read('retained_original_pairs.csv')==x.read('retained_original_pairs.csv'))
 check('Normalized input retained',x.read('normalized_input.csv')==csv)
 prov=json.loads(x.read('input_provenance.json'));check('Workbook and canonical CSV hash provenance',prov['original_file_sha256']==easy.sha(raw) and prov['normalized_csv_sha256']==easy.sha(csv))
 ids=[l.split('  ',1) for l in x.read('SHA256SUMS.txt').decode().splitlines()];check('Updated package manifest and CRC',x.testzip() is None and len(ids)==len(x.namelist())-1 and all(easy.sha(x.read(n))==h for h,n in ids))
 _,idx,rr=a69.verify(easy.load_record(csv),x.read('record.fla.gz'),'extended','reference',easy.sha(csv),r2['context']);check('Independent archive verifier accepts Excel-derived result',len(idx)==4 and rr==json.loads(x.read('unsigned_receipt.json')))
check('Preview binds source format and bytes',p1['preview_ticket']!=p2['preview_ticket'])
try:app.issue({**body(number),'confirmed':True,'preview_ticket':p2['preview_ticket']});check('Edited workbook stale preview rejected',False)
except ValueError as e:check('Edited workbook stale preview rejected','out of date' in str(e))
check('Changed workbook not marked synthetic',not app.preview(body(number))['synthetic'])
(ROOT/'evidence/U3_EXCEL_QA.json').write_text(json.dumps({'checks':checks,'count':len(checks),'pass_count':sum(c['status']=='PASS' for c in checks),'scope':'Constructed intake controls and exact same synthetic data replay; no human or physical validation.'},indent=2)+'\n')
(ROOT/'evidence/excel_training_result.zip').write_bytes(z2)
print('PASS',len(checks),'checks',r2['original_pairs'],r2['retained_pairs'],r2['byte_saving_percent'])
