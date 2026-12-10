# Kết quả cuối giai đoạn 4, cấu hình cuối I+D+P+B

Tài liệu chốt kết quả của nhóm sau khi thêm lai ghép giữ nguyên tuyến BCRC của TV3 vào cấu hình cuối (10/12/2026):
NSGA-II gốc (baseline), I+D+P (cấu hình cuối cũ) và **I+D+P+B** (cấu hình cuối mới) trên đủ 9 instance Solomon
mà bài báo dùng và case thực tế 29 điểm, kèm bảng đặt cạnh số của bài báo.

- Bản trước, cấu hình cuối I+D+P (27/11), **giữ nguyên** ở `docs/final_results.md` (bản PDF
  `docs/final_results.pdf`), hình ở `docs/figures/final/`.
- Bản này dùng hình ở `docs/figures/final_idpb/`.
- Thí nghiệm BCRC gốc của TV3 (4 instance, so cùng thời gian, archive lớn): `docs/tv3_extra_results.md`.
- Số liệu tổng hợp ở `results/final_summary.csv` (không đưa lên git); lệnh tái hiện ở mục 8.

**Số HV/IGD trong file này khác bản 27/11, kể cả của baseline và I+D+P.** Các run của baseline, I+D+P,
I+L+D+P giữ nguyên, không chạy lại. Nhưng HV được chuẩn hoá theo mọi điểm của mọi cấu hình trong cùng thí
nghiệm, và reference set của IGD cũng gộp mọi cấu hình, nên khi thêm I+D+P+B thì mọi con số HV/IGD đều tính
lại. Ví dụ HV baseline C102-25 ở 200 thế hệ: 0.865 (bản cũ) thành 0.838 (bản này). Giá trị f1, f2, f3,
SP, số điểm front và thời gian của các cấu hình cũ không đổi.

## Tóm tắt

1. **I+D+P+B tốt hơn NSGA-II gốc có ý nghĩa thống kê trên 10/10 instance ở cả 200 lẫn 1000 thế hệ** (HV và
   IGD đều p < 0.005). I+D+P chỉ đạt 7/10 ở 1000 thế hệ.
2. **So trực tiếp với I+D+P** (cùng seed, cùng số lần đánh giá):
   - HV cao hơn trên 10/10 instance ở 200 thế hệ, mọi p < 0.001, thắng 16–20/20 seed.
   - Ở 1000 thế hệ có ý nghĩa trên 7/10. Ba instance không có ý nghĩa: R201-25 (p = 0.15), R201-50 (p = 0.07),
     RC201-100 (p = 0.55).
3. **Đổi lại một phần hài lòng (f3) trên R và RC.**
   - f2 nhỏ nhất giảm trên mọi instance, mạnh nhất ở R201-100 (1127 → 686 kg ở 1000 thế hệ, −39%).
   - f3 lớn nhất giảm có ý nghĩa trên R201-50 và R201-100 ở 1000 thế hệ (R201-100: 0.851 → 0.764), và trên
     5 instance R/RC ở 200 thế hệ.
   - Trên C102 thì f3 không giảm, ở C102-50 và C102-100 còn tăng.
   - Chi tiết ở mục 4.
4. **Chi phí:**
   - Số lần đánh giá như I+D+P (16 880 ở 200 thế hệ).
   - Thời gian tăng 1.2–1.6 lần, theo thí nghiệm có đối chứng của TV3.
   - Thời gian trong bảng mục 7 không dùng để so, vì I+D+P+B chạy sau, lúc máy chịu tải khác.
5. **So với bài báo, chỉ đặt cạnh:**
   - Mức tăng HV so với NSGA-II của chính mình lớn hơn mức INSGA-III tăng so với NSGA-II trong bài báo, trên
     10/10 instance ở 200 thế hệ.
   - case29: f1 nhỏ nhất của nhóm (2133 ở 200 thế hệ) thấp hơn INSGA-III (2262).
   - Hai mô hình khác nhau (mục 6.3), nên không kết luận "tốt hơn bài báo".
6. Mọi lời giải trên front của mọi run đều không vượt đội xe.

## 1. Thiết lập

| Mục | Giá trị |
|---|---|
| Instance | C102, R201, RC202 ở 25 và 50 khách; C102, R201, RC201 ở 100 khách (đúng danh sách bài báo); case29 |
| Mô hình | mô hình đã sửa của nhóm (README mục "Chỉnh sửa bài báo và giả định"); `satisfaction_time: arrival`, `split_rule: capacity_time`, vận tốc hằng 40 km/h |
| NSGA-II | n_pop 80, pc 0.7, pm 0.1 (Solomon) / 0.2 (case29), lai ghép OX, đột biến `standard`, loại cá thể trùng |
| baseline | NSGA-II gốc, mọi cờ cải tiến tắt |
| I+D+P | `init_smart` (20/20/60) + `diversity` (SDE, k = 1, tắt archive) + `dp_split` chế độ polish (K = 10); cấu hình cuối cũ |
| **I+D+P+B** (cấu hình cuối) | I+D+P + `route_crossover` (BCRC, `p_route` = 0.5): mỗi cặp cha mẹ được lai ghép thì dùng BCRC với xác suất 0.5, còn lại dùng OX |
| I+L+D+P (tham khảo) | I+D+P cộng `local_search`; chỉ chạy 200 thế hệ vì tốn 3–7 lần số lần đánh giá |
| Ngân sách | `final_g200`: 200 thế hệ (bằng bài báo), seed 0–19; `final_g1000`: 1000 thế hệ, seed 0–9 |
| Chỉ số | HV (điểm tham chiếu 1.1), IGD, SP, DM; chuẩn hoá và reference set gộp mọi front của mọi cấu hình trong cùng thí nghiệm |
| Kiểm định | Wilcoxon rank-sum hai phía, cùng bộ seed |

**BCRC** (`src/improvements/route_crossover.py`) dựng con theo bốn bước:

