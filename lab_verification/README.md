# Runbook Tuần 5 — chạy trên máy có Docker (DVWA/bWAPP)

Các bước này cần Docker Desktop và **phải chạy trên máy có lab**, không chạy trong container cloud.
Mọi script chỉ target `127.0.0.1` hoặc tên dịch vụ trong `labnet` (có chặn an toàn).

## 0. Dựng lab
```bash
# Lab mở cổng 127.0.0.1 (để xem bằng trình duyệt khi cần):
docker compose -f lab/docker-compose.yml up -d
# HOẶC lab cách ly hoàn toàn (internal: true) cho thí nghiệm né tránh / Exp.6:
docker compose -f lab/docker-compose.internal.yml up -d db dvwa bwapp
```
DVWA lần đầu: mở `http://127.0.0.1:4280`, Create/Reset Database, đăng nhập `admin`/`password`, đặt DVWA Security = **Low**.

## 1. RQ3 — bypass rate của tập né tránh
```bash
python lab_verification/scripts/gen_evasion.py                 # -> data/evasion/evasion_candidates.csv (294 payload, 5 kỹ thuật)
# dự đoán 5 mô hình trên tập này (chưa cần lab):
python classical_ml/predict.py --model classical_ml/models/exp3_ml_svm.pkl --input data/evasion/evasion_candidates.csv --exp evasion --output classical_ml/results/evasion_svm.csv
python classical_ml/predict.py --model classical_ml/models/exp3_ml_rf.pkl  --input data/evasion/evasion_candidates.csv --exp evasion --output classical_ml/results/evasion_rf.csv
python deep_learning/predict.py --checkpoint deep_learning/best_cnn1d.pt   --input data/evasion/evasion_candidates.csv --exp evasion --output deep_learning/results/evasion_cnn1d.csv
python deep_learning/ccba/predict_ccba.py --checkpoint deep_learning/ccba/best_ccba_mc1.pt --input data/evasion/evasion_candidates.csv --exp evasion --output deep_learning/results/evasion_ccba_mc1.csv
python deep_learning/ccba/predict_ccba.py --checkpoint deep_learning/ccba/best_ccba_mc2.pt --input data/evasion/evasion_candidates.csv --exp evasion --output deep_learning/results/evasion_ccba_mc2.csv
# kiểm chứng trên DVWA (điền cột executed) — CẦN LAB:
python lab_verification/scripts/run_evasion_lab.py --base http://127.0.0.1:4280     # hoặc http://dvwa nếu chạy trong runner
# bảng bypass rate (chỉ trên payload executed=1, kèm Wilson 95%):
python scripts/bypass_report.py --evasion data/evasion/evasion_candidates.csv \
    --preds classical_ml/results/evasion_*.csv deep_learning/results/evasion_*.csv --output reports/bypass_rate.csv
```
Ghi chú: tập mã hoá hai lần `data/evasion/encode_double.csv` (2.760 payload) báo **riêng** như phép thử độ bền, không cộng vào bypass rate (DVWA chỉ decode 1 lần nên phần lớn không chạy được).

## 2. RQ0 — Exp.6 traffic thật
```bash
python lab_verification/scripts/gen_traffic_lab.py --base http://127.0.0.1:4280 \
    --attack-file "data/raw/payloadsallthethings/Command Injection/Intruder/command-execution-unix.txt"
# dự đoán 5 mô hình trên traffic (đổi --input thành data/exp6/traffic.csv, --exp exp6), rồi:
python scripts/metrics_exp6.py --traffic data/exp6/traffic.csv \
    --preds classical_ml/results/exp6_*.csv deep_learning/results/exp6_*.csv \
    --train data/processed/dataset_all.csv --output reports/exp6_metrics.csv
```
Payload tấn công lấy từ nguồn **khác Commix**; `metrics_exp6.py` tự loại phần trùng train theo khuôn đã che.

## 3. Semgrep trên lab (phần A, đã chạy sẵn 06/12)
`python semgrep/scan_lab_source.py --src <thư mục mã nguồn> --rules semgrep/v2_rules/php-cmdi-taint-v2.yml --version v2`

Gửi lại cho mình 4 file CSV: `reports/bypass_rate.csv`, `reports/exp6_metrics.csv`, `data/evasion/evasion_candidates.csv` (đã có executed), `data/exp6/traffic.csv`.
