# TV4: vận tốc phụ thuộc giờ trong ngày, kết quả trên case29

Viết cho: TV1 (đưa vào báo cáo) và nhóm. Mọi số lấy từ `results/tdsp_*` bằng `python -m scripts.tv4_time_speed_report`.

## Cách làm

- **Mô hình vận tốc** (`speed_model.type = time_dependent`, mặc định vẫn là `constant`): v(t) = (1 − θ(t)) × 40 km/h,
  θ(t) là hàm từng khúc của Wang et al. 2026 (Sustainability 18, 5319, Eq. 8, trời nắng). Bài không nói chặng vắt qua
  các khung θ thì tính giờ thế nào. **Quy ước của nhóm** (không phải của bài): chia ngày thành ô 15 phút, trong ô
  vận tốc không đổi và bằng v tại giữa ô, chặng đi qua nhiều ô thì lái từng đoạn. Khí thải mỗi đoạn là
  φ(v)ψ(v)·km/1000 với ψ đã sửa (v², README mục 3). F1 (nhiên liệu), F3, F4 và f3 giữ nguyên, chỉ vận tốc đổi.
  Chi tiết và kiểm tra: `src/speed.py`, `tests/test_time_speed.py`.
- **Thí nghiệm** (case29, 29 khách, chạy bằng `scripts/final_runs.py`, mỗi thí nghiệm có `--exp` riêng, không đụng
  `final_*`): `tdsp_g200` (seed 0-19, 200 thế hệ) và `tdsp_g1000` (seed 0-9, 1000 thế hệ), mỗi cái hai cấu hình:
  `baseline` và `IDP` (init_smart + diversity SDE k = 1, archive tắt, dp_split polish K = 10), đúng như `final_g200`.
- **Bản đối chứng vận tốc hằng.** Các file `results/final_g200` và `final_g1000` **không có trên máy này**
  (thư mục `results/` không được git theo dõi), nên tôi chạy lại hai cấu hình trên với **cùng seed** và vận tốc
  hằng 40 km/h, lưu ở `tdsp_const_g200` và `tdsp_const_g1000`. Vì vậy số tương quan "hằng" ở mục 2 là số tính lại,
  chưa đối chiếu với `final_*`.
- HV và IGD được chuẩn hoá **trong riêng từng thí nghiệm** (reference set gộp từ hai cấu hình của thí nghiệm đó),
  nên **không so được giữa các thí nghiệm** (kể cả giữa g200 và g1000, hay giữa vận tốc hằng và theo giờ).
- Thời gian chạy đo lúc 16 tiến trình chạy song song (`OMP_NUM_THREADS=1`), chỉ nên so tương đối.
  Các p-value dưới đây là rank-sum (như `src/runner.py`), chưa hiệu chỉnh cho việc thử nhiều chỉ số.

## 1. IDP so với baseline

**tdsp_g200** (200 thế hệ, 20 seed)

| cấu hình | seed | HV | IGD | số điểm front | n_evals | thời gian chạy (s) |
|---|---|---|---|---|---|---|
| baseline | 20 | 0.6910 ± 0.0989 | 0.2681 ± 0.0734 | 13.2 ± 4.2 | 16,080 | 12.1 |
| IDP | 20 | 0.9398 ± 0.0869 | 0.0944 ± 0.0432 | 40.9 ± 25.1 | 16,880 | 12.6 |

Rank-sum IDP so với baseline: p(HV) = 0.0000, p(IGD) = 0.0000, p(số điểm front) = 0.0000. ΔHV = +0.2488.

**tdsp_g1000** (1000 thế hệ, 10 seed)

| cấu hình | seed | HV | IGD | số điểm front | n_evals | thời gian chạy (s) |
|---|---|---|---|---|---|---|
| baseline | 10 | 0.6707 ± 0.0846 | 0.1678 ± 0.0489 | 70.6 ± 12.1 | 80,080 | 69.1 |
| IDP | 10 | 0.7758 ± 0.1118 | 0.1230 ± 0.0517 | 73.9 ± 19.1 | 80,880 | 61.6 |

Rank-sum IDP so với baseline: p(HV) = 0.0413, p(IGD) = 0.0588, p(số điểm front) = 0.0376. ΔHV = +0.1051.

Đọc kết quả:

- **200 thế hệ:** IDP hơn baseline rõ ở cả HV, IGD và số điểm front (p < 0.0001). Số điểm front của baseline chỉ
  khoảng 13 vì baseline không có SDE nên front hẹp; IDP có 41 điểm. IDP chỉ tốn thêm 800 lần đánh giá (polish)
  và thời gian chạy hầu như bằng baseline.
