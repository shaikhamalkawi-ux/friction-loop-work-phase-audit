"""Bounded value-only reader for the documented Data!A:B XLSX intake schema.
No formula calculation, external retrieval, macros, or spreadsheet execution.
The S20 engine receives the normalized CSV, not Excel display values.
"""
import csv, io, math, posixpath, re, zipfile
from xml.etree import ElementTree as ET
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PKG='{http://schemas.openxmlformats.org/package/2006/relationships}'
MAX_BYTES=16_000_000;MAX_EXPANDED=64_000_000;MAX_ROWS=40000
DEC=re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z')
REF=re.compile(r'([A-Z]{1,3})([1-9][0-9]{0,6})\Z')
def need(v,m):
    if not v:raise ValueError(m)
def xml(z,name):
    need(name in z.namelist(),f'XLSX component missing: {name}.')
    b=z.read(name);need(b'\x00' not in b and not re.search(br'<!\s*(?:DOCTYPE|ENTITY)',b,re.I),'Unsupported XLSX XML encoding or declaration.')
    try:return ET.fromstring(b)
    except ET.ParseError as e:raise ValueError('Invalid XLSX XML.') from e
def rels(z):
    result={}
    for r in xml(z,'xl/_rels/workbook.xml.rels').findall(PKG+'Relationship'):
        rid=r.get('Id');need(rid and rid not in result,'Invalid XLSX relationship IDs.')
        need(r.get('TargetMode','Internal')=='Internal','External workbook links are not supported.')
        t=r.get('Target','');need(t and '\\' not in t and ':' not in t and '?' not in t and '#' not in t,'Invalid XLSX relationship target.')
        path=posixpath.normpath(t.lstrip('/') if t.startswith('/') else 'xl/'+t)
        need(path.startswith('xl/'),'Invalid XLSX relationship target.')
        result[rid]=(r.get('Type',''),path)
    return result

def normalize(raw):
    need(isinstance(raw,bytes) and 0<len(raw)<=MAX_BYTES,'XLSX must be nonempty and at most 16 MB.')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist();names=[i.filename for i in infos]
            need(len(infos)<=500 and len(set(names))==len(names),'Unsupported XLSX ZIP structure.')
            need(sum(i.file_size for i in infos)<=MAX_EXPANDED,'Expanded XLSX exceeds 64 MB.')
            need(not any(i.flag_bits&1 for i in infos),'Encrypted workbooks are not supported.')
            need(not any('vbaproject' in n.lower() or '/externallinks/' in n.lower() or n.lower().endswith('.bin') for n in names),'Macro-enabled or externally linked workbooks are not supported.')
            need(z.testzip() is None,'XLSX ZIP integrity check failed.')
            wb=xml(z,'xl/workbook.xml');rs=rels(z)
            sheets=[s for s in wb.findall(NS+'sheets/'+NS+'sheet') if s.get('name')=='Data']
            need(len(sheets)==1,'Use one worksheet named Data (download the template).')
            need(sheets[0].get('state','visible')=='visible','The Data sheet must be visible.')
            typ,path=rs.get(sheets[0].get(REL+'id'),('',''));need(typ.endswith('/worksheet'),'Data must be a normal worksheet.')
            root=xml(z,path);need(root.tag==NS+'worksheet','Unsupported worksheet type.')
            need(root.find(NS+'mergeCells') is None,'Do not merge cells on Data.')
            for col in root.findall(NS+'cols/'+NS+'col'):
                need(not(int(col.get('min','0'))<=2 and int(col.get('max','0'))>=1 and col.get('hidden','0') in ('1','true')),'Unhide the x and f columns.')
            strings=[];formats={};styles=[]
            for typ,p in rs.values():
                if typ.endswith('/sharedStrings'):
                    strings=[''.join(t.text or '' for t in si.iter(NS+'t')) for si in xml(z,p).findall(NS+'si')]
                if typ.endswith('/styles'):
                    st=xml(z,p);formats={int(x.get('numFmtId')):x.get('formatCode','') for x in st.findall(NS+'numFmts/'+NS+'numFmt')};styles=[int(x.get('numFmtId','0')) for x in st.findall(NS+'cellXfs/'+NS+'xf')]
            records={};lastrow=0;maxdata=0
            for row in root.findall(NS+'sheetData/'+NS+'row'):
                r=int(row.get('r','0'));need(1<=r<=1_048_576 and r>lastrow,'Data rows must be in increasing native order.');lastrow=r
                vals={};seen=set()
                for c in row.findall(NS+'c'):
                    address=c.get('r','');m=REF.fullmatch(address);need(m and int(m[2])==r and address not in seen,'Invalid or duplicate cell address.');seen.add(address)
                    need(c.find(NS+'f') is None,f'{address}: formulas are not accepted; paste values only.')
                    t=c.get('t','n');v=c.findtext(NS+'v');inline=c.find(NS+'is')
                    if t=='inlineStr':v=''.join(q.text or '' for q in inline.iter(NS+'t')) if inline is not None else ''
                    elif t=='s' and v is not None:
                        i=int(v);need(0<=i<len(strings),'Invalid shared string index.');v=strings[i]
                    elif t not in ('n','str','s'):raise ValueError(f'{address}: expected decimal numbers or decimal text (no dates, booleans or errors).')
                    if v is None or not v.strip():continue
                    need(m[1] in ('A','B'),f'{address}: use only x and f in Data.')
                    if t=='n' and r!=1:
                        si=int(c.get('s','0'));need(si>=0 and (si<len(styles) if styles else si==0),'Invalid cell style.')
                        fid=styles[si] if styles else 0;fmt=formats.get(fid,'')
                        need(fid in (0,1,2,3,4,11,48,49) or fmt=='@' or bool(re.fullmatch(r'[0#.,Ee+\- ]+',fmt)),f'{address}: use General, Number, scientific number or decimal text, not date/percent/currency formats.')
                    vals[m[1]]=v.strip()
                if not vals:continue
                need(row.get('hidden','0') not in ('1','true'),f'Row {r} is hidden; unhide all data rows.')
                need(r<=MAX_ROWS+1,'Maximum 40,000 native pairs.')
                need(set(vals)=={'A','B'},f'Row {r}: missing displacement or force. Do not fill missing measurements.')
                records[r]=(vals['A'],vals['B']);maxdata=r
            need(records.get(1)==('x','f'),'Data!A1:B1 must be exactly x,f.')
            need(maxdata>=4,'At least three native rows are required; fill the blank template first.')
            need(len(records)==maxdata,'Blank row inside the record; preserve contiguous native order.')
            buf=io.StringIO(newline='');wr=csv.writer(buf,lineterminator='\n');wr.writerow(['x','f'])
            for r in range(2,maxdata+1):
                row=records[r]
                for value in row:
                    need(len(value)<=400 and DEC.fullmatch(value) is not None,f'Row {r}: expected a finite decimal number (use a decimal point).')
                    need(math.isfinite(float(value)),f'Row {r}: nonfinite number.')
                wr.writerow(row)
            result=buf.getvalue().encode('ascii');need(len(result)<=MAX_BYTES,'Normalized CSV exceeds the 16 MB limit.')
            return result
    except (zipfile.BadZipFile,KeyError,IndexError,OverflowError,RuntimeError,NotImplementedError) as e:raise ValueError('Invalid or unsupported XLSX file.') from e
