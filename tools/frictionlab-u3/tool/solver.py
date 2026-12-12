"""Unchanged candidate-selection functions extracted from archived R63, R64 and R66 research scripts.
Floating-point proposals only; exact admission is independent.
"""
import numpy as np
from numba import njit
GUARD=1e-12

# From R63/archive63.py
@njit(cache=True)
def graph(x,f):
 n=len(x)-1;p=np.zeros(n+1)
 for i in range(n):p[i+1]=p[i]+(x[i+1]-x[i])*(f[i+1]+f[i])*.5
 d=np.full((n+1,n+1),np.inf);ok=np.zeros((n+1,n+1),np.uint8)
 for i in range(n):
  lx=-np.inf;ux=np.inf;lf=-np.inf;uf=np.inf;lx5=-np.inf;ux5=np.inf;lf5=-np.inf;uf5=np.inf
  for j in range(i+1,n+1):
   m=j-i;s=(x[j]-x[i])/m;t=(f[j]-f[i])/m
   if lx<=s<=ux and lf<=t<=uf:
    ok[i,j]=1
    if lx5<=s<=ux5 and lf5<=t<=uf5:ok[i,j]=2
    d[i,j]=abs(p[j]-p[i]-(x[j]-x[i])*(f[j]+f[i])*.5) if m>1 else 0.
   v=.10-GUARD;u=.05-GUARD
   lx=max(lx,s-v/m);ux=min(ux,s+v/m);lf=max(lf,t-v/m);uf=min(uf,t+v/m)
   lx5=max(lx5,s-u/m);ux5=min(ux5,s+u/m);lf5=max(lf5,t-u/m);uf5=min(uf5,t+u/m)
   if lx>ux or lf>uf:break
 return d,ok,p[-1]

# From R63/archive63.py
@njit(cache=True)
def first_opt(d,ok,level,work):
 n=d.shape[0]-1;counts=np.zeros(n+1,np.int32)
 for i in range(n):
  for j in range(i+1,n+1):
   if ok[i,j]>=level:counts[i+1]+=1
 off=np.cumsum(counts);idx=np.empty(off[-1],np.int32);cost=np.empty(off[-1])
 for i in range(n):
  pos=off[i]
  for j in range(i+1,n+1):
   if ok[i,j]>=level:idx[pos]=j;cost[pos]=d[i,j];pos+=1
 prev=np.full(n+1,np.inf);prev[0]=0;parent=np.full((n+1,n+1),-1,np.int32);found=np.zeros(2,np.int32);out=np.full((2,n),-1,np.int32)
 for k in range(1,n+1):
  curr=np.full(n+1,np.inf)
  for i in range(k-1,n):
   if not np.isfinite(prev[i]):continue
   for q in range(off[i],off[i+1]):
    j=idx[q];v=prev[i]+cost[q]
    if v<curr[j]:curr[j]=v;parent[k,j]=i
  if k>=3:
   for u in range(2):
    eps=.01 if u==0 else .05
    if found[u]==0 and curr[n]<=(eps-GUARD)*abs(work):
     found[u]=k;j=n
     for t in range(k,0,-1):j=parent[t,j];out[u,t-1]=j
   if found[0] and found[1]:break
  prev=curr
 return found,out

# From R63/archive63.py
def normal(x,f):
 X=np.ptp(x);F=np.ptp(f)
 if min(X,F)<=0:raise ValueError('degenerate range')
 return np.r_[(x-x[0])/X,0.],np.r_[(f-f[0])/F,0.],X,F

# From R63/archive63.py
def optimize(x,f,eps,tau):
 xx,ff,*_=normal(x,f);d,ok,w=graph(xx,ff)
 if not np.isfinite(w) or abs(w)<1e-14:raise ValueError('zero or numerically negligible work')
 if eps not in (.01,.05) or tau not in (.05,.10):raise ValueError('registered tolerances only')
 counts,out=first_opt(d,ok,2 if tau==.05 else 1,w);u=0 if eps==.01 else 1;assert counts[u]>=3
 return out[u,:counts[u]]

# From R64/audit64.py
def required(x,f):return np.unique([0,np.argmin(x),np.argmax(x),np.argmin(f),np.argmax(f)]).astype(np.int32)