1. Cắt cả hai cha mẹ thành tuyến.
2. Chọn ngẫu nhiên một tuyến của cha mẹ thứ hai, bỏ các khách của tuyến đó khỏi các tuyến của cha mẹ thứ
   nhất. Các tuyến còn lại của cha mẹ thứ nhất giữ nguyên thứ tự.
3. Chèn lại từng khách vừa bỏ vào vị trí làm tăng quãng đường ít nhất mà không vượt tải trọng.
4. Hoán vị con vẫn được decoder cắt tuyến và chấm như mọi cá thể khác.

Bước chèn chỉ xét quãng đường, không xét khung giờ.

**Cách đọc bảng.** Mỗi ô: trung bình ± độ lệch chuẩn qua các seed. Dòng dưới là chênh lệch với baseline cùng
ngân sách và p-value. Ô **đậm** là p < 0.05. HV lớn là tốt, IGD nhỏ là tốt. Cột 200 thế hệ và cột 1000 thế hệ
thuộc hai thí nghiệm chuẩn hoá riêng, **không so ngang giữa hai nhóm cột**.

## 2. HV

| Instance | baseline (200) | I+D+P (200) | I+D+P+B (200) | I+L+D+P (200) | baseline (1000) | I+D+P (1000) | I+D+P+B (1000) |
|---|---|---|---|---|---|---|---|
| C102-25 | 0.838 ± 0.158 | **1.145 ± 0.038<br>Δ +0.307, p < 0.001** | **1.195 ± 0.016<br>Δ +0.357, p < 0.001** | **1.188 ± 0.012<br>Δ +0.349, p < 0.001** | 0.980 ± 0.122 | **1.094 ± 0.040<br>Δ +0.115, p 0.002** | **1.149 ± 0.007<br>Δ +0.169, p < 0.001** |
| R201-25 | 0.784 ± 0.069 | **0.872 ± 0.054<br>Δ +0.088, p < 0.001** | **0.946 ± 0.028<br>Δ +0.163, p < 0.001** | **0.898 ± 0.044<br>Δ +0.114, p < 0.001** | 0.917 ± 0.033 | 0.950 ± 0.058<br>Δ +0.033, p 0.151 | **0.988 ± 0.032<br>Δ +0.071, p < 0.001** |
| RC202-25 | 0.895 ± 0.050 | **0.966 ± 0.033<br>Δ +0.070, p < 0.001** | **1.056 ± 0.033<br>Δ +0.160, p < 0.001** | **1.021 ± 0.048<br>Δ +0.126, p < 0.001** | 0.925 ± 0.046 | 0.945 ± 0.034<br>Δ +0.021, p 0.290 | **1.050 ± 0.025<br>Δ +0.125, p < 0.001** |
| C102-50 | 0.533 ± 0.076 | **1.068 ± 0.062<br>Δ +0.535, p < 0.001** | **1.254 ± 0.018<br>Δ +0.721, p < 0.001** | **1.046 ± 0.069<br>Δ +0.513, p < 0.001** | 0.774 ± 0.111 | **1.151 ± 0.068<br>Δ +0.377, p < 0.001** | **1.254 ± 0.006<br>Δ +0.480, p < 0.001** |
| R201-50 | 0.580 ± 0.068 | **0.821 ± 0.052<br>Δ +0.241, p < 0.001** | **0.958 ± 0.032<br>Δ +0.378, p < 0.001** | **0.935 ± 0.044<br>Δ +0.355, p < 0.001** | 0.846 ± 0.070 | **0.942 ± 0.047<br>Δ +0.095, p 0.002** | **0.990 ± 0.054<br>Δ +0.144, p < 0.001** |
| RC202-50 | 0.671 ± 0.058 | **0.970 ± 0.047<br>Δ +0.299, p < 0.001** | **1.051 ± 0.018<br>Δ +0.380, p < 0.001** | **1.025 ± 0.050<br>Δ +0.354, p < 0.001** | 0.741 ± 0.067 | **0.957 ± 0.089<br>Δ +0.216, p < 0.001** | **1.041 ± 0.038<br>Δ +0.300, p < 0.001** |
| C102-100 | 0.260 ± 0.046 | **1.030 ± 0.038<br>Δ +0.770, p < 0.001** | **1.265 ± 0.025<br>Δ +1.005, p < 0.001** | **1.045 ± 0.037<br>Δ +0.785, p < 0.001** | 0.469 ± 0.073 | **1.061 ± 0.055<br>Δ +0.592, p < 0.001** | **1.266 ± 0.019<br>Δ +0.797, p < 0.001** |
| R201-100 | 0.328 ± 0.035 | **0.691 ± 0.054<br>Δ +0.363, p < 0.001** | **0.858 ± 0.031<br>Δ +0.531, p < 0.001** | **0.796 ± 0.049<br>Δ +0.468, p < 0.001** | 0.547 ± 0.056 | **0.732 ± 0.057<br>Δ +0.184, p < 0.001** | **0.886 ± 0.026<br>Δ +0.339, p < 0.001** |
| RC201-100 | 0.389 ± 0.041 | **0.850 ± 0.047<br>Δ +0.461, p < 0.001** | **0.905 ± 0.025<br>Δ +0.516, p < 0.001** | **0.955 ± 0.033<br>Δ +0.566, p < 0.001** | 0.696 ± 0.064 | **0.960 ± 0.051<br>Δ +0.265, p < 0.001** | **0.977 ± 0.045<br>Δ +0.281, p < 0.001** |
| case29 | 0.629 ± 0.093 | **0.787 ± 0.061<br>Δ +0.158, p < 0.001** | **0.961 ± 0.090<br>Δ +0.331, p < 0.001** | **0.857 ± 0.066<br>Δ +0.228, p < 0.001** | 0.683 ± 0.117 | 0.724 ± 0.080<br>Δ +0.041, p 0.326 | **0.916 ± 0.108<br>Δ +0.233, p 0.001** |

