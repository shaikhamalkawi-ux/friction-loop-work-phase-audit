"""Exact counterexample to an incorrectly strengthened finite phase bound.
EP20 states the asymptotic bound correctly; this is a scope regression guard.
"""
from pathlib import Path
import json
import sympy as s
L,N=3,9
f=s.Matrix([1,s.Rational(-1,2),s.Rational(-1,2)])
j=s.Matrix([L*(f[(i-1)%L]-2*f[i]+f[(i+1)%L]) for i in range(L)])
A=4*s.eye(N)
for i in range(N):
 A[i,(i-1)%N]+=1;A[i,(i+1)%N]+=1
B=s.zeros(N,L)
for k in range(L):
 B[(3*k-1)%N,k]=s.Rational(1,2);B[(3*k)%N,k]=s.Rational(1,2)
E=6*N*(j.T*B.T*A.inv()*B*j)[0]
C=(j.T*j)[0]
ratio=s.simplify(E/(s.sqrt(3)*N*C))
assert E==s.Rational(45927,68)
assert C==s.Rational(243,2)
assert ratio==7*s.sqrt(3)/34
gap=s.simplify((s.sqrt(3)-1)/2-ratio)
assert gap==5*s.sqrt(3)/17-s.Rational(1,2)
# Positive because 10sqrt(3)>17 follows by squaring positive sides:300>289.
assert 300>289
d={"status":"PASS_EXACT","L":L,"N":N,"shift":"1/2",
   "x":["0","0","0"],"f":[str(v) for v in f],
   "energy":str(E),"jump_distance_squared":str(C),
   "scaled_energy":str(ratio),"asymptotic_constant":"(sqrt(3)-1)/2",
   "positive_gap":str(gap),"scope":"Does not contradict EP20; prevents finite-grid overstatement"}
(Path(__file__).parent/"EXACT_PHASE_SCOPE_GUARD.json").write_text(json.dumps(d,indent=2)+"\n")
print(json.dumps(d,indent=2))

