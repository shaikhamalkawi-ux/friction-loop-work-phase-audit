from pathlib import Path
import argparse, numpy as np, matplotlib.pyplot as plt
from run_multirate_v2 import load,moments,direct
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
t,f,tx,x,_=load(a.source);xc,A,B=moments(t,tx,x);c=(f[1:]+f[:-1])/2*np.diff(xc);fine,*_=direct(t,f,tx,x);d=fine-c;bound=np.abs(np.diff(f)/np.diff(t))*B
fig,axs=plt.subplots(1,3,figsize=(10.4,3.25),layout='constrained')
ax=axs[0];tt=[0,.33,.7,1];xx=[0,.75,-.25,0];ax.plot(tt,xx,'o-',color='#17658a',label='Fine displacement');ax.plot([0,1],[0,0],'--',color='#525252',label='Endpoint chord');ax.fill_between(tt,xx,0,color='#17658a',alpha=.18);ax.set(xlabel='Normalized cell time',ylabel='Illustrative displacement',title='(a) Signed area');ax.legend(fontsize=7,loc='upper right')
ax=axs[1];ax.plot(t[1:],np.cumsum(d)*1e6,color='#17658a',lw=1);ax.axhline(0,color='gray',lw=.5);ax.set(xlabel='Time (s)',ylabel='Signed defect (µJ)',title='(b) Prefix discrepancy')
ax=axs[2];ax.plot(t[1:],np.cumsum(abs(d))*1e6,color='#17658a',label='Absolute local defects');ax.plot(t[1:],np.cumsum(bound)*1e6,'--',color='#ba641f',label='Sum of local bounds');ax.set(xlabel='Time (s)',ylabel='Cumulative magnitude (µJ)',title='(c) Cancellation diagnostic');ax.legend(fontsize=7,loc='upper left')
for ax in axs:ax.tick_params(labelsize=8);ax.title.set_fontsize(10);ax.xaxis.label.set_size(9);ax.yaxis.label.set_size(9);ax.grid(alpha=.18)
fig.savefig(a.out,bbox_inches='tight');plt.close(fig)
