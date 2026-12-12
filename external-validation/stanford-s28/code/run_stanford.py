#!/usr/bin/env python3
"""Shared-source reader extracted from the locked H2A V28 Stanford trial.
Only source loading/segmentation is reused for H2B; no H2A recovery results are included.
Original run_stanford.py SHA-256: 24e68798f0494a020713d66b5b2d09691469360e7b4a707b15da4cfa20ad93fa.
The original load() is unchanged except the name of the integral helper.
"""
import hashlib,io,zipfile
import numpy as np
import pandas as pd
from scipy.signal import find_peaks
CAL_MATS={'Layed HDPE','PTFE','Oil-filled nylon','Oil-filled UHMWPE','POM'}
COLS=['t (s)','d_actuator (mm)','d_interface (mm)','F_normal (kN)','F_actuator (kN)','F_friction (kN)','Pressure (MPa)','F_friction/F_normal']

def digest(b):return hashlib.sha256(b).hexdigest()
def integral(y):
    x,f=y.T
    return float(np.sum((f+np.roll(f,-1))*(np.roll(x,-1)-x)*.5))

def load(zip_path):
    led=[];cycles=[];cyc_led=[];rejected=[];sha=set();hashes=set()
    with zipfile.ZipFile(zip_path) as z:
        assert z.testzip() is None
        names=sorted(n for n in z.namelist() if n.lower().endswith('.csv'));assert len(names)==208
        for name in names:
            b=z.read(name);h=digest(b);assert h not in sha;sha.add(h)
            phase,mat,fn=name.split('/')[1:];test=fn.split(' - Test ')[-1].removesuffix('.csv');role='target' if phase=='Phase 2' else ('calibration' if mat in CAL_MATS and test.startswith('C-') else 'excluded')
            d=pd.read_csv(io.BytesIO(b));assert list(d.columns)==COLS,(name,d.columns);a=d.to_numpy(float);assert np.isfinite(a).all() and np.all(np.diff(a[:,0])>0)
            dt=np.diff(a[:,0]);x=a[:,1];span=float(np.ptp(x));force_relation=float(np.max(np.abs(a[:,5]-a[:,4]/13.8)))
            assert force_relation<1e-9,(name,force_relation)
            test_group=mat+'/'+test.split('-')[0] if phase=='Phase 2' else mat+'/'+test
            led.append(dict(path=name,sha256=h,rows=len(a),phase=phase,material=mat,test=test,test_group=test_group,role=role,dt_min=float(dt.min()),dt_max=float(dt.max()),dt_median=float(np.median(dt)),actuator_span_mm=span,force_conversion_max_abs=force_relation))
            if role=='excluded':continue
            p,_=find_peaks(x,prominence=.30*span);q,_=find_peaks(-x,prominence=.30*span)
            if len(p)<2:rejected.append(dict(path=name,role=role,start='',stop='',reason='fewer_than_two_prominent_actuator_maxima'))
            for j,(s,e) in enumerate(zip(p[:-1],p[1:])):
                s=int(s);e=int(e);record=f'{phase}/{mat}/{test}/cycle{j+1:03d}'
                reason=None
                if np.sum((q>s)&(q<e))!=1:reason='not_exactly_one_prominent_actuator_minimum'
                elif np.ptp(x[s:e+1])<.30*span:reason='insufficient_actuator_excursion'
                elif abs(x[s]-x[e])>.05*span:reason='actuator_peak_closure_exceeds_5pct_span'
                elif e-s<63:reason='native_cycle_shorter_than_63'
                if reason:rejected.append(dict(path=name,role=role,start=s,stop=e,reason=reason));continue
                y=a[s:e,[2,5]].copy();yh=digest(y.astype('<f8').tobytes());assert yh not in hashes,(name,j);hashes.add(yh)
                cycles.append(dict(group=mat,record=record,test_group=test_group,role=role,y=y,path=name,start=s,stop=e))
                cyc_led.append(dict(record=record,material=mat,test_group=test_group,role=role,path=name,start=s,stop_exclusive=e,n=len(y),array_sha256=yh,duration_s=float(a[e,0]-a[s,0]),actuator_peak_diff_mm=float(abs(x[e]-x[s])),interface_closing_edge_mm=float(y[-1,0]-y[0,0]),interface_span_mm=float(np.ptp(y[:,0])),force_span_kN=float(np.ptp(y[:,1])),signed_closed_integral_kN_mm=integral(y),peak_abs_force_kN=float(np.max(np.abs(y[:,1])))))
    assert set(c['group'] for c in cycles if c['role']=='calibration').isdisjoint(set(c['group'] for c in cycles if c['role']=='target'))
    return led,cycles,cyc_led,rejected

