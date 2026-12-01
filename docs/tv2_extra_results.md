# TV2 làm thêm sau giai đoạn 4: local search giữa các xe và local search một lần ở cuối

Nhánh `feat/tv2-inter-route`, tách từ `main` tại `80dbe3b` (30/11). Làm theo mục "TV2: local search giữa các
xe" trong README. Mọi số dưới đây lấy từ các lần chạy thật bằng `src/runner.py`; bảng gốc ở `docs/tv2_extra/`.

## 1. Đã làm gì

### Việc chính: `route_ls`, local search thao tác trực tiếp trên bộ tuyến

- Toán tử giữa hai xe: **relocate** (chuyển một khách sang xe khác), **swap** (đổi hai khách của hai xe),
  **2-opt\*** (đổi phần đuôi của hai tuyến; có thể gộp hai tuyến thành một). Có thể thêm 2-opt và Or-opt trong
  tuyến qua tham số `operators`.
- **Không cắt lại tuyến.** Cá thể được cải thiện giữ bộ tuyến mới của nó (`R[i]` trong kết quả `nsga2.run`),
  giống cách polish giữ trọng số DP (`W[i]`). Mục tiêu của cá thể là mục tiêu của chính bộ tuyến đó, nên không có
  lệch biên tuyến, nguyên nhân khiến L cũ bị loại 71–88% bước đi. Con sinh ra từ lai ghép, đột biến vẫn là hoán vị
  và được cắt tuyến bằng decoder như cũ.
- **Chấm tăng dần:** mục tiêu là tổng đóng góp từng tuyến (mỗi xe xuất phát độc lập), nên mỗi ứng viên chỉ tính lại
  hai tuyến bị đổi bằng `dp_split.route_cost_terms` (đã có test khớp `evaluate_routes_detail`). Bộ tuyến cuối
  cùng được chấm lại đầy đủ bằng `evaluate_routes_detail`, nên mục tiêu lưu lại là con số chính thức.
- Không mở thêm xe, không vượt tải; số xe chỉ có thể giảm. Tiêu chí chấp nhận, trọng số (bốc một lần mỗi lần
  gọi), hệ số chuẩn hoá dùng lại của L.
- Gắn vào `nsga2.py` đúng chỗ của L: sau đột biến (và sau khi gán trọng số DP nếu bật `every_eval`), trước khi
  chấm con, với xác suất `p_ls`.

### Thử nghiệm thêm: `final_ls`, local search một lần trên front cuối

Sau thế hệ cuối (và sau polish), chạy local search trên bộ tuyến một lần cho mỗi lời giải của front, thêm các lời
giải được cải thiện vào, bỏ hàng trùng rồi lấy front mới, giống cách polish làm. Hai biến thể:
`IDP_F2` dùng đúng toán tử của L (2-opt, Or-opt) — "L một lần ở cuối"; `IDP_F5` dùng cả 5 toán tử.

### Cờ và tham số

```yaml
improvements:
  route_ls: false        # mặc định tắt
  final_ls: false        # mặc định tắt
  route_ls_params: {p_ls: 0.2, max_candidate_evals: 40, max_accepted_moves: 5,
                    operators: [relocate, swap, two_opt_star], acceptance: weighted, ...}
  final_ls_params: {max_candidate_evals: 40, operators: [relocate, swap, two_opt_star, two_opt, or_opt], ...}
```

Tắt cả hai cờ thì `nsga2.run` đi đúng đường cũ: không dựng hook, không gọi RNG, `R = None`. Mốc
`tests/fixtures/tv4_alloff_main.json` (sinh từ `nsga2.py` của `main`) vẫn khớp từng bit. `route_ls` không bật
cùng `local_search` và không bật cùng archive của TV3 (archive không giữ bộ tuyến): cả hai trường hợp báo lỗi rõ
ràng. `final_ls` chạy được với archive.

**Cách đếm số lần đánh giá:** mỗi ứng viên tính **một lần đánh giá**, dù thực tế chỉ chấm lại hai tuyến. Đây là
cách đếm bảo thủ, cùng quy ước với L; vì vậy với `route_ls` phải nhìn cả thời gian chạy (mục 3).

## 2. Thiết lập thí nghiệm

