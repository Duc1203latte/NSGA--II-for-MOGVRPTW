# TV4: chạy DP định kỳ trong quá trình tiến hoá (thí nghiệm `dp_periodic`)

Mô hình: vận tốc cố định (mô hình chính). Cấu hình nền I+D = `init_smart` + `diversity` (SDE, k = 1, tắt archive),
200 thế hệ, 80 cá thể, seed 0-19, hai instance RC201-100 và R201-50. Năm cấu hình, chỉ khác cách dùng DP:

| tên | cách dùng DP |
|---|---|
| P | `polish`: DP một lần ở cuối (K = 10 trọng số) |
| EE | `every_eval`: DP ở mọi lần chấm, trọng số riêng của cá thể |
| N10 / N25 / N50 | `periodic`, `dp_scope = front1`: mỗi N thế hệ chạy bước polish trên front 1 |

## Cách `periodic` hoạt động

- Tiến hoá như baseline: con luôn chấm bằng split baseline. Mỗi N thế hệ (thế hệ N, 2N, ...), lấy front 1 (hoặc cả
  quần thể khi `dp_scope = pop`), chấm lại từng hoán vị với K = 10 trọng số của lưới simplex tất định
  (`evaluate_dp`), rồi **thêm** các lời giải đó như cá thể mới vào pool của thế hệ đó, trước chọn lọc sống sót.
- Mỗi cá thể DP mang hàng trọng số W (cờ dp = hàng W không NaN, trả về trong `dp_mask`), nên F tái chấm được từ
  hoán vị + W, giống `every_eval`. Cuối run vẫn polish như mode `polish` (cá thể dp trong quần thể giữ W của nó).
- Bước chèn không dùng RNG. Ứng viên có (F, CV) trùng hệt một hàng đã có trong pool bị bỏ (như `polish_front`
  bỏ điểm trùng); khi loại trùng hoán vị lúc chọn lọc, cá thể dp trùng khi cùng hoán vị **và** cùng W.
- Mọi lần `evaluate_dp` (kể cả của ứng viên bị bỏ) tính vào `n_evals` và `n_dp_calls`.
- `N > n_gen` cho kết quả giống mode `polish` từng bit (có test). `periodic` chưa hỗ trợ `archive = true`.

## Kết quả

HV và IGD chuẩn hoá **trong riêng thí nghiệm này** (reference set và cận min-max gộp từ năm cấu hình), nên không
so được với HV của các thí nghiệm khác (kể cả +0.061 của TV1). p là rank-sum, so với P. Thời gian là thời gian
tường trong lúc 16 tiến trình chạy song song, `OMP_NUM_THREADS=1`; riêng seed 0 của RC201-100 chạy lúc 5 tiến
trình song song (lượt ước lượng thời gian) nên nhanh hơn chút. Dùng thời gian để so tương đối giữa cấu hình.

### RC201-100 (20 seed)

| cấu hình | HV | IGD | n_evals | n_dp_calls | runtime (s) | runtime / P | ΔHV so với P | p (HV) vs P | p (IGD) vs P | điểm front là dp |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.8088 ± 0.0514 | 0.2040 ± 0.0444 | 16,880 | 800 | 53 | 1.0× |  |  |  | 87% |
| EE | 0.9545 ± 0.0294 | 0.0558 ± 0.0114 | 16,080 | 16,080 | 1103 | 20.9× | +0.1457 | 0.000 | 0.000 | 100% |
| N10 | 0.7765 ± 0.0610 | 0.1876 ± 0.0425 | 26,636 | 10,556 | 427 | 8.1× | -0.0322 | 0.083 | 0.245 | 98% |
| N25 | 0.7802 ± 0.0606 | 0.1831 ± 0.0443 | 20,674 | 4,594 | 189 | 3.6× | -0.0285 | 0.130 | 0.176 | 98% |
| N50 | 0.7850 ± 0.0636 | 0.1906 ± 0.0458 | 18,582 | 2,502 | 110 | 2.1× | -0.0237 | 0.234 | 0.291 | 94% |

Phần lợi của EE so với P: ΔHV = +0.1457, p = 0.000, thời gian 20.9× P.

Tỉ lệ phần lợi EE giữ được (ΔHV của cấu hình / ΔHV của EE), và chi phí tăng thêm so với P tính theo thời gian:

