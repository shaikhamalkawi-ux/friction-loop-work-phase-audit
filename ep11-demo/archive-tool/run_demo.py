"""Portable workflow demonstration using synthetic loops only; not experimental evidence."""
import argparse, json, subprocess, sys
from pathlib import Path
import numpy as np

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('demo_output'))
    out=parser.parse_args().out.resolve();out.mkdir(parents=True,exist_ok=False)
    script=Path(__file__).resolve().with_name('archive69.py')
    phase=np.arange(501)*2*np.pi/501
    context=dict(x_unit='arbitrary displacement unit',f_unit='arbitrary force unit',comparison_basis='synthetic workflow demonstration; identical phase grid',force_zero='synthetic-as-defined',orientation='native-row-order')
    log={}
    def call(key,*args):
        run=subprocess.run([sys.executable,str(script),*map(str,args)],check=True,capture_output=True,text=True)
        log[key]=json.loads(run.stdout);print(key,run.stdout.strip());return log[key]
    for name,scale in [('A',1.0),('B',1.25)]:
        x=np.cos(phase);f=-scale*np.sin(phase)
        np.savetxt(out/f'{name}.csv',np.column_stack((x,f)),delimiter=',',header='x,f',comments='',fmt='%.17g')
        (out/f'{name}.json').write_text(json.dumps(dict(context,record_id='synthetic_'+name),indent=2)+'\n')
        a=call('issue_'+name,'issue',out/f'{name}.csv',out/f'{name}.fla.gz',out/f'{name}.receipt.json','--context',out/f'{name}.json','--profile','extended','--policy','reference')
        assert a['archive_bytes']<=a['full_bytes']
        v=call('verify_'+name,'verify',out/f'{name}.csv',out/f'{name}.fla.gz',out/f'{name}.recheck.json','--context',out/f'{name}.json','--profile','extended','--policy','reference')
        assert v['status']=='EXACT_CONTRACT_RECOMPUTED'
        assert (out/f'{name}.receipt.json').read_bytes()==(out/f'{name}.recheck.json').read_bytes()
    c=call('compare','compare',out/'A.fla.gz',out/'A.receipt.json',out/'B.fla.gz',out/'B.receipt.json','--trust-issued-receipts')
    assert c['status']=='B_GT_A'
    d=call('decode','decode',out/'A.fla.gz',out/'A.display.csv')
    assert d['status']=='DECODED_NOT_VERIFIED'
    (out/'demo_report.json').write_text(json.dumps(dict(scope='Synthetic demonstration only; no new scientific validation',status='PASS',operations=log),indent=2)+'\n')
    print('PASS: both archives independently verified, correct synthetic order, decode labeled non-measured')
if __name__=='__main__':main()
