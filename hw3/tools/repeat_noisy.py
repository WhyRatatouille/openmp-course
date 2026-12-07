#!/usr/bin/env python3
"""One additional five-run batch for configurations with >10% time spread.

Original CSVs are archived; all old and new samples enter the final aggregates.
Only time is used for heat, RESULT (bandwidth) for STREAM.
"""
import csv
import json
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
archive = ROOT / "results/attempt1"
archive.mkdir(exist_ok=True)
repeat_dir = ROOT / "results/repeats"
repeat_dir.mkdir(exist_ok=True)
evidence = ROOT.parent / "evidence/hw3-2026-12-08"
records = []
for name in ("stream", "strong", "weak", "small", "bind"):
    source = ROOT / f"results/{name}.csv"
    shutil.copyfile(source, archive / source.name)
    shutil.copyfile(source.with_suffix(".meta.json"), archive / (name + ".meta.json"))
    with source.open(newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    keys = [field for field in fields if field not in ("rep", "time", "result")]
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row[key] for key in keys), []).append(row)
    for index, (values, samples) in enumerate(groups.items()):
        column = "result" if name == "stream" else "time"
        numbers = [float(row[column]) for row in samples]
        scatter = (max(numbers) - min(numbers)) / median(numbers)
        if scatter <= 0.1:
            continue
        params = dict(zip(keys, values))
        out = repeat_dir / f"{name}-{index:03d}.csv"
        command = [sys.executable, "../tools/bench.py", "--threads", params["threads"],
                   "--repeat", "5", "--warmup", "1", "--out", str(out)]
        if name == "stream":
            command += ["--cmd", "./build/stream"]
        else:
            method = params.get("method", "B")
            size = "weak" if name == "weak" else "128" if name == "small" else "strong"
            steps = "5000" if name == "small" else "50"
            command += ["--cmd", f"./build/heat 7 {method} {size} {steps}"]
        for key in keys:
            if key == "method":
                # Preserve the method column in each repeat CSV.
                command += ["--set", "method=" + params[key]]
            elif key != "threads":
                command += ["--env", key + "=" + params[key]]
        print(name, params, f"initial spread={scatter:.1%}", flush=True)
        with (evidence / f"repeat-{name}-{index:03d}.log").open("w") as log:
            subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
        with out.open(newline="") as handle:
            new = list(csv.DictReader(handle))
        offset = max(int(row["rep"]) for row in samples)
        for row in new:
            row["rep"] = str(offset + int(row["rep"]))
        rows.extend(new)
        records.append(dict(series=name, configuration=params, initial_scatter=scatter,
                            additional_samples=len(new), source=str(out.relative_to(ROOT))))
    with source.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    metadata = [json.loads((archive / (name + ".meta.json")).read_text())]
    metadata.extend(json.loads(path.read_text())
                    for path in sorted(repeat_dir.glob(name + "-*.meta.json")))
    source.with_suffix(".meta.json").write_text(json.dumps(dict(
        runs=metadata, aggregation="All initial and repeat samples; no discarded observations",
        initial_csv="attempt1/" + source.name), indent=2) + "\n")
(evidence / "adaptive-repeats.json").write_text(json.dumps(records, indent=2) + "\n")
print("Additional batches:", len(records))