| Mục | Giá trị |
|---|---|
| Mốc so sánh | **I+D+P** (cấu hình cuối), đúng nhóm ghi đè trong `scripts/ablation.py` |
| Instance | C102-25, R201-50, RC201-100, case29-29 (như ablation giai đoạn 3) |
| Ngân sách | 200 thế hệ, **20 seed (0–19)** |
| Tuning | seed 100–104, tách khỏi seed báo cáo (`tv2x_tune`) |
| Kiểm định | Wilcoxon rank-sum trên 20 giá trị HV (như runner của nhóm); thêm signed-rank vì seed ghép cặp |
| Chỉ số | HV, IGD tính bằng `src.runner analyze`: tập tham chiếu và cận chuẩn hoá chung cho mọi cấu hình cùng instance |

| Cấu hình | Nội dung |
|---|---|
| `IDP` | mốc |
| `IDP_R` | IDP + route_ls, `p_ls` = 0.2 |
| `IDP_Rp005` | IDP + route_ls, `p_ls` = 0.05 (rẻ hơn khoảng 3 lần) |
| `IDP_F2`, `IDP_F5` | IDP + final_ls (2 toán tử của L / cả 5 toán tử) |
| `ILDP` | IDP + L cũ, để đặt cạnh |
| `IDP_eqR`, `IDP_eqRp005` | IDP chạy thêm thế hệ cho **cùng số lần đánh giá** với `IDP_R` / `IDP_Rp005` (1695–1810 và 578–595 thế hệ) |
| `IDP_eqTR`, `IDP_eqTRp005` | IDP chạy thêm thế hệ cho **cùng thời gian chạy** với `IDP_R` / `IDP_Rp005` (220–431 và 138–301 thế hệ) |

Tổng cộng 160 run tuning + 720 run báo cáo, 16 tiến trình song song.

**Giới hạn của phép so cùng thời gian:** thời gian đo khi máy chạy 16 tiến trình cùng lúc nên có nhiễu. Số thế hệ
của `IDP_eqT*` lấy theo tỉ lệ thời gian trung bình của cấu hình đó so với `IDP` trong cùng một lượt chạy, nên tỉ
lệ công bằng, nhưng con số tuyệt đối chỉ để tham khảo. Số lần đánh giá vẫn là thước đo chính của nhóm.

## 3. Kết quả

### 3.1 So với I+D+P ở cùng 200 thế hệ

ΔHV = HV trung bình của cấu hình − HV của I+D+P; "thắng" = số seed (trên 20) có HV cao hơn I+D+P cùng seed.

| Instance | I+D+P (HV) | `IDP_R` | `IDP_Rp005` | `IDP_F2` | `IDP_F5` | `ILDP` (L cũ) |
|---|---|---|---|---|---|---|
| C102-25 | 1.043 | **+0.098** (20, p<0.001) | +0.074 (19, p<0.001) | +0.009 (18, p=0.10) | +0.013 (20, p=0.23) | +0.074 (20, p<0.001) |
| R201-50 | 0.866 | **+0.139** (19, p<0.001) | +0.045 (16, p=0.009) | +0.022 (20, p=0.19) | +0.020 (20, p=0.18) | +0.124 (19, p<0.001) |
| RC201-100 | 0.668 | +0.090 (17, p<0.001) | +0.036 (13, p=0.040) | +0.013 (20, p=0.43) | +0.014 (20, p=0.37) | **+0.103** (18, p<0.001) |
| case29-29 | 0.729 | **+0.142** (18, p<0.001) | +0.112 (16, p<0.001) | +0.010 (20, p=0.48) | +0.006 (19, p=0.58) | +0.069 (15, p=0.008) |
| Số lần đánh giá / I+D+P | 1 | 8.1–8.6 | 2.8–2.9 | 1.03–1.17 | 1.03–1.17 | 3.2–6.6 |
| Thời gian / I+D+P | 1 | 1.1–2.2 | 0.7–1.5 | 1.0–1.1 | 0.9–1.1 | 2.3–3.6 |

(p = rank-sum. IGD đi cùng chiều HV ở mọi dòng; số đầy đủ ở `docs/tv2_extra/tv2x_g200_summary.csv`.)

### 3.2 route_ls so với I+D+P chạy thêm thế hệ (cùng chi phí)

