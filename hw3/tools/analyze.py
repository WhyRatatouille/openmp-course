#!/usr/bin/env python3
"""Summarize the five HW3 series; no solver launches or generated measurements."""
import argparse
import csv
import math
from pathlib import Path
import re
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def load(name, parameter=None, value="time"):
    groups = {}
    with (ROOT / "results" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            p = int(row["threads"])
            seconds, result = float(row["time"]), float(row["result"])
            if seconds <= 0 or not math.isfinite(seconds) or not math.isfinite(result):
                raise ValueError(f"Invalid sample in {name}: {row}")
            key = row[parameter] if parameter else "triad"
            groups.setdefault(key, {}).setdefault(p, []).append(float(row[value]))
    if not groups:
        raise ValueError(f"Empty series: {name}")
    stats = {}
    for key, series in groups.items():
        stats[key] = {}
        for p, samples in sorted(series.items()):
            if len(samples) < 5:
                raise ValueError(f"{name}: {key}, p={p}: fewer than five samples")
            mid = median(samples)
            stats[key][p] = (mid, min(samples), max(samples))
            if (max(samples) - min(samples)) / mid > 0.1:
                print(f"Repeat recommended: {name}, {key}, p={p}: spread >10%")
    return stats


def graph(groups, filename, ylabel, convert=None, ideal=False):
    fig, axis = plt.subplots(figsize=(8, 4.8))
    ticks = set()
    highest = 0.0
    for label, series in groups.items():
        points = []
        for p, (mid, low, high) in sorted(series.items()):
            y, lo, hi = convert(label, p, mid, low, high) if convert else (mid, low, high)
            points.append((p, y, lo, hi))
            highest = max(highest, hi)
            ticks.add(p)
        xs, ys, lows, highs = zip(*points)
        axis.errorbar(xs, ys, yerr=[[y - lo for y, lo in zip(ys, lows)],
                                   [hi - y for y, hi in zip(ys, highs)]],
                      marker="o", capsize=3, label=label)
    if ideal:
        axis.plot(sorted(ticks), sorted(ticks), "k--", alpha=0.4, label="ideal S=p")
        axis.set_ylim(0, highest * 1.15)
    axis.set(xlabel="OpenMP threads", ylabel=ylabel, xticks=sorted(ticks))
    axis.grid(alpha=0.3)
    axis.legend()
    fig.tight_layout()
    fig.savefig(ROOT / "plots" / filename, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", type=int, default=7)
    parser.add_argument("--steps", type=int, default=50)
    parser.add_argument("--small-steps", type=int, default=5000)
    args = parser.parse_args()
    variants = re.findall(r"\{'([DM])',\s*(\d+),\s*(\d+),\s*([\d.]+),\s*(\d+),\s*(\d+)\}",
                          (ROOT / "src/heat.c").read_text(encoding="utf-8"))
    if not 1 <= args.variant <= len(variants) or min(args.steps, args.small_steps) <= 0:
        parser.error("Invalid variant or step count")
    bc, _, _, _, ns, _ = variants[args.variant - 1]
    last = int(ns) - (bc == "D")
    updates = last * last * args.steps
    stream = load("stream", value="result")
    strong = load("strong", "method")
    weak = load("weak", "method")
    small = load("small", "method")
    bind = load("bind", "OMP_PROC_BIND")
    seq = strong["seq"][1][0]
    (ROOT / "plots").mkdir(exist_ok=True)
    graph(stream, "stream_bandwidth.png", "STREAM triad, GB/s")
    graph(strong, "strong_time.png", "Time, s")
    graph(strong, "strong_speedup.png", "Speedup: seq(1) / T(p)",
          lambda label, p, mid, low, high: (seq / mid, seq / high, seq / low), ideal=True)
    graph(weak, "weak_time.png", "Time, s (fixed work per thread)")
    graph(weak, "weak_efficiency.png", "Weak efficiency: T(1) / T(p)",
          lambda label, p, mid, low, high: tuple(weak[label][1][0] / t
                                                for t in (mid, high, low)))
    graph(small, "small_time.png", "Time, s (N=128)")
    graph(bind, "bind_time.png", "Time, s (OMP_PLACES=cores)")
    paired = {}
    for path in sorted((ROOT / "results").glob("paired-small-p*.csv")):
        with path.open(newline="") as handle:
            samples = {}
            for row in csv.DictReader(handle):
                samples.setdefault((row["method"], int(row["threads"])), []).append(float(row["time"]))
        for (method, p), times in samples.items():
            paired.setdefault(method, {})[p] = (median(times), min(times), max(times))
    if paired:
        graph(paired, "small_control_time.png", "Time, s (interleaved within process)")
    rows = []
    for method, series in strong.items():
        for p, (mid, low, high) in sorted(series.items()):
            speedup = seq / mid
            karp = (1 / speedup - 1 / p) / (1 - 1 / p) if p > 1 else ""
            gb16, gb24 = 16 * updates / mid / 1e9, 24 * updates / mid / 1e9
            triad = stream["triad"][p][0]
            rows.append([method, p, mid, low, high, speedup, karp,
                         updates / mid / 1e6, gb16, gb24, gb16 / triad, gb24 / triad])
    with (ROOT / "results/strong_summary.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["method", "threads", "median_s", "min_s", "max_s", "speedup_seq",
                         "karp_flatt", "Mupd_s", "GB_s_16", "GB_s_24", "fraction_stream_16",
                         "fraction_stream_24"])
        writer.writerows(rows)
    table = ["# ДЗ3: сводка измерений", "",
             f"V={args.variant}, N={ns}, steps={args.steps}; база seq(1)={seq:.6g} с.", "",
             "## STREAM triad", "", "| p | Медиана, ГБ/с | min–max |", "|---|---:|---|"]
    for p, (mid, low, high) in sorted(stream["triad"].items()):
        table.append(f"| {p} | {mid:.3f} | {low:.3f}–{high:.3f} |")
    table += ["", "## Сильное масштабирование", "",
              "| Метод | p | Медиана, с | min–max, с | S_seq | e(p) | 16 Б: ГБ/с | 24 Б: ГБ/с | Доли STREAM, 16 / 24 Б |",
              "|---|---|---|---|---|---|---|---|---|"]
    for method, p, mid, low, high, speedup, karp, _, gb16, gb24, f16, f24 in rows:
        e = f"{karp:.4f}" if karp != "" else "—"
        table.append(f"| {method} | {p} | {mid:.6g} | {low:.6g}–{high:.6g} | {speedup:.3f} | {e} | {gb16:.3f} | {gb24:.3f} | {f16:.3f} / {f24:.3f} |")
    table += ["", "## Цена дополнительного региона на малой сетке", "",
              "Оценка (median TA − median TB) / steps; включает различия организации синхронизации, не является изолированным измерением fork/join.", "",
              "| p | TA/TB | Оценка, мкс |", "|---|---:|---:|"]
    for p, (ta, _, _) in sorted(small["A"].items()):
        tb = small["B"][p][0]
        table.append(f"| {p} | {ta / tb:.3f} | {(ta - tb) / args.small_steps * 1e6:.3f} |")
    if paired:
        table += ["", "## Контроль A/B внутри процесса", "",
                  "По десять измерений метода; порядок чередуется, перед серией оба метода прогреты.", "",
                  "| p | TA, с | TB, с | TA/TB | Разность / шаг, мкс |", "|---|---|---|---|---|"]
        for p, (ta, _, _) in sorted(paired["A"].items()):
            tb = paired["B"][p][0]
            table.append(f"| {p} | {ta:.6f} | {tb:.6f} | {ta/tb:.3f} | {(ta-tb)/args.small_steps*1e6:.3f} |")
    table += ["", "Погрешности S и e здесь не оценены; на графиках времени показан min–max. Сводка рассчитана по данным CSV без отбора повторов.", ""]
    (ROOT / "results/summary.md").write_text("\n".join(table), encoding="utf-8")
    print("Saved plots and results/strong_summary.csv, results/summary.md")


if __name__ == "__main__":
    main()
