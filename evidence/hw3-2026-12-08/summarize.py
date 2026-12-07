import csv
import json
from pathlib import Path
import re
from statistics import median

root = Path.cwd()


def load(name, key):
    groups = {}
    for row in csv.DictReader((root / "results" / name).open()):
        groups.setdefault(tuple(row[k] for k in key), []).append(row)
    return groups


def stat(rows, field="time"):
    a = [float(r[field]) for r in rows]
    return [round(median(a), 9), round(min(a), 9), round(max(a), 9), len(a)]


data = {}
for name, keys in [("stream", ["threads"]), ("strong", ["method", "threads"]),
                   ("weak", ["method", "threads"]), ("small", ["method", "threads"]),
                   ("bind", ["OMP_PROC_BIND", "threads"])]:
    g = load(name + ".csv", keys)
    data[name] = {":".join(k): stat(v, "result" if name == "stream" else "time")
                  for k, v in g.items()}
    data[name + "_residual_noise"] = sum((s[2] - s[1]) / s[0] > .1 for s in data[name].values())
    data[name + "_sample_count"] = sum(len(v) for v in g.values())
data["overhead_parallel_us"] = {}
for p in (1, 2, 4, 6, 8, 14, 19, 20):
    samples = []
    for file in (root / "results").glob(f"overhead-p{p}-r*.log"):
        samples.append(float(re.search(r"^parallel\s+(\S+)", file.read_text(), re.M)[1]))
    if samples:
        data["overhead_parallel_us"][p] = [median(samples), min(samples), max(samples)]
    paired = root / f"results/paired-small-p{p}.csv"
    if paired.exists():
        data[f"paired_{p}"] = {k[0]: stat(v) for k, v in load(paired.name, ["method"]).items()}
if (root / "results/bind_control.csv").exists():
    data["bind_control"] = {k[0]: stat(v) for k, v in load("bind_control.csv", ["OMP_PROC_BIND"]).items()}
if (root / "results/native-audit/summary.json").exists():
    data["native_audit"] = json.loads((root / "results/native-audit/summary.json").read_text())
print(json.dumps(data, ensure_ascii=False, indent=2))
