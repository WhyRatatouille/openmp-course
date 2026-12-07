#!/usr/bin/env python3
"""Require the current numeric prediction in HEAD before measurements."""
from pathlib import Path
import re
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]


def prediction(text):
    match = re.search(r"^## 1\. Прогноз\s*\n(.*?)(?=^## 2\.)", text, re.M | re.S)
    return re.sub(r"<!--.*?-->", "", match[1], flags=re.S).strip() if match else ""


try:
    saved = subprocess.check_output(
        ["git", "show", "HEAD:hw3/REPORT.md"], cwd=REPO,
        stderr=subprocess.DEVNULL).decode("utf-8")
except subprocess.CalledProcessError:
    sys.exit("Сначала сохраните прогноз ДЗ3 отдельным коммитом.")
current = (REPO / "hw3/REPORT.md").read_text(encoding="utf-8-sig")
if len(prediction(saved)) < 300 or prediction(saved) != prediction(current):
    sys.exit("До измерений нужен отдельный коммит с текущим численным прогнозом ДЗ3.")
print("Текущий прогноз ДЗ3 найден в HEAD.")
