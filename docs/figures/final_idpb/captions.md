# Chú thích hình giai đoạn 4, cấu hình cuối I+D+P+B

Tạo bằng `python -m scripts.plot_final` (cần kết quả `final_g200`, `final_g1000`, `abl5_g200`, `abl5_g1000`).
Bộ hình của cấu hình cuối cũ I+D+P (27/11) giữ nguyên ở `docs/figures/final/`.

Màu đi theo đối tượng ở mọi hình:

| Màu | Đối tượng |
|---|---|
| xanh dương | NSGA-II gốc |
| cam | I+D+P (cấu hình cuối cũ) |
| đỏ mận | I+D+P+B (cấu hình cuối) |
| xanh lục | I+L+D+P (tham khảo) |
| tím | số của bài báo |

Số liệu đầy đủ ở `docs/final_results_idpb.md`.

## Trực quan bài toán

**f01_case29_map.** Case thực tế: kho (ô vuông đen) nằm ở rìa phải, 29 khách rải về phía tây. Kích thước
điểm tỉ lệ với nhu cầu. Tổng nhu cầu 31.3 tấn, xe chở 4 tấn, nên cần ít nhất 8 xe.

**f02_satisfaction.** Hai thành phần phụ thuộc giờ đến của một khách Solomon (khung [882, 912, 967, 997]
phút).

- Trên: mức hài lòng W(t) hình thang. W bằng 100 trong khung kỳ vọng [ETa, LTb] và giảm tuyến tính về 0 ở ET
  và LT.
- Dưới: tiền phạt F4. Đến sớm thì xe chờ tới ETa, phạt α = 20 CNY mỗi giờ chờ. Đến muộn sau LTb thì phạt
  β = 60 CNY mỗi giờ.
- f1 (qua F4) và f3 cùng phạt việc lệch giờ, nhưng theo hai cách khác nhau: f3 về 0 sau LT, còn F4 tăng mãi.

**f03_algorithm.** Vòng lặp NSGA-II của nhóm. Bốn ô viền cam là bốn cải tiến được giữ ở cấu hình cuối:

- I: khởi tạo thông minh;
- D: mật độ SDE trong chọn lọc;
- B: lai ghép BCRC giữ nguyên tuyến, dùng cho một nửa số cặp ghép, nửa còn lại dùng OX;
- P: polish bằng quy hoạch động sau thế hệ cuối.

**f04_routes_case29.** Ba lời giải đầu mút trên front của I+D+P+B (gộp 10 seed, 1000 thế hệ).

- Chi phí nhỏ nhất: dùng đúng 8 xe (số xe tối thiểu theo tải trọng), vì phí cố định 100 CNY mỗi xe.
- Khí thải nhỏ nhất: gần như cùng quãng đường với lời giải chi phí nhỏ nhất (290.4 so với 290.7 km, f2 chỉ
  kém 0.2 kg), nhưng dùng 9 xe nên đắt hơn 127 CNY.
- Hài lòng lớn nhất: đi nhiều km nhất (318.3 km) để giao đúng giờ nhiều khách hơn.

Ba lời giải này thể hiện đánh đổi giữa các mục tiêu trên front Pareto. So với bộ hình cũ: f1 nhỏ nhất giảm
từ 2224 (I+D+P) xuống 2142, nhưng f3 lớn nhất giảm từ 0.931 xuống 0.897.

**f05_timeline_case29.** Lời giải hài lòng lớn nhất ở f04. Thanh xám là khung giờ của từng khách, chấm là giờ
xe đến.

- 26/29 khách được giao trong khung, không xe nào đến muộn.
- Ba khách 3, 5, 17 bị đến sớm trước ET, nên W = 0 với ba khách này và f3 = 26/29 = 0.897. Xe rời kho lúc
  6:00, còn khung của ba khách mở lúc 7:30, 7:00 và 8:00.
- Hình này giải thích vì sao f3 của nhóm không đạt 1.000 như bài báo: nhóm tính hài lòng tại giờ xe đến
  (`arrival`), nên đến sớm cũng bị trừ điểm.

## Kết quả