Ở 200 thế hệ I+D+P+B có HV cao nhất trên 9/10 instance. RC201-100 là ngoại lệ: I+L+D+P cao hơn, nhưng tốn
6.6 lần số lần đánh giá. Ở 1000 thế hệ I+D+P+B cao nhất trên 10/10 instance, và độ lệch chuẩn nhỏ hơn I+D+P
ở 8/10 instance (trừ R201-50 và case29).

## 3. IGD

| Instance | baseline (200) | I+D+P (200) | I+D+P+B (200) | I+L+D+P (200) | baseline (1000) | I+D+P (1000) | I+D+P+B (1000) |
|---|---|---|---|---|---|---|---|
| C102-25 | 0.401 ± 0.071 | **0.167 ± 0.031<br>Δ -0.234, p < 0.001** | **0.101 ± 0.028<br>Δ -0.301, p < 0.001** | **0.135 ± 0.014<br>Δ -0.267, p < 0.001** | 0.283 ± 0.025 | **0.144 ± 0.011<br>Δ -0.140, p < 0.001** | **0.079 ± 0.015<br>Δ -0.204, p < 0.001** |
| R201-25 | 0.170 ± 0.040 | **0.111 ± 0.028<br>Δ -0.059, p < 0.001** | **0.079 ± 0.015<br>Δ -0.091, p < 0.001** | **0.101 ± 0.027<br>Δ -0.069, p < 0.001** | 0.117 ± 0.019 | **0.067 ± 0.024<br>Δ -0.050, p < 0.001** | **0.050 ± 0.015<br>Δ -0.067, p < 0.001** |
| RC202-25 | 0.109 ± 0.019 | **0.082 ± 0.011<br>Δ -0.026, p < 0.001** | **0.060 ± 0.016<br>Δ -0.048, p < 0.001** | **0.066 ± 0.017<br>Δ -0.042, p < 0.001** | 0.076 ± 0.018 | 0.073 ± 0.014<br>Δ -0.003, p 0.940 | **0.043 ± 0.010<br>Δ -0.033, p < 0.001** |
| C102-50 | 0.562 ± 0.053 | **0.178 ± 0.051<br>Δ -0.385, p < 0.001** | **0.039 ± 0.009<br>Δ -0.523, p < 0.001** | **0.211 ± 0.067<br>Δ -0.351, p < 0.001** | 0.475 ± 0.054 | **0.108 ± 0.061<br>Δ -0.367, p < 0.001** | **0.037 ± 0.009<br>Δ -0.438, p < 0.001** |
| R201-50 | 0.303 ± 0.050 | **0.146 ± 0.032<br>Δ -0.157, p < 0.001** | **0.099 ± 0.019<br>Δ -0.204, p < 0.001** | **0.089 ± 0.019<br>Δ -0.214, p < 0.001** | 0.140 ± 0.034 | **0.087 ± 0.027<br>Δ -0.053, p 0.003** | **0.073 ± 0.018<br>Δ -0.067, p < 0.001** |
| RC202-50 | 0.270 ± 0.040 | **0.098 ± 0.025<br>Δ -0.172, p < 0.001** | **0.062 ± 0.010<br>Δ -0.208, p < 0.001** | **0.071 ± 0.022<br>Δ -0.199, p < 0.001** | 0.208 ± 0.042 | **0.100 ± 0.048<br>Δ -0.108, p < 0.001** | **0.060 ± 0.013<br>Δ -0.148, p < 0.001** |
| C102-100 | 0.765 ± 0.049 | **0.203 ± 0.030<br>Δ -0.562, p < 0.001** | **0.051 ± 0.021<br>Δ -0.714, p < 0.001** | **0.211 ± 0.036<br>Δ -0.554, p < 0.001** | 0.624 ± 0.053 | **0.207 ± 0.058<br>Δ -0.417, p < 0.001** | **0.052 ± 0.024<br>Δ -0.572, p < 0.001** |
| R201-100 | 0.501 ± 0.033 | **0.234 ± 0.044<br>Δ -0.267, p < 0.001** | **0.104 ± 0.018<br>Δ -0.397, p < 0.001** | **0.181 ± 0.042<br>Δ -0.320, p < 0.001** | 0.327 ± 0.038 | **0.216 ± 0.044<br>Δ -0.111, p < 0.001** | **0.085 ± 0.018<br>Δ -0.242, p < 0.001** |
| RC201-100 | 0.461 ± 0.046 | **0.150 ± 0.024<br>Δ -0.311, p < 0.001** | **0.133 ± 0.018<br>Δ -0.328, p < 0.001** | **0.100 ± 0.022<br>Δ -0.361, p < 0.001** | 0.311 ± 0.035 | **0.147 ± 0.032<br>Δ -0.164, p < 0.001** | **0.120 ± 0.021<br>Δ -0.191, p < 0.001** |
| case29 | 0.399 ± 0.069 | **0.278 ± 0.036<br>Δ -0.122, p < 0.001** | **0.194 ± 0.055<br>Δ -0.206, p < 0.001** | **0.252 ± 0.045<br>Δ -0.148, p < 0.001** | 0.263 ± 0.052 | 0.238 ± 0.051<br>Δ -0.025, p 0.257 | **0.184 ± 0.041<br>Δ -0.080, p 0.003** |

## 4. I+D+P+B so với I+D+P

### 4.1. HV và IGD

Hai cấu hình chạy cùng seed và cùng số lần đánh giá, chỉ khác lai ghép. ΔHV = HV(I+D+P+B) − HV(I+D+P),
trung bình qua seed. "Seed thắng" là số seed mà I+D+P+B có HV cao hơn I+D+P cùng seed. **Đậm** là p HV < 0.05.

