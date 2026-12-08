#!/usr/bin/env python3
"""Finite rational controls for a declared operator; no empirical calibration.

Uses independent bounded-input vertex enumeration as a matched comparator.
The protocol is immutable and all decisions below use exact rational algebra.
"""
from pathlib import Path
from itertools import product, combinations
import csv
import hashlib
import json
import sympy as s

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / 'PROTOCOL.json').read_text())
N = P['native_count']
Q = s.Rational
X = s.Matrix([Q(v) for v in P['displacement']])
C = s.Matrix([(X[(j+1)%N]-X[(j-1)%N])/2 for j in range(N)])
I = s.eye(N)
S = s.zeros(N)
Z = s.zeros(N)
for j in range(N):
    S[j,(j-1)%N] = 1
    if j:
        Z[j,j-1] = 1
D = S+S.T-2*I
M = 6*N**3*D.T*(4*I+S+S.T).inv()*D
MX = M*X
MXQ = M - MX*MX.T/(X.T*MX)[0]
K = s.zeros(N)
for j in range(N):
    for k in range(N):
        v = Q((j-k)%N,N)
        K[j,k] = -(v**4-2*v**3+v**2-Q(1,30))/24
OPERATORS = {
    'identity': I,
    'cyclic_two_cascade_r_1_2': Q(1,4)*(I-S/2).inv()**2,
    'zero_state_two_cascade_r_1_2': Q(1,4)*(I-Z/2).inv()**2,
}
assert list(OPERATORS) == P['operators']
VERTICES = [s.Matrix(v) for v in product((-1,1), repeat=N)]

def scalar(v):
    return v[0] if isinstance(v, s.MatrixBase) else v

def fstr(v):
    return str(v)

def contains(m, h2, point, padding=Q(0)):
    d = abs(point-m)-padding
    return d <= 0 or d*d <= h2

def relative_eligible(m,h2,padding=Q(0),eps=Q(1,20)):
    budget = eps*abs(m)-padding
    return bool(m != 0 and budget >= 0 and h2 <= budget*budget)

def section(y,mask,r2):
    a,b=mask[:2]
    assert X[a] != X[b]
    B=s.zeros(len(mask)-2,N)
    for row,j in enumerate(mask[2:]):
        lam=(X[j]-X[a])/(X[b]-X[a])
        B[row,j]=1
        B[row,a]-=1-lam
        B[row,b]-=lam
    gram=B*K*B.T
    z=B*y
    g=B*K*C
    inv=gram.inv()
    j=scalar(z.T*inv*z)
    m=scalar(g.T*inv*z)
    delta2=scalar(C.T*K*C-g.T*inv*g)
    h2=delta2*(r2-j)
    assert delta2>0 and h2>=0
    return m,h2,j,delta2

def feasible_vertices_cache(A):
    q=A.rows
    rows=list(range(q))
    ans=[]
    for free in combinations(range(N),q):
        free=list(free)
        fixed=[i for i in range(N) if i not in free]
        F=A.extract(rows,free)
        if F.det()==0:
            continue
        ans.append((free,fixed,F.inv(),A.extract(rows,fixed)))
    return ans

def exact_work_extrema(A,b,cache,objectives):
    vertices=set()
    for free,fixed,inv,Ab in cache:
        for signs in product((-1,1),repeat=len(fixed)):
            z=inv*(b-Ab*s.Matrix(signs))
            if any(abs(v)>1 for v in z):
                continue
            u=[Q(0)]*N
            for j,v in zip(free,z): u[j]=v
            for j,v in zip(fixed,signs): u[j]=Q(v)
            vertices.add(tuple(u))
    assert vertices
    out=[]
    for obj in objectives:
        vals=[sum(a*b for a,b in zip(obj,u)) for u in vertices]
        out.append((min(vals),max(vals)))
    return out,len(vertices)

