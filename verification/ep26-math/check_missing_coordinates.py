"""Independent exact controls for the strengthened rank condition and its boundary.
Constructed data only; not physical measurements or new calibration."""
from itertools import combinations,product
from fractions import Fraction
import sympy as sp
import json
from pathlib import Path
out=Path(__file__).resolve().parent
n=0; boundary=0; examples=[]; zero_nonaffine=[]
for L in (3,4,5):
 K=sp.Matrix(L,L,lambda i,j: -(sp.Rational((i-j)%L,L)**4-2*sp.Rational((i-j)%L,L)**3+sp.Rational((i-j)%L,L)**2-sp.Rational(1,30))/24)
 Ki=K.inv()
 for xt in product((0,1),repeat=L):
  if len(set(xt))<2: continue
  x=sp.Matrix(xt);X=sp.ones(L,1).row_join(x)
  A=Ki-Ki*X*(X.T*Ki*X).inv()*X.T*Ki
  assert A*X==sp.zeros(L,2)
  for k in range(2,L):
   for I in combinations(range(L),k):
    if len({xt[i] for i in I})<2: continue
    for j in set(range(L))-set(I):
     assert A[j,j]>0
     n+=1
  # Without two distinct observed displacements positive diagonal need not hold.
  for j in range(L):
   if A[j,j]==0:
    assert len({xt[i] for i in range(L) if i!=j})==1
    boundary+=1
    if len(examples)<3: examples.append({'x':xt,'missing':j,'A_jj':'0'})
# Nonaffine zero-work example from a constructed symmetric polygon.
x=sp.Matrix([0,1,2,1]);f=sp.Matrix([0,1,4,1]);L=len(x);c=sp.Matrix([(x[(j+1)%L]-x[(j-1)%L])/2 for j in range(L)])
assert (c.T*f)[0]==0
jx=sp.Matrix([L*(x[(j+1)%L]-2*x[j]+x[(j-1)%L]) for j in range(L)]);jf=sp.Matrix([L*(f[(j+1)%L]-2*f[j]+f[(j-1)%L]) for j in range(L)])
C=(jf.T*jf)[0]-(jx.T*jf)[0]**2/(jx.T*jx)[0];assert C>0
info={'status':'PASS','exact_rank_two_missing_coordinate_checks':n,'rank_loss_zero_diagonal_boundary_cases':boundary,'examples':examples,'zero_work_nonaffine_counterexample':{'x':list(map(int,x)),'f':list(map(int,f)),'W':'0','C':str(C)},'scope':'Exhaustive over binary displacements for L=3,4,5 and every proper rank-two seed; no new empirical or priority result.'}
(out/'missing_coordinate_exact_controls.json').write_text(json.dumps(info,indent=2)); print(json.dumps(info,indent=2))
