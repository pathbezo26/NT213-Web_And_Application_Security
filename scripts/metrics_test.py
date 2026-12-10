#!/usr/bin/env python3
"""Tong hop chi so tren tap test tu cac file reports/test/test_<model>_s<seed>.csv."""
import csv, glob, os, re, math
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TDIR = os.path.join(REPO, "reports", "test")

NAME = {"svm": "SVM", "rf": "Random Forest", "cnn": "CharCNN-1D",
        "ccbamc1": "CCBA-mc1", "ccbamc2": "CCBA-mc2"}
ORDER = ["svm", "rf", "cnn", "ccbamc1", "ccbamc2"]

def metrics(path):
    tp = fp = fn = tn = 0
    for r in csv.DictReader(open(path, encoding="utf-8")):
        y = int(r["true_label"]); p = int(r["prediction"])
        if y == 1 and p == 1: tp += 1
        elif y == 1 and p == 0: fn += 1
        elif y == 0 and p == 1: fp += 1
        else: tn += 1
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    fnr = fn / (fn + tp) if fn + tp else 0.0
    return dict(n=tp+fp+fn+tn, tp=tp, fp=fp, fn=fn, tn=tn,
                precision=prec, recall=rec, f1=f1, fpr=fpr, fnr=fnr)

def mean_std(xs):
    m = sum(xs) / len(xs)
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs)) if len(xs) > 1 else 0.0
    return m, sd

rows = defaultdict(dict)
for f in glob.glob(os.path.join(TDIR, "test_*.csv")):
    m = re.search(r"test_([a-z0-9]+)_s(\d+)\.csv$", os.path.basename(f))
    if not m: continue
    rows[m.group(1)][m.group(2)] = metrics(f)

if not rows:
    raise SystemExit(f"Khong tim thay file ket qua trong {TDIR}. Chay run_test_once.py truoc.")

print("\n--- Chi tiet theo seed ---")
print(f"{'Mo hinh':14s} {'seed':5s} {'P':>7s} {'R':>7s} {'F1':>7s} {'FPR':>7s} {'FNR':>7s}")
for mk in ORDER:
    for sd in ("42", "1", "2"):
        if sd in rows.get(mk, {}):
            d = rows[mk][sd]
            print(f"{NAME[mk]:14s} {sd:5s} {d['precision']:7.4f} {d['recall']:7.4f} "
                  f"{d['f1']:7.4f} {d['fpr']*100:6.2f}% {d['fnr']*100:6.2f}%")

print("\n--- Trung binh +/- do lech chuan (3 seed) ---")
print(f"{'Mo hinh':14s} {'N':>5s} {'F1':>16s} {'FPR':>14s} {'Recall':>16s}")
summary = []
for mk in ORDER:
    if mk not in rows: continue
    ds = list(rows[mk].values())
    n = ds[0]["n"]
    f1m, f1s = mean_std([d["f1"] for d in ds])
    fprm, fprs = mean_std([d["fpr"] for d in ds])
    recm, recs = mean_std([d["recall"] for d in ds])
    print(f"{NAME[mk]:14s} {n:5d} {f1m:7.4f} +/-{f1s:5.4f} {fprm*100:5.2f}% +/-{fprs*100:4.2f}% "
          f"{recm*100:6.2f}% +/-{recs*100:4.2f}%")
    summary.append(dict(model=NAME[mk], n=n, f1_mean=round(f1m,4), f1_std=round(f1s,4),
                        fpr_mean=round(fprm,4), fpr_std=round(fprs,4),
                        recall_mean=round(recm,4), recall_std=round(recs,4)))

out = os.path.join(TDIR, "test_summary.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
    w.writeheader(); w.writerows(summary)
print(f"\nDa ghi: {out}")
print("Nho: so sanh F1 test voi F1 val (bang 6.2). Test ~ val = khong ro ri. KHONG tinh chinh them.")