| Instance | ΔHV (200) | Seed thắng (200) | p HV (200) | p IGD (200) | ΔHV (1000) | Seed thắng (1000) | p HV (1000) | p IGD (1000) |
|---|---|---|---|---|---|---|---|---|
| C102-25 | **+0.050** | 19/20 | p < 0.001 | p < 0.001 | **+0.054** | 10/10 | p < 0.001 | p < 0.001 |
| R201-25 | **+0.075** | 17/20 | p < 0.001 | p < 0.001 | +0.039 | 5/10 | p 0.151 | p 0.096 |
| RC202-25 | **+0.090** | 20/20 | p < 0.001 | p < 0.001 | **+0.105** | 10/10 | p < 0.001 | p < 0.001 |
| C102-50 | **+0.187** | 20/20 | p < 0.001 | p < 0.001 | **+0.103** | 10/10 | p < 0.001 | p 0.001 |
| R201-50 | **+0.137** | 20/20 | p < 0.001 | p < 0.001 | +0.048 | 7/10 | p 0.070 | p 0.199 |
| RC202-50 | **+0.081** | 19/20 | p < 0.001 | p < 0.001 | **+0.084** | 7/10 | p 0.019 | p 0.016 |
| C102-100 | **+0.235** | 20/20 | p < 0.001 | p < 0.001 | **+0.205** | 10/10 | p < 0.001 | p < 0.001 |
| R201-100 | **+0.168** | 20/20 | p < 0.001 | p < 0.001 | **+0.155** | 10/10 | p < 0.001 | p < 0.001 |
| RC201-100 | **+0.055** | 16/20 | p < 0.001 | p 0.019 | +0.017 | 5/10 | p 0.545 | p 0.059 |
| case29 | **+0.173** | 20/20 | p < 0.001 | p < 0.001 | **+0.192** | 9/10 | p < 0.001 | p 0.028 |

### 4.2. Giá trị mục tiêu

Trung bình qua các run của giá trị tốt nhất trên front mỗi run (f1, f2 nhỏ nhất; f3 lớn nhất). Mỗi ô ghi
I+D+P → I+D+P+B. **Đậm** là khác nhau có ý nghĩa (rank-sum, p < 0.05), theo chiều tốt hoặc xấu.

| Instance | f1 nhỏ nhất (200) | f2 nhỏ nhất (200) | f3 lớn nhất (200) | f1 nhỏ nhất (1000) | f2 nhỏ nhất (1000) | f3 lớn nhất (1000) |
|---|---|---|---|---|---|---|
| C102-25 | **1187 → 1168** | **116.0 → 109.3** | 0.990 → 0.988 | **1168 → 1152** | **114.9 → 110.1** | 0.992 → 0.992 |
| R201-25 | **2594 → 2537** | **315.7 → 264.9** | **0.879 → 0.856** | 2488 → 2457 | **299.7 → 271.8** | 0.887 → 0.876 |
| RC202-25 | **2303 → 2167** | **262.2 → 209.2** | 0.916 → 0.917 | **2235 → 2093** | **256.7 → 195.4** | 0.938 → 0.944 |
| C102-50 | **2594 → 1966** | **255.6 → 208.7** | **0.944 → 0.982** | **2211 → 1941** | **238.2 → 210.6** | 0.987 → 0.989 |
| R201-50 | **5165 → 4906** | **667.9 → 526.0** | **0.869 → 0.833** | 4519 → 4464 | **615.9 → 527.1** | **0.922 → 0.877** |
| RC202-50 | **4879 → 4438** | **554.1 → 402.3** | **0.909 → 0.883** | 4278 → 4083 | **516.2 → 412.9** | 0.939 → 0.929 |
| C102-100 | **6844 → 4631** | **663.3 → 491.7** | **0.890 → 0.963** | **5826 → 4315** | **634.9 → 486.6** | **0.949 → 0.984** |
| R201-100 | 10603 → 10588 | **1224.8 → 722.8** | **0.786 → 0.727** | 9099 → 9348 | **1126.6 → 685.8** | **0.851 → 0.764** |
| RC201-100 | 11462 → 11125 | **1256.1 → 925.0** | **0.775 → 0.711** | 9758 → 9660 | **1225.8 → 973.1** | 0.850 → 0.788 |
| case29 | **2310 → 2227** | **204.2 → 199.3** | 0.866 → 0.878 | **2275 → 2199** | 200.9 → 198.0 | 0.890 → 0.879 |

**Đọc bảng:**

- **f2 (quãng đường) tốt hơn ở mọi instance**, có ý nghĩa ở 19/20 ô. Giảm mạnh nhất trên R201-100 (−41% ở 200
  thế hệ, −39% ở 1000 thế hệ) và RC201-100 (−26%, −21%).
- **f1 tốt hơn hoặc ngang.** Không ô nào xấu đi có ý nghĩa.
- **f3 xấu đi trên R và RC:**
  - có ý nghĩa ở R201-25, R201-50, RC202-50, R201-100, RC201-100 (200 thế hệ);
  - và ở R201-50, R201-100 (1000 thế hệ).
  - Trên C102, f3 ngang hoặc tốt hơn.
- **Giải thích khả dĩ, chưa kiểm chứng riêng:** bước chèn khách của BCRC chỉ xét quãng đường, không xét khung
  giờ (mục 1), nên con của BCRC thiên về tuyến ngắn. C102 có khung giờ hẹp và cụm khách gần nhau, nên tuyến
  ngắn thường cũng đúng giờ. Còn với R2/RC2, tuyến dài, ít xe, khung rộng, tuyến ngắn nhất thường đến lệch giờ
  nhiều khách hơn.

### 4.3. RC201-100 ở 1000 thế hệ: kết luận phụ thuộc cách chuẩn hoá

Trong thí nghiệm của TV3 (`docs/tv3_extra_results.md`, chỉ gồm các biến thể I+D+P, không có baseline), BCRC
trên RC201-100 ở 1000 thế hệ cho ΔHV +0.099, thắng 10/10 seed, p = 0.005. Ở đây cùng các run đó (cùng cấu
hình, cùng seed, kết quả từng run trùng khít) chỉ cho ΔHV +0.017, thắng 5/10 seed, p = 0.55.

