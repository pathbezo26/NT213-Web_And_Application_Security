"""Quet rule Semgrep tren ma nguon module Command Injection cua DVWA va bWAPP (Chuong 7, phan A)."""
import argparse
import collections
import csv
import json
import subprocess
from pathlib import Path

LABELS = {
    "low.php": 1, "medium.php": 1, "high.php": 1, "impossible.php": 0,
    "bwapp_commandi.php": 1, "bwapp_commandi_blind.php": 1,
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--rules", required=True)
    ap.add_argument("--version", required=True)
    ap.add_argument("--output", default=None)
    a = ap.parse_args()
    out = subprocess.run(["semgrep", "scan", "--config", a.rules, "--json", "--metrics=off", "--quiet", a.src],
                         capture_output=True, text=True, encoding="utf-8")
    res = json.loads(out.stdout)
    lines = collections.defaultdict(list)
    for r in res["results"]:
        lines[Path(r["path"]).name].append(r["start"]["line"])
    rows, c = [], collections.Counter()
    for f, lab in LABELS.items():
        n = len(lines[f]); pred = int(n > 0)
        outcome = {(1, 1): "TP", (1, 0): "FN", (0, 1): "FP", (0, 0): "TN"}[(lab, pred)]
        c[outcome] += 1
        rows.append({"file": f, "true_label": lab, "prediction": pred, "so_finding": n,
                     "dong_bao": " ".join(map(str, sorted(lines[f]))), "outcome": outcome, "rule": a.version})
    output = a.output or f"semgrep/results/lab_source_{a.version}.csv"
    with open(output, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    p = c["TP"] / (c["TP"] + c["FP"]) if c["TP"] + c["FP"] else float("nan")
    r = c["TP"] / (c["TP"] + c["FN"]) if c["TP"] + c["FN"] else float("nan")
    print(f"{a.version}: TP={c['TP']} FP={c['FP']} FN={c['FN']} TN={c['TN']} | Precision={p:.4f} Recall={r:.4f} -> {output}")

if __name__ == "__main__":
    main()