- **1000 thế hệ:** IDP vẫn hơn nhưng yếu hơn: HV p = 0.041, IGD p = 0.059 (không có ý nghĩa ở mức 0.05), số điểm
  front 73.9 so với 70.6. Với 10 seed và độ lệch chuẩn HV khoảng 0.1 thì kết luận này mong manh.
- Cả hai kết luận chỉ áp dụng cho **một instance** (case29) và một mô hình vận tốc.

## 2. Tương quan f1–f2 trên front cuối: vận tốc hằng so với theo giờ

Lý do thử: với vận tốc hằng f2 chỉ là 0.679 kg/km × tổng km, tức gần như một phần của f1 (README mục TV1, số
tham khảo ≈ 0.93 trên case29). Nếu vận tốc đổi theo giờ làm f2 thành mục tiêu riêng thì tương quan phải giảm.

| thí nghiệm | cấu hình | corr f1–f2, vận tốc hằng (front gộp) | corr f1–f2, vận tốc theo giờ (front gộp) | hằng: trung bình theo run ± std | theo giờ: trung bình theo run ± std |
|---|---|---|---|---|---|
| g200 | baseline | 0.944 | 0.919 | 0.917 ± 0.099 | 0.739 ± 0.428 |
| g200 | IDP | 0.957 | 0.925 | 0.727 ± 0.258 | 0.708 ± 0.410 |
| g1000 | baseline | 0.607 | 0.833 | 0.819 ± 0.198 | 0.666 ± 0.230 |
| g1000 | IDP | 0.884 | 0.716 | 0.747 ± 0.429 | 0.574 ± 0.374 |

Cột "front gộp" là Pearson trên các điểm front của mọi seed gộp lại (cách `runner.analyze` tính; số cho TV1).
Cột "trung bình theo run" tính tương quan trong từng run rồi lấy trung bình, ít bị ảnh hưởng bởi khác biệt giữa seed.

- **Số để đặt cạnh nhau cho TV1 (200 thế hệ, front gộp):** baseline 0.944 → 0.919, IDP 0.957 → 0.925
  (hằng → theo giờ). Số tính lại cho vận tốc hằng (0.944-0.957) hơi cao hơn ≈ 0.93 trong README; tôi không có
  `final_g200` để biết lệch do đâu (README có thể gộp khác, hoặc dùng seed/cấu hình khác).
- **Giảm có nhưng nhỏ (0.03), và không nhất quán.** Ở 1000 thế hệ baseline *tăng* (0.607 → 0.833) còn IDP giảm
  (0.884 → 0.716). Trung bình theo run có độ lệch chuẩn 0.2-0.4, lớn hơn mọi chênh lệch giữa hai mô hình.
  **Không đủ cơ sở để nói vận tốc theo giờ làm f2 độc lập với f1**: f1 và f2 vẫn tương quan mạnh.
- Giải thích dưới đây là **giả thuyết, chưa kiểm chứng riêng**: mọi xe cùng rời kho lúc 6:00 và chạy gần như
  hết trong khoảng 6h-10h30 (tuyến muộn nhất về kho khoảng 10h-10h30) (mục 3), nên mọi tuyến chịu gần như cùng một dải vận tốc; km vẫn quyết định phần lớn
  cả f1 lẫn f2.
- Tương quan gộp ở 1000 thế hệ chỉ có 10 seed nên dao động mạnh (baseline hằng 0.607 là giá trị thấp bất thường).

## 3. Lời giải ít khí thải có né giờ cao điểm không?

Với mỗi run lấy hai lời giải trên front cuối: min f1 và min f2 (hoà thì lấy cá thể đầu). Dựng lại bộ tuyến
(split baseline, hoặc DP với trọng số của cá thể sau polish), đi lại từng tuyến bằng `travel()` và kiểm
f2 dựng lại khớp F đã lưu. "km lúc v < 30" tính theo km của từng đoạn vận tốc. **Lưu ý ngưỡng:** v(t) < 30 gần như
suốt 7:00-19:45 (xem hình), nên chỉ số này thực ra là tỉ lệ km chạy sau 7:00; ngưỡng v < 25 (khoảng 7:45-9:30 và
15:45-18:45) mới là giờ cao điểm thật, tôi báo cả hai.

**tdsp_g200** (trung bình trên 20 seed)

