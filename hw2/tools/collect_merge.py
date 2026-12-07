#!/usr/bin/env python3
"""Collect explicit private-grid phases; run only after the prediction commit."""
import argparse,csv,os,re,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--variant',type=int,default=7);ap.add_argument('--repeat',type=int,default=5)
ap.add_argument('--n',default='1000,10000,100000,1000000,5000000,20000000');a=ap.parse_args()
if a.repeat<5:ap.error('At least five measured repeats are required.')
subprocess.run(['python3','tools/require_forecast.py'],check=True)
Path('results').mkdir(exist_ok=True)
with open('results/merge.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['threads','n','variant','rep','init','deposit','merge','release','time','result'])
 for n in map(int,a.n.split(',')):
  for p in [1,2,4,8]:
   env=dict(os.environ,OMP_NUM_THREADS=str(p),OMP_DYNAMIC='FALSE',OMP_PROC_BIND='FALSE',CIC_PROFILE='1')
   for rep in range(a.repeat+1):
    out=subprocess.run(['./build/cic',str(a.variant),'private',str(n)],env=env,capture_output=True,text=True,check=True).stdout
    phase=re.search(r'^PHASE INIT (\S+) DEPOSIT (\S+) MERGE (\S+) RELEASE (\S+)$',out,re.M)
    t=re.search(r'^TIME (\S+)$',out,re.M); result=re.search(r'^RESULT (\S+)$',out,re.M)
    if not (phase and t and result):raise RuntimeError('Missing phase or result output')
    if rep:w.writerow([p,n,a.variant,rep,*phase.groups(),t.group(1),result.group(1)]);f.flush()
