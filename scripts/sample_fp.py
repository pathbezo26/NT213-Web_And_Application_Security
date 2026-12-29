"""Chon N mau False Positive DIEN HINH cua mot model de phan tich dinh tinh (Tuan 4)."""
import argparse
import re
from pathlib import Path

import pandas as pd

GROUPS = [
    ("thay_the_lenh ($( hoac backtick)", re.compile(r"\$\(|`")),
    ("xuong_dong (that hoac \\n)", re.compile(r"\n|\\n")),
    ("ong_dan |", re.compile(r"\|")),
    ("cham_phay ;", re.compile(r";")),
    ("va &", re.compile(r"&")),
    ("dau $", re.compile(r"\$")),
    ("ngoac < > ( ) { }", re.compile(r"[<>(){}]")),
]

def group_of(s):
    for name, rx in GROUPS:
        if rx.search(s):
            return name
    return "khong co ky tu dac biet ro rang"

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", required=True, help="1 file ket qua schema chung")
    ap.add_argument("--data", nargs="+", required=True, help="File du lieu chua payload theo payload_id")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    data = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in args.data], ignore_index=True)
    data = data.drop_duplicates(subset="payload_id")
    for c in ("category", "context"):
        if c not in data.columns:
            data[c] = ""
    r = pd.read_csv(args.results, dtype={"payload_id": str})
    r = r.merge(data[["payload_id", "payload", "category", "context"]], on="payload_id", how="left")
    if r["payload"].isna().all():
        raise SystemExit("Khong payload_id nao khop voi --data.")

    fp = r[(r["true_label"] == 0) & (r["prediction"] == 1)].copy()
    n_neg = int((r["true_label"] == 0).sum())
    print(f"{args.results}: {len(fp)} False Positive / {n_neg} dong lanh tinh")
    if fp.empty:
        print("Khong co FP nao — ghi nhan FPR = 0 trong bao cao, khong can phan tich mau.")
        return

    fp["nhom_ky_tu"] = fp["payload"].map(group_of)
    fp["_khuon"] = fp["payload"].str.lower().str.replace(r"\d+", "0", regex=True).str.strip()
    fp = fp.sort_values("confidence", ascending=False).drop_duplicates("_khuon")

    counts = fp["nhom_ky_tu"].value_counts()
    print("\nSo FP (da bo mau gan giong) theo nhom ky tu:")
    print(counts.to_string())

    n = min(args.n, len(fp))
    quota = {g: 1 for g in counts.index[:n]}
    while sum(quota.values()) < n:
        g = max(counts.index, key=lambda x: counts[x] / (quota.get(x, 0) + 1) if quota.get(x, 0) < counts[x] else -1)
        quota[g] = quota.get(g, 0) + 1
    picked = pd.concat([fp[fp["nhom_ky_tu"] == g].head(q) for g, q in quota.items()])

    out = picked[["payload_id", "payload", "category", "context", "nhom_ky_tu", "confidence"]].copy()
    out["model"] = r["model"].iloc[0]
    out["nguyen_nhan"] = ""
    out["ghi_chu"] = ""
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.output, index=False, encoding="utf-8-sig")
    print(f"\nDa chon {len(out)} mau:")
    for _, x in out.iterrows():
        print(f"  [{x['nhom_ky_tu']}] p={x['confidence']:.3f} | {x['payload'][:80]!r}")
    print(f"Da ghi: {args.output}  (dien cot nguyen_nhan, ghi_chu khi phan tich)")

if __name__ == "__main__":
    main()
