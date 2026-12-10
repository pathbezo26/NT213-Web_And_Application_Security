"""Bang bypass rate theo ky thuat ne tranh (RQ3, Tuan 5)."""
import argparse
import glob
import math
from pathlib import Path

import pandas as pd

def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evasion", default="data/evasion/evasion_candidates.csv")
    ap.add_argument("--preds", nargs="+", required=True)
    ap.add_argument("--output", default="reports/bypass_rate.csv")
    a = ap.parse_args()
    ev = pd.read_csv(a.evasion, dtype=str, keep_default_na=False)
    ev["executed"] = pd.to_numeric(ev["executed"], errors="coerce").fillna(0).astype(int)
    files = [f for pat in a.preds for f in glob.glob(pat)]
    rows = []
    for f in files:
        p = pd.read_csv(f)
        model = str(p["model"].iloc[0]) if "model" in p and len(p) else Path(f).stem
        m = ev.merge(p[["payload_id", "prediction"]], on="payload_id", how="inner")
        run = m[m.executed == 1]
        for tech, g in list(run.groupby("technique")) + [("TAT CA", run)]:
            n = len(g)
            missed = int((g.prediction == 0).sum())
            lo, hi = wilson(missed, n)
            rows.append({"model": model, "technique": tech, "n_executed": n, "bypassed": missed,
                         "bypass_rate": round(missed / n, 4) if n else float("nan"),
                         "ci95_lo": round(lo, 4), "ci95_hi": round(hi, 4)})
    out = pd.DataFrame(rows)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.output, index=False, encoding="utf-8")
    piv = out[out.technique != "TAT CA"].pivot(index="technique", columns="model", values="bypass_rate")
    print(piv.to_string())
    print("\nSemgrep: Khong ap dung (quet ma nguon, khong nhan payload).")
    print(f"Da ghi: {a.output}")

if __name__ == "__main__":
    main()
