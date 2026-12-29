"""Kiem tra + chuan hoa mot tap danh gia MOI (Tuan 4), truoc khi dua vao model."""
import argparse
import re
from pathlib import Path
from urllib.parse import unquote

import pandas as pd

PCT_RE = re.compile(r"%[0-9A-Fa-f]{2}")

SEP_RE = re.compile(r"[;|&\n]|\\n")
SUB_RE = re.compile(r"\$\(|`")

CMD_AFTER_SEP_RE = re.compile(
    r"(?:[;|&\n]|\$\(|`)\s*(?:whoami|id|uname|cat|ls|ping|nc|sleep|curl|wget|bash|sh|echo|rm|chmod|python|perl)\b")

SQL_OS_EXEC_RE = re.compile(r"xp_cmdshell|sys_exec|sys_eval|exec\s+master\.|into\s+outfile|dbms_scheduler", re.I)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True)
    ap.add_argument("--kind", required=True, choices=["benign_hard", "exp5"])
    ap.add_argument("--dataset", default="data/processed/dataset_all.csv",
                    help="Dataset chinh, de bo cac dong model da thay")
    ap.add_argument("--output", required=True)
    ap.add_argument("--prefix", default=None, help="Tien to payload_id (mac dinh: fpr hoac exp5)")
    ap.add_argument("--max-per-source", type=int, default=None,
                    help="Lay mau ngau nhien toi da N dong cho moi cap (category, source), SAU khi bo trung")
    ap.add_argument("--balance-dau-noi", action="store_true",
                    help="Khi lay mau: chia N dong moi nguon thanh nua co dau noi / nua khong (con thieu thi lay bu)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    prefix = args.prefix or ("fpr" if args.kind == "benign_hard" else "exp5")
    df = pd.read_csv(args.input, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if "payload" not in df.columns:
        raise SystemExit("File vao phai co cot 'payload'.")
    for col in ("category", "context", "source"):
        if col not in df.columns:
            df[col] = ""
    if args.kind == "benign_hard":
        df["category"] = df["category"].replace("", "benign_hard")
    n0 = len(df)

    df["payload"] = df["payload"].str.strip()
    df = df[df["payload"] != ""].copy()
    df["payload_raw"] = df["payload"]
    enc = df["payload"].str.contains(PCT_RE)
    df.loc[enc, "payload"] = df.loc[enc, "payload"].map(unquote)
    print(f"Doc {n0} dong | bo dong rong: {n0 - len(df)} | URL-decode 1 lan: {int(enc.sum())} dong")

    n1 = len(df)
    df = df.drop_duplicates(subset="payload").copy()
    print(f"Bo trung trong file: {n1 - len(df)}")

    main_df = pd.read_csv(args.dataset, dtype=str, keep_default_na=False)
    seen = set(main_df["payload"])
    overlap = df["payload"].isin(seen)
    if overlap.any():
        print(f"Bo {int(overlap.sum())} dong DA CO trong {args.dataset} (model da thay khi train/val):")
        for p in df.loc[overlap, "payload"].head(10):
            print(f"    {p[:90]!r}")
    df = df[~overlap].reset_index(drop=True)

    df["co_dau_noi"] = (df["payload"].str.contains(SEP_RE) | df["payload"].str.contains(SUB_RE)).astype(int)
    if args.max_per_source:
        before = df.groupby(["category", "source"]).size()

        df = df.sample(frac=1, random_state=args.seed)
        if args.balance_dau_noi:
            half = (args.max_per_source + 1) // 2
            rank = df.groupby(["category", "source", "co_dau_noi"]).cumcount()
            first = df[rank < half]
            rest = df[rank >= half]
            room = (args.max_per_source - first.groupby(["category", "source"]).size()).to_dict()
            rest_rank = rest.groupby(["category", "source"]).cumcount()
            fill = rest[[rr < room.get(k, 0) for rr, k in zip(rest_rank, zip(rest["category"], rest["source"]))]]
            df = pd.concat([first, fill])
        else:
            df = df[df.groupby(["category", "source"]).cumcount() < args.max_per_source]
        df = df.sort_index().reset_index(drop=True)
        after = df.groupby(["category", "source"]).size()
        print(f"\nLay mau toi da {args.max_per_source} dong / (category, source), seed {args.seed}:")
        print(pd.DataFrame({"sau_bo_trung": before, "lay": after}).to_string())

    if args.kind == "exp5":
        bad = ~df["category"].isin(["sqli", "xss"])
        if bad.any():
            raise SystemExit(f"{int(bad.sum())} dong co category khac 'sqli'/'xss', vd: "
                             f"{df.loc[bad, 'category'].unique()[:5].tolist()} — sua roi chay lai.")

    df["label"] = "0"
    df["payload_id"] = [f"{prefix}_{i:05d}" for i in range(1, len(df) + 1)]

    cols = ["payload_id", "payload", "label", "category", "context", "source", "payload_raw", "co_dau_noi"]
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    df[cols].to_csv(args.output, index=False, encoding="utf-8")
    print(f"\nDa ghi {len(df)} dong: {args.output}")

    print("\nSo dong theo category:")
    print(df["category"].value_counts().to_string())
    if args.kind == "benign_hard":
        print("\nSo dong theo context (nen co nhieu loai, moi loai >= 15 dong):")
        print(df["context"].replace("", "(trong)").value_counts().to_string())
        print(f"\nTy le dong co dau noi / thay the lenh (; | & xuong dong $( backtick): "
              f"{df['co_dau_noi'].mean():.1%}  (tap 'kho' nen >= 60%)")
        what = "co dung la lanh tinh khong"
    else:
        print("\nSo dong co / khong co dau noi lenh theo category (dung de doc ket qua Exp.5):")
        print(pd.crosstab(df["category"], df["co_dau_noi"].map({1: "co_dau_noi", 0: "khong"})).to_string())
        what = "co phai payload tron ca command injection khong (neu phai thi xoa khoi tap Exp.5)"
    if args.kind == "exp5":
        osx = df[df["payload"].str.contains(SQL_OS_EXEC_RE)]
        if len(osx):
            print(f"\nCANH BAO: {len(osx)} dong SQL goi lenh he dieu hanh / ghi file (xp_cmdshell, sys_exec, "
                  f"into outfile...). Nen XOA khoi tap Exp.5 vi nhan khong ro:")
            for _, r in osx.head(20).iterrows():
                print(f"    {r['payload_id']} | {r['payload'][:90]!r}")
    sus = df[df["payload"].str.contains(CMD_AFTER_SEP_RE)]
    if len(sus):
        print(f"\nCANH BAO: {len(sus)} dong co dau noi dung ngay truoc ten lenh shell. Ra soat tay xem {what}:")
        for _, r in sus.head(20).iterrows():
            print(f"    {r['payload_id']} | {r['payload'][:90]!r}")

if __name__ == "__main__":
    main()