| cấu hình | lời giải | km chạy lúc v < 30 | km chạy lúc v < 25 | v trung bình theo km (km/h) | g CO2/km | tổng km | số tuyến | giờ đến khách (trung vị, h) | giờ về kho TB (h) | giờ về kho muộn nhất TB (h) |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | min f1 | 59.5% | 37.8% | 28.43 | 869.0 | 320.8 | 9.0 | 7.06 | 8.78 | 10.11 |
| baseline | min f2 | 57.2% | 35.7% | 28.74 | 862.4 | 318.0 | 9.0 | 7.11 | 8.82 | 10.23 |
| IDP | min f1 | 59.6% | 38.0% | 28.47 | 868.0 | 302.1 | 9.0 | 7.03 | 8.66 | 10.05 |
| IDP | min f2 | 56.3% | 34.4% | 28.93 | 858.5 | 300.1 | 9.0 | 7.04 | 8.72 | 10.25 |

Hiệu (min f2) − (min f1), ghép theo seed, Wilcoxon signed-rank:

| cấu hình | chỉ số | hiệu trung bình | số seed có hiệu > 0 | p |
|---|---|---|---|---|
| baseline | tỉ lệ km lúc v < 30 | -0.023 | 2/20 | 0.0003 |
| baseline | tỉ lệ km lúc v < 25 | -0.021 | 2/20 | 0.0029 |
| baseline | v trung bình (km/h) | +0.309 | 18/20 | 0.0002 |
| baseline | g CO2/km | -6.588 | 0/20 | 0.0002 |
| baseline | tổng km | -2.766 | 1/20 | 0.0003 |
| baseline | giờ về kho TB (h) | +0.040 | 13/20 | 0.0475 |
| IDP | tỉ lệ km lúc v < 30 | -0.032 | 0/20 | 0.0001 |
| IDP | tỉ lệ km lúc v < 25 | -0.036 | 0/20 | 0.0002 |
| IDP | v trung bình (km/h) | +0.458 | 19/20 | 0.0001 |
| IDP | g CO2/km | -9.494 | 0/20 | 0.0001 |
| IDP | tổng km | -2.051 | 5/20 | 0.0061 |
| IDP | giờ về kho TB (h) | +0.058 | 13/20 | 0.0196 |

Phân bố km theo giờ trong ngày (%, baseline):

| lời giải | 6h–8h | 8h–10h | 10h–12h | 12h–14h | 14h–16h | 16h–24h |
|---|---|---|---|---|---|---|
| min f1 | 60.5 | 38.0 | 1.5 | 0.0 | 0.0 | 0.0 |
| min f2 | 60.8 | 36.9 | 2.3 | 0.0 | 0.0 | 0.0 |

Phân bố km theo giờ trong ngày (%, IDP):

| lời giải | 6h–8h | 8h–10h | 10h–12h | 12h–14h | 14h–16h | 16h–24h |
|---|---|---|---|---|---|---|
| min f1 | 60.7 | 38.4 | 0.9 | 0.0 | 0.0 | 0.0 |
| min f2 | 61.6 | 36.1 | 2.4 | 0.0 | 0.0 | 0.0 |

**tdsp_g1000** (trung bình trên 10 seed)

| cấu hình | lời giải | km chạy lúc v < 30 | km chạy lúc v < 25 | v trung bình theo km (km/h) | g CO2/km | tổng km | số tuyến | giờ đến khách (trung vị, h) | giờ về kho TB (h) | giờ về kho muộn nhất TB (h) |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | min f1 | 59.1% | 39.3% | 28.51 | 867.1 | 304.1 | 9.0 | 7.02 | 8.63 | 9.86 |
| baseline | min f2 | 54.7% | 34.1% | 29.14 | 854.1 | 302.4 | 9.0 | 7.02 | 8.71 | 10.21 |
| IDP | min f1 | 60.0% | 37.7% | 28.48 | 867.7 | 296.3 | 8.9 | 6.95 | 8.66 | 10.06 |
| IDP | min f2 | 54.8% | 32.4% | 29.22 | 852.5 | 294.8 | 9.0 | 6.92 | 8.74 | 10.41 |

Hiệu (min f2) − (min f1), ghép theo seed, Wilcoxon signed-rank:

| cấu hình | chỉ số | hiệu trung bình | số seed có hiệu > 0 | p |
|---|---|---|---|---|
| baseline | tỉ lệ km lúc v < 30 | -0.044 | 1/10 | 0.0117 |
| baseline | tỉ lệ km lúc v < 25 | -0.052 | 0/10 | 0.0039 |
| baseline | v trung bình (km/h) | +0.635 | 9/10 | 0.0039 |
| baseline | g CO2/km | -12.954 | 0/10 | 0.0039 |
| baseline | tổng km | -1.671 | 2/10 | 0.0391 |
| baseline | giờ về kho TB (h) | +0.082 | 8/10 | 0.0078 |
| IDP | tỉ lệ km lúc v < 30 | -0.052 | 0/10 | 0.0020 |
| IDP | tỉ lệ km lúc v < 25 | -0.053 | 1/10 | 0.0039 |
| IDP | v trung bình (km/h) | +0.745 | 10/10 | 0.0020 |
| IDP | g CO2/km | -15.201 | 0/10 | 0.0020 |
| IDP | tổng km | -1.518 | 1/10 | 0.0938 |
| IDP | giờ về kho TB (h) | +0.084 | 7/10 | 0.0488 |

