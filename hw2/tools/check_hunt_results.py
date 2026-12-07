#!/usr/bin/env python3
"""Attach deterministic/statistical checks to the saved TSan matrix."""
from pathlib import Path
import csv,math,subprocess,re,os
R=Path.cwd();H=R/'hw2';E=R/'evidence/hw2-2026-12-08'
with (H/'results/hunt_tsan.csv').open() as f:rows=list(csv.DictReader(f))
ref6={}
for n in {int(x['n']) for x in rows if x['fragment']=='6'}:
 out=subprocess.run(['./build/fix6',str(n)],cwd=H,env=dict(os.environ,OMP_NUM_THREADS='1'),capture_output=True,text=True,check=True).stdout
 (E/f'fix6-reference-n{n}.log').write_text(out);ref6[n]=float(re.search(r'^RESULT (\S+)',out,re.M).group(1))
def simpson(n):
 f=lambda x:math.exp(-x*x)*math.cos(3*x)
 h=2/n
 return (f(0)+sum((4 if i%2 else 2)*f(i*h) for i in range(1,n))+f(2))*h/3
ref1={n:simpson(n) for n in {int(x['n']) for x in rows if x['fragment']=='1'}}
fields=['fragment','version','requested_threads','effective_threads','n','rep','result','expected','abs_error','tolerance','outside_tolerance','race_reports','log']
with (H/'results/hunt_numerical.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(fields)
 for x in rows:
  h=int(x['fragment']);n=int(x['n']);s=x['result']
  expected={1:ref1.get(n,0),2:math.sqrt(math.pi)/2*math.erf(1),3:n//3-1,4:0,5:0,6:ref6.get(n,0),7:n*(n-1)/2,8:2.5*math.sqrt(2)}[h]
  tol={1:1e-10,2:6*math.sqrt(.75*.25/n),3:0,4:1e-10,5:(10/(n-1))**2/6+1e-8,6:1e-10*max(1,abs(expected)),7:0,8:1e-8}[h]
  error=abs(float(s)-expected) if s else math.nan
  w.writerow([x['fragment'],x['version'],x['requested_threads'],x['effective_threads'],n,x['rep'],s,expected,error,tol,int(error>tol) if s else '',x['race_reports'],x['log']])
print('Hunt numerical evidence linked to all recorded runs.')
