#!/usr/bin/env python3
"""Prevent accidental performance measurements before the prediction commit."""
from pathlib import Path
import subprocess,re,sys
repo=Path(__file__).resolve().parents[2]
def section(t):
 m=re.search(r'^## 1\. Прогноз\s*\n(.*?)(?=^## 2\.)',t,re.M|re.S)
 return re.sub(r'<!--.*?-->','',m.group(1),flags=re.S).strip() if m else ''
try:
 saved=subprocess.check_output(['git','show','HEAD:hw2/REPORT.md'],cwd=repo,stderr=subprocess.DEVNULL).decode()
except subprocess.CalledProcessError:
 sys.exit('First commit the numeric HW2 prediction, then run benchmarks.')
current=(repo/'hw2/REPORT.md').read_text(encoding='utf-8')
if len(section(saved))<200 or section(saved)!=section(current):
 sys.exit('Commit the current numeric prediction before running performance experiments.')
print('Committed numeric prediction verified.')