| Instance | `IDP_R` | cùng **số lần đánh giá** (`IDP_eqR`) | cùng **thời gian** (`IDP_eqTR`) |
|---|---|---|---|
| C102-25 | 1.141 | 1.078 → R **thắng** 20/20, ΔHV +0.062, p<0.001 | 1.065 → R **thắng** 20/20, +0.076, p<0.001 |
| R201-50 | 1.005 | 1.106 → R **thua** 1/20, −0.101, p<0.001 | 0.931 → R **thắng** 17/20, +0.074, p<0.001 |
| RC201-100 | 0.758 | 0.889 → R **thua** 0/20, −0.130, p<0.001 | 0.679 → R **thắng** 17/20, +0.079, p<0.001 |
| case29-29 | 0.871 | 0.921 → R **thua** 5/20, −0.050, p=0.027 | 0.803 → R **thắng** 14/20, +0.068, p=0.008 |

| Instance | `IDP_Rp005` | cùng số lần đánh giá (`IDP_eqRp005`) | cùng thời gian (`IDP_eqTRp005`) |
|---|---|---|---|
| C102-25 | 1.116 | 1.068 → thắng 18/20, +0.049, p<0.001 | 1.060 → thắng 18/20, +0.057, p<0.001 |
| R201-50 | 0.911 | 1.014 → thua 1/20, −0.103, p<0.001 | 0.879 → thắng 15/20, +0.032, p=0.025 |
| RC201-100 | 0.704 | 0.783 → thua 6/20, −0.079, p<0.001 | 0.638 → thắng 14/20, +0.066, p=0.002 |
| case29-29 | 0.841 | 0.832 → ngang 10/20, +0.009, p=0.94 | 0.749 → thắng 14/20, +0.092, p=0.004 |

### 3.3 route_ls so với L cũ (`IDP_R` so với `ILDP`)

| Instance | `IDP_R` | `ILDP` | ΔHV, thắng, p | Thời gian `IDP_R` / `ILDP` |
|---|---|---|---|---|
| C102-25 | 1.141 | 1.117 | +0.024, 20/20, p<0.001 | 62 s / 71 s |
| R201-50 | 1.005 | 0.990 | +0.015, 13/20, p=0.21 | 119 s / 197 s |
| RC201-100 | 0.758 | 0.771 | −0.013, 8/20, p=0.37 | 154 s / 470 s |
| case29-29 | 0.871 | 0.798 | +0.073, 15/20, p=0.005 | 64 s / 107 s |

### 3.4 Thống kê bên trong (trung bình một run)

| Instance | Cấu hình | Lần chạy LS | Ứng viên | Nhận | Bị loại do vượt tải | Lời giải trên front cuối mang bộ tuyến riêng |
|---|---|---|---|---|---|---|
| C102-25 | `IDP_R` | 3208 | 123 936 | 3.4% | 0.0% | 16% |
| R201-50 | `IDP_R` | 3222 | 123 266 | 5.9% | 0.0% | 44% |
| RC201-100 | `IDP_R` | 3181 | 116 663 | 8.2% | 0.2% | 10% |
| case29-29 | `IDP_R` | 3212 | 126 626 | 3.9% | 67.6% | 33% |
| RC201-100 | `IDP_F2` | 71 | 2 666 | 7.7% | 0.0% | 62% |

Không có lời giải nào trên front cuối vượt đội xe, ở mọi cấu hình và mọi seed.

## 4. Kết luận

1. **route_ls tốt hơn I+D+P có ý nghĩa thống kê trên cả 4 instance khi so cùng số thế hệ** (ΔHV +0.09 đến +0.14,
   p<0.001), và tốt hơn hoặc ngang L cũ trong khi chạy nhanh hơn L cũ 1.1–3 lần.
2. **So cùng số lần đánh giá, route_ls lặp lại đúng vấn đề của L:** chỉ thắng trên C102-25, thua trên R201-50,
   RC201-100, case29-29. Cho thuật toán chạy thêm thế hệ vẫn là cách dùng số lần đánh giá hiệu quả hơn.
