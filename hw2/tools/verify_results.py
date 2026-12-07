#!/usr/bin/env python3
"""Verify completeness and provenance of HW2's measured artifacts."""
from pathlib import Path
import collections,csv,hashlib,json,math,re,subprocess
R=Path.cwd();H=R/'hw2';D=H/'results';E=R/'evidence/hw2-2026-12-08'
def read(p):
 with p.open() as f:return list(csv.DictReader(f))
total=0
for name,count in [('methods',200),('sigma',60),('review',100),('methods_long',40),('hunt2_perf',40),('merge',120)]:
 initial=read(D/(name+'_initial.csv'));final=read(D/(name+'.csv'))
 assert len(initial)==count and final[:count]==initial,(name,'initial data not preserved')
 groups=collections.defaultdict(list)
 for x in final:
  if name=='merge':key=(x['threads'],x['n'],x['variant'])
  else:key=tuple(x[k] for k in x if k not in ['time','rep','result'])
  groups[key].append(x)
  assert math.isfinite(float(x['time'])) and float(x['time'])>0
 for k,v in groups.items():
  assert len(v) in [5,10] and sorted(int(x['rep']) for x in v)==list(range(1,len(v)+1)),(name,k)
 total+=len(final)
 assert len({x['result'] for x in final})>=1
 if name=='merge':
  for x in final:
   phase=sum(float(x[k]) for k in ['init','deposit','merge','release'])
   assert all(float(x[k])>=0 for k in ['init','deposit','merge','release'])
   assert phase<=float(x['time'])+2e-6,(name,x)
assert total==970,total
repeats=json.loads((E/'adaptive-repeats.json').read_text())
assert len(repeats)==82
for record in repeats:
 rows=read(H/record['raw']);assert len(rows)==5
 assert (R/record['log']).is_file()
hunt=read(D/'hunt_tsan.csv')
assert len(hunt)==170 and all(x['fatal']=='0' for x in hunt)
g=collections.defaultdict(list)
for x in hunt:g[x['fragment'],x['version'],x['requested_threads'],x['n']].append(x)
assert all(len(v)==5 for v in g.values())
for x in hunt:
 assert (H/x['log']).is_file()
 if int(x['fragment']) in [1,4,5,6,7]:assert int(x['race_reports'])>0
 if int(x['fragment']) in [2,3,8]:assert int(x['race_reports'])==0
for x in read(D/'review_precision.csv'):
 assert float(x['double_adapter_error'])<=float(x['tolerance'])
 assert float(x['float_vs_quantized_ref'])>float(x['tolerance'])
for doc in [H/'REPORT.md',H/'SOURCES.md',H/'review/source.md']:
 text=doc.read_text()
 for link in re.findall(r'\]\(([^)]+)\)',text):
  if not link.startswith('http'):assert (doc.parent/link).exists(),(doc,link)
before=(E/'report-before.md').read_text();after=(H/'REPORT.md').read_text()
prefix=before.split('## 7. Охота',1)[0].split('\n',1)[1].rstrip()
assert after.split('### Фактически выполненные проверки',1)[0].rstrip()==prefix
for p in (H/'src').iterdir():
 if p.suffix in ['.c','.h']:
  original=subprocess.check_output(['git','show','f1c128f:hw2/src/'+p.name])
  assert p.read_bytes().replace(b'\r\n',b'\n')==original.replace(b'\r\n',b'\n'),p
assert hashlib.sha256((H/'review/external.c').read_bytes()).hexdigest()=='30a5a694811467573bacf2f689d515bb25818c207a68956d6d1ec0f19a7ce6da'
assert 'template:unfilled' not in after
for p in (H/'tools').glob('*.py'):compile(p.read_text(),str(p),'exec')
message=f'''HW2 verification passed.
Prediction and original description preserved exactly (apart from the unfilled marker).
Original C sources, fixes and headers match prediction commit f1c128f.
Unchanged upstream procedure SHA256 verified.
All initial observations preserved, no discarded samples.
Performance observations: {total}; groups contain five or ten repeats.
TSan matrix: 170 runs, five repetitions per configuration, no runtime failures.
Double adapter passes precision tolerance; native float limitation recorded separately.
Relative report links and Python helper syntax verified.
'''
(E/'verification.txt').write_text(message)
print(message)