Khác nhau ở chuẩn hoá: thí nghiệm ở đây có thêm baseline, nên khoảng min–max dùng để chuẩn hoá rộng hơn. Trên
RC201-100, I+D+P+B được f2 nhưng mất f3 (bảng 4.2), và HV đổi hai thứ đó theo tỉ lệ nào là do khoảng chuẩn
hoá quyết định. Kết luận: **trên RC201-100 ở 1000 thế hệ, I+D+P+B so với I+D+P là đánh đổi f2 lấy f3, không
phải thắng rõ.**

Kiểm tra chéo: trên case29 cả hai thí nghiệm có cùng khoảng chuẩn hoá và cho cùng HV đến 6 chữ số
(I+D+P 0.724111, I+D+P+B 0.916489).

## 5. Độ đều và độ trải của front (1000 thế hệ)

SP: độ đều khoảng cách giữa các điểm, nhỏ là đều. DM: độ trải trên ba mục tiêu đã chuẩn hoá, lớn là trải
rộng. Trung bình qua 10 seed.

| Instance | SP baseline | SP I+D+P | SP I+D+P+B | DM baseline | DM I+D+P | DM I+D+P+B | Số điểm baseline | Số điểm I+D+P | Số điểm I+D+P+B |
|---|---|---|---|---|---|---|---|---|---|
| C102-25 | 0.021 | 0.029 | 0.072 | 0.411 | 1.231 | 1.157 | 27.6 | 48.2 | 9.9 |
| R201-25 | 0.013 | 0.034 | 0.036 | 0.811 | 1.290 | 1.393 | 58.4 | 72.3 | 67.4 |
| RC202-25 | 0.009 | 0.009 | 0.025 | 0.703 | 0.875 | 0.958 | 75.1 | 77.6 | 74.8 |
| C102-50 | 0.013 | 0.024 | 0.018 | 0.317 | 0.956 | 0.732 | 22.0 | 28.2 | 12.6 |
| R201-50 | 0.008 | 0.025 | 0.035 | 0.505 | 1.017 | 1.214 | 47.8 | 71.4 | 70.6 |
| RC202-50 | 0.006 | 0.016 | 0.031 | 0.591 | 0.996 | 1.180 | 71.4 | 92.2 | 102.3 |
| C102-100 | 0.009 | 0.021 | 0.027 | 0.278 | 1.096 | 0.933 | 29.1 | 52.2 | 19.9 |
| R201-100 | 0.007 | 0.023 | 0.013 | 0.322 | 1.013 | 1.221 | 39.2 | 94.5 | 132.5 |
| RC201-100 | 0.005 | 0.026 | 0.016 | 0.306 | 0.920 | 0.993 | 45.8 | 91.7 | 89.3 |
| case29 | 0.065 | 0.064 | 0.036 | 0.714 | 0.859 | 0.674 | 15.8 | 23.8 | 25.2 |

**R và RC:**

- I+D+P+B giữ số điểm front xấp xỉ I+D+P, hoặc nhiều hơn (R201-100: 94.5 → 132.5).
- DM lớn hơn: front trải rộng hơn.

**C102:**

- Front của I+D+P+B ít điểm hơn hẳn (C102-25: 48.2 → 9.9; C102-100: 52.2 → 19.9), DM nhỏ hơn.
- HV và IGD vẫn tốt hơn rõ (mục 2, 3): ít điểm nhưng các điểm đó nằm gần reference set hơn.
- C102 là loại có cụm khách rõ. Front gồm ít lời giải chất lượng cao, nhưng người ra quyết định có ít lựa chọn
  hơn để đánh đổi. Đây là hạn chế cần nêu khi trình bày.

## 6. Đặt cạnh bài báo

### 6.1. Mức cải thiện HV so với NSGA-II của chính mình

Bài báo và nhóm chuẩn hoá HV khác nhau (bài báo không ghi cách chuẩn hoá và điểm tham chiếu), nên **không so
số HV giữa hai bên**. Chỉ so mức tăng tương đối mỗi bên đạt được so với NSGA-II của chính mình.

| Instance | Bài báo: NSGA-II → INSGA-III | Tăng | Nhóm 200 thế hệ: baseline → I+D+P+B | Tăng | Nhóm 1000 thế hệ: baseline → I+D+P+B | Tăng |
|---|---|---|---|---|---|---|
| C102-25 | 0.845 → 0.861 | +1.9% | 0.838 → 1.195 | +42.5% | 0.980 → 1.149 | +17.3% |
| R201-25 | 0.720 → 0.849 | +17.9% | 0.784 → 0.946 | +20.8% | 0.917 → 0.988 | +7.8% |
| RC202-25 | 0.731 → 0.818 | +11.9% | 0.895 → 1.056 | +17.9% | 0.925 → 1.050 | +13.6% |
| C102-50 | 0.737 → 0.858 | +16.4% | 0.533 → 1.254 | +135.3% | 0.774 → 1.254 | +62.0% |
| R201-50 | 0.760 → 0.830 | +9.3% | 0.580 → 0.958 | +65.2% | 0.846 → 0.990 | +17.0% |
| RC202-50 | 0.755 → 0.811 | +7.4% | 0.671 → 1.051 | +56.7% | 0.741 → 1.041 | +40.5% |
| C102-100 | 0.779 → 0.829 | +6.4% | 0.260 → 1.265 | +387.0% | 0.469 → 1.266 | +170.1% |
| R201-100 | 0.530 → 0.753 | +41.9% | 0.328 → 0.858 | +161.9% | 0.547 → 0.886 | +61.9% |
| RC201-100 | 0.692 → 0.803 | +16.1% | 0.389 → 0.905 | +132.8% | 0.696 → 0.977 | +40.4% |
| case29 | 0.604 → 0.805 | +33.3% | 0.629 → 0.961 | +52.7% | 0.683 → 0.916 | +34.1% |

