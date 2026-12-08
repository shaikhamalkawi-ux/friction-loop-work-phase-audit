"""Independent cross-check of Committee1 exact controls.
No production module imported. Reconstructs all matrices from the protocol,
uses elimination in native spline precision for section centers and widths,
and scipy.optimize.linprog as a different sharp-range solver.
"""
import csv,json
from pathlib import Path
from fractions import Fraction
import numpy as np
from scipy.optimize import linprog
from scipy.interpolate import CubicSpline
from itertools import product
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent/"radius"
p=json.loads((ROOT/"PROTOCOL.json").read_text())
bounds=json.loads((ROOT/"outputs/OPERATOR_BOUNDS.json").read_text())
rows=list(csv.DictReader((ROOT/"outputs/EXACT_CONTROLS.csv").open()))
flt=lambda x:float(Fraction(x))
N=p["native_count"]; x=np.array(list(map(flt,p["displacement"])))
c=(np.roll(x,-1)-np.roll(x,1))/2
t=np.arange(N+1)/N
# Get spline basis directly from SciPy and integrate second derivative products.
basis=CubicSpline(t,np.vstack([np.eye(N),np.eye(N)[0]]),bc_type="periodic")
M=np.zeros((N,N))
for k in range(N):
 a=6*basis.c[0,k];b=2*basis.c[1,k];h=1/N
 M+=np.outer(a,a)*h**3/3+(np.outer(a,b)+np.outer(b,a))*h*h/2+np.outer(b,b)*h
mx=M@x
Q=M-np.outer(mx,mx)/(x@mx)
records=[]
max_radius_relative_error=0.
for bd in bounds:
 H=np.array([[flt(v) for v in row] for row in bd["matrix"]])
 energies=[]
 for v in product([-1,1],repeat=N):
  y=H@np.array(v)
  energies.append(y@Q@y)
 max_radius_relative_error=max(max_radius_relative_error,abs(max(energies)-flt(bd["radius_squared"]))/max(1,flt(bd["radius_squared"])))
 for row in (r for r in rows if r["operator"]==bd["operator"]):
  mask=np.array(list(map(int,row["mask"].split(","))))
  unobs=np.array([i for i in range(N) if i not in mask])
  u=np.array(list(map(flt,p["drivers"][row["driver"]])))
  y=H@u;A=H[mask,:];rhs=A@u
  inv=np.linalg.inv(Q[np.ix_(unobs,unobs)])
  ycenter=np.zeros(N);ycenter[mask]=y[mask]
  ycenter[unobs]=-inv@Q[np.ix_(unobs,mask)]@y[mask]
  m=c@ycenter;J=ycenter@Q@ycenter;d2=c[unobs]@inv@c[unobs]
  h2=(flt(row["radius_squared"])-J)*d2
  endpoint_errors=[]
  for label,obj in [("raw",c),("filtered",H.T@c)]:
   lo=linprog(obj,A_eq=A,b_eq=rhs,bounds=[(-1,1)]*N,method="highs")
   hi=linprog(-obj,A_eq=A,b_eq=rhs,bounds=[(-1,1)]*N,method="highs")
   assert lo.success and hi.success
   endpoint_errors.extend([abs(lo.fun-flt(row[f"direct_{label}_lo"])),abs(-hi.fun-flt(row[f"direct_{label}_hi"]))])
  records.append({"operator":bd["operator"],"driver":row["driver"],"q":len(mask),
   "center_error":abs(m-flt(row["center"])),
   "relative_J_error":abs(J-flt(row["minimum_observed_energy"]))/max(1,abs(flt(row["minimum_observed_energy"]))),
   "relative_halfwidth_squared_error":abs(h2-flt(row["halfwidth_squared"]))/max(1,abs(flt(row["halfwidth_squared"]))),
   "max_lp_endpoint_error":max(endpoint_errors)})
summary={"status":"PASS_INDEPENDENT_FLOAT_CROSSCHECK","cases":len(records),
 "max_radius_relative_error":max_radius_relative_error,
 "max_center_error":max(r["center_error"] for r in records),
 "max_relative_J_error":max(r["relative_J_error"] for r in records),
 "max_relative_halfwidth_squared_error":max(r["relative_halfwidth_squared_error"] for r in records),
 "max_lp_endpoint_error":max(r["max_lp_endpoint_error"] for r in records),
 "limitations":"Crosschecks exact committee results by different floating algorithms; not additional physical evidence.",
 "records":records}
assert len(records)==18
assert max_radius_relative_error<1e-11
assert summary["max_center_error"]<1e-10
assert summary["max_relative_halfwidth_squared_error"]<1e-10
assert summary["max_lp_endpoint_error"]<1e-9
(HERE/"INDEPENDENT_RADIUS_CHECKS.json").write_text(json.dumps(summary,indent=2)+"\n")
print(json.dumps({k:v for k,v in summary.items() if k!="records"},indent=2))