# From R64/audit64.py
@njit(cache=True)
def extended_graph(x,f,mandatory):
    d,ok,w=graph(x,f); n=len(x)-1; p=np.zeros(n+1)
    for i in range(n):p[i+1]=p[i]+(x[i+1]-x[i])*(f[i]+f[i+1])*.5
    end=n; m=len(mandatory)-1
    for i in range(n-1,-1,-1):
        while m>=0 and mandatory[m]>i:
            end=mandatory[m];m-=1
        for j in range(i+1,n+1):
            if ok[i,j]<2 or j>end:ok[i,j]=0;d[i,j]=np.inf;continue
            if j==i+1:d[i,j]=0.;continue
            mx=0.;dx=x[j]-x[i];df=f[j]-f[i]
            for k in range(i+1,j+1):
                t=(k-i)/(j-i);u=abs((p[k]-p[i])-dx*t*(f[i]+df*t*.5));mx=max(mx,u)
            d[i,j]=mx
    return d,ok,p[-1]

# From R63/goal_aware.py
@njit(cache=True)
def shortest(off,js,ds,lam):
 n=len(off)-1;s=np.full(n+1,np.inf);s[0]=0.;D=np.full(n+1,np.inf);D[0]=0.;K=np.full(n+1,n+1,np.int32);K[0]=0;pred=np.full(n+1,-1,np.int32)
 for i in range(n):
  for t in range(off[i],off[i+1]):
   j=js[t];v=D[i]+ds[t];k=K[i]+1;val=k+lam*v
   if val<s[j] or (val==s[j] and (k<K[j] or (k==K[j] and v<D[j]))):s[j]=val;D[j]=v;K[j]=k;pred[j]=i
 k=K[n];ii=np.empty(k,np.int32);j=n
 for t in range(k-1,-1,-1):j=pred[j];ii[t]=j
 return ii,D[n]

# From R63/goal_aware.py
@njit(cache=True)
def heuristic(off,js,ds):
 n=len(off)-1;best=np.arange(n,dtype=np.int32);bd=0.;budget=.01-GUARD
 a,v=shortest(off,js,ds,0.)
 if len(a)>=3 and v<=budget:return a,v,1
 lo=0.;hi=1.;runs=1
 for z in range(60):
  a,v=shortest(off,js,ds,hi);runs+=1
  if len(a)>=3 and v<=budget:
   if len(a)<len(best) or (len(a)==len(best) and v<bd):best=a;bd=v
   break
  lo=hi;hi*=2
 for z in range(16):
  mid=(lo+hi)/2;a,v=shortest(off,js,ds,mid);runs+=1
  if len(a)>=3 and v<=budget:
   hi=mid
   if len(a)<len(best) or (len(a)==len(best) and v<bd):best=a;bd=v
  else:lo=mid
 return best,bd,runs

# From R66/long_graph66.py
STEPS=np.array(list(range(1,17))+[24,32,48,64,96,128,192,256],dtype=np.int64)

# From R66/long_graph66.py
@njit(cache=True)
def sparse_edges(x,f):
 n=len(x);xr=np.max(x)-np.min(x);fr=np.max(f)-np.min(f);xx=np.empty(n+1);ff=np.empty(n+1);xx[:n]=(x-x[0])/xr;ff[:n]=f/fr;xx[n]=xx[0];ff[n]=ff[0];p=np.zeros(n+1)
 for i in range(n):p[i+1]=p[i]+(xx[i+1]-xx[i])*(ff[i+1]+ff[i])/2
 mand=np.zeros(n+1,np.bool_);mand[0]=True;mand[n]=True;mand[np.argmin(x)]=True;mand[np.argmax(x)]=True;mand[np.argmin(f)]=True;mand[np.argmax(f)]=True
 nextm=np.empty(n,np.int64);v=n
 for i in range(n-1,-1,-1):
  nextm[i]=v
  if mand[i]:v=i
 off=np.zeros(n+1,np.int64);js=np.empty(n*(len(STEPS)+1),np.int32);ds=np.empty(n*(len(STEPS)+1));pos=0
 for i in range(n):
  stop=min(n,i+256,nextm[i]);at=0
  for k in range(len(STEPS)+1):
   m=STEPS[k] if k<len(STEPS) else stop-i;j=i+m
   if j>stop:continue
   if k==len(STEPS) and (j!=nextm[i] or m in STEPS):continue
   good=True;peak=0.;dx=xx[j]-xx[i];df=ff[j]-ff[i]
   if m>1:
    for t in range(i+1,j+1):
     u=(t-i)/m
     if abs(xx[t]-xx[i]-u*dx)>.05-1e-12 or abs(ff[t]-ff[i]-u*df)>.05-1e-12:good=False;break
     peak=max(peak,abs(p[t]-p[i]-dx*u*(ff[i]+df*u*.5)))
   if good:
    js[pos]=j;ds[pos]=peak/abs(p[-1]);pos+=1
  off[i+1]=pos
 return off,js[:pos],ds[:pos]

