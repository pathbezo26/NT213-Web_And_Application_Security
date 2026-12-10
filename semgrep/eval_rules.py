"""Cham cac phien ban rule (v0, v1) tren 14 testcase PHP goc, tach theo nhom."""
import json
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "testcases_php"
RULES = {
    "v0": ROOT / "rules" / "php-cmdi-taint.yml",
    "v1": ROOT / "truc_rules" / "php-cmdi-taint-v1.yml",
}
GROUPS = {"vulnerable": 1, "extra_cases": 1, "safe": 0}

def scan(rule):
    out = subprocess.run(["semgrep", "scan", "--config", str(rule), "--json", "--metrics=off", "--quiet", str(CASES)],
                         capture_output=True, text=True, encoding="utf-8")
    res = json.loads(out.stdout)
    if res["errors"]:
        raise SystemExit(f"Semgrep loi voi {rule}: {res['errors'][:1]}")
    return {Path(r["path"]).name for r in res["results"]}

def main():
    rows = []
    for ver, rule in RULES.items():
        flagged = scan(rule)
        for g, lab in GROUPS.items():
            for f in sorted((CASES / g).glob("*.php")):
                pred = int(f.name in flagged)
                rows.append({"rule": ver, "nhom": g, "file": f.name, "true_label": lab, "prediction": pred,
                             "outcome": {(1, 1): "TP", (1, 0): "FN", (0, 1): "FP", (0, 0): "TN"}[(lab, pred)]})
    df = pd.DataFrame(rows)
    out = ROOT / "results"; out.mkdir(exist_ok=True)
    df.to_csv(out / "eval_rules_theo_file.csv", index=False)
    summ = df.pivot_table(index=["nhom"], columns="rule", values="prediction", aggfunc="sum").astype(int)
    summ.insert(0, "so_file", df[df.rule == "v0"].groupby("nhom").size())
    summ["nhan"] = [("co lo hong" if GROUPS[g] else "an toan") for g in summ.index]
    summ.to_csv(out / "eval_rules_tong_hop.csv")
    print("So file bi rule BAO theo nhom:\n", summ.to_string())
    for ver in RULES:
        d = df[df.rule == ver]; c = d.outcome.value_counts()
        tp, fp, fn, tn = (int(c.get(k, 0)) for k in ("TP", "FP", "FN", "TN"))
        print(f"{ver}: TP={tp} FP={fp} FN={fn} TN={tn} | Recall={tp / (tp + fn):.3f} | FPR={fp / (fp + tn):.3f}")

if __name__ == "__main__":
    main()
