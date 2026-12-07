#!/usr/bin/env python3
"""Two speedup bases and private-grid phase costs, after experiments."""
import csv,collections,statistics as st
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def read(n):
 with open('results/'+n+'.csv') as f:return list(csv.DictReader(f))
g=collections.defaultdict(list)
for x in read('methods'):g[x['method'],int(x['threads']),x['n']].append(float(x['time']))
Path('plots').mkdir(exist_ok=True)
fig,ax=plt.subplots(figsize=(9,5),layout='constrained')
with open('results/methods_summary.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['method','threads','n','median','min','max','speedup_own','speedup_seq','efficiency_own','spread_pct'])
 for method in sorted({k[0] for k in g}):
  for n in sorted({k[2] for k in g if k[0]==method}):
   ps=sorted(k[1] for k in g if k[0]==method and k[2]==n);speeds=[]
   for p in ps:
    v=g[method,p,n];m=st.median(v);own=st.median(g[method,1,n])/m;seq=st.median(g['seq',1,n])/m;speeds.append(seq)
    w.writerow([method,p,n,m,min(v),max(v),own,seq,own/p,100*(max(v)-min(v))/m])
   ax.plot(ps,speeds,'o-',label=method+' N='+n)
ax.set(xlabel='Threads',ylabel='T(seq, 1) / T(method, p)',title='Speedup relative to sequential CIC');ax.legend();fig.savefig('plots/methods_vs_seq.png',dpi=150);plt.close(fig)
g=collections.defaultdict(list)
for x in read('merge'):g[int(x['threads']),int(x['n'])].append(x)
fig,ax=plt.subplots(figsize=(9,5),layout='constrained')
with open('results/merge_summary.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['threads','n','particles_per_node','init','deposit','merge','release','time','merge_fraction'])
 for p in sorted({k[0] for k in g}):
  ns=sorted(k[1] for k in g if k[0]==p);ratios=[]
  for n in ns:
   v=g[p,n];med={c:st.median(float(x[c]) for x in v) for c in ['init','deposit','merge','release','time']}
   # Variant 7 has 1048576 nodes. The phase collector is configured for this assignment.
   w.writerow([p,n,n/1048576,*[med[c] for c in ['init','deposit','merge','release','time']],med['merge']/med['time']]);ratios.append(med['merge']/med['deposit'])
  ax.plot([n/1048576 for n in ns],ratios,'o-',label=f'p={p}')
ax.axhline(1,color='grey',ls='--');ax.set(xscale='log',yscale='log',xlabel='Particles per grid node',ylabel='Merge / deposit time',title='Private grids: when merging dominates');ax.legend();fig.savefig('plots/merge_cost.png',dpi=150)
