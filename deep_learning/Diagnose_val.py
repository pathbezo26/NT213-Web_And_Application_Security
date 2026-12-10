"""Chan doan vi sao F1=1.0 tren val qua hoan hao — kiem tra 2 gia thuyet:"""
import argparse
import re

import pandas as pd
from sklearn.metrics import classification_report, f1_score

SPECIAL = re.compile(r"[;|&$`(){}<>]")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    args = ap.parse_args()

    df = pd.read_csv(args.input, dtype=str, keep_default_na=False)
    df["label"] = df["label"].astype(int)

    print("===== 1) Phan bo category theo tung split =====")
    print(df.groupby(["split", "category"]).size().unstack(fill_value=0).to_string())

    val = df[df["split"] == "val"]
    n_bsc_val = (val["category"] == "benign_special_char").sum()
    print(f"\n-> So dong benign_special_char trong VAL: {n_bsc_val} / {len(val)} dong val "
          f"({n_bsc_val / max(len(val), 1):.1%})")
    if n_bsc_val == 0:
        print("   [!] VAL KHONG CO benign_special_char nao -> val qua de, khong co benign "
              "nao 'trong giong' malicious de thu thach model.")
    elif n_bsc_val < 20:
        print("   [!] VAL co rat it benign_special_char -> do tin cay cua F1=1.0 tren nhom nay thap.")

    print("\n===== 2) Baseline ngay tho: chi can co ky tu dac biet -> du doan malicious =====")
    val = val.copy()
    val["naive_pred"] = val["payload"].apply(lambda p: 1 if SPECIAL.search(p) else 0)
    naive_f1 = f1_score(val["label"], val["naive_pred"])
    print(f"F1 cua baseline ngay tho (chi 1 dong regex, KHONG hoc gi ca): {naive_f1:.4f}")
    print(classification_report(val["label"], val["naive_pred"], target_names=["benign", "cmdi"], digits=3))

    print("===== Ket luan =====")
    if naive_f1 > 0.95:
        print("[!] Baseline ngay tho CUNG dat F1 rat cao -> nghi ngo CNN chi hoc duoc 'shortcut' "
              "ky tu dac biet, chua chac hoc duoc pattern command injection THAT SU. "
              "Can them benign_special_char (that su kho, da dang hon) va/hoac kiem tra lai cach chia nhom.")
    else:
        print("Baseline ngay tho KHONG dat F1 cao bang CNN -> CNN co kha nang da hoc duoc "
              "thu gi do hon la chi dua vao ky tu dac biet. Van nen kiem tra further voi "
              "payload ne tranh (Tuan 3-5) truoc khi ket luan model tot.")

if __name__ == "__main__":
    main()
