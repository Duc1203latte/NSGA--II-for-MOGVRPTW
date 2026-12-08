# TV3 làm thêm sau giai đoạn 4: lai ghép giữ nguyên tuyến (BCRC) và archive lớn hơn quần thể

Nhánh `feat/tv3-extra`, tách từ `main` tại `80dbe3b`. Làm theo mục "TV3: lai ghép giữ nguyên tuyến" trong README.
Mọi số dưới đây lấy từ các lần chạy thật bằng `src/runner.py`; bảng gốc ở `docs/tv3_extra/`.

## Tóm tắt

| Ý | Kết quả |
|---|---|
| **BCRC** (việc chính) | Hơn I+D+P **trên cả 4 instance**. Ở 200 thế hệ: ΔHV +0.09 đến +0.18, thắng 19–20/20 seed, p < 10⁻⁴. Ở 1000 thế hệ: hơn rõ trên 3/4 instance (p ≤ 0.005); R201-50 hơn nhưng chỉ gần có ý nghĩa (p = 0.07 rank-sum, 0.049 signed-rank). Cùng số lần đánh giá; thời gian chạy tăng 1.2–1.6 lần. Chạy IDP thêm 30% thế hệ chỉ được ΔHV +0.02–0.03. |
| **Archive lớn hơn quần thể** (thử nghiệm thêm) | **Không có tác dụng.** Sức chứa 160 và 240 cho kết quả giống hệt nhau, và HV bằng IDP (ΔHV từ −0.001 đến 0, p ≥ 0.85). Nguyên nhân: front "gần đầy 80/80" trên case29 thực ra chỉ có **23.8 vector mục tiêu khác nhau**; phần còn lại là các hoán vị khác nhau cắt ra cùng một bộ tuyến. |

Đề xuất: **thêm BCRC (`p_route` = 0.5) vào cấu hình cuối**. Giữ archive tắt như cũ.

## 1. Đã làm gì

### Việc chính: `route_crossover`, lai ghép BCRC

Code ở `src/improvements/route_crossover.py`; hàm `bcrc(p1, p2, rng, inst)` tạo con như sau:

1. Cắt p1 và p2 thành các tuyến bằng `decoder.split`.
2. Chọn ngẫu nhiên **một tuyến của p2**, bỏ các khách của tuyến đó khỏi các tuyến của p1.
   Các tuyến khác của p1 giữ nguyên thứ tự khách.
3. Chèn lại từng khách đã bỏ, theo thứ tự ngẫu nhiên, vào vị trí làm **tăng quãng đường ít nhất** mà không vượt
   tải trọng. Không tuyến nào còn chỗ thì mở tuyến mới.
4. Nối các tuyến thành một hoán vị.

Con vẫn là hoán vị, nên decoder chấm như mọi cá thể khác. Với `split_rule = capacity_time`, decoder có thể cắt
khác bộ tuyến vừa dựng, nhưng thứ tự khách trong mỗi tuyến vẫn được giữ.

Gắn vào `make_offspring`: với mỗi cặp được lai ghép (xác suất `pc`), dùng BCRC với xác suất `p_route`, còn lại dùng
OX như cũ. Hai con là `bcrc(p1, p2)` và `bcrc(p2, p1)`, giống BCRC gốc (Ombuki và cộng sự 2006).

Giới hạn đã biết: bước chèn chỉ xét quãng đường, không xét khung giờ (ghi chú `ponytail:` trong code). Đó là lý do
f3 tốt nhất giảm trên Solomon (mục 3.3).

### Thử nghiệm thêm: archive lớn hơn quần thể

Không cần code mới. Dùng archive TV3 đã viết ở giai đoạn 2, với `diversity.archive = true` và `archive_size` = 160
hoặc 240. Kết quả cuối (và đầu vào của polish) là archive.

### Cờ và tham số

```yaml
improvements:
  route_crossover: false      # mặc định tắt
  route_crossover_params:
    p_route: 0.5              # xác suất một cặp ghép dùng BCRC; còn lại dùng nsga2.crossover (OX)
```