def run():
    metadata=[]
    rows=[]
    counts={'operator_box_vertices':0,'exact_sections':0,'direct_work_intervals':0,
            'direct_filtered_nested':0,'direct_raw_nested':0,
            'reference_containment':0,'quantization_corner_bounds':0}
    for opname,H in OPERATORS.items():
        energy=H.T*MXQ*H
        vals=[scalar(v.T*energy*v) for v in VERTICES]
        r2=max(vals)
        witness=VERTICES[vals.index(r2)]
        raw_energy=H.T*M*H
        rho=max(sum(abs(raw_energy[j,k]) for k in range(N)) for j in range(N))
        row_r2=N*rho
        assert r2<=row_r2
        distortion=(I-H).T*C
        bias=sum(abs(v) for v in distortion)
        assert max(abs(scalar(distortion.T*v)) for v in VERTICES)==bias
        assert all(v<=r2 for v in vals)
        counts['operator_box_vertices']+=len(VERTICES)
        eps=Q(1,256)
        qerror_r2=48*N**4*eps**2
        qerror_work=eps*sum(abs(v) for v in C)
        for v in VERTICES:
            e=eps*v
            assert scalar(e.T*M*e)<=qerror_r2
            assert abs(scalar(C.T*e))<=qerror_work
            counts['quantization_corner_bounds']+=1
        metadata.append({'operator':opname,'radius_squared':fstr(r2),
                         'row_sum_radius_squared':fstr(row_r2),
                         'radius_maximizer':[fstr(v) for v in witness],
                         'raw_work_bridge':fstr(bias),
                         'quantization_radius_squared':fstr(qerror_r2),
                         'quantization_work_bridge':fstr(qerror_work),
                         'matrix':[[fstr(H[j,k]) for k in range(N)] for j in range(N)]})
        for mask in P['masks']:
            A=H.extract(mask,list(range(N)))
            cache=feasible_vertices_cache(A)
            for name,vals in P['drivers'].items():
                u=s.Matrix([Q(v) for v in vals])
                y=H*u
                m,h2,j,d2=section(y,mask,r2)
                objectives=[C,H.T*C]
                intervals,vertex_count=exact_work_extrema(A,A*u,cache,objectives)
                (lo_raw,hi_raw),(lo_filtered,hi_filtered)=intervals
                wraw=scalar(C.T*u); wy=scalar(C.T*y)
                assert lo_raw<=wraw<=hi_raw
                assert lo_filtered<=wy<=hi_filtered
                assert contains(m,h2,wy)
                assert contains(m,h2,wraw,bias)
                assert contains(m,h2,lo_filtered) and contains(m,h2,hi_filtered)
                assert contains(m,h2,lo_raw,bias) and contains(m,h2,hi_raw,bias)
                counts['exact_sections']+=1
                counts['direct_work_intervals']+=2
                counts['direct_filtered_nested']+=1
                counts['direct_raw_nested']+=1
                counts['reference_containment']+=4
                dmr=(hi_raw+lo_raw)/2; dhr=(hi_raw-lo_raw)/2
                dmy=(hi_filtered+lo_filtered)/2; dhy=(hi_filtered-lo_filtered)/2
                rows.append({'operator':opname,'driver':name,'mask':','.join(map(str,mask)),
                             'q':len(mask),'radius_squared':fstr(r2),
                             'center':fstr(m),'halfwidth_squared':fstr(h2),
                             'minimum_observed_energy':fstr(j),'delta_squared':fstr(d2),
                             'bridge_budget':fstr(bias),'raw_work':fstr(wraw),'filtered_work':fstr(wy),
                             'direct_raw_lo':fstr(lo_raw),'direct_raw_hi':fstr(hi_raw),
                             'direct_filtered_lo':fstr(lo_filtered),'direct_filtered_hi':fstr(hi_filtered),
                             'polytope_vertices':vertex_count,
                             'radius_filtered_5pct':relative_eligible(m,h2),
                             'radius_bridge_raw_5pct':relative_eligible(m,h2,bias),
                             'direct_filtered_5pct':relative_eligible(dmy,dhy*dhy),
                             'direct_raw_5pct':relative_eligible(dmr,dhr*dhr)})
    out=HERE/'outputs'
    out.mkdir(exist_ok=True)
    (out/'OPERATOR_BOUNDS.json').write_text(json.dumps(metadata,indent=2)+'\n')
    with (out/'EXACT_CONTROLS.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    decisions={key:sum(row[key] for row in rows) for key in ('radius_filtered_5pct','radius_bridge_raw_5pct','direct_filtered_5pct','direct_raw_5pct')}
    summary={'protocol_sha256':hashlib.sha256((HERE/'PROTOCOL.json').read_bytes()).hexdigest(),
             'status':'PASS_EXACT_ALGEBRAIC_CONTROLS',
             'meaning':'No empirical or physical calibration claim; nonvacuity is only for the frozen finite synthetic contract',
             'counts':counts,'decisions_5pct':decisions,'cases':len(rows),
             'no_omitted_cases':len(rows)==len(P['operators'])*len(P['drivers'])*len(P['masks']),
             'source':'Declared exact rational arrays in PROTOCOL.json; no external measurements'}
    (out/'SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    run()
