import csv
import hashlib
import json
import math
from pathlib import Path
import re

repo = Path(__file__).resolve().parents[2]
hw = repo / "hw3"
total = 0
for name in ("stream", "strong", "weak", "small", "bind"):
    rows = list(csv.DictReader((hw / f"results/{name}.csv").open()))
    assert rows
    for row in rows:
        assert float(row['time']) > 0 and math.isfinite(float(row['time']))
        assert math.isfinite(float(row['result']))
    metadata = json.loads((hw / f"results/{name}.meta.json").read_text())
    expected = sum(int(run['repeat']) * len(run['threads']) *
                   math.prod(len(v) for v in run['set'].values()) *
                   math.prod(len(v) for v in run['env_sweep'].values())
                   for run in metadata['runs'])
    assert len(rows) == expected, (name, len(rows), expected)
    total += len(rows)
    print(name, len(rows), "valid samples, metadata match")
assert total == 885
sources = (hw / "SOURCES.md").read_text(encoding="utf-8-sig")
for path, digest in re.findall(r'\| (review/[^ |]+) \| [^|]+ \| ([0-9a-f]{64}) \|', sources):
    assert hashlib.sha256((hw / path).read_bytes()).hexdigest() == digest, path
    print(path, "original SHA256 matches")
assert len(list((hw / 'plots').glob('*.png'))) == 8
print('8 plots; artifact checks OK')