Tắt cờ thì `make_offspring` đi đúng đường cũ và không bốc thêm số ngẫu nhiên. Toàn bộ 440 test cũ vẫn qua, kể cả
mốc `tests/fixtures/tv4_alloff_main.json`. Test mới ở `tests/test_route_crossover.py`:

- con là hoán vị và giữ thứ tự khách của các tuyến không bị đụng tới;
- chèn đúng vị trí rẻ nhất (ví dụ tính tay);
- tắt cờ thì ra đúng kết quả cũ; bật cờ thì kết quả khác; cùng seed thì cùng kết quả.

## 2. Thiết lập thí nghiệm

| Mục | Giá trị |
|---|---|
| Mốc so sánh | **I+D+P** (cấu hình cuối), đúng nhóm ghi đè trong `scripts/ablation.py` |
| Instance | C102-25, R201-50, RC201-100, case29-29 (như ablation giai đoạn 3 và TV2 làm thêm) |
| Ngân sách | 200 thế hệ × 20 seed (0–19); 1000 thế hệ × 10 seed (0–9) |
| Tuning | seed 100–104, tách khỏi seed báo cáo (`tv3x_tune`) |
| Kiểm định | Wilcoxon rank-sum trên HV (như runner của nhóm); thêm signed-rank vì seed ghép cặp |
| Chỉ số | HV, IGD bằng `src.runner analyze`: tập tham chiếu và cận chuẩn hoá chung cho mọi cấu hình **trong cùng thí nghiệm**, nên không so HV giữa bảng 200 và 1000 thế hệ |

| Cấu hình | Nội dung |
|---|---|
| `IDP` | mốc |
| `IDP_B05` | IDP + BCRC, `p_route` = 0.5 |
| `IDP_G260` | IDP chạy 260 thế hệ (~1.3 lần thời gian), để so **cùng thời gian** với `IDP_B05` |
| `IDP_A160`, `IDP_A240` | IDP + archive sức chứa 160 / 240 |

Lệnh chạy (`scripts/tv3_extra_runs.py`), 12 tiến trình song song:

```
python -m scripts.tv3_extra_runs run --exp tv3x_tune --seeds 100-104 --configs IDP,IDP_B02,IDP_B05,IDP_B10,IDP_A160,IDP_A240
python -m scripts.tv3_extra_runs run --exp tv3x_g200 --seeds 0-19 --configs IDP,IDP_B05,IDP_G260
python -m scripts.tv3_extra_runs run --exp tv3x_g1000 --seeds 0-9 --configs IDP,IDP_B05,IDP_A160,IDP_A240 --set nsga2.n_gen=1000
python -m scripts.tv3_extra_runs summarize <exp>
```

## 3. Kết quả

### 3.1 Tuning `p_route` (seed 100–104, 200 thế hệ)

ΔHV so với IDP (số seed thắng trên 5):

| Instance | p = 0.2 | p = 0.5 | p = 1.0 |
|---|---|---|---|
| C102-25 | +0.048 (5) | +0.050 (4) | **+0.086** (5) |
| R201-50 | **+0.117** (5) | +0.095 (5) | +0.049 (4) |
| RC201-100 | +0.025 (4) | **+0.091** (4) | −0.006 (3) |
| case29-29 | +0.201 (5) | **+0.230** (5) | +0.043 (4) |

Chọn **p = 0.5**: tốt nhất trên 2/4 instance, không instance nào kém. Chỉ dùng BCRC (p = 1.0) thì kém trên
RC201-100 và case29: thiếu OX, quần thể mất đa dạng thứ tự khách giữa các tuyến. Thời gian chạy tăng theo p
(1.1, 1.3, 1.6 lần IDP).

Ở bước tuning, archive 160 và 240 đã cho kết quả giống hệt nhau và hơi kém IDP. Ở 200 thế hệ archive chưa bao giờ
đầy, nên sức chứa không có tác dụng. Vì vậy archive chỉ được chạy chính thức ở 1000 thế hệ (mục 3.4).

### 3.2 BCRC, 200 thế hệ × 20 seed

