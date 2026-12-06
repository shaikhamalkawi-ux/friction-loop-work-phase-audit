"""Recompute browser engine sections from the frozen EP11 Python source.
Run from any directory: python verification/browser-app-v2/verify_browser.py
Requirements: Python >=3.10, Node.js >=18. No network, no third-party data.
"""
from pathlib import Path
from fractions import Fraction as F
import hashlib, json, re, subprocess, tempfile, sys, random
ROOT=Path(__file__).resolve().parents[2]
HTML=ROOT/'docs/index.html'
ORIG=ROOT/'ep11-demo/friction_demo.py'
EXPECTED_ORIG='920893e729587ea16c77580b2dc6bcec7b10e45141eab60de323097f2ac7fe96'
assert hashlib.sha256(ORIG.read_bytes()).hexdigest()==EXPECTED_ORIG, 'Frozen Python source changed'
sys.path.insert(0,str(ORIG.parent)); import friction_demo as orig
text=HTML.read_text(encoding='utf-8'); engine=re.search(r'<script>\n([\s\S]*)</script>',text).group(1)
data=json.loads(re.search(r'const DATA=(\{.*?\});\n',engine).group(1)); original_json=json.loads((ORIG.parent/'browser_data.json').read_text());assert data==original_json
# 108 synthetic masks with the original rational solver, plus complete records,
# non-integer/negative/zero-work/affine-nuisance cases, and a 32-row case.
cases=[]
def add_case(x,f,I,label):
    xx=list(map(F,x)); ff=[None if v is None else F(v) for v in f];j,m,d=orig.section(xx,ff,I);linear=[]
    for i,v in enumerate(ff):
        if v is not None:linear.append(v);continue
        a=b=1
        while ff[(i-a)%len(ff)] is None:a+=1
        while ff[(i+b)%len(ff)] is None:b+=1
        linear.append((b*ff[(i-a)%len(ff)]+a*ff[(i+b)%len(ff)])/(a+b))
    cases.append(dict(label=label,x=list(map(str,xx)),f=[None if v is None else str(v) for v in ff],I=I,J=str(j),m=str(m),d2=str(d),linear=str(orig.full_work(xx,linear))))
for k in range(3,12):
    for o in range(12):
        I=data['masks'][f'{k}:{o}']['indices'];add_case(orig.X,[v if i in I else None for i,v in enumerate(orig.F)],I,f'mask-{k}-{o}')
add_case(orig.X,orig.F,list(range(12)),'full-example')
add_case(orig.X,[-v for v in orig.F],list(range(12)),'negative-full-work')
add_case(orig.X,[7+2*x for x in orig.X],list(range(12)),'affine-zero-work')
add_case(orig.X,[v+7+2*x if i in [0,3,6,9] else None for i,(x,v) in enumerate(zip(orig.X,orig.F))],[0,3,6,9],'affine-invariance')
rg=random.Random(5602)
for n in [3,4,5,7,10,16,24,32]:
    xx=[F(i*2-n,7) if i<n//2 else F(2*n-2*i,7) for i in range(n)]
    ff=[F(rg.randrange(-45,45),10) for i in range(n)]
    for I in [list(range(n)),sorted(set([0,n-1,*range(1,n-1,3)]))]:
        if len(I)>=3 and len({xx[i] for i in I})>1:
            add_case(xx,[v if i in I else None for i,v in enumerate(ff)],I,f'custom-{n}-{len(I)}')
# Every interactive budget/offset/radius/tolerance combination. Python Fraction oracle.
status=[]
for k in range(3,12):
    for o in range(12):
        b=data['masks'][f'{k}:{o}']; J,m,d=map(F,[b['J'],b['center'],b['delta2']])
        for r in range(50,201,5):
            R2=F(data['JF'])*F(r,100)**2;h2=d*(R2-J)
            for t in range(1,26):
                code='I' if R2<J else 'D' if d==0 else 'Z' if m==0 or h2>=m*m else 'C' if h2<=F(t,100)**2*m*m else 'T'
                status.append(code)
# validate every non-precomputed custom section and the UI parameter-grid decision codes
js=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(process.argv[2],'utf8'),context={module:{exports:{}},console};
vm.runInNewContext(html.match(/<script>\n([\s\S]*)<\/script>/)[1],context);
const e=context.module.exports;const oracle=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));let n=0;
for(const c of oracle.cases){let x=c.x.map(e.Q),f=c.f.map(v=>v===null?null:e.Q(v));let z=e.section(x,f,c.I);assert(e.qs(z.J)===c.J&&e.qs(z.m)===c.m&&e.qs(z.d2)===c.d2,c.label);assert(e.qs(e.fullWork(x,e.linearFill(f)))===c.linear,c.label+' linear');n++}
let status='';const code={INCOMPATIBLE:'I',DEGENERATE:'D',ZERO_CROSSING:'Z',CERTIFY:'C',TOLERANCE:'T'};for(let k=3;k<12;k++)for(let o=0;o<12;o++)for(let r=50;r<=200;r+=5)for(let t=1;t<=25;t++)status+=code[e.exampleOutcome(k,o,r,t).code];assert(status===oracle.status,'Parameter grid mismatch');
let invalid=0;for(const input of ['x,y\n1,2\n2,3\n3,4','x,f\n1,2\n2,\n3,3','x,f\n1,2\n2,3\n1,2','x,f\n0,NaN\n1,2\n2,3','x,f\n0,1/0\n1,2\n2,3']){assert.throws(()=>e.parseCSV(input));invalid++}
const z=e.decision({J:e.Q('1'),m:e.Q('-2'),d2:e.Q('1')},e.Q('2'),e.Q('1/2'));assert(z.cert&&e.qs(z.minimax)==='-3/2');const b=e.decision({J:e.Q('1'),m:e.Q('2'),d2:e.Q('1')},e.Q('5'),e.Q('1/2'));assert(b.code==='ZERO_CROSSING');
console.log(JSON.stringify({status:'PASS',original_sections:n,synthetic_masks:108,other_sections:n-108,grid_decisions:status.length,invalid_csv_controls:invalid,boundary_controls:2,embedded_checks:e.selfTest(),runtime:process.version}));
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d); (p/'oracle.json').write_text(json.dumps(dict(cases=cases,status=''.join(status))));(p/'check.js').write_text(js)
    proc=subprocess.run(['node',str(p/'check.js'),str(HTML),str(p/'oracle.json')],check=True,capture_output=True,text=True,timeout=180)
    print(proc.stdout.strip())