- Ở 200 thế hệ (cùng ngân sách với bài báo), mức tăng của nhóm lớn hơn bài báo trên 10/10 instance.
- Ở 1000 thế hệ là 9/10 (trừ R201-25). Mức tăng nhỏ hơn vì baseline có thêm thời gian để bắt kịp.
- Phần trăm tăng phụ thuộc cách chuẩn hoá, nên chỉ dùng để nói "cùng chiều, cùng độ lớn hay lớn hơn", không
  dùng để xếp hạng chính xác.

### 6.2. Giá trị mục tiêu

Mỗi ô: **tốt nhất qua các run / trung bình qua các run**. Với nhóm:

- "tốt nhất" là giá trị nhỏ nhất (f1, f2) hoặc lớn nhất (f3) trên front của run tốt nhất;
- "trung bình" là trung bình qua các run của giá trị đó.

Bài báo không nói rõ cột min/avg của họ tính thế nào; đây là cách hiểu của nhóm. Cột I+D+P (1000) giữ lại để
thấy BCRC đổi f3 lấy f2 thế nào.

**f1, chi phí (CNY), nhỏ là tốt:**

| Instance | NSGA-II (bài báo) | INSGA-III (bài báo) | baseline nhóm (1000) | I+D+P nhóm (1000) | I+D+P+B nhóm (200) | I+D+P+B nhóm (1000) |
|---|---|---|---|---|---|---|
| C102-25 | 5042 / 5236 | 2205 / 2456 | 1180 / 1249 | 1150 / 1168 | 1150 / 1168 | 1150 / 1152 |
| R201-25 | 14965 / 16143 | 8072 / 8451 | 2355 / 2487 | 2413 / 2488 | 2406 / 2537 | 2355 / 2457 |
| RC202-25 | 9422 / 10123 | 6768 / 7265 | 1995 / 2217 | 2003 / 2235 | 2021 / 2167 | 1995 / 2093 |
| C102-50 | 35704 / 36874 | 12025 / 13495 | 2572 / 3018 | 1956 / 2211 | 1937 / 1966 | 1937 / 1941 |
| R201-50 | 21448 / 22587 | 15491 / 16389 | 4298 / 4741 | 4276 / 4519 | 4602 / 4906 | 4296 / 4464 |
| RC202-50 | 27903 / 29006 | 15882 / 16004 | 4391 / 5020 | 3968 / 4278 | 3890 / 4438 | 3847 / 4083 |
| C102-100 | 153007 / 158598 | 34458 / 54962 | 9565 / 10396 | 5038 / 5826 | 4287 / 4631 | 4205 / 4315 |
| R201-100 | 47380 / 49423 | 33544 / 41019 | 9205 / 9870 | 8231 / 9099 | 9867 / 10588 | 8752 / 9348 |
| RC201-100 | 60521 / 61362 | 47715 / 50715 | 10781 / 11983 | 9157 / 9758 | 10384 / 11125 | 8980 / 9660 |
| case29 | 4179 / 4342 | 2262 / 2448 | 2200 / 2276 | 2224 / 2275 | 2133 / 2227 | 2142 / 2199 |

**f2, khí thải (kg CO₂), nhỏ là tốt:**

| Instance | NSGA-II (bài báo) | INSGA-III (bài báo) | baseline nhóm (1000) | I+D+P nhóm (1000) | I+D+P+B nhóm (200) | I+D+P+B nhóm (1000) |
|---|---|---|---|---|---|---|
| C102-25 | 280.5 / 315.5 | 257.5 / 306.0 | 129.6 / 140.3 | 112.3 / 114.9 | 105.0 / 109.3 | 109.3 / 110.1 |
| R201-25 | 738.4 / 750.9 | 660.6 / 683.5 | 315.5 / 322.8 | 269.3 / 299.7 | 235.0 / 264.9 | 265.7 / 271.8 |
| RC202-25 | 594.1 / 613.5 | 458.0 / 490.6 | 253.6 / 278.1 | 217.4 / 256.7 | 190.1 / 209.2 | 194.1 / 195.4 |
| C102-50 | 212.8 / 229.8 | 175.8 / 204.1 | 309.2 / 393.2 | 214.8 / 238.2 | 202.8 / 208.7 | 209.0 / 210.6 |
| R201-50 | 532.6 / 559.3 | 486.9 / 512.4 | 606.3 / 659.0 | 575.9 / 615.9 | 458.2 / 526.0 | 477.8 / 527.1 |
| RC202-50 | 544.8 / 583.8 | 503.6 / 529.6 | 564.6 / 693.0 | 404.6 / 516.2 | 349.5 / 402.3 | 376.1 / 412.9 |
| C102-100 | 661.3 / 702.7 | 552.4 / 581.0 | 1319.6 / 1422.2 | 586.5 / 634.9 | 474.8 / 491.7 | 472.2 / 486.6 |
| R201-100 | 1115.9 / 1256.8 | 991.4 / 1084.7 | 1265.9 / 1351.5 | 895.4 / 1126.6 | 640.8 / 722.8 | 623.1 / 685.8 |
| RC201-100 | 1150.1 / 1365.7 | 1070.1 / 1296.8 | 1573.6 / 1665.6 | 1105.8 / 1225.8 | 752.6 / 925.0 | 759.6 / 973.1 |
| case29 | 172.0 / 191.4 | 140.7 / 160.4 | 197.3 / 204.4 | 197.3 / 200.9 | 192.2 / 199.3 | 197.3 / 198.0 |

**f3, hài lòng trung bình (0–1), lớn là tốt:**

