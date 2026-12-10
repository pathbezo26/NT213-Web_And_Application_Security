#!/usr/bin/env python3
"""MO TAP TEST — CHAY MOT LAN DUY NHAT (cross-platform, chay tren Windows/Linux/mac)."""
import subprocess, sys, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = "data/processed/dataset_all.csv"
OUT = os.path.join("reports", "test")
PY = sys.executable
os.makedirs(os.path.join(REPO, OUT), exist_ok=True)

JOBS = [

    ("classical_ml/predict.py", "--model", "classical_ml/models/exp3_ml_svm.pkl",  "test_svm_s42"),
    ("classical_ml/predict.py", "--model", "classical_ml/models/seed1_ml_svm.pkl", "test_svm_s1"),
    ("classical_ml/predict.py", "--model", "classical_ml/models/seed2_ml_svm.pkl", "test_svm_s2"),

    ("classical_ml/predict.py", "--model", "classical_ml/models/exp3_ml_rf.pkl",  "test_rf_s42"),
    ("classical_ml/predict.py", "--model", "classical_ml/models/seed1_ml_rf.pkl", "test_rf_s1"),
    ("classical_ml/predict.py", "--model", "classical_ml/models/seed2_ml_rf.pkl", "test_rf_s2"),

    ("deep_learning/predict.py", "--checkpoint", "deep_learning/best_cnn1d.pt",  "test_cnn_s42"),
    ("deep_learning/predict.py", "--checkpoint", "deep_learning/seed1_cnn1d.pt", "test_cnn_s1"),
    ("deep_learning/predict.py", "--checkpoint", "deep_learning/seed2_cnn1d.pt", "test_cnn_s2"),

    ("deep_learning/ccba/predict_ccba.py", "--checkpoint", "deep_learning/ccba/best_ccba_mc1.pt",  "test_ccbamc1_s42"),
    ("deep_learning/ccba/predict_ccba.py", "--checkpoint", "deep_learning/ccba/seed1_ccba_mc1.pt", "test_ccbamc1_s1"),
    ("deep_learning/ccba/predict_ccba.py", "--checkpoint", "deep_learning/ccba/seed2_ccba_mc1.pt", "test_ccbamc1_s2"),

    ("deep_learning/ccba/predict_ccba.py", "--checkpoint", "deep_learning/ccba/best_ccba_mc2.pt",  "test_ccbamc2_s42"),
    ("deep_learning/ccba/predict_ccba.py", "--checkpoint", "deep_learning/ccba/seed1_ccba_mc2.pt", "test_ccbamc2_s1"),
    ("deep_learning/ccba/predict_ccba.py", "--checkpoint", "deep_learning/ccba/seed2_ccba_mc2.pt", "test_ccbamc2_s2"),
]

print("############ MO TAP TEST — chay 5 mo hinh x 3 seed ############")
for script, flag, ckpt, exp in JOBS:
    cmd = [PY, script, flag, ckpt, "--input", DATA, "--split", "test",
           "--unlock-test", "--exp", exp, "--output", os.path.join(OUT, exp + ".csv")]
    print("\n>>>", " ".join(cmd))
    r = subprocess.run(cmd, cwd=REPO)
    if r.returncode != 0:
        sys.exit(f"LOI khi chay {exp} (ma loi {r.returncode}). Dung lai.")

print("\n############ BANG CHI SO TREN TAP TEST ############")
subprocess.run([PY, "scripts/metrics_test.py"], cwd=REPO)
