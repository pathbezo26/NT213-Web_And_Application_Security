"""Chay Semgrep tren testcase PHP va ghi ket qua theo file cho bang FPR (Tuan 4)."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", default="semgrep/rules", help="File .yml hoac thu muc rule")
    ap.add_argument("--testcases", default="semgrep/testcases_php", help="Thu muc co 2 thu muc con safe/ va vulnerable/")
    ap.add_argument("--output", default="semgrep/results/semgrep_fpr.csv")
    args = ap.parse_args()

    tc = Path(args.testcases)
    files = []
    for sub, lab in (("safe", 0), ("vulnerable", 1)):
        d = tc / sub
        if not d.is_dir():
            raise SystemExit(f"Khong thay thu muc {d}")
        files += [(p, lab) for p in sorted(d.glob("*.php"))]
    if not files:
        raise SystemExit("Khong co file .php nao.")

    exe = shutil.which("semgrep")
    if exe is None:
        raise SystemExit("Khong tim thay lenh semgrep trong moi truong dang dung. "
                         "Kich hoat venv da cai semgrep (vd .venv) hoac chay: pip install semgrep")
    cmd = [exe, "scan", "--config", args.rules, "--json", "--metrics=off", "--quiet",
           *[str(p) for p, _ in files]]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if not proc.stdout.strip():
        sys.stderr.write(proc.stderr)
        raise SystemExit("Semgrep khong tra ve JSON (kiem tra da cai semgrep va duong dan rule).")
    out = json.loads(proc.stdout)
    for e in out.get("errors", []):
        print("Semgrep bao loi:", e.get("message", e)[:200])

    hits = {}
    for r in out.get("results", []):
        key = Path(r["path"]).resolve()
        hits.setdefault(key, []).append(str(r["start"]["line"]))

    rows = []
    for p, lab in files:
        lines = hits.get(p.resolve(), [])
        rows.append({"testcase": p.name, "true_label": lab, "prediction": int(bool(lines)),
                     "so_finding": len(lines), "dong_bao": " ".join(lines)})
    df = pd.DataFrame(rows)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.output, index=False, encoding="utf-8")

    for lab, name in ((0, "SAFE (bao = False Positive)"), (1, "VULNERABLE (khong bao = False Negative)")):
        g = df[df["true_label"] == lab]
        print(f"\n{name}: {int(g['prediction'].sum())}/{len(g)} file bi bao")
        for _, r in g.iterrows():
            mark = "BAO " if r["prediction"] else "    "
            print(f"  {mark}{r['testcase']}" + (f"  (dong {r['dong_bao']})" if r["dong_bao"] else ""))
    neg = df[df["true_label"] == 0]
    print(f"\nFPR Semgrep = {int(neg['prediction'].sum())}/{len(neg)}"
          f" = {neg['prediction'].mean():.1%}" if len(neg) else "")
    print(f"Da ghi: {args.output}")

if __name__ == "__main__":
    main()
