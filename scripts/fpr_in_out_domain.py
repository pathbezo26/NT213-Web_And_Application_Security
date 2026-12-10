#!/usr/bin/env python3
"""Gan nhan xuat xu (source) + phan nhom in-domain/out-of-domain cho tap benign kho,"""
import csv, glob, os
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BH = os.path.join(REPO, "data/fpr/benign_hard.csv")

CTX = {

    "form data":        ("in_domain",  "web_param"),
    "url_params":       ("in_domain",  "web_param"),
    "search_query":     ("in_domain",  "web_param"),
    "giá tiền":         ("in_domain",  "web_param"),
    "danh sách email":  ("in_domain",  "web_param"),
    "tên file":         ("in_domain",  "web_param"),

    "câu tiếng Anh":                    ("in_domain", "prose"),
    "câu chứa tên lệnh như từ thường":  ("in_domain", "prose"),
    "câu văn tiếng Việt":               ("in_domain", "prose"),

    "đoạn code":          ("out_domain", "code"),
    "logic_expression":   ("out_domain", "code"),
    "biểu thức":          ("out_domain", "code"),
    "bảng markdown":      ("out_domain", "doc"),
    "HTML / XML":         ("out_domain", "doc"),
    "văn bản nhiều dòng": ("out_domain", "doc"),
    "đường dẫn Windows":  ("out_domain", "path"),
    "JSON":               ("out_domain", "structured"),
    "json_flags":         ("out_domain", "structured"),
}

rows = list(csv.DictReader(open(BH, encoding="utf-8")))
unknown = sorted(set(r["context"] for r in rows) - set(CTX))
assert not unknown, f"ngu canh chua gan: {unknown}"

for r in rows:
    dom, fam = CTX[r["context"]]
    r["source"] = "tu_soan"
    r["domain"] = dom
    r["domain_family"] = fam

fields = list(rows[0].keys())
for c in ("domain", "domain_family"):
    if c not in fields:
        fields.append(c)
with open(BH, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader(); w.writerows(rows)

dom_of = {r["payload_id"]: r["domain"] for r in rows}
fam_of = {r["payload_id"]: r["domain_family"] for r in rows}
n_in  = sum(1 for r in rows if r["domain"] == "in_domain")
n_out = len(rows) - n_in
print(f"Da ghi {BH}: {len(rows)} dong | in_domain={n_in} out_domain={n_out}")
print("Phan bo family:", dict((f, sum(1 for r in rows if r['domain_family']==f)) for f in sorted(set(fam_of.values()))))

MODELS = {
    "SVM":      "classical_ml/results/exp4_fpr_svm.csv",
    "RF":       "classical_ml/results/exp4_fpr_rf.csv",
    "CharCNN":  "deep_learning/results/exp4_fpr_cnn1d.csv",
    "CCBA-mc1": "deep_learning/results/exp4_fpr_ccba_mc1.csv",
    "CCBA-mc2": "deep_learning/results/exp4_fpr_ccba_mc2.csv",
}

def fpr(preds, keep):
    ids = [i for i in preds if keep(i)]
    fp  = sum(preds[i] for i in ids)
    return fp, len(ids), (100.0*fp/len(ids) if ids else 0.0)

out = []
print("\n{:9s} | {:>14s} | {:>14s} | {:>12s}".format("Model","in-domain","out-of-domain","toan bo"))
print("-"*60)
for name, path in MODELS.items():
    pr = {r["payload_id"]: int(r["prediction"]) for r in csv.DictReader(open(os.path.join(REPO, path)))}
    fin  = fpr(pr, lambda i: dom_of[i] == "in_domain")
    fout = fpr(pr, lambda i: dom_of[i] == "out_domain")
    fall = fpr(pr, lambda i: True)
    print("{:9s} | {:4d}/{:4d} = {:5.1f}% | {:4d}/{:4d} = {:5.1f}% | {:5.1f}%".format(
        name, fin[0],fin[1],fin[2], fout[0],fout[1],fout[2], fall[2]))
    row = {"model": name,
           "fp_in": fin[0], "n_in": fin[1], "fpr_in": round(fin[2],1),
           "fp_out": fout[0], "n_out": fout[1], "fpr_out": round(fout[2],1),
           "fpr_all": round(fall[2],1)}

    for fam in ["web_param","prose","code","doc","path","structured"]:
        ff = fpr(pr, lambda i,fam=fam: fam_of[i]==fam)
        row[f"fpr_{fam}"] = round(ff[2],1)
    out.append(row)

OUT = os.path.join(REPO, "reports/fpr_in_out_domain.csv")
with open(OUT, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
    w.writeheader(); w.writerows(out)
print(f"\nDa ghi {OUT}")

print("\nFPR theo family (so FP / so mau):")
fams = ["web_param","prose","code","doc","path","structured"]
nfam = {fam: sum(1 for r in rows if r["domain_family"]==fam) for fam in fams}
print("family       n   " + "  ".join(f"{m:>8s}" for m in MODELS))
for fam in fams:
    line = f"{fam:11s} {nfam[fam]:3d}  "
    for name,path in MODELS.items():
        pr = {r["payload_id"]: int(r["prediction"]) for r in csv.DictReader(open(os.path.join(REPO, path)))}
        ff = fpr(pr, lambda i,fam=fam: fam_of[i]==fam)
        line += f"  {ff[2]:6.1f}%"
    print(line)