| Instance | HV IDP | HV IDP_B05 | ΔHV | thắng | p rank-sum | p signed | IGD IDP → B05 | thời gian | ΔHV IDP_G260 (p rank-sum) |
|---|---|---|---|---|---|---|---|---|---|
| C102-25 | 0.991 ± 0.069 | **1.084 ± 0.022** | +0.094 | 20/20 | < 10⁻⁴ | < 10⁻⁴ | 0.195 → 0.121 | ×1.38 | +0.007 (0.08) |
| R201-50 | 0.794 ± 0.053 | **0.939 ± 0.033** | +0.145 | 20/20 | < 10⁻⁴ | < 10⁻⁴ | 0.168 → 0.096 | ×1.29 | +0.032 (0.06) |
| RC201-100 | 0.742 ± 0.068 | **0.865 ± 0.030** | +0.123 | 19/20 | < 10⁻⁴ | < 10⁻⁴ | 0.171 → 0.104 | ×1.32 | +0.028 (0.20) |
| case29-29 | 0.740 ± 0.064 | **0.925 ± 0.099** | +0.185 | 20/20 | < 10⁻⁴ | < 10⁻⁴ | 0.306 → 0.213 | ×1.18 | +0.023 (0.22) |

- Cùng số lần đánh giá (16 880): BCRC không chấm thêm cá thể nào, chỉ gọi thêm `split` khi ghép.
- **So cùng thời gian:** `IDP_G260` tốn 1.10–1.19 lần thời gian của IDP, tức gần bằng `IDP_B05`, nhưng chỉ được
  ΔHV +0.007 đến +0.032 và không có ý nghĩa theo rank-sum. Phần lợi của BCRC không đến từ việc chạy lâu hơn.
- Độ lệch chuẩn HV giảm trên 3/4 instance: kết quả ổn định hơn giữa các seed.

### 3.3 Lợi ở đâu: từng mục tiêu (trung bình qua seed, 200 thế hệ)

| Instance | f1 min IDP → B05 | f2 min (kg CO₂) IDP → B05 | f3 max IDP → B05 |
|---|---|---|---|
| C102-25 | 1187 → 1168 | 116.0 → 109.3 | 0.990 → 0.988 |
| R201-50 | 5165 → 4906 | 667.9 → **526.0** (−21%) | 0.869 → 0.833 |
| RC201-100 | 11462 → 11125 | 1256.1 → **925.0** (−26%) | 0.775 → 0.711 |
| case29-29 | 2310 → 2227 | 204.2 → 199.3 | 0.866 → **0.878** |

BCRC mở rộng front mạnh về phía ít khí thải, tức ít km: bước chèn của BCRC tối ưu đúng quãng đường. Đổi lại, lời
giải hài lòng nhất trên R201-50 và RC201-100 kém đi, vì bước chèn không xét khung giờ. HV vẫn tăng rõ vì phần mở
rộng về f1, f2 lớn hơn nhiều phần mất ở f3. Trên case29, f3 tốt nhất còn tăng.

Hướng tiếp: cộng chi phí đến sớm/muộn vào tiêu chí chèn, có thể giữ được f3.

### 3.4 1000 thế hệ × 10 seed: BCRC và archive

| Instance | HV IDP | IDP_B05 ΔHV (thắng, p rank-sum / signed) | IDP_A160 ΔHV (p) | IDP_A240 ΔHV (p) | thời gian B05 |
|---|---|---|---|---|---|
| C102-25 | 0.962 | **+0.086** (10/10, 0.0002 / 0.002) | −0.001 (0.85) | −0.001 (0.85) | ×1.50 |
| R201-50 | 0.941 | +0.048 (7/10, 0.070 / 0.049) | 0.000 (0.94) | 0.000 (0.94) | ×1.47 |
| RC201-100 | 0.741 | **+0.099** (10/10, 0.005 / 0.002) | −0.001 (1.00) | −0.001 (1.00) | ×1.61 |
| case29-29 | 0.724 | **+0.192** (9/10, 0.0009 / 0.004) | −0.001 (0.94) | −0.001 (0.94) | ×1.16 |