| cấu hình | giữ được | thời gian thêm so với P |
|---|---|---|
| N10 | -22% | 36% của khoảng P→EE |
| N25 | -20% | 13% của khoảng P→EE |
| N50 | -16% | 5% của khoảng P→EE |

### R201-50 (20 seed)

| cấu hình | HV | IGD | n_evals | n_dp_calls | runtime (s) | runtime / P | ΔHV so với P | p (HV) vs P | p (IGD) vs P | điểm front là dp |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0.8502 ± 0.0426 | 0.1879 ± 0.0262 | 16,880 | 800 | 18 | 1.0× |  |  |  | 59% |
| EE | 0.9194 ± 0.0254 | 0.0772 ± 0.0107 | 16,080 | 16,080 | 258 | 14.1× | +0.0692 | 0.000 | 0.000 | 100% |
| N10 | 0.8506 ± 0.0297 | 0.1675 ± 0.0463 | 24,178 | 8,098 | 130 | 7.1× | +0.0004 | 0.850 | 0.007 | 72% |
| N25 | 0.8531 ± 0.0495 | 0.1707 ± 0.0287 | 19,392 | 3,312 | 56 | 3.0× | +0.0029 | 0.914 | 0.028 | 67% |
| N50 | 0.8546 ± 0.0506 | 0.1819 ± 0.0352 | 17,880 | 1,800 | 35 | 1.9× | +0.0044 | 0.570 | 0.516 | 61% |

Phần lợi của EE so với P: ΔHV = +0.0692, p = 0.000, thời gian 14.1× P.

Tỉ lệ phần lợi EE giữ được (ΔHV của cấu hình / ΔHV của EE), và chi phí tăng thêm so với P tính theo thời gian:

| cấu hình | giữ được | thời gian thêm so với P |
|---|---|---|
| N10 | 1% | 46% của khoảng P→EE |
| N25 | 4% | 16% của khoảng P→EE |
| N50 | 6% | 7% của khoảng P→EE |

## Kết luận

- **Không có N nào giữ được phần lợi của `every_eval`.** Trên RC201-100 cả ba mức N đều có HV *thấp hơn* P
  (ΔHV −0.024 đến −0.032, p = 0.08-0.23, không có ý nghĩa), tốn 2.1-8.1 lần thời gian P. Trên R201-50 ΔHV
  của N chỉ +0.0004 đến +0.0044 (p ≥ 0.57), tức giữ 1-6% phần lợi của EE (+0.069). IGD có cải thiện nhẹ có ý nghĩa
  ở N10 và N25 trên R201-50 (p = 0.007 và 0.028), nhưng không kéo theo HV.
- EE hơn P rất rõ ở cả hai instance (p < 0.001; +0.146 HV trên RC201-100, +0.069 trên R201-50), lớn hơn +0.061
  của TV1 vì cấu hình nền và cách chuẩn hoá khác. Cái giá là 14-21 lần thời gian P.
- Chi phí của periodic gần tuyến tính theo số lần gọi DP: N50 tốn 1.9-2.1× P, N25 3.0-3.6×, N10 7.1-8.1×. Không
  mức nào "gần P" mà đã có lợi; N50 rẻ nhất nhưng cũng không có lợi.
- Giả thuyết (chưa kiểm chứng): phần lợi của EE đến từ việc **chọn lọc diễn ra trên giá trị DP**, nên các hoán vị
  được chọn là những hoán vị hợp với split DP. `periodic` chỉ thêm lời giải DP rời rạc, còn con vẫn sinh và chấm
  bằng split baseline, nên hướng tiến hoá hầu như không đổi; cá thể dp chiếm 94-98% front cuối trên RC201-100
  chủ yếu vì cũng được polish cuối, không vì chúng dẫn dắt tìm kiếm.
- Giới hạn: chỉ thử `dp_scope = front1`, K = 10 và hai instance; chưa thử `dp_scope = pop` (đã có test, chưa chạy
  thí nghiệm) và chưa thử cho con thừa hưởng cờ dp, hướng gần EE hơn.

Tái lập: `python -m scripts.tv4_periodic_dp run --seeds 0-19` rồi `... report` (đặt `OMP_NUM_THREADS=1`; trên
Windows thêm `PYTHONUTF8=1`). Kết quả thô ở `results/dp_periodic/`.
