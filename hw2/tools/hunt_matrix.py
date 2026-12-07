#!/usr/bin/env python3
"""Repeated TSan evidence for all originals; never run implicitly in normal CI."""
import argparse,csv,os,re,shlex,subprocess
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--archer',default='');ap.add_argument('--cc',default='clang')
ap.add_argument('--cflags',default='-g -O1 -std=c11 -fsanitize=thread -fopenmp');ap.add_argument('--ldflags',default='-lm')
ap.add_argument('--sizes',default='1000,100000');ap.add_argument('--repeat',type=int,default=5);ap.add_argument('--timeout',type=int,default=30);a=ap.parse_args()
if a.repeat<5:ap.error('At least five repeats are required.')
logdir=Path('results/hunt_logs');logdir.mkdir(parents=True,exist_ok=True)
# The original hunt7 explicitly requests two threads; OMP_NUM_THREADS=4 cannot change it.
# Keep it unchanged and additionally compile a labelled team=4 derivative under build/.
text=Path('src/hunt7.c').read_text(encoding='utf-8');assert 'num_threads(2)' in text
Path('build/hunt7_team4.c').write_text(text.replace('num_threads(2)','num_threads(4)'),encoding='utf-8')
subprocess.run([a.cc,*shlex.split(a.cflags),'build/hunt7_team4.c','-o','build/hunt7_team4_tsan',*shlex.split(a.ldflags)],check=True)
failed=False
with open('results/hunt_tsan.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['fragment','version','requested_threads','effective_threads','n','rep','exit_code','race_reports','fatal','result','log'])
 for h in range(1,9):
  for p in [2,4]:
   cases=[('original',f'./build/hunt{h}_tsan',2 if h==7 else p)]
   if h==7 and p==4:cases.append(('explicit_team4','./build/hunt7_team4_tsan',4))
   for label,exe,effective in cases:
    for n in map(int,a.sizes.split(',')):
     for rep in range(1,a.repeat+1):
      env=dict(os.environ,OMP_NUM_THREADS=str(p),OMP_DYNAMIC='FALSE',TSAN_OPTIONS='ignore_noninstrumented_modules=1 halt_on_error=0 exitcode=66 history_size=4')
      if a.archer:env['OMP_TOOL_LIBRARIES']=a.archer
      logfile=logdir/f'hunt{h}-{label}-p{p}-n{n}-r{rep}.log'
      try:
       run=subprocess.run([exe,str(n)],env=env,capture_output=True,text=True,timeout=a.timeout)
       out=run.stdout+run.stderr;code=run.returncode
      except subprocess.TimeoutExpired as e:
       out='TIMEOUT\n'+str(e.stdout or '')+str(e.stderr or '');code=124
      logfile.write_text(out,encoding='utf-8');fatal=bool(re.search(r'FATAL:|CHECK failed|TIMEOUT|Segmentation fault',out))
      reports=len(re.findall(r'WARNING: ThreadSanitizer: data race',out));result=re.search(r'^RESULT (\S+)',out,re.M)
      failed |= fatal or (code not in [0,66]) or (code==66 and not reports)
      w.writerow([h,label,p,effective,n,rep,code,reports,int(fatal),result.group(1) if result else '',str(logfile)]);f.flush()
if failed:raise SystemExit('Some runs timed out or the analysis environment failed; inspect saved logs.')