Phân bố km theo giờ trong ngày (%, baseline):

| lời giải | 6h–8h | 8h–10h | 10h–12h | 12h–14h | 14h–16h | 16h–24h |
|---|---|---|---|---|---|---|
| min f1 | 62.3 | 37.5 | 0.2 | 0.0 | 0.0 | 0.0 |
| min f2 | 63.6 | 34.0 | 2.5 | 0.0 | 0.0 | 0.0 |

Phân bố km theo giờ trong ngày (%, IDP):

| lời giải | 6h–8h | 8h–10h | 10h–12h | 12h–14h | 14h–16h | 16h–24h |
|---|---|---|---|---|---|---|
| min f1 | 60.7 | 38.7 | 0.6 | 0.0 | 0.0 | 0.0 |
| min f2 | 62.8 | 33.4 | 3.7 | 0.0 | 0.0 | 0.0 |

Đọc kết quả:

- **Mọi xe rời kho cùng lúc 6:00** (`depart_time` cố định) và **tuyến muộn nhất kết thúc trung bình khoảng 10h-10h30**. Gần như
  100% km nằm trong 6h-12h, 0% sau 12h; buổi chiều (cao điểm thứ hai) không bao giờ được dùng. Chỉ có thứ tự
  khách và cách cắt tuyến để điều chỉnh, nên "né cao điểm" rất hạn chế.
- **Có xu hướng nhưng nhỏ.** So với min f1, lời giải min f2 có tỉ lệ km lúc v < 25 thấp hơn 2.1-3.6 điểm phần trăm
  (200 thế hệ) và 5.2-5.3 điểm (1000 thế hệ); vận tốc trung bình theo km cao hơn 0.3-0.75 km/h; g CO2/km thấp hơn
  khoảng 0.8-1.8% (6.6-15.2 g/km trên khoảng 860 g/km); tổng km cũng ít hơn 0.5-0.9%. Hầu như seed nào cũng cùng chiều
  (cột "số seed có hiệu > 0"), Wilcoxon p ≤ 0.005 ở phần lớn chỉ số, trừ vài ngoại lệ (tổng km của IDP ở 1000 thế
  hệ p = 0.094; giờ về kho p khoảng 0.02-0.05). Phần giảm g CO2/km lớn hơn phần giảm km, nên **một phần** (chưa tách
  được bao nhiêu) đến từ việc chạy ở vận tốc cao hơn, không chỉ từ chạy ít km hơn.
- **Cách min f2 làm điều đó:** không phải về kho sớm hơn. Giờ về kho trung bình của min f2 muộn hơn min f1 khoảng
  0.04-0.08 h, và tuyến muộn nhất kết thúc muộn hơn 0.1-0.35 h (10.25 so với 10.05 h ở IDP g200). Phần km trong
  khung 10h-12h tăng (0.9% → 2.4%, IDP g200; 0.6% → 3.7%, g1000) còn 8h-10h giảm. Tức min f2 đẩy một phần
  nhỏ chặng đi ra sau đáy cao điểm sáng, không phải tránh hẳn.
- Vận tốc trung bình theo km chỉ khoảng 28.5-29.2 km/h (g CO2/km khoảng 850-870, so với 679 ở 40 km/h), nên **f2
  tuyệt đối cao hơn khoảng 25-26%** so với vận tốc hằng (mục 4), trong khi f1 gần như không đổi.

## 4. Giá trị tốt nhất theo cấu hình

Cột "tốt nhất" là tốt nhất qua các seed; phần sau dấu "/" là trung bình ± độ lệch chuẩn của giá trị tốt nhất mỗi seed.
Hàng "hằng" là bản đối chứng (cùng seed) để đặt cạnh.

