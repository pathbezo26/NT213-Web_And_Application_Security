"""Tong hop bang FPR (va ty le bao doc hai) cua nhieu model tren cung mot tap (Tuan 4)."""
import argparse
import glob
import math
import re
from pathlib import Path

import pandas as pd

SEP_RE = re.compile(r"[;|&\n]|\\n|\$\(|`")

def wilson(k, n, z=1.96):
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)

def expand(patterns):
    files = []
    for p in patterns:
        hit = sorted(glob.glob(p))
        if not hit:
            raise SystemExit(f"Khong tim thay file ket qua: {p}")
        files += hit
    return files

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", nargs="+", required=True, help="File du lieu co payload_id, payload (+ category, context)")
    ap.add_argument("--results", nargs="+", required=True, help="File ket qua schema chung (cho phep *)")
    ap.add_argument("--by", default="category", help="Cot nhom, cach nhau dau phay: category, context, co_dau_noi")
    ap.add_argument("--semgrep", default=None, help="CSV testcase,true_label,prediction cua Semgrep (tuy chon)")
    ap.add_argument("--output", default="reports/fpr_table.csv")
    args = ap.parse_args()

    data = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in args.data], ignore_index=True)
    data = data.drop_duplicates(subset="payload_id")
    if "co_dau_noi" not in data.columns:
        data["co_dau_noi"] = data["payload"].str.contains(SEP_RE).astype(int).astype(str)
    by = [c.strip() for c in args.by.split(",") if c.strip()]
    for c in by:
        if c not in data.columns:
            raise SystemExit(f"File du lieu khong co cot '{c}'.")

    frames = []
    for f in expand(args.results):
        r = pd.read_csv(f, dtype={"payload_id": str})
        m = r.merge(data[["payload_id"] + by], on="payload_id", how="left")
        miss = m[by[0]].isna().sum()
        if miss == len(m):
            print(f"Bo qua {f}: khong payload_id nao khop voi --data")
            continue
        if miss:
            print(f"Luu y {f}: {miss} dong khong khop --data, bo qua cac dong nay")
            m = m.dropna(subset=[by[0]])
        m["model_exp"] = m["model"].astype(str) + " (" + m["exp"].astype(str) + ")"
        frames.append(m)

    if args.semgrep:
        s = pd.read_csv(args.semgrep)
        s = s.rename(columns={"testcase": "payload_id"})
        s["model_exp"] = "semgrep (file PHP)"
        for c in by:
            s[c] = s["true_label"].map({0: "php_safe", 1: "php_vulnerable"})
        frames.append(s)

    if not frames:
        raise SystemExit("Khong co ket qua nao de tong hop.")
    allr = pd.concat(frames, ignore_index=True)
    allr["true_label"] = allr["true_label"].astype(int)
    allr["prediction"] = allr["prediction"].astype(int)

    rows = []
    for (me, lab, *grp), g in allr.groupby(["model_exp", "true_label"] + by):
        n, k = len(g), int(g["prediction"].sum())
        lo, hi = wilson(k, n)
        rows.append({"model_exp": me, "nhan_that": lab, **dict(zip(by, grp)), "so_dong": n,
                     "so_bao_doc_hai": k, "ty_le": round(k / n, 4),
                     "ci95_thap": round(lo, 4), "ci95_cao": round(hi, 4),
                     "chi_so": "FPR" if lab == 0 else "ty_le_phat_hien"})
    table = pd.DataFrame(rows)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False, encoding="utf-8")

    table["o"] = table.apply(lambda r: f"{r['so_bao_doc_hai']}/{r['so_dong']} ({r['ty_le']:.1%})", axis=1)
    for lab, name in [(0, "FPR (dong lanh tinh / khong phai CI bi bao doc hai)"), (1, "Ty le phat hien (dong doc hai)")]:
        t = table[table["nhan_that"] == lab]
        if t.empty:
            continue
        wide = t.pivot_table(index=by, columns="model_exp", values="o", aggfunc="first").fillna("-")
        tot = t.groupby("model_exp")[["so_bao_doc_hai", "so_dong"]].sum()
        total_row = pd.DataFrame([{c: f"{tot.loc[c, 'so_bao_doc_hai']}/{tot.loc[c, 'so_dong']} "
                                      f"({tot.loc[c, 'so_bao_doc_hai'] / tot.loc[c, 'so_dong']:.1%})"
                                   for c in wide.columns}])
        wide = pd.concat([wide.reset_index(), total_row.assign(**{by[0]: "TONG"})], ignore_index=True).fillna("")
        print(f"\n===== {name} =====")
        try:
            print(wide.to_markdown(index=False))
        except ImportError:
            print(wide.to_string(index=False))
    print(f"\nDa ghi bang day du (kem khoang tin cay 95%): {out}")

if __name__ == "__main__":
    main()
