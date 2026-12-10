"""Quet Semgrep tren testcases_php/ va cham TP/FP/FN/TN (Exp.1)."""
import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE / "rules"
CASES = HERE / "testcases_php"
EXTRA = HERE / "extra_cases"
OUT = HERE / "results"

def run_semgrep(rules, targets):
    cmd = ["semgrep", "--config", str(rules), "--json", "--metrics=off",
           "--quiet", *map(str, targets)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode not in (0, 1):
        sys.exit(f"Semgrep loi (exit {proc.returncode}):\n{proc.stderr}")
    flagged = {}
    for r in json.loads(proc.stdout)["results"]:
        name = Path(r["path"]).name
        flagged.setdefault(name, (r["start"]["line"], r["check_id"].split(".")[-1]))
    return flagged

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v0")
    ap.add_argument("--rules", type=Path, default=RULES)
    ap.add_argument("--extra", action="store_true")
    args = ap.parse_args()

    groups = [("vulnerable", CASES / "vulnerable"), ("safe", CASES / "safe")]
    if args.extra:
        groups.append(("vulnerable", EXTRA))
    flagged = run_semgrep(args.rules, [CASES] + ([EXTRA] if args.extra else []))
    rows, c = [], {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    for label, folder in groups:
        for php in sorted(folder.glob("*.php")):
            hit = php.name in flagged
            line, rule = flagged.get(php.name, (0, "-"))
            outcome = {("vulnerable", True): "TP", ("vulnerable", False): "FN",
                       ("safe", True): "FP", ("safe", False): "TN"}[(label, hit)]
            c[outcome] += 1
            rows.append([php.name, line, rule, int(hit), label, outcome])

    OUT.mkdir(exist_ok=True)
    out = OUT / f"exp1_semgrep_{args.version}.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "line", "rule_id", "matched", "true_label", "outcome"])
        w.writerows(rows)

    print(f"{'file':42}{'nhan':12}ket qua")
    for r in rows:
        print(f"{r[0]:42}{r[4]:12}{r[5]}")
    tp, fp, fn, tn = c["TP"], c["FP"], c["FN"], c["TN"]
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    print(f"\nTP={tp} FP={fp} FN={fn} TN={tn} | Precision={prec:.2f} Recall={rec:.2f}")
    print(f"Da ghi: {out.relative_to(HERE.parent)}")

if __name__ == "__main__":
    main()