| thí nghiệm | vận tốc | cấu hình | min f1: tốt nhất / TB ± std | min f2 (kg): tốt nhất / TB ± std | max f3: tốt nhất / TB ± std |
|---|---|---|---|---|---|
| g200 | theo giờ | baseline | 2318.4 / 2381.5 ± 32.0 | 263.36 / 274.23 ± 5.72 | 0.9310 / 0.8931 ± 0.0154 |
| g200 | theo giờ | IDP | 2262.0 / 2292.0 ± 22.8 | 249.58 / 257.61 ± 4.03 | 0.9310 / 0.8897 ± 0.0180 |
| g200 | hằng | baseline | 2307.7 / 2384.0 ± 38.6 | 208.15 / 215.83 ± 5.22 | 0.8966 / 0.8810 ± 0.0176 |
| g200 | hằng | IDP | 2273.5 / 2309.9 ± 22.2 | 200.32 / 204.24 ± 2.63 | 0.8966 / 0.8655 ± 0.0221 |
| g1000 | theo giờ | baseline | 2272.0 / 2298.5 ± 17.0 | 253.16 / 258.32 ± 3.89 | 0.9310 / 0.9000 ± 0.0196 |
| g1000 | theo giờ | IDP | 2151.6 / 2261.8 ± 42.9 | 247.77 / 251.29 ± 3.64 | 0.9310 / 0.8966 ± 0.0163 |
| g1000 | hằng | baseline | 2200.1 / 2275.8 ± 46.1 | 197.34 / 204.41 ± 2.99 | 0.8966 / 0.8931 ± 0.0109 |
| g1000 | hằng | IDP | 2224.5 / 2275.3 ± 25.0 | 197.34 / 200.90 ± 3.46 | 0.9310 / 0.8897 ± 0.0218 |

- f1 gần như không đổi giữa hai mô hình (F1 nhiên liệu không phụ thuộc vận tốc), f2 tăng khoảng 25-26% (IDP g200:
  257.6 so với 204.2 kg) vì hệ số phát thải ở 22-30 km/h cao hơn ở 40 km/h.
- max f3 (giá trị tốt nhất) là 0.9310 (27/29 khách) với vận tốc theo giờ, so với 0.8966 (26/29) với vận tốc hằng;
  trung bình qua seed cũng nhỉnh hơn (ví dụ IDP g200 0.890 so với 0.866) nhưng chênh lệch cỡ một độ lệch chuẩn,
  **tôi chưa kiểm định**. Hướng giải thích (chưa kiểm chứng): xe chậm hơn nên đến muộn hơn, bớt khách bị đến
  trước giờ mở khung (README mục TV4, hình f05).

## 5. Hình

![time_speed](figures/tv4/time_speed.png)

`docs/figures/tv4/time_speed.png`. Seed 1 là seed có HV gần trung vị nhất của IDP trong `tdsp_g200`. Trái trên:
v(t) theo ô 15 phút (vùng nền: v < 25 km/h). Trái dưới: khoảng thời gian chạy của từng tuyến (từ 6:00 đến khi về
kho) của lời giải min f2 (xanh) và min f1 (cam). Phải: front (f1, f2) của cùng seed với vận tốc hằng (xám) và theo
giờ (xanh). Hai front nằm ở hai mức f2 khác hẳn, nên không so được hình dạng bằng mắt; số điểm front của hai mô
hình trong seed này khác nhau (vận tốc hằng 7 điểm, f2 từ 201 đến 208 kg; theo giờ 41 điểm, f2 từ 254 đến 264 kg).

## Giới hạn

- Một instance (case29), thời tiết nắng, một giờ xuất phát (6:00) cho mọi xe; chưa làm Solomon
  (cần `speed_model.day_start_hour`), chưa thử mưa/sương mù, chưa cho xe chọn giờ xuất phát.
- Quy ước ô 15 phút là của nhóm; chưa thử `bin_minutes` khác để xem kết quả có nhạy không.
- HV/IGD chỉ so được trong từng thí nghiệm; p-value chưa hiệu chỉnh; 10 seed ở 1000 thế hệ cho kết luận yếu.
- Bản đối chứng vận tốc hằng là chạy lại, không phải `final_*` gốc.

## Tái lập

```
set OMP_NUM_THREADS=1
python -m scripts.final_runs run --exp tdsp_g200  --seeds 0-19 --configs baseline,IDP --instances case29-29 --set speed_model.type=time_dependent
python -m scripts.final_runs run --exp tdsp_g1000 --seeds 0-9  --configs baseline,IDP --instances case29-29 --set speed_model.type=time_dependent --set nsga2.n_gen=1000
python -m scripts.final_runs run --exp tdsp_const_g200  --seeds 0-19 --configs baseline,IDP --instances case29-29
python -m scripts.final_runs run --exp tdsp_const_g1000 --seeds 0-9  --configs baseline,IDP --instances case29-29 --set nsga2.n_gen=1000
python -m scripts.tv4_time_speed_report
```
