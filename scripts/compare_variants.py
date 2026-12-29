"""So du doan cua model tren chuoi goc va cac bien the (Tuan 4, buoc 4.3)."""
import argparse
from pathlib import Path

import pandas as pd

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", required=True)
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--output", default="reports/bien_the_ket_qua.csv")
    ap.add_argument("--drop", type=float, default=0.3, help="Coi la giam manh neu P(doc hai) giam it nhat muc nay")
    args = ap.parse_args()

    v = pd.read_csv(args.variants, dtype={"payload_id": str, "mau": str}, keep_default_na=False)
    wide = v[["payload_id", "mau", "thay_doi", "payload"]].copy()
    models = []
    for f in args.results:
        r = pd.read_csv(f, dtype={"payload_id": str})
        m = str(r["model"].iloc[0])
        models.append(m)
        wide = wide.merge(r[["payload_id", "confidence"]].rename(columns={"confidence": f"p_{m}"}),
                          on="payload_id", how="left")

    out = []
    for mau, g in wide.groupby("mau", sort=True):
        goc = g[g["thay_doi"] == "(goc)"].iloc[0]
        print(f"\n=== Mau {mau}: {goc['payload'][:70]!r}")
        print("  " + "  ".join(f"{m:>8s}" for m in models) + "  | thay doi")
        for _, x in g.iterrows():
            cells, flags = [], []
            for m in models:
                p, p0 = x[f"p_{m}"], goc[f"p_{m}"]
                cells.append(f"{p:8.3f}")
                if x["thay_doi"] != "(goc)" and p0 >= 0.5 and (p < 0.5 or p0 - p >= args.drop):
                    flags.append(f"{m}:{'LAT' if p < 0.5 else 'GIAM'}")
            print("  " + "  ".join(cells) + f"  | {x['thay_doi']}" + (f"   <- {', '.join(flags)}" if flags else ""))
            out.append({**x.to_dict(), "ket_luan": ", ".join(flags)})
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(out).to_csv(args.output, index=False, encoding="utf-8-sig")
    print(f"\nLAT = doi tu bao doc hai sang lanh tinh; GIAM = P(doc hai) giam >= {args.drop}. Da ghi: {args.output}")

if __name__ == "__main__":
    main()
