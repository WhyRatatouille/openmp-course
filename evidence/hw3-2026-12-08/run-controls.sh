set -eu
run=$(cat /mnt/d/openmp/hw3-run-path.txt)
cp /mnt/d/openmp/student-repo-preliminary/hw3/tools/paired.c "$run/hw3/tools/"
cp /mnt/d/openmp/student-repo-preliminary/hw3/tools/bind_control.py "$run/hw3/tools/"
cp /mnt/d/openmp/student-repo-preliminary/hw3/Makefile "$run/hw3/Makefile"
cp /mnt/d/openmp/student-repo-preliminary/evidence/hw3-2026-12-08/summarize.py "$run/evidence/hw3-2026-12-08/"
cd "$run/hw3"
make control-small WERROR=-Werror > ../evidence/hw3-2026-12-08/paired-control.log 2>&1
python3 tools/bind_control.py > ../evidence/hw3-2026-12-08/bind-control.log 2>&1
python3 - <<'PY'
import json
from pathlib import Path
for name in ('stream', 'strong', 'weak', 'small', 'bind'):
    original = json.loads(Path('results/attempt1', name + '.meta.json').read_text())
    runs = [original] + [json.loads(p.read_text()) for p in sorted(Path('results/repeats').glob(name + '-*.meta.json'))]
    Path('results', name + '.meta.json').write_text(json.dumps(dict(runs=runs,
        aggregation='All initial and repeat samples; no discarded observations',
        initial_csv='attempt1/' + name + '.csv'), indent=2) + '\n')
PY
python3 ../evidence/hw3-2026-12-08/summarize.py > ../evidence/hw3-2026-12-08/summary.json
echo CONTROLS_COMPLETE
