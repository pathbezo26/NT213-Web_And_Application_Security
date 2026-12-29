# T05 — Phát hiện OS Command Injection

Đồ án NT213 so sánh ba cách phát hiện Command Injection (CWE-78): Semgrep trên mã PHP, ML cổ điển (TF-IDF ký tự + SVM/Random Forest) và CNN-1D phân loại payload.

**Phạm vi:** ML/DL phân loại chuỗi payload, không đánh giá ngữ cảnh thực thi lệnh trong ứng dụng. Lab chỉ dùng cục bộ; không thử payload trên hệ thống bên ngoài.

## Cấu trúc

- `semgrep/`: rule taint và testcase PHP.
- `classical_ml/`: trích đặc trưng, huấn luyện và dự đoán bằng SVM/RF.
- `deep_learning/`: tokenizer ký tự, CNN-1D và giải thích SHAP/LIME.
- `data/processed/dataset_all.csv`: dataset chuẩn đã chia theo cột `split`.
- `lab/`: DVWA và bWAPP qua Docker Compose.
- `report/`: báo cáo và phân tích kết quả.

## Tái lập

Các lệnh dưới đây chạy từ thư mục gốc repo. Cần Python 3.10+; Docker Compose v2 chỉ cần cho lab. Trên Windows, thay lệnh kích hoạt venv bằng `.venv\Scripts\Activate.ps1`.

### 1. Cài môi trường Python

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

`requirements.lock.txt` ghi lại phiên bản môi trường đã dùng; cài PyTorch theo lệnh riêng ở trên để chọn bản CPU. Kiểm tra nhanh các thư viện và công cụ:

```bash
python scripts/check_env.py
```

### 2. Kiểm tra và xuất các split

Dataset `data/processed/dataset_all.csv` đã được đưa vào repo. Kiểm tra schema, trùng payload và rò rỉ `group_id`, đồng thời xuất các file split:

```bash
python data/processed/train_test_split/split_and_check.py
```

Để tái tạo bước chia từ dataset chuẩn, dùng seed 42:

```bash
python scripts/split.py --input data/processed/dataset_all.csv --output data/processed/dataset_all.csv --seed 42 --force-resplit
python data/processed/train_test_split/split_and_check.py
```

> **Giới hạn tái lập dữ liệu:** repo có dataset đã xử lý, nhưng chưa có pipeline end-to-end để dựng lại chính xác dataset từ toàn bộ nguồn thô. Vì vậy, kết quả bên dưới tái lập từ `dataset_all.csv` đã commit.

### 3. Chạy các nhánh chính

```bash
# Semgrep v0 và v1 trên 14 testcase PHP (Bảng 6.1)
python semgrep/eval_rules.py

# Hoặc chấm riêng từng rule
python semgrep/run_scan.py --version v0 --extra

# Semgrep v1 trên testcase gốc và hai testcase bổ sung
python semgrep/run_scan.py --version v1 --rules semgrep/truc_rules --extra

# ML: train/tune SVM và Random Forest, chọn theo validation
python classical_ml/train.py --input data/processed/dataset_all.csv --exp exp3_ml

# CNN-1D: chạy cấu hình đã chọn
python deep_learning/train.py --input data/processed/dataset_all.csv \
  --max-len-grid 100 --emb-dim-grid 16 --epochs 20 --exp exp3_dl

# SHAP + LIME trên validation (cần checkpoint CNN đã train)
python deep_learning/explainability/run_shap.py \
  --checkpoint deep_learning/best_cnn1d.pt \
  --input data/processed/dataset_all.csv --split val --method both
```

Seed mặc định là `42`. Kết quả Semgrep được ghi trong `semgrep/results/`; ML và DL ghi CSV trong thư mục `results/` tương ứng. CNN checkpoint mặc định ở `deep_learning/best_cnn1d.pt`. Xem [classical_ml/README.md](classical_ml/README.md) và [deep_learning/README.md](deep_learning/README.md) để biết tùy chọn holdout, tham số và định dạng đầu ra.

### 4. Lab Docker (tùy chọn)

```bash
cp lab/.env.example lab/.env
docker compose -f lab/docker-compose.yml up -d
```

Khởi tạo DVWA tại `http://127.0.0.1:4280/setup.php` và bWAPP tại `http://127.0.0.1:4281/install.php`. Thông tin đăng nhập và bước kiểm tra/dừng lab ở [lab/README.md](lab/README.md). Chỉ chạy lab cục bộ. Cần cách ly hoàn toàn (không ra internet, không mở cổng ra host) thì dùng `lab/docker-compose.internal.yml`.


## Nguyên tắc đánh giá

- Dùng split và `group_id` có sẵn để tránh cùng nhóm payload xuất hiện ở nhiều tập; không dùng test để chọn mô hình.
- Đo riêng FPR trên benign có ký tự đặc biệt.
- Chỉ tính bypass rate trên payload đã thực thi thành công trong lab.
- Dataset hiện phân loại ở mức payload; kết quả không khẳng định khả năng phát hiện theo ngữ cảnh ứng dụng.
