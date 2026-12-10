#!/usr/bin/env bash
# Chay lai 5 mo hinh voi cac seed bo sung, GIU NGUYEN cau hinh chinh thuc (khong tune lai).
set -euo pipefail
D=data/processed/dataset_all.csv
PATT="command_exec|command-execution-unix"
for S in "$@"; do
  echo "================ SEED $S ================"
  python3 classical_ml/train.py --input $D --models svm --ngram-grid 1-3 --svm-c-grid 10 --seed $S --exp seed${S}_ml
  python3 classical_ml/train.py --input $D --models rf --ngram-grid 2-4 --rf-n-grid 200 --rf-depth-grid None --seed $S --exp seed${S}_ml
  python3 classical_ml/train.py --input $D --models svm --ngram-grid 1-3 --svm-c-grid 10 --seed $S --exp seed${S}_ml_holdout_patt --holdout-source "$PATT"
  python3 classical_ml/train.py --input $D --models rf --ngram-grid 2-4 --rf-n-grid 200 --rf-depth-grid None --seed $S --exp seed${S}_ml_holdout_patt --holdout-source "$PATT"
  for M in svm rf; do
    python3 classical_ml/predict.py --model classical_ml/models/seed${S}_ml_$M.pkl --input data/fpr/benign_hard.csv --exp seed${S}_fpr --output classical_ml/results/seed${S}_fpr_$M.csv
    python3 classical_ml/predict.py --model classical_ml/models/seed${S}_ml_$M.pkl --input data/exp5/sqli_xss.csv --exp seed${S}_exp5 --output classical_ml/results/seed${S}_exp5_$M.csv
  done
  python3 deep_learning/train.py --input $D --max-len-grid 100 --emb-dim-grid 16 --epochs 20 --seed $S \
      --exp seed${S}_dl --checkpoint deep_learning/seed${S}_cnn1d.pt
  python3 deep_learning/train.py --input $D --max-len-grid 100 --emb-dim-grid 16 --epochs 20 --seed $S \
      --exp seed${S}_dl_holdout_patt --checkpoint deep_learning/seed${S}_cnn1d_holdout_patt.pt --holdout-source "$PATT"
  python3 deep_learning/predict.py --checkpoint deep_learning/seed${S}_cnn1d.pt --input data/fpr/benign_hard.csv --exp seed${S}_fpr --output deep_learning/results/seed${S}_fpr_cnn1d.csv
  python3 deep_learning/predict.py --checkpoint deep_learning/seed${S}_cnn1d.pt --input data/exp5/sqli_xss.csv --exp seed${S}_exp5 --output deep_learning/results/seed${S}_exp5_cnn1d.csv
  for MC in 1 2; do
    python3 -W ignore deep_learning/ccba/train_ccba.py --input $D --min-count $MC --seed $S \
        --exp seed${S}_ccba_mc$MC --checkpoint deep_learning/ccba/seed${S}_ccba_mc$MC.pt
    python3 -W ignore deep_learning/ccba/train_ccba.py --input $D --min-count $MC --seed $S --holdout-source "$PATT" \
        --exp seed${S}_ccba_mc${MC}_holdout_patt --checkpoint deep_learning/ccba/seed${S}_ccba_mc${MC}_holdout_patt.pt
    python3 -W ignore deep_learning/ccba/predict_ccba.py --checkpoint deep_learning/ccba/seed${S}_ccba_mc$MC.pt \
        --input data/fpr/benign_hard.csv --exp seed${S}_fpr --output deep_learning/results/seed${S}_fpr_ccba_mc$MC.csv
    python3 -W ignore deep_learning/ccba/predict_ccba.py --checkpoint deep_learning/ccba/seed${S}_ccba_mc$MC.pt \
        --input data/exp5/sqli_xss.csv --exp seed${S}_exp5 --output deep_learning/results/seed${S}_exp5_ccba_mc$MC.csv
  done
done
echo "XONG"