- **BCRC** vẫn hơn khi chạy lâu. Ở 1000 thế hệ IDP đã hội tụ gần hơn, nên trên R201-50 khoảng cách thu hẹp.
  Thời gian tăng lên 1.2–1.6 lần.
- **Archive** không đổi gì. A160 và A240 cho đúng cùng HV.

### 3.5 Vì sao archive lớn không giúp

Kích thước front, lấy trước bước polish, trung bình 10 seed ở 1000 thế hệ:

| Instance | front IDP (cá thể) | số vector mục tiêu khác nhau | archive A240 lúc cuối | archive A240 lớn nhất qua các thế hệ |
|---|---|---|---|---|
| C102-25 | 42.3 | 42.3 | 43.9 | 96 |
| R201-50 | 65.6 | 65.0 | 82.5 | 162 |
| RC201-100 | 59.5 | 59.1 | 66.7 | 126 |
| case29-29 | **77.8** | **23.8** | 23.8 | 64 |

- **case29:** front gần đầy quần thể (77.8/80; 7/10 run đủ 80) chỉ vì **trùng mục tiêu**. Bước loại trùng của
  NSGA-II so byte của hoán vị. Nhiều hoán vị khác nhau, ví dụ cùng các tuyến nhưng xếp tuyến theo thứ tự khác,
  cắt ra cùng một bộ tuyến. Archive bỏ trùng theo vector mục tiêu nên chỉ còn 23.8 điểm, ít hơn nhiều so với 160.
  Căn cứ "front lấp đầy quần thể" của README đúng về số cá thể, nhưng không đúng về số lời giải khác nhau.
- **R201-50, RC201-100:** archive có lúc vượt 80 (lớn nhất 162 và 126), và giữ thêm được khoảng 7–17 điểm ở cuối.
  Nhưng các điểm thêm nằm sát các điểm đã có, nên HV và IGD không đổi. Archive chỉ thật sự đầy 160 trong vài thế hệ
  của một vài seed trên R201-50, nên A160 và A240 khác nhau không đáng kể.
- Archive lại rẻ hơn một chút (thời gian ×0.77–1.04): polish chạy trên archive gồm toàn điểm không trội, không chạy
  trên cả 80 cá thể của quần thể.

Hệ quả phụ, có thể đáng làm: loại trùng theo **bộ tuyến** (hoặc theo vector mục tiêu), không theo hoán vị. Trên
case29, khoảng 2/3 quần thể cuối hiện là bản trùng chiếm chỗ.

## 4. Kết luận

1. **BCRC nên đưa vào cấu hình cuối** (`route_crossover: true`, `p_route: 0.5`). Hơn I+D+P có ý nghĩa thống kê
   trên 4/4 instance ở 200 thế hệ và 3/4 ở 1000 thế hệ, với cùng số lần đánh giá. Phần lợi lớn hơn nhiều so với
   việc cho I+D+P chạy thêm cùng lượng thời gian. Giả thuyết "giữ cấu trúc ở mức cả tuyến thì tốt hơn" (suy từ việc
   OX thắng OBX) được xác nhận.
2. **Archive lớn hơn quần thể: không cải thiện**, giữ tắt. Nguyên nhân là front ít lời giải khác nhau hơn ta tưởng,
   nhất là trên case29.
3. Hướng tiếp: chèn có xét khung giờ trong BCRC; loại trùng theo bộ tuyến.

## 5. File

| File | Nội dung |
|---|---|
| `src/improvements/route_crossover.py` | BCRC |
| `src/nsga2.py` | gắn cờ `route_crossover` vào `make_offspring` và `run` |
| `config.yaml` | cờ `route_crossover`, tham số `p_route` |
| `tests/test_route_crossover.py` | test BCRC và test tắt cờ ra đúng kết quả cũ |
| `scripts/tv3_extra_runs.py` | chạy và tổng hợp thí nghiệm |
| `docs/tv3_extra/*_summary.csv` | bảng tổng hợp (tuning, 200 và 1000 thế hệ) |
| `docs/tv3_extra/*_per_run_*.csv` | chỉ số từng run |