| Instance | NSGA-II (bài báo) | INSGA-III (bài báo) | baseline nhóm (1000) | I+D+P nhóm (1000) | I+D+P+B nhóm (200) | I+D+P+B nhóm (1000) |
|---|---|---|---|---|---|---|
| C102-25 | 0.902 / 0.863 | 0.997 / 0.915 | 0.999 / 0.985 | 0.992 / 0.992 | 0.992 / 0.988 | 0.996 / 0.992 |
| R201-25 | 0.782 / 0.761 | 0.844 / 0.820 | 0.904 / 0.882 | 0.904 / 0.887 | 0.900 / 0.856 | 0.904 / 0.876 |
| RC202-25 | 0.886 / 0.844 | 0.947 / 0.907 | 0.960 / 0.930 | 0.990 / 0.938 | 0.951 / 0.917 | 0.960 / 0.944 |
| C102-50 | 0.824 / 0.786 | 0.926 / 0.900 | 0.980 / 0.950 | 0.996 / 0.987 | 0.995 / 0.982 | 0.996 / 0.989 |
| R201-50 | 0.803 / 0.785 | 0.865 / 0.839 | 0.932 / 0.894 | 0.954 / 0.922 | 0.874 / 0.833 | 0.900 / 0.877 |
| RC202-50 | 0.835 / 0.816 | 0.909 / 0.885 | 0.970 / 0.948 | 0.960 / 0.939 | 0.926 / 0.883 | 0.942 / 0.929 |
| C102-100 | 0.693 / 0.679 | 0.912 / 0.906 | 0.914 / 0.845 | 0.973 / 0.949 | 0.979 / 0.963 | 0.991 / 0.984 |
| R201-100 | 0.773 / 0.760 | 0.865 / 0.832 | 0.857 / 0.814 | 0.885 / 0.851 | 0.758 / 0.727 | 0.786 / 0.764 |
| RC201-100 | 0.789 / 0.777 | 0.855 / 0.827 | 0.852 / 0.824 | 0.889 / 0.850 | 0.756 / 0.711 | 0.859 / 0.788 |
| case29 | 0.978 / 0.946 | 1.000 / 0.944 | 0.897 / 0.893 | 0.931 / 0.890 | 0.897 / 0.878 | 0.897 / 0.879 |

### 6.3. Vì sao số của nhóm lệch bài báo

Các con số chỉ đặt cạnh nhau, không dùng để kết luận "nhóm tốt hơn bài báo", vì mô hình hai bên khác nhau ở
nhiều chỗ (chi tiết ở README mục "Chỉnh sửa bài báo và giả định của nhóm"):

- **f1 nhỏ nhất của nhóm (I+D+P+B, 1000 thế hệ) thấp hơn bài báo trên Solomon:** 2–8 lần so với INSGA-III,
  4–36 lần so với NSGA-II.
  - Phần lớn f1 là tiền phạt đến muộn F4. Cách cắt tuyến `capacity_time` của nhóm mở thêm xe khi xe sắp đến
    khách sau giờ muộn nhất, nên lời giải ít bị phạt muộn hơn nhiều.
  - Bài báo không nói cách cắt tuyến. Nếu họ chỉ cắt khi xe đầy thì tiền phạt sẽ rất lớn (với cách đó,
    C102-25 ngẫu nhiên có f1 khoảng 25 000).
  - Đơn vị phạt (chia 60 để đổi phút sang giờ) cũng có thể khác.
- **f2 là mục tiêu so được sát nhất trên Solomon**, vì f2 chỉ phụ thuộc quãng đường (hệ số 679.44 g/km sau khi
  sửa công thức).
  - I+D+P+B (1000 thế hệ) thấp hơn INSGA-III trên 8/9 instance Solomon.
  - Ngoại lệ là C102-50 (209.0 so với 175.8, cao hơn 19%).
  - Riêng số này của bài báo đáng ngờ. Bài báo báo min f2 của C102-50 (175.8) thấp hơn của C102-25 (257.5),
    điều không thể xảy ra: bản 50 khách chứa 25 khách đầu, và f2 tỉ lệ với quãng đường. Bỏ 25 khách cuối khỏi
    một lời giải 50 khách rồi nối tắt thì quãng đường không tăng.
  - Cần đối chiếu lại PDF bài báo trước khi đưa nhận xét này vào bản nộp.
- **f3 trên Solomon:**
  - I+D+P+B (1000 thế hệ) cao hơn hoặc ngang INSGA-III trên 8/9 instance; thấp hơn trên R201-100 (0.786 so
    với 0.865).
  - I+D+P (1000 thế hệ) thì cao hơn hoặc ngang trên cả 9. Đây là cái giá f3 của BCRC (mục 4.2).
- **case29:**
  - f1 nhỏ nhất của nhóm (2133 ở 200 thế hệ, 2142 ở 1000 thế hệ) thấp hơn INSGA-III (2262).
  - f2 nhỏ nhất (192.2) cao hơn 140.65 của bài báo. Đây là chỗ bài báo tự mâu thuẫn về hệ số phát thải:
    140.65 kg ứng với 417 g/km, trong khi công thức cho 679 g/km.
  - f3 lớn nhất 0.897, so với 1.000 của bài báo. Lý do: nhóm tính hài lòng tại giờ xe đến (`arrival`), nên
    xe đến sớm cũng bị trừ điểm.

## 7. Chi phí tính toán