**f06_pareto_2d, f07_pareto_3d.** Front cuối của run có HV trung vị (không chọn run đẹp nhất), 200 thế hệ,
trên C102-100, RC201-100 và case29.

- Hàng trên: chi phí so với hài lòng, tốt ở góc trên trái.
- Hàng dưới: chi phí so với khí thải, tốt ở góc dưới trái.
- C102-100: front của I+D+P+B gồm hai cụm tách xa nhau.
  - Cụm f1 khoảng 5 000: tốt hơn baseline ở cả ba mục tiêu.
  - Cụm f1 khoảng 42 000: khí thải thấp nhất nhưng hài lòng chỉ khoảng 0.5.
  - Giữa hai cụm không có điểm nào. Đúng với bảng số điểm front: front trên C102 ít điểm.
- RC201-100: front của I+D+P+B nằm hẳn về phía chi phí và khí thải thấp hơn baseline. Đổi lại, phần hài lòng
  cao nhất chỉ ngang baseline. Đây là cái giá f3 của BCRC.
- case29: front của I+D+P+B nằm hẳn về phía chi phí thấp hơn baseline ở cả hai mặt chiếu.

**f08_convergence.** HV trung bình 10 seed theo thế hệ, 1000 thế hệ. Đường cong là front **trước** bước polish
(polish chỉ chạy sau thế hệ cuối).

- Đường đỏ mận (I+D+P+B) nằm trên đường cam (I+D+P) gần như suốt quá trình ở 9/10 instance.
- RC201-100 là ngoại lệ: I+D+P+B cao hơn từ thế hệ 9 đến 384, sau đó I+D+P vượt lên, đến thế hệ 1000 thì
  0.932 so với 0.919. Sau polish thì I+D+P+B lại hơi cao hơn (0.977 so với 0.960, p = 0.55).
- Số thế hệ I+D+P+B cần để bằng HV của baseline chạy đủ 1000 thế hệ:

  | Instance | Số thế hệ |
  |---|---|
  | C102-100 | 10 |
  | C102-50 | 31 |
  | C102-25 | 38 |
  | RC202-50 | 122 |
  | R201-100 | 139 |
  | case29 | 144 |
  | RC201-100 | 147 |
  | RC202-25 | 199 |
  | R201-50 | 371 |
  | R201-25 | 707 |

- I+D+P đạt được mốc đó trên 8/10 instance. Hai instance không đạt trước polish là R201-25 và RC202-25.
- Ví dụ case29: I+D+P cần 489 thế hệ, I+D+P+B chỉ cần 144.

**f09_hv_box.** Phân bố HV qua 20 seed, 200 thế hệ, bốn cấu hình.

- I+D+P+B cao nhất trên 9/10 instance (trừ RC201-100, nơi I+L+D+P cao hơn nhưng tốn 6.6 lần số lần đánh giá).
- Hộp của I+D+P+B hẹp hơn I+D+P ở hầu hết instance, tức ổn định hơn qua các seed.
- HV chuẩn hoá riêng từng instance nên không so độ cao giữa các instance.

**f10_ablation_heatmap.** ΔHV so với NSGA-II gốc của 11 cấu hình ablation giai đoạn 3, dấu * là p < 0.05.
Hình này không có B (BCRC làm sau ablation), nội dung giống bộ cũ.

- Hàng "chỉ I" và hàng "bỏ I" cho thấy I đóng góp lớn nhất.
- Hàng "chỉ A" ở 1000 thế hệ có ô đỏ: A gây hại trên C102-25.
- Hàng "bỏ A" luôn ngang hoặc cao hơn hàng "cả năm".

**f11_paper_vs_ours.** Mức tăng HV mỗi bên đạt được so với NSGA-II của chính mình. Hai bên chuẩn hoá HV khác
nhau nên chỉ so chiều và độ lớn. Ở 200 thế hệ (cùng ngân sách với bài báo), mức tăng của I+D+P+B lớn hơn mức
INSGA-III đạt được trong bài báo trên 10/10 instance. Ở 1000 thế hệ là 9/10 (trừ R201-25).
