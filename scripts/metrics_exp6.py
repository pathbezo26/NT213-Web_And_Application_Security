"""Exp.6 (RQ0): do P/R/F1/FPR/FNR cua cac model tren traffic that thu trong lab."""
import argparse
import glob
import re
from pathlib import Path

import pandas as pd

UPPER = re.compile(r"[A-Z]{5,}")
DIGIT = re.compile(r"\d+")
WS = re.compile(r"\s+")

def mask(s):
    s = UPPER.sub("X", str(s))
    s = DIGIT.sub("0", s)
    s = WS.sub("", s)
    return s

def metrics(y, p):
    tp = int(((y == 1) & (p == 1)).sum()); fp = int(((y == 0) & (p == 1)).sum())
    fn = int(((y == 1) & (p == 0)).sum()); tn = int(((y == 0) & (p == 0)).sum())
    pr = tp / (tp + fp) if tp + fp else float("nan")
    rc = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * pr * rc / (pr + rc) if pr and rc and pr + rc else float("nan")
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "precision": round(pr, 4), "recall": round(rc, 4),
            "f1": round(f1, 4) if f1 == f1 else f1, "fpr": round(fp / (fp + tn), 4) if fp + tn else float("nan"),
            "fnr": round(fn / (fn + tp), 4) if fn + tp else float("nan")}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", default="data/exp6/traffic.csv")
    ap.add_argument("--preds", nargs="+", required=True)
    ap.add_argument("--train", default="data/processed/dataset_all.csv")
    ap.add_argument("--output", default="reports/exp6_metrics.csv")
    a = ap.parse_args()
    tr = pd.read_csv(a.traffic, dtype=str, keep_default_na=False)
    tr["label"] = tr["label"].astype(int)
    train = pd.read_csv(a.train, dtype=str, keep_default_na=False)
    train_masks = set(train[train.split != "test"].payload.map(mask))

    tr["trung_train"] = (tr.label == 1) & tr.payload.map(mask).isin(train_masks)
    kept = tr[~tr.trung_train].copy()
    nb, na = int((kept.label == 0).sum()), int((kept.label == 1).sum())
    print(f"Traffic {len(tr)} | loai {int(tr.trung_train.sum())} attack trung train theo khuon | "
          f"con {len(kept)} ({nb} benign, {na} attack)")
    rows = []
    for f in [x for pat in a.preds for x in glob.glob(pat)]:
        p = pd.read_csv(f)
        model = str(p["model"].iloc[0]) if "model" in p and len(p) else Path(f).stem
        m = kept.merge(p[["payload_id", "prediction"]], on="payload_id", how="inner")
        rows.append({"model": model, "n": len(m), **metrics(m.label.values, m.prediction.values)})
    out = pd.DataFrame(rows)
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.output, index=False, encoding="utf-8")
    print(out.to_string(index=False))
    print(f"Da ghi: {a.output}")

if __name__ == "__main__":
    main()