| Instance | Lần đánh giá baseline / I+D+P / I+D+P+B / I+L+D+P (200) | Thời gian TB (s) baseline / I+D+P / I+D+P+B / I+L+D+P (200) | Thời gian TB (s) baseline / I+D+P / I+D+P+B (1000) |
|---|---|---|---|
| C102-25 | 16,080 / 16,880 / 16,880 / 54,074 | 6 / 8 / 23 / 20 | 27 / 28 / 73 |
| R201-25 | 16,080 / 16,880 / 16,880 / 52,846 | 6 / 8 / 23 / 20 | 26 / 29 / 56 |
| RC202-25 | 16,080 / 16,880 / 16,880 / 49,094 | 5 / 7 / 18 / 19 | 25 / 28 / 44 |
| C102-50 | 16,080 / 16,880 / 16,880 / 91,259 | 10 / 19 / 48 / 58 | 47 / 53 / 152 |
| R201-50 | 16,080 / 16,880 / 16,880 / 81,234 | 10 / 20 / 51 / 54 | 44 / 52 / 159 |
| RC202-50 | 16,080 / 16,880 / 16,880 / 77,600 | 10 / 18 / 46 / 50 | 43 / 50 / 152 |
| C102-100 | 16,080 / 16,880 / 16,880 / 120,546 | 18 / 38 / 51 / 188 | 90 / 105 / 313 |
| R201-100 | 16,080 / 16,880 / 16,880 / 105,340 | 18 / 42 / 81 / 147 | 85 / 108 / 339 |
| RC201-100 | 16,080 / 16,880 / 16,880 / 111,531 | 18 / 39 / 102 / 136 | 86 / 104 / 310 |
| case29 | 16,080 / 16,880 / 16,880 / 84,279 | 7 / 8 / 19 / 34 | 33 / 33 / 83 |

**Số lần đánh giá** là số lần gọi decoder, thước đo chi phí không phụ thuộc máy. BCRC không chấm thêm lần
nào: con của BCRC được chấm đúng một lần như con của OX. Vì vậy I+D+P+B có cùng số lần đánh giá với I+D+P.

**Thời gian của cột I+D+P+B không so được với các cột khác.**

- Cột này chạy ngày 10/12, sau các cấu hình kia, lúc máy chịu tải khác: số tiến trình song song khác, có
  việc khác chạy cùng.
- Đo có đối chứng thì lấy từ thí nghiệm của TV3: hai cấu hình chạy cùng lúc, cùng máy. Ở đó BCRC tốn 1.2–1.4
  lần thời gian I+D+P ở 200 thế hệ và 1.2–1.6 lần ở 1000 thế hệ (`docs/tv3_extra_results.md`).
- Phần tốn thêm nằm trong BCRC: mỗi lần lai ghép cắt tuyến hai cha mẹ (không tính là lần đánh giá vì không
  chấm mục tiêu) và chèn từng khách bằng vòng lặp Python.

## 8. Tái hiện

```powershell
python -m scripts.final_runs run --exp final_g200 --seeds 0-19 --configs baseline,IDP,IDPB,ILDP
python -m scripts.final_runs run --exp final_g1000 --seeds 0-9 --configs baseline,IDP,IDPB --set nsga2.n_gen=1000
python -m scripts.final_runs summarize final_g200 final_g1000
python -m scripts.plot_final
```

`run` bỏ qua seed đã có kết quả, nên chạy lại lệnh trên chỉ chạy phần I+D+P+B còn thiếu. Mọi tiến trình đặt
`OMP_NUM_THREADS=1`.

Lúc thêm I+D+P+B, `summarize` báo lỗi `KeyError: 'speed_model'`. Nguyên nhân là các run cũ lưu
`config_used.yaml` từ trước khi có vận tốc theo giờ của TV4. Đã sửa trong `src/runner.py`
(`_model_view`): config không có `speed_model` được coi là vận tốc hằng. Khi vận tốc hằng thì các tham số
khác của `speed_model` không tính là khác mô hình. Sửa xong không đổi kết quả nào; 557 test qua.

## 9. Hạn chế

- **BCRC đổi một phần f3 lấy f2 trên R và RC** (mục 4.2), và trên C102 cho front ít điểm hơn (mục 5).
  Hướng sửa có căn cứ từ hai kết quả này: cho bước chèn của BCRC xét cả khung giờ. Chưa thử.
- **RC201-100 ở 1000 thế hệ:** I+D+P+B hơn I+D+P hay không phụ thuộc cách chuẩn hoá HV (mục 4.3).
- Một instance cho mỗi loại và kích thước (đúng như bài báo), nên kết luận chưa chắc đúng cho các instance
  Solomon khác.
- 1000 thế hệ có lẽ vẫn chưa hội tụ hẳn ở 100 khách.
- So với bài báo chỉ ở mức đặt cạnh: khác mô hình, khác cách chuẩn hoá HV, và bài báo không nói rõ cách tính
  cột min/avg.
- Tham số NSGA-II (n_pop, pc, pm) lấy theo bài báo, chưa tuning lại. `p_route` = 0.5 lấy theo thí nghiệm của
  TV3 trên 4 instance.

## 10. Hình

Ảnh ở `docs/figures/final_idpb/`, chú thích và cách đọc từng hình ở `docs/figures/final_idpb/captions.md`,
tạo bằng `python -m scripts.plot_final`. Bộ hình của cấu hình cuối cũ I+D+P giữ nguyên ở `docs/figures/final/`.

| Hình | Nội dung |
|---|---|
| `f01_case29_map` | kho và 29 khách của case thực tế, kích thước điểm theo nhu cầu |
| `f02_satisfaction` | hàm hài lòng W(t) và tiền phạt F4 theo giờ đến |
| `f03_algorithm` | sơ đồ vòng lặp NSGA-II và chỗ gắn bốn cải tiến I, D, P, B |
| `f04_routes_case29` | bộ tuyến của ba lời giải đầu mút của I+D+P+B: chi phí nhỏ nhất, khí thải nhỏ nhất, hài lòng lớn nhất |
| `f05_timeline_case29` | giờ xe đến so với khung giờ từng khách, lời giải hài lòng lớn nhất |
| `f06_pareto_2d`, `f07_pareto_3d` | front của baseline và I+D+P+B, run có HV trung vị |
| `f08_convergence` | HV theo thế hệ, 1000 thế hệ: baseline, I+D+P, I+D+P+B |
| `f09_hv_box` | phân bố HV qua 20 seed, 200 thế hệ, bốn cấu hình |
| `f10_ablation_heatmap` | ΔHV của 11 cấu hình ablation giai đoạn 3 (không đổi so với bộ cũ) |
| `f11_paper_vs_ours` | mức tăng HV so với NSGA-II của chính mình: bài báo và I+D+P+B |