3. **So cùng thời gian chạy thì route_ls thắng trên cả 4 instance** (p ≤ 0.008), vì một ứng viên chỉ chấm lại hai
   tuyến nên rẻ hơn nhiều so với một lần giải mã cả hoán vị. Kết luận "có nên bật" vì vậy phụ thuộc thước đo chi
   phí nhóm chọn. Với quy ước hiện tại (số lần đánh giá, mỗi ứng viên tính một lần), **đề xuất giữ route_ls tắt
   trong cấu hình cuối**, và ghi route_ls như cấu hình mạnh nhất khi so cùng số thế hệ hoặc cùng thời gian.
4. **final_ls (L một lần ở cuối) giữ được một phần nhỏ lợi ích với chi phí rất thấp:** HV tăng ở 18–20/20 seed
   trên mọi instance (signed-rank p<0.001), thêm 3–17% số lần đánh giá, thời gian gần như không đổi. Nhưng mức tăng
   nhỏ (+0.006 đến +0.022) và kiểm định rank-sum của nhóm chưa thấy ý nghĩa (p = 0.10–0.58). Bản dùng đúng toán tử
   của L (`IDP_F2`) và bản 5 toán tử (`IDP_F5`) gần như bằng nhau. Câu hỏi của README ("giữ phần lợi của L mà bỏ phần
   chi phí") được trả lời một phần: bỏ được chi phí, nhưng chỉ giữ được khoảng 10–20% phần lợi của L.
5. Trên case29, 68% bước đi giữa xe bị loại vì vượt tải (xe 4 tấn chở gần đầy), nên với dữ liệu này các toán tử
   giữa xe ít có đất dụng võ hơn.

## 5. Kiểm thử

| Lệnh | Kết quả |
|---|---|
| `python -m pytest tests/test_route_ls.py` | 50 passed |
| `python -m pytest tests/test_tv2_integration.py` | 48 passed (14 test mới cho `route_ls`, `final_ls`) |
| `python -m pytest` | 501 passed (toàn bộ dự án) |

Các test mới kiểm: ba toán tử giữa xe theo ví dụ và biên; mỗi bước chỉ chia lại khách giữa các tuyến bị đổi; không
vượt tải, không mở thêm xe; tổng cộng dồn theo tuyến khớp chấm đầy đủ; mỗi bước nhận đều giảm điểm (weighted) hoặc
trội (pareto); trọng số bốc một lần; tái lập theo seed; trần ngân sách; trên `nsga2.py` thật: mọi lời giải của quần
thể cuối có F khớp chấm lại từ `R`, `W` hoặc decoder; công thức số lần đánh giá; front sau `final_ls` không kém front
trước; cờ tắt không gọi code mới; các tổ hợp không hỗ trợ báo lỗi.

## 6. Tái hiện

```powershell
python -m scripts.tv2_extra_runs run --exp tv2x_tune --seeds 100-104 --configs tune
python -m scripts.tv2_extra_runs run --exp tv2x_g200 --seeds 0-19 --configs IDP,IDP_R,IDP_Rp005,IDP_F2,IDP_F5,ILDP
python -m scripts.tv2_extra_runs eqcost --exp tv2x_g200 --seeds 0-19 --like IDP_R
python -m scripts.tv2_extra_runs eqcost --exp tv2x_g200 --seeds 0-19 --like IDP_Rp005
python -m scripts.tv2_extra_runs eqtime --exp tv2x_g200 --seeds 0-19 --like IDP_R
python -m scripts.tv2_extra_runs eqtime --exp tv2x_g200 --seeds 0-19 --like IDP_Rp005
python -m scripts.tv2_extra_runs summarize tv2x_g200 --ref IDP
```

Trên máy 18 luồng (16 tiến trình), phần báo cáo (720 run) mất khoảng 1 giờ 45 phút: thí nghiệm chính khoảng
55 phút, cùng số lần đánh giá khoảng 40 phút, cùng thời gian khoảng 10 phút.

## 7. Việc còn lại, đề xuất

- Nhóm chốt thước đo chi phí cho route_ls: số lần đánh giá như hiện tại, hay đếm theo số tuyến được chấm lại, hay
  theo thời gian chạy. Kết luận ở mục 4 đổi theo lựa chọn này.
- Chưa chạy 10 seed × 1000 thế hệ (README cho phép chọn một trong hai ngân sách).
- Bước đi mở thêm xe (chuyển khách sang một xe mới) chưa có; với cách cắt `capacity_time`, thêm xe để kịp giờ có thể
  giúp f3.
