#!/usr/bin/env python3
"""Preserve first series and add five repeats to configurations with >10% spread."""
from pathlib import Path
import collections,csv,datetime,json,os,random,re,shutil,statistics as st,subprocess,sys
H=Path.cwd();E=H.parent/'evidence/hw2-2026-12-08';outdir=H/'results/repeats';outdir.mkdir(exist_ok=True)
def load(p):
 with p.open() as f:
  reader=csv.DictReader(f);return reader.fieldnames,list(reader)
def write(p,header,rows):
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=header,lineterminator='\n');w.writeheader();w.writerows(rows)
def spread(v):
 med=st.median(v);return 100*(max(v)-min(v))/med if med>0 else 0
records=[]
for dataset in ['methods','sigma','review','methods_long','hunt2_perf','merge']:
 p=H/f'results/{dataset}.csv';initial=H/f'results/{dataset}_initial.csv'
 if initial.exists():raise RuntimeError('Initial backup already exists; refusing an ambiguous rerun')
 shutil.copyfile(p,initial);header,rows=load(p)
 if dataset!='merge':
  meta=json.loads(p.with_suffix('.meta.json').read_text());shutil.copyfile(p.with_suffix('.meta.json'),initial.with_suffix('.meta.json'))
 params=header[1:-3] if dataset!='merge' else ['n','variant']
 groups=collections.defaultdict(list)
 for x in rows:groups[tuple(x[k] for k in ['threads',*params])].append(x)
 cases=[]
 for key,v in groups.items():
  values=[float(x['time']) for x in v]
  if len(v)!=5 or any(not __import__('math').isfinite(t) or t<=0 for t in values):raise RuntimeError((dataset,key,'invalid data'))
  spreads=[spread(values)]
  if dataset=='merge':spreads += [spread([float(x[c]) for x in v]) for c in ['init','deposit','merge','release']]
  if max(spreads)>10:cases.append((key,v,max(spreads)))
 random.Random(7).shuffle(cases)
 for index,(key,v,oldspread) in enumerate(cases):
  config=dict(zip(['threads',*params],key));target=outdir/f'{dataset}-{index:03d}.csv';log=E/f'repeat-{dataset}-{index:03d}.log'
  if dataset!='merge':
   cmd=[sys.executable,'../tools/bench.py','--cmd',meta['cmd'],'--threads',config['threads']]
   for name in params:cmd+=['--set',name+'='+config[name]]
   cmd+=['--repeat','5','--warmup','1','--out',str(target.relative_to(H))]
   with log.open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
   extra_header,extra=load(target);assert extra_header==header
  else:
   env=dict(os.environ,OMP_NUM_THREADS=config['threads'],OMP_DYNAMIC='FALSE',OMP_PROC_BIND='FALSE',CIC_PROFILE='1')
   extra=[]
   with log.open('w') as f:
    for rep in range(6):
     cmd=['./build/cic',config['variant'],'private',config['n']]
     out=subprocess.run(cmd,env=env,capture_output=True,text=True,check=True).stdout;f.write(out+'\n')
     phase=re.search(r'^PHASE INIT (\S+) DEPOSIT (\S+) MERGE (\S+) RELEASE (\S+)$',out,re.M)
     t=re.search(r'^TIME (\S+)$',out,re.M);result=re.search(r'^RESULT (\S+)$',out,re.M)
     if not (phase and t and result):raise RuntimeError('Missing phase output')
     if rep:extra.append(dict(zip(header,[config['threads'],config['n'],config['variant'],str(rep),*phase.groups(),t.group(1),result.group(1)])))
   write(target,header,extra)
  for x in extra:x['rep']=str(int(x['rep'])+5)
  rows.extend(extra)
  records.append(dict(dataset=dataset,config=config,initial_spread_pct=oldspread,raw=str(target.relative_to(H)),log=str(log.relative_to(H.parent))))
  print('REPEATED',dataset,config,'initial spread',round(oldspread,1),flush=True)
 write(p,header,rows)
 if dataset!='merge':
  meta['adaptive_repeats']=[x for x in records if x['dataset']==dataset];p.with_suffix('.meta.json').write_text(json.dumps(meta,indent=2))
(E/'adaptive-repeats.json').write_text(json.dumps(records,indent=2))
print('ADAPTIVE_REPEATS_COMPLETE',len(records))
