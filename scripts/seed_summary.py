"""Tong hop ket qua 3 seed (42, 1, 2) cua 5 mo hinh: trung binh +- do lech chuan."""
from pathlib import Path

import pandas as pd
from sklearn.metrics import f1_score

ML, DL = Path("classical_ml/results"), Path("deep_learning/results")

def files(model, seed):
    if seed == 42:
        if model in ("svm", "rf"):
            return (ML / f"exp3_ml_{model}.csv", ML / f"exp4_fpr_{model}.csv", ML / f"exp5_{model}.csv",
                    ML / f"exp3_ml_holdout_patt_{model}_holdout.csv")
        if model == "cnn1d":
            return (DL / "exp3_dl_final_cnn1d.csv", DL / "exp4_fpr_cnn1d.csv", DL / "exp5_cnn1d.csv",
                    DL / "exp3_dl_holdout_patt_cnn1d_holdout.csv")
        mc = model.split("_")[1]
        return (DL / f"exp3_ccba_{mc}.csv", DL / f"exp4_fpr_ccba_{mc}.csv", DL / f"exp5_ccba_{mc}.csv",
                DL / f"exp3_ccba_{mc}_holdout_patt_ccba_holdout.csv")
    s = f"seed{seed}"
    if model in ("svm", "rf"):
        return (ML / f"{s}_ml_{model}.csv", ML / f"{s}_fpr_{model}.csv", ML / f"{s}_exp5_{model}.csv",
                ML / f"{s}_ml_holdout_patt_{model}_holdout.csv")
    if model == "cnn1d":
        return (DL / f"{s}_dl_cnn1d.csv", DL / f"{s}_fpr_cnn1d.csv", DL / f"{s}_exp5_cnn1d.csv",
                DL / f"{s}_dl_holdout_patt_cnn1d_holdout.csv")
    mc = model.split("_")[1]
    return (DL / f"{s}_ccba_{mc}_ccba.csv", DL / f"{s}_fpr_ccba_{mc}.csv", DL / f"{s}_exp5_ccba_{mc}.csv",
            DL / f"{s}_ccba_{mc}_holdout_patt_ccba_holdout.csv")

def main():
    rows = []
    for model in ["svm", "rf", "cnn1d", "ccba_mc1", "ccba_mc2"]:
        for seed in (42, 1, 2):
            fv, ff, fe, fh = (pd.read_csv(f) for f in files(model, seed))
            h = fh[fh.true_label == 1]
            rows.append({"model": model, "seed": seed, "n_val": len(fv),
                         "f1_val": f1_score(fv.true_label, fv.prediction),
                         "fpr_val": ((fv.true_label == 0) & (fv.prediction == 1)).sum() / (fv.true_label == 0).sum(),
                         "fpr_lanh_tinh_kho": ff.prediction.mean(), "nham_sqli_xss": fe.prediction.mean(),
                         "phat_hien_patt_chua_thay": h.prediction.mean()})
    df = pd.DataFrame(rows)
    out = Path("reports"); df.round(4).to_csv(out / "seed_tong_hop.csv", index=False)
    cols = ["f1_val", "fpr_val", "fpr_lanh_tinh_kho", "nham_sqli_xss", "phat_hien_patt_chua_thay"]
    agg = df.groupby("model", sort=False)[cols].agg(["mean", "std"])
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    agg.round(4).to_csv(out / "seed_trung_binh.csv")
    show = pd.DataFrame({c: [f"{m:.4f} ± {s:.4f}" if c == "f1_val" else f"{100 * m:.1f}% ± {100 * s:.1f}"
                             for m, s in zip(agg[c + "_mean"], agg[c + "_std"])] for c in cols}, index=agg.index)
    print(show.to_string())
    print("\nTheo tung seed:\n", df.round(4).to_string(index=False))

if __name__ == "__main__":
    main()
