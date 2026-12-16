# NSGA-II cho bài toán định tuyến xe xanh đa mục tiêu có khung thời gian

Bài tập lớn môn **Tính toán tiến hóa**, nhóm 4 người.

Repo cài đặt thuật toán NSGA-II để giải bài toán MOGVRPTW (Multi-Objective Green Vehicle Routing
Problem with Time Windows), thêm bốn cải tiến và đo xem mỗi cải tiến đóng góp bao nhiêu. Kết quả
được so với bài báo:

> Li, X.; Gao, C.; Wang, J.; Tang, H.; Ma, T.; Yuan, F. *Research on Multi-Objective Green Vehicle
> Routing Problem with Time Windows Based on the Improved Non-Dominated Sorting Genetic Algorithm
> III*. Symmetry 2025, 17, 734.

Bài báo dùng NSGA-III. Nhóm dùng NSGA-II và so với cả hai cột NSGA-II và INSGA-III trong các bảng
kết quả của họ.

Bài báo là nguồn mô hình, tham số, dữ liệu và là mốc để so sánh, không phải đáp án. Bài báo có công
thức sai và nhiều chỗ không nói rõ, nên nhóm không cố tái tạo đúng số của họ. Code được kiểm bằng test
tính tay theo mô hình của nhóm. Chỗ nào số lệch bài báo thì ghi vào báo cáo kèm nguyên nhân.

Nhóm cũng không bắt buộc dùng đúng phương pháp của bài báo (cách mã hoá, toán tử lai ghép, đột biến,
chọn lọc...). Mỗi lựa chọn được quyết định bằng lý do hợp lý hoặc bằng thực nghiệm, cách nào cho kết
quả tốt hơn thì dùng. Chỗ nào khác bài báo thì ghi rõ khác ở đâu và vì sao.

## Bài toán

Một kho, một đội xe tải giống nhau, n khách. Mỗi khách có toạ độ, lượng hàng cần giao, thời gian dỡ
hàng và khung giờ muốn nhận. Cần quyết định xe nào phục vụ khách nào và ghé theo thứ tự nào, sao
cho đồng thời:

- **chi phí giao hàng** thấp nhất (nhiên liệu, chi phí cố định mỗi xe, chi phí theo km, phạt sai giờ),
- **khí thải CO₂** thấp nhất,
- **mức hài lòng trung bình** của khách cao nhất.

Ba mục tiêu này xung đột nhau nên đầu ra không phải một lời giải mà là một tập Pareto.

## Tiến độ

| Giai đoạn | Thời gian | Nội dung | Số người | Trạng thái |
|---|---|---|---|---|
| 0 | 3/11 – 4/11 | Cấu trúc repo, môi trường, dữ liệu, data loader, decoder | 1 | xong |
| 1 | 5/11 – 11/11 | Test decoder, NSGA-II baseline, bộ đo | 1 | xong (13/11) |
| 2 | 12/11 – 18/11 | Bốn nhánh cải tiến | 3 | xong, merge vào `main` 26–27/11 |
| 3 | 19/11 – 25/11 | Merge, ablation, tuning | 3 | xong (27/11), xem mục "Kết quả giai đoạn 3" |
| 4 | 26/11 – 2/12 | Chạy đầy đủ, báo cáo, slide | 4 | thí nghiệm và hình xong (27/11), chạy lại với cấu hình cuối I+D+P+B (10/12), xem mục "Kết quả giai đoạn 4"; báo cáo LaTeX ở `docs/bao_cao/` (11/12), slide đang làm |
| Thêm | 30/11 – 5/12 | Làm thêm sau giai đoạn 4 (hạn nộp nới tới 5/12) | 4 | xong: TV2, TV3, TV4 đã merge; BCRC của TV3 vào cấu hình cuối; TV1 xong thử nghiệm độ bền (11/12). Xem mục "Làm thêm sau giai đoạn 4" ở cuối file |

## Phân công

| Mã | Thành viên |
|---|---|
| TV1 | *(điền tên)* |
| TV2 | *(điền tên)* |
| TV3 | *(điền tên)* |
| TV4 | *(điền tên)* |

### Giai đoạn 0 (3/11 – 4/11): TV1

- [x] Cấu trúc thư mục, môi trường Python 3.11, `requirements.txt`, `config.yaml`
- [x] Dữ liệu Solomon, `data/paper/case29.csv`, `data/paper/fixture_routes.csv`
- [x] `src/instance.py`: đọc instance, đổi đơn vị, sinh hai khung giờ
- [x] `src/decoder.py`: split, tính giờ đến, tính f1, f2, f3
- [x] `scripts/smoke_phase0.py`: chạy thử decoder trên cả 10 instance

### Giai đoạn 1 (5/11 – 11/11): TV1

Mục tiêu: có một NSGA-II gốc chạy đúng và bộ đo đầy đủ, làm nền cho ba người làm cải tiến ở giai đoạn 2.

- [x] `tests/test_decoder.py`: test tính tay từng thành phần (hàm hài lòng, split, F1–F4, f2, f3) và
      test bất biến (mỗi khách đúng một lần, không vượt tải)
- [x] Đối chiếu ba bộ tuyến mẫu với số bài báo, ghi lại chỗ lệch
- [x] Chốt tải trọng Solomon 400 kg và cách cắt tuyến `capacity_time` (12/11)
- [x] `src/nsga2.py`: sắp xếp không trội, crowding distance, chọn lọc giải đấu, lai ghép, đột biến,
      vòng lặp chính. Chỉ dùng một bộ sinh ngẫu nhiên có seed
- [x] `tests/test_nsga2.py`: test sắp xếp không trội, crowding distance, toán tử, cùng seed ra cùng
      kết quả
- [x] So sánh toán tử (OX/OBX, `standard`/`always`) trên 3 instance × 10 seed, chốt mặc định (13/11)
- [x] Thêm bước loại cá thể trùng, có thí nghiệm so sánh (12/11)
- [x] `src/metrics.py` và `tests/test_metrics.py`: HV và IGD qua pymoo, tự viết SP, SC, DM
- [x] `src/runner.py` và `tests/test_runner.py`: chạy nhiều seed, lưu kết quả thô vào `results/`,
      phân tích ra CSV
- [x] Số liệu so sánh của bài báo: `data/paper/paper_metrics.csv` (Table 5, 9),
      `data/paper/paper_objectives.csv` (Table 6, 7, 10)
- [x] Đo hệ số tương quan giữa f1, f2, f3 trên front của baseline
- [x] Chạy baseline với cả hai cách tính hài lòng (`satisfaction_time: arrival` và `service_start`),
      lưu kết quả tách thư mục, so front và hệ số tương quan của hai cách
- [x] Bàn giao: chốt interface, viết hướng dẫn ngắn cách thêm một cải tiến (cờ trong config, chỗ gắn
      vào vòng lặp)

Cổng: test decoder pass; baseline hội tụ, tốt hơn hẳn lời giải ngẫu nhiên, ổn định qua 10 seed.
**Đạt ngày 13/11**, xem mục "Kết quả baseline giai đoạn 1".

### Giai đoạn 2 (12/11 – 18/11): TV2, TV3, TV4

Mỗi người một branch, mỗi cải tiến một file trong `src/improvements/`, bật tắt bằng một cờ trong
`config.yaml`, mặc định tắt.

| Người | Cải tiến | Việc cụ thể |
|---|---|---|
| TV2 | `init_smart`, `local_search` | khởi tạo trộn nearest-neighbor, sắp theo khung giờ và ngẫu nhiên; 2-opt và Or-opt trên từng tuyến sau đột biến |
| TV3 | `diversity` | SDE hoặc kNN density thay crowding distance; external archive |
| TV4 | `dp_split` | split tối ưu bằng quy hoạch động (mỗi lần gọi chọn ngẫu nhiên một mục tiêu hoặc trọng số); Pc/Pm thích nghi |

Mỗi người đều phải:

- [ ] Viết test riêng cho cải tiến của mình
- [ ] Chứng minh tắt cờ thì ra đúng kết quả baseline với cùng seed
- [ ] Chạy 10 seed trên ít nhất 3 instance, so HV với baseline

#### Quy tắc chung cho cả ba người

- Branch đặt tên `feat/<tên-cải-tiến>`, ví dụ `feat/init-smart`. Không sửa thẳng `main`.
- Không đổi chữ ký của `load_instance`, `evaluate`, `evaluate_detail`. Cần thêm thông tin thì thêm
  trường vào `Instance` hoặc thêm hàm mới.
- Mọi tham số mới (tỉ lệ, xác suất, kích thước archive...) để trong `config.yaml`, dưới mục
  `improvements`.
- Chỉ dùng bộ sinh ngẫu nhiên mà `nsga2.py` truyền vào, không tự tạo `random` hay
  `np.random` riêng. **Khi cờ tắt, code của cải tiến không được gọi bộ sinh ngẫu nhiên lần nào.** Nếu
  gọi dù chỉ một lần thì dãy số ngẫu nhiên phía sau bị lệch, và kết quả không còn giống baseline.

#### TV2: `init_smart`, khởi tạo quần thể thông minh

- **Gắn vào đâu:** thay bước tạo quần thể ban đầu ngẫu nhiên trong `nsga2.py`.
- **Làm gì:** sinh `nPop` hoán vị bằng ba cách, tỉ lệ đặt trong config (ví dụ 20% / 20% / 60%):
  - *Nearest-neighbor:* bắt đầu từ kho, mỗi bước chọn khách chưa ghé gần nhất.
  - *Theo khung giờ:* sắp khách theo giờ mở khung `ETa`, bằng nhau thì xét khoảng cách.
  - *Ngẫu nhiên:* như baseline.

  Hai cách đầu luôn cho cùng một hoán vị, nên cần xáo nhẹ vài vị trí (hoặc chọn ngẫu nhiên trong vài
  khách gần nhất) để quần thể không có nhiều cá thể trùng nhau.
- **Test:** mọi cá thể là hoán vị hợp lệ của 1..n; tỉ lệ ba nhóm đúng như config; HV của quần thể ban
  đầu cao hơn khởi tạo ngẫu nhiên.

#### TV2: `local_search`, tìm kiếm cục bộ

- **Gắn vào đâu:** sau đột biến, trước khi đánh giá con.
- **Làm gì:** với xác suất `p_ls`, giải mã con thành các tuyến, rồi cải thiện từng tuyến bằng:
  - *2-opt:* đảo ngược một đoạn trong tuyến.
  - *Or-opt:* chuyển một đoạn 1–3 khách sang vị trí khác trong cùng tuyến.

  Có ba mục tiêu nên phải định nghĩa thế nào là "tốt hơn". Hai cách: nhận bước đi nếu tuyến mới trội
  hơn tuyến cũ, hoặc nhận nếu tổng có trọng số ngẫu nhiên giảm. Giới hạn số vòng lặp để không chạy quá
  lâu.
- **Cẩn thận:** nối các tuyến đã cải thiện lại thành hoán vị, rồi split tham lam lần nữa, có thể ra bộ
  tuyến **khác**. Sau 2-opt, khách đầu tuyến sau có thể vừa chỗ vào tuyến trước. Phải kiểm tra điều này,
  nếu không thì phần cải thiện bị mất khi đánh giá.
- **Test:** mỗi tuyến giữ nguyên tập khách; không có bước nào làm tuyến tệ hơn theo tiêu chí đã chọn;
  hoán vị ghép lại khi split lại ra đúng bộ tuyến đó.

#### TV3: `diversity`, cơ chế giữ đa dạng

- **Gắn vào đâu:** bước chọn lọc môi trường, khi phải chọn bớt cá thể trong front cuối cùng. Thay
  crowding distance bằng một độ đo mật độ khác.
- **Làm gì:**
  - *SDE (shift-based density estimation):* khi đo mật độ quanh cá thể p, dịch các cá thể khác về
    phía p ở những mục tiêu mà chúng tốt hơn p, rồi mới đo khoảng cách. Cách này phạt các cá thể chỉ
    giỏi một mục tiêu.
  - *Hoặc kNN density:* khoảng cách tới láng giềng gần thứ k.

  Chọn một trong hai bằng config. Chuẩn hoá ba mục tiêu về [0, 1] trước khi đo khoảng cách, vì f1 cỡ
  vài nghìn còn f3 nhỏ hơn 1.
- **External archive:** lưu mọi lời giải không bị trội tìm được qua các generation, giới hạn kích
  thước. Khi đầy thì loại cá thể ở vùng đông nhất. Khi bật archive, kết quả cuối là archive chứ không
  phải front của quần thể cuối.
- **Test:** trên một tập điểm nhỏ tự dựng, thứ hạng mật độ đúng như tính tay; archive chỉ chứa lời giải
  không bị trội và không vượt kích thước tối đa.

#### TV4: `dp_split`, split tối ưu bằng quy hoạch động

- **Gắn vào đâu:** thay `split_greedy` trong decoder khi cờ bật.
- **Làm gì (thuật toán split của Prins):** giữ nguyên thứ tự hoán vị, chỉ chọn chỗ cắt tối ưu. Dựng đồ
  thị có các nút 0..n là các vị trí cắt. Cung (i, j) nghĩa là một tuyến phục vụ các khách ở vị trí
  i+1..j, chỉ tồn tại khi không vượt tải. Trọng số của cung là chi phí của tuyến đó. Tìm đường ngắn nhất
  từ 0 đến n bằng quy hoạch động.
- **Chi phí một tuyến:** chỉ tối ưu được một con số. Chọn ngẫu nhiên một mục tiêu hoặc một tổng có
  trọng số ngẫu nhiên, đã chuẩn hoá. **Trọng số phải gắn với từng cá thể và lưu lại**, không được chọn
  lại mỗi lần đánh giá. Nếu chọn lại thì cùng một hoán vị đánh giá hai lần sẽ ra hai kết quả khác nhau.
- **Pc/Pm thích nghi:** Pc và Pm thay đổi trong một khoảng đặt trong config. Ví dụ: cá thể ở front tốt
  thì lai và đột biến ít hơn, hoặc tăng Pm khi HV không cải thiện sau vài generation.
- **Test:** với n ≤ 8, kết quả DP bằng kết quả thử hết mọi cách cắt; DP không bao giờ tệ hơn split tham
  lam trên mục tiêu đã chọn; Pc, Pm luôn nằm trong khoảng cho phép.

### Giai đoạn 3 (19/11 – 25/11): TV2, TV3, TV4

| Người | Việc |
|---|---|
| TV2 | Merge bốn branch vào `main`, giải quyết xung đột; test hồi quy: tắt hết cờ phải ra đúng baseline |
| TV3 | Ablation: từng cải tiến riêng, bật tất cả, bật tất cả trừ một; tính delta HV và p-value (Wilcoxon rank-sum) |
| TV4 | Tuning tham số của các cải tiến; kiểm tra `dp_split` và `local_search` có dẫm chân nhau không |

Cổng: mỗi cải tiến có một con số delta HV kèm p-value.

#### TV2: merge và test hồi quy

- **Trước khi merge:** lưu kết quả baseline làm mốc, gồm front cuối của 3 instance × 2 seed, vào
  `tests/test_regression.py`.
- **Merge từng branch một vào `main`.** Sau mỗi lần merge, chạy đủ ba loại test:
  - test của các branch đã merge,
  - test decoder,
  - test hồi quy: tắt hết cờ phải ra **đúng từng số** như mốc baseline.

  Fail thì sửa ngay trước khi merge branch tiếp theo, để biết lỗi do branch nào gây ra.
- Xung đột hay gặp nhất là ở `nsga2.py` (chỗ gắn các cải tiến) và `config.yaml`.
- Sau khi merge đủ bốn branch, bật tất cả cờ rồi chạy thử: không lỗi, và ghi lại thời gian chạy.

#### TV3: ablation, đo đóng góp của từng cải tiến

- **10 cấu hình:**

  | Nhóm | Cấu hình | Số cấu hình |
  |---|---|---|
  | Mốc | baseline, tắt hết | 1 |
  | Bật từng cái | chỉ bật một cải tiến | 4 |
  | Bật tất cả | | 1 |
  | Bật tất cả trừ một | tắt đúng một cải tiến | 4 |

  "Bật từng cái" cho biết cải tiến đó tốt đến đâu khi đứng riêng. "Bật tất cả trừ một" cho biết nó còn
  đóng góp bao nhiêu khi đã có các cải tiến khác.
- **Instance:** giai đoạn này chạy trên một tập nhỏ đại diện, ví dụ C102-25, R201-50, RC201-100 và case
  thực tế. Bản đầy đủ chạy ở giai đoạn 4.
- **Cách đo:** cùng bộ 10 seed cho mọi cấu hình.
  - Tính HV, IGD, SP.
  - Reference set của IGD gộp front của **cả 10 cấu hình**.
  - Delta HV = HV trung bình của cấu hình trừ HV trung bình của baseline.
  - p-value dùng Wilcoxon rank-sum.
- **Ngân sách tính toán:** `local_search` và `dp_split` tốn thêm phép đánh giá, nên so theo số
  generation là thiên vị cho chúng. Phải ghi lại số lần gọi `evaluate` của mỗi cấu hình và nêu trong báo
  cáo. Nếu kịp thì chạy thêm một lượt so sánh với cùng số lần đánh giá.
- **Đầu ra:** một bảng gồm cấu hình × instance, mỗi ô có HV (trung bình ± độ lệch chuẩn), delta HV và
  p-value. Lưu vào `results/`.

#### TV4: tuning và kiểm tra tương tác

- **Tham số cần chỉnh:**
  - tỉ lệ ba nhóm khởi tạo,
  - `p_ls` và số vòng lặp tối đa của local search,
  - kích thước archive và k,
  - khoảng Pc/Pm thích nghi,
  - cách chọn trọng số trong DP.
- **Cách chỉnh:**
  - Chỉnh từng tham số một (giữ các tham số khác cố định) trên 2–3 instance.
  - Dùng **seed riêng cho tuning** (ví dụ 100–104), khác bộ seed 0–9 dùng để báo kết quả. Nếu dùng chung
    thì tham số bị chỉnh vừa khít với chính các seed đó, và kết quả báo cáo sẽ đẹp hơn thực tế.
- **Kiểm tra `dp_split` × `local_search`:** so ba cấu hình: chỉ `dp_split`, chỉ `local_search`, và bật
  cả hai. Nếu bật cả hai mà tệ hơn bật một cái thì tìm nguyên nhân và đề xuất cách sửa, ví dụ giảm
  `p_ls` khi đã bật DP.
- **Đầu ra:** giá trị đã chọn ghi vào `config.yaml`, kèm comment lý do. Sau giai đoạn 3 thì **khoá
  config**, giai đoạn 4 không chỉnh nữa.

### Giai đoạn 4 (26/11 – 2/12): cả nhóm

| Người | Việc |
|---|---|
| TV1 | Chạy đầy đủ 10 seed trên 9 instance Solomon và case thực tế; bảng so sánh với cột NSGA-II và INSGA-III của bài báo |
| TV2 | Hình vẽ: Pareto front 3D, đường hội tụ HV, boxplot HV/IGD qua 10 seed |
| TV3 | Báo cáo: mô hình, các chỗ sửa bài báo, giả định của nhóm, kết quả và thảo luận |
| TV4 | Slide thuyết trình; nếu kịp, thí nghiệm thêm với vận tốc khác nhau theo cung đường |

Mỗi người viết phần báo cáo về việc mình đã làm ở giai đoạn 2 và 3, TV3 ghép và thống nhất văn phong.

## Cài đặt

Cần Python 3.11 trên Windows. Các bước dưới đây chạy trong PowerShell.

```powershell
git clone https://github.com/Duc1203latte/NSGA--II-for-MOGVRPTW.git
cd NSGA--II-for-MOGVRPTW
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Kiểm tra cài đặt:

```powershell
python -c "import vrplib; print(vrplib.read_instance('data/solomon/C102.txt', instance_format='solomon')['demand'].sum())"
```

Lệnh in ra `1810` là môi trường đã sẵn sàng.

Phiên bản thư viện được ghim cố định trong `requirements.txt` để cả nhóm chạy ra cùng kết quả. Muốn
thêm thư viện mới thì hỏi cả nhóm trước.

## Demo (Streamlit, 16/12)

Giao diện để demo khi thuyết trình: chọn instance, cấu hình có sẵn hoặc tick từng cải tiến (I, L, D, P, A, B),
so sánh hai cấu hình cạnh nhau. Bốn tab: front Pareto, bản đồ tuyến xe (khách tô màu theo đúng khung, đến sớm,
đến muộn), HV và front qua các thế hệ, thống kê qua các seed. Khi chạy trực tiếp có thêm tab thứ năm, tuyến qua các
thế hệ (mô tả ở dưới).

- **Xem kết quả đã chạy:** đọc `demo/data/saved.json.gz`, gồm 154 tổ hợp (4 cấu hình chính × 10 instance, 12
  cấu hình ablation × 4 instance, ở 200 và 1000 thế hệ). Mỗi tổ hợp lấy run có HV trung vị trong thí nghiệm gốc.
  File này xuất từ `results/` bằng `python demo/export_results.py`; vì `results/` không lên git nên bản chạy trên
  mạng chỉ đọc được file xuất. Lúc xuất, tuyến của từng lời giải được dựng lại và kiểm khớp vector mục tiêu đã lưu.
- **Chạy trực tiếp:** gọi `src.nsga2.run` với cấu hình đã chọn, có thanh tiến độ theo thế hệ. 25 khách, 100 thế hệ
  mất khoảng 6 giây (NSGA-II gốc) đến 11 giây (I+D+P+B) trên máy TV1. Không sửa `src/`: tiến độ lấy bằng cách bọc
  hai hàm `rank_and_crowding` và `make_offspring` trong lúc chạy; đã kiểm cùng seed vẫn ra đúng cùng front.
  Trước khi bấm chạy, bản đồ hiện kho và vị trí khách (cỡ điểm theo nhu cầu, di chuột xem khung giờ). Trong lúc chạy,
  khoảng mỗi n_gen/40 thế hệ bản đồ cập nhật tuyến của lời giải tốt nhất trên front hiện tại theo tiêu chí chọn
  (chi phí nhỏ nhất, khí thải nhỏ nhất hoặc hài lòng lớn nhất). Các ảnh chụp này được giữ lại; sau khi chạy, tab
  "Tuyến qua các thế hệ" cho kéo hoặc bấm phát để xem lại tuyến thay đổi qua từng mốc thế hệ, mốc cuối là kết quả
  sau polish.
- HV trong demo chuẩn hoá theo các run đang xem, không so trực tiếp với số HV trong báo cáo.

Chạy trên máy (streamlit chỉ dùng cho demo, không thêm vào `requirements.txt` gốc):

```powershell
pip install streamlit==1.68.0
streamlit run demo/app.py
```

Đưa lên mạng: share.streamlit.io, đăng nhập GitHub, *Create app*, chọn repo này, nhánh `main`, file
`demo/app.py`, Python 3.11 trong *Advanced settings*. Streamlit Cloud đọc `demo/requirements.txt` cạnh `app.py`.
Máy chủ miễn phí yếu hơn laptop: khi demo trên link, chạy trực tiếp với 25 khách hoặc case29, còn 100 khách thì
dùng phần xem kết quả đã chạy.

## Cấu trúc thư mục và luồng chạy

Cập nhật 9/12, sau khi merge phần làm thêm của TV2 và TV4.

### Cây thư mục

Code trong `src/` xếp theo bốn tầng. Tầng mô hình (`instance`, `speed`, `decoder`) không import gì của thuật toán.
`nsga2.py` gọi các cải tiến, cải tiến gọi ngược xuống decoder. Ngoại lệ duy nhất: `diversity.py` và `metrics.py`
mượn hàm `domination_matrix` của `nsga2.py`.

```
config.yaml            mọi tham số (mô hình, thuật toán, cờ cải tiến); không hardcode số trong code
data/
  solomon/             56 instance Solomon bản 100 khách (bản 25, 50 lấy khách đầu)
  paper/               số liệu gõ lại từ bài báo: case29, tuyến mẫu phụ lục B, bảng kết quả
src/
  # Tầng 1: mô hình bài toán
  instance.py          load_instance: đọc dữ liệu, đổi đơn vị MỘT LẦN, sinh hai khung giờ, ma trận khoảng cách
  speed.py             travel: giờ đến và khí thải của một chặng (vận tốc hằng hoặc theo giờ), giờ rời kho
  decoder.py           split (hoán vị -> tuyến), evaluate_routes_detail (tuyến -> f1, f2, f3)
  # Tầng 2: thuật toán
  nsga2.py             sắp xếp không trội, crowding, chọn lọc, lai ghép, đột biến, vòng lặp run()
  # Tầng 3: cải tiến, mỗi cái bật tắt bằng một cờ, tắt hết = baseline
  improvements/
    init_smart.py      I  (TV2) khởi tạo nearest-neighbor + theo khung giờ + ngẫu nhiên
    local_search.py    L  (TV2) 2-opt, Or-opt trong từng tuyến
    route_ls.py        (TV2, làm thêm) relocate, swap, 2-opt* giữa hai xe
    tv2_hooks.py       lớp dán: gắn ba file trên vào nsga2.run
    diversity.py       D  (TV3) SDE / kNN density thay crowding, external archive
    route_crossover.py B  (TV3, làm thêm) lai ghép giữ nguyên tuyến BCRC; thuộc cấu hình cuối I+D+P+B
    dp_split.py        P  (TV4) split tối ưu bằng quy hoạch động; polish, every_eval, periodic
    adaptive.py        A  (TV4) Pc/Pm thích nghi (đã tắt trong cấu hình cuối)
  # Tầng 4: đo và chạy thí nghiệm
  metrics.py           HV, IGD (qua pymoo), SP, SC, DM; chuẩn hoá min-max
  runner.py            run_config (chạy nhiều seed, lưu .pkl), analyze (bảng HV/IGD, rank-sum), MODEL_KEYS
scripts/               script chạy thí nghiệm, vẽ hình, kiểm tra; chạy bằng python -m scripts.<tên>
tests/                 pytest; test_decoder.py là cổng kiểm tra mục 6
demo/                  giao diện demo Streamlit (app.py), dữ liệu đã xuất (data/saved.json.gz); xem mục "Demo"
docs/                  báo cáo từng giai đoạn và từng thành viên; xem bảng bên dưới
results/               kết quả thô (.pkl, .csv), không đưa lên git
```

### Luồng một lần chạy

```
python -m scripts.final_runs run ...  (hoặc python -m src.runner)
 └─ runner.apply_overrides(config, --set)        ghi đè config cho riêng lần chạy
 └─ instance.load_instance(name, n, cfg)         -> Instance (đơn vị nội bộ: phút, kg, km)
 └─ runner.run_config -> nsga2.run(inst, cfg, seed)
      1. khởi tạo quần thể          rng.permutation, hoặc init_smart (cờ I)
      2. chấm điểm                  evaluate_population -> decoder.evaluate_detail
                                       split_capacity_time -> evaluate_routes_detail -> speed.travel
                                    (DP every_eval: dp_split.evaluate_dp thay cho split)
      3. lặp n_gen thế hệ:
           rank_and_crowding        hạng không trội + crowding (hoặc mật độ SDE, cờ D)
           make_offspring           giải đấu 2 -> OX -> đột biến (inversion/swap)
           local search tuỳ chọn    local_search_children (L) hoặc route_ls_children (route_ls)
           chấm con                 evaluate_population
           periodic_injection       (DP định kỳ) thêm lời giải DP vào pool
           select_survivors         loại trùng + environmental_selection, giữ n_pop
      4. sau thế hệ cuối            polish_front (P) -> final_route_ls (final_ls)
      5. trả dict                   pop, F (min: f1, f2, 1 - f3), CV, front, history, n_evals, ...
 └─ lưu results/<exp>/<instance>/<cấu hình>/seed_XX.pkl
 └─ runner.analyze -> metrics.*                  HV, IGD, SP, DM, rank-sum giữa các cấu hình
```

Ba mảng đi song song với quần thể trong `nsga2.run`, cùng bị lọc theo chỉ số `keep` mỗi thế hệ: `F` (mục tiêu),
`W` (trọng số DP, chỉ khi bật dp_split), `R` (bộ tuyến riêng, chỉ khi bật route_ls/final_ls). Chỗ hay sai khi sửa
`nsga2.py` là thêm cá thể vào `merged` mà quên kéo dài `W` hoặc `R` cho thẳng hàng.

Trong `nsga2.run`, mỗi chỗ cắm cải tiến có comment `# --- TV2`, `# --- TV3`, `# --- TV4`. Tìm các dấu này là thấy
hết chỗ code khác baseline.

### Tài liệu trong `docs/`

| Giai đoạn | File |
|---|---|
| 2 (cải tiến từng nhánh) | `tv2_report.md`, `tv2_results/`, `tv3_report_section.md`, `TV3_BaoCao_Diversity.docx`, `tv4_results.md`, `tv4_report_section.md`, `figures/tv4/` |
| 3 (merge, ablation) | `tv2_integration.md`, `tv2_merge_playbook.md`, `tv4_integration.md`, `ablation_results.md` (.pdf) |
| 4 (kết quả cuối) | **`final_results_idpb.md`, `figures/final_idpb/`** (cấu hình cuối I+D+P+B, 10/12); bản cũ I+D+P giữ nguyên ở `final_results.md` (.pdf), `figures/final/` (cả hai thư mục hình kèm `captions.md`) |
| Làm thêm | `tv2_extra_results.md`, `tv2_extra/`, `tv3_extra_results.md`, `tv3_extra/`, `tv4_time_speed.md`, `tv4_periodic_dp.md`, `figures/tv4/time_speed.png` |
| Báo cáo nộp | **`bao_cao/`**: mã nguồn LaTeX (`main.tex`, `chapters/`, `refs.bib`, `hinh/`) và `main.pdf`; hình kết quả lấy thẳng từ `figures/` |

## Dữ liệu

**Solomon benchmark.** Bản 25 và 50 khách lấy từ 25 hoặc 50 khách đầu của file 100 khách, nên repo
chỉ lưu bản 100. Nhóm dùng chín cấu hình theo đúng bài báo:

| Số khách | Instance |
|---|---|
| 25 | C102, R201, RC202 |
| 50 | C102, R201, RC202 |
| 100 | C102, R201, RC201 |

**Case thực tế.** 29 điểm giao hàng của một công ty logistics, lấy từ Table 8 của bài báo, lưu ở
`data/paper/case29.csv`. File `data/paper/fixture_routes.csv` chứa ba lời giải mẫu bài báo công bố
(Tables 11, 12, 13), dùng để kiểm tra decoder.

## Chỉnh sửa bài báo và giả định của nhóm

Bài báo có vài công thức sai và nhiều chỗ không nói rõ. Mục này ghi lại cách nhóm xử lý, để cả nhóm
code theo cùng một cách hiểu. Muốn đổi điều nào thì bàn với cả nhóm trước, vì mọi con số phía sau
đều phụ thuộc vào đây.

### Những chỗ bài báo sai, nhóm đã sửa

1. **Hàm hiệu chỉnh khí thải sai bậc.** Bài báo in số hạng `0.0011·v³`. Với v = 40 km/h hàm này ra
   số âm, tức là xe càng chạy thì khí thải càng giảm. Nhóm dùng `0.0011·v²`. Khi đó mỗi km xe
   thải khoảng 679 g CO₂.
2. **Khí thải tỉ lệ thuận với quãng đường.** Vận tốc là hằng số và hàm hiệu chỉnh không phụ thuộc
   tải trọng, nên f2 chỉ là một hằng số nhân tổng km, giống hệt khoản chi phí theo km trong f1.
   Thực chất bài toán chỉ có hai chiều độc lập. Nhóm giữ nguyên mô hình để so được số với bài báo,
   nhưng sẽ đo hệ số tương quan giữa ba mục tiêu và đưa vào báo cáo.
3. **Công thức hài lòng thừa một dấu tổng** theo xe, và cho giá trị thang 0–100 trong khi bảng kết
   quả dùng thang 0–1. Nhóm bỏ tổng theo xe và chia cho 100.
4. **Tải trọng xe không thống nhất.** Bài báo ghi 400 kg cho benchmark và 4000 kg cho case thực
   tế, trong khi capacity gốc của Solomon là 200 hoặc 1000. Nhóm dùng đúng hai số của bài báo.
5. **Lỗi gõ ở Table 11.** Tuyến 7 in là `0-13-9-27-0`, nhưng đúng phải là `0-13-9-29-0`. Với bản
   đã sửa, độ dài tuyến khớp số bài báo và mỗi khách xuất hiện đúng một lần.

### Một chỗ bài báo tự mâu thuẫn

Theo công thức đã sửa, lời giải ở Table 12 (337.09 km) phải thải **229.03 kg** CO₂, và decoder của
nhóm cho đúng số đó. Bài báo lại báo **140.65 kg**, tức chỉ khoảng 417 g/km, trong khi chỗ khác của
bài báo ngầm định khoảng 680 g/km. Nhóm giữ công thức, không chỉnh hệ số cho khớp, và ghi chỗ này
vào báo cáo.

### Giả định nhóm tự chốt

| Vấn đề | Nhóm chọn |
|---|---|
| Đơn vị bên trong code | thời gian tính bằng phút, khối lượng bằng kg, khoảng cách bằng km. Mọi phép đổi đơn vị làm một lần khi đọc dữ liệu |
| Khoảng cách | Euclid trên toạ độ gốc, không làm tròn |
| Thời gian chạy giữa hai điểm | khoảng cách chia vận tốc 40 km/h, đổi ra phút |
| Phạt sớm/muộn | hệ số tính theo CNY/giờ, nên số phút sớm hoặc muộn phải chia 60 |
| Xe đến sớm | xe chờ đến đầu khung kỳ vọng rồi mới phục vụ, thời gian chờ bị phạt ở F4 |
| Cắt hoán vị thành tuyến | khoá `split_rule` trong config. Mặc định `capacity_time`: mở xe mới khi xe đầy hàng, hoặc khi xe sẽ đến khách sau hết khung chấp nhận được mà đội xe còn xe trống. `capacity` (chỉ cắt khi đầy hàng) giữ lại để so sánh: với Solomon nó luôn cho cùng một số xe, nên thuật toán không thể thêm xe để kịp giờ |
| Tải trọng xe Solomon | 400 kg theo bài báo |
| Thời điểm tính mức hài lòng | làm cả hai cách, chọn bằng khoá `satisfaction_time` trong config: `arrival` tính theo giờ đến (mặc định), `service_start` tính theo giờ bắt đầu phục vụ. Hai cách chỉ khác nhau ở f3 |
| Giờ xe rời kho | lúc kho mở cửa: phút 0 với Solomon, 6:00 với case thực tế |
| Hai khung giờ cho Solomon | khung trong file là khung kỳ vọng. Khung chấp nhận được là khung đó nới thêm 30 phút mỗi đầu, không xuống dưới 0 |
| Hai khung giờ cho case thực tế | bài báo chỉ cho một khung, nhóm dùng nó cho cả hai. Giao trong khung thì hài lòng 100%, ngoài khung thì 0% |
| Xác suất đột biến | 0.1 cho benchmark, 0.2 cho case thực tế |

Hai giả định về giờ rời kho và khung giờ của case thực tế dựa trên kết quả bài báo: họ báo mức hài
lòng tối đa 1.0000, chỉ đạt được nếu xe xuất phát lúc 6:00 và mọi khách được giao trong khung.

### Cách cắt hoán vị thành tuyến (`split_rule`), chốt 12/11

**Bối cảnh.** Mỗi lời giải được mã hoá bằng một hoán vị khách, ví dụ `[5, 2, 8, 1, ...]`. Decoder
phải cắt hoán vị đó thành các tuyến, mỗi tuyến là một xe. Bài báo không nói cách cắt.

**Vấn đề của cách cắt đơn giản nhất.** Cách đơn giản nhất là đi dọc hoán vị, cộng dồn hàng, xe đầy
thì mở xe mới (`split_rule: capacity`). Với Solomon, mỗi khách chỉ cần 10–40 kg trong khi xe chở được
400 kg, nên **hoán vị nào cũng ra cùng một số xe**. Thử 200 hoán vị ngẫu nhiên: C102-25 luôn ra 2 xe,
R201-25 luôn ra 1 xe, C102-100 luôn ra 5 xe. Thuật toán chỉ đổi được thứ tự ghé, không bao giờ thử
được phương án "thêm một xe để kịp giờ". Hai xe phục vụ 25 khách C102 (mỗi khách mất 90 phút dỡ
hàng) thì đến muộn hàng nghìn phút là không tránh được.

**Cách nhóm chọn: `split_rule: capacity_time` (mặc định).** Đi dọc hoán vị, mở xe mới khi:

1. thêm khách tiếp theo sẽ làm xe vượt tải. Điều kiện này luôn bắt buộc, vì tải trọng là ràng buộc
   cứng; hoặc
2. xe sẽ đến khách tiếp theo **sau LT** (hết khung chấp nhận được), **và** đội xe vẫn còn xe trống.

Khi cắt, xe mới xuất phát từ kho lúc kho mở cửa.

**Vì sao mốc là LT chứ không phải LTb.** `[ET, LT]` theo định nghĩa là giới hạn chấp nhận được. Nếu
cắt theo LTb thì xe không bao giờ đến muộn, và mất đánh đổi "muộn một chút để đỡ tốn một xe". Thử
nghiệm cho thấy cắt theo LT dùng ít xe hơn, chi phí thấp hơn, mức hài lòng tương đương.

**Hiệu quả.** Cùng một hoán vị ngẫu nhiên trên C102-25 (seed 0):

| | Số xe | f1 (chi phí) | f2 (khí thải) | f3 (hài lòng) | Phút đến muộn |
|---|---|---|---|---|---|
| `capacity` | 2 | 25658 | 355 | 0.12 | 22914 |
| `capacity_time` | 11 | 5022 | 515 | 0.36 | 0 |

Thêm xe làm chi phí giảm 5 lần và hài lòng tăng gấp 3, vì mỗi xe chỉ tốn 100 CNY trong khi phạt
muộn là 60 CNY mỗi giờ. Đổi lại, khí thải tăng vì nhiều xe đi nhiều km hơn. Đây là đánh đổi giữa các
mục tiêu mà cách cắt cũ không bao giờ thấy được.

**Lưu ý khi sửa code.** Hàm `split_capacity_time` tự tính giờ đến để quyết định chỗ cắt. Cách tính
phải **giống hệt** `evaluate_routes_detail` (chờ tới đầu khung kỳ vọng, cộng thời gian dỡ hàng). Sửa
cách tính giờ ở một chỗ thì phải sửa cả chỗ kia.

`capacity` vẫn giữ lại để đưa vào báo cáo như một phép so sánh.

### Thời điểm tính mức hài lòng (`satisfaction_time`), chốt 12/11

**Bối cảnh.** Xe đến sớm thì đứng chờ tới đầu khung kỳ vọng rồi mới dỡ hàng, và thời gian chờ bị phạt
ở F4. Câu hỏi là mức hài lòng W của khách tính tại lúc xe **đến**, hay lúc **bắt đầu dỡ hàng**. Bài
báo không nói rõ.

| | `arrival` (mặc định) | `service_start` |
|---|---|---|
| W tính tại | giờ xe đến | giờ bắt đầu dỡ hàng = max(giờ đến, ETa) |
| Đến sớm bị trừ hài lòng? | có | không |
| Đến sớm bị phạt ở | F4 và f3 | chỉ F4 |
| Cách hiểu | khách khó chịu khi xe tới sớm, đỗ chờ trước cửa | khách chỉ quan tâm lúc nhận hàng |

Hai cách cho cùng tuyến, cùng giờ đến, cùng f1 và f2. **Chỉ f3 khác.** Ví dụ khách 17 trong Table 11:
xe đến lúc 6:13, khung giờ 8:00–12:00, chờ 107 phút. Theo `arrival` thì W = 0; theo `service_start`
thì W = 100. Trên ba lời giải mẫu của bài báo:

| | f3 theo `arrival` | f3 theo `service_start` |
|---|---|---|
| Table 11 | 0.8276 | 1.0000 |
| Table 12 | 0.7586 | 1.0000 |
| Table 13 | 0.7931 | 1.0000 |

**Vì sao làm cả hai.** Mỗi cách có một rủi ro:

- `arrival` tính việc đến sớm hai lần: một lần là chi phí chờ của công ty (F4), một lần là sự không
  hài lòng của khách (f3).
- `service_start` làm f3 chỉ còn đo việc đến muộn. Trên case thực tế, f3 có thể gần như luôn bằng 1.0.
  Cộng với việc f2 tỉ lệ thuận với quãng đường (lỗi số 2 ở trên), bài toán ba mục tiêu gần như chỉ còn
  một chiều.

Giai đoạn 1 chạy NSGA-II baseline với cả hai giá trị, so front Pareto và hệ số tương quan giữa ba mục
tiêu, rồi đưa kết quả vào báo cáo. **Kết quả hai cách phải lưu ở hai thư mục riêng**, không trộn.

**Chốt (27/11): dùng `arrival` cho mọi thí nghiệm chính** (tuning, ablation, giai đoạn 4). Lý do: kết quả
baseline giai đoạn 1 cho thấy với `service_start` ngay cả hoán vị ngẫu nhiên cũng đạt f3 = 1.000 trên 7/10
instance, tức mục tiêu thứ ba gần như mất tác dụng (xem "Những điều rút ra" ở mục kết quả baseline).
`service_start` chỉ còn xuất hiện trong báo cáo như một phân tích độ nhạy, dùng kết quả đã có ở
`results/baseline_service_start/`.

### Những điểm mô hình chưa xử lý

- **Số xe tối đa** (`fleet_size`): decoder chỉ báo ra qua `fleet_ok`. NSGA-II xử lý bằng constrained
  domination (xem mục "NSGA-II baseline" bên dưới). Với hoán vị ngẫu nhiên, Solomon 100 khách thường
  cần 26–27 xe, vượt giới hạn 25 xe, vì với v = 40 km/h một đơn vị toạ độ Solomon mất 1.5 phút thay vì
  1 phút như thiết kế gốc, và nhóm C1 có thời gian dỡ hàng 90 phút mỗi khách. Sau 200 thế hệ, NSGA-II
  tìm được lời giải không vượt 25 xe (chạy thử C102-100, seed 0).
- **Giờ đóng cửa kho** chưa được mô hình hoá: xe về kho muộn không bị phạt. Với case thực tế thì chưa
  ảnh hưởng (các lời giải mẫu đều về trước 12:00).
- **Case thực tế** chưa có giới hạn số xe (`case29.fleet_size: null`).

## NSGA-II baseline

Code ở `src/nsga2.py`, test ở `tests/test_nsga2.py`. Các lựa chọn dưới đây chọn theo lý do kỹ thuật,
không theo bài báo. Chỗ nào chưa chắc thì để chọn được trong config và sẽ so bằng thực nghiệm.

| Thành phần | Nhóm dùng | Bài báo | Lý do |
|---|---|---|---|
| Mã hoá | hoán vị khách, decoder cắt tuyến theo `split_rule` | hoán vị có số 0 làm dấu ngăn tuyến | lai ghép và đột biến đơn giản, luôn ra lời giải hợp lệ; số xe do decoder quyết định |
| Mục tiêu bên trong | (f1, f2, 1 - f3), cả ba cực tiểu | | để so trội cùng một chiều |
| Khởi tạo | hoán vị ngẫu nhiên | ngẫu nhiên | khởi tạo thông minh là cải tiến `init_smart` |
| Chọn lọc cha mẹ | giải đấu `tournament_size` = 2: hạng thấp hơn thắng, cùng hạng thì crowding lớn hơn thắng | giống, không ghi kích thước | NSGA-II chuẩn |
| Lai ghép | `crossover: ox` mặc định, `obx` để so | OBX | OX giữ nguyên một đoạn liền của cha 1, tức giữ được các cụm khách đi liền nhau. OBX giữ vị trí tuyệt đối, ít giữ cặp khách liền kề |
| Đột biến | `mutation: standard`: với xác suất pm, inversion hoặc swap 50/50. `always` để so | inversion ba điểm hoặc swap | inversion giống một bước 2-opt, chỉ phá 2 cạnh; swap phá 4 cạnh |
| Số xe tối đa | constrained domination: lời giải vượt ít xe hơn luôn thắng; vượt bằng nhau thì so Pareto | ràng buộc cứng (23) | cách xử lý ràng buộc chuẩn của NSGA-II, không cần chọn hệ số phạt |
| Chọn lọc môi trường | gộp cha mẹ và con, lấy theo front, front cuối lấy theo crowding | | NSGA-II chuẩn |
| Loại cá thể trùng | `eliminate_duplicates: true`: khi chọn cá thể sống sót, mỗi hoán vị chỉ giữ một bản; bản sao chỉ dùng để lấp chỗ khi không đủ hoán vị khác nhau | | thí nghiệm bên dưới |
| Ngẫu nhiên | một bộ sinh `np.random.default_rng(seed)` cho mọi thứ | | cùng seed ra đúng cùng kết quả |

**Về hai chỗ bài báo viết không rõ ở phần đột biến:**

- Bài báo viết: mỗi cá thể bốc số ngẫu nhiên; nhỏ hơn Pm thì inversion, **lớn hơn hoặc bằng Pm thì
  swap**. Đọc đúng chữ thì đứa con nào cũng bị đột biến. Đây là chế độ `mutation: always`.
- "Inversion ba điểm" trong Hình 4a không khớp với phép đảo đoạn thông thường. Nhóm dùng phép đảo đoạn
  thông thường ở cả hai chế độ.

**Chạy thử** (200 thế hệ, 80 cá thể, seed 0, cấu hình mặc định):

| Instance | Thời gian | f1 nhỏ nhất: thế hệ 0 → cuối | f2 nhỏ nhất | f3 lớn nhất |
|---|---|---|---|---|
| C102-25 | 2 giây | 3607 → 1707 | 409.7 → 240.9 | 0.543 → 0.952 |
| case29 | 2 giây | 2834 → 2375 | 288.5 → 219.3 | 0.759 → 0.862 |
| C102-100 | 6 giây | 67073 → 16857 | 2835.7 → 1952.9 | 0.343 → 0.605 |

Đây mới là một seed, chưa phải kết quả để báo cáo. Bảng này chạy trước khi thêm bước loại cá thể trùng.

### Thí nghiệm: có nên loại cá thể trùng không (12/11)

**Vấn đề.** NSGA-II gốc không loại cá thể trùng. Một lời giải tốt được chọn lặp lại nhiều lần, các bản
sao chiếm dần quần thể. Đếm ở thế hệ cuối (seed 0): C102-25 chỉ có 18/80 hoán vị khác nhau, case29
13/80, R201-50 24/80. Quần thể thật chỉ còn khoảng 15–25 cá thể.

**Thí nghiệm.** So `eliminate_duplicates: false` và `true`, 3 instance × 10 seed (0–9), cùng bộ seed,
cấu hình mặc định còn lại. Reference set và cận chuẩn hoá lấy chung từ cả hai cấu hình. p-value là
Wilcoxon rank-sum trên 10 giá trị HV.

| Instance | HV không loại | HV loại trùng | p | SC(loại, không loại) | SC(không loại, loại) |
|---|---|---|---|---|---|
| C102-25 | 0.261 ± 0.142 | **0.720 ± 0.273** | **0.0007** | 0.900 | 0.094 |
| R201-50 | 0.671 ± 0.226 | 0.702 ± 0.175 | 0.71 | 0.434 | 0.376 |
| case29 | 0.744 ± 0.193 | 0.791 ± 0.205 | 0.65 | 0.571 | 0.293 |

**Kết luận.** Loại cá thể trùng tốt hơn rõ rệt trên C102-25 (HV gần gấp 3, có ý nghĩa thống kê, và phủ
90% front của bản không loại). Trên R201-50 và case29, trung bình tốt hơn nhưng chưa có ý nghĩa thống
kê. Không instance nào tệ đi. **Chốt: bật `eliminate_duplicates: true` trong baseline.**

**Ghi chú phụ từ thí nghiệm:**

- HV trung bình vẫn còn tăng từ thế hệ 150 đến 200 trên cả ba instance, tức là 200 thế hệ chưa hội tụ
  hẳn.
- Front cuối chỉ có khoảng 10–20 điểm khác nhau, dù quần thể có 80 cá thể.

### Thí nghiệm: chọn toán tử lai ghép và đột biến (13/11)

**Thí nghiệm.** 4 cấu hình: lai ghép `ox` hoặc `obx`, kết hợp với đột biến `standard` hoặc `always`.
Chạy trên 3 instance, mỗi cấu hình 10 seed (0–9), `satisfaction_time: arrival`, có loại cá thể trùng.
Thí nghiệm `ops_arrival` trong `results/`.

| Instance | `ox_standard` | `ox_always` | `obx_standard` | `obx_always` |
|---|---|---|---|---|
| C102-25 | **0.890 ± 0.212** | 0.607 ± 0.190 | 0.542 ± 0.169 | 0.484 ± 0.133 |
| R201-50 | **0.980 ± 0.148** | 0.562 ± 0.078 | 0.401 ± 0.203 | 0.369 ± 0.042 |
| case29 | **0.977 ± 0.152** | 0.940 ± 0.084 | 0.881 ± 0.102 | 0.841 ± 0.058 |

(HV trung bình ± độ lệch chuẩn; HV chỉ so được giữa các cấu hình trong cùng một instance.)

p-value rank-sum trên HV, `ox_standard` so với từng cấu hình còn lại:

| Instance | so với `ox_always` | so với `obx_standard` | so với `obx_always` |
|---|---|---|---|
| C102-25 | 0.004 | 0.003 | 0.0007 |
| R201-50 | 0.0002 | 0.0003 | 0.0002 |
| case29 | 0.41 | 0.07 | 0.010 |

Trên R201-50, front của `ox_standard` phủ 98–100% front của ba cấu hình kia (SC), còn chiều ngược lại
là 0%.

**Kết luận.**

- **OX tốt hơn OBX** ở mọi instance, đúng như lý do đã nêu: OX giữ nguyên một đoạn liền của cha mẹ, tức
  giữ được các cụm khách đi liền nhau.
- **`standard` tốt hơn `always`** (đột biến mọi đứa con như cách đọc đúng chữ bài báo): đột biến quá
  nhiều làm hỏng lời giải tốt.
- Khác biệt có ý nghĩa thống kê trên C102-25 và R201-50. Trên case29, `ox_standard` vẫn có HV cao nhất
  nhưng chỉ khác `obx_always` có ý nghĩa thống kê.
- **Chốt: giữ mặc định `crossover: ox`, `mutation: standard`.** Đây là chỗ nhóm làm khác bài báo (bài
  báo dùng OBX và đột biến mọi cá thể), có số liệu để ghi vào báo cáo.

## Chỉ số đánh giá

Code ở `src/metrics.py`, test ở `tests/test_metrics.py`. Mọi tập điểm là mục tiêu cực tiểu
(f1, f2, 1 - f3), đúng như `nsga2.run` trả về.

| Chỉ số | Ý nghĩa | Tốt khi | Cách tính |
|---|---|---|---|
| HV (hypervolume) | thể tích vùng bị front trội, tính tới điểm tham chiếu | lớn, tối đa 1.1³ = 1.331 | pymoo, trên mục tiêu đã chuẩn hoá, điểm tham chiếu (1.1, 1.1, 1.1) |
| IGD | khoảng cách trung bình từ mỗi điểm của reference set tới điểm gần nhất của front | nhỏ | pymoo, trên mục tiêu đã chuẩn hoá |
| SP (spacing) | độ lệch chuẩn của khoảng cách từ mỗi điểm tới điểm gần nó nhất, công thức (29) của bài báo | nhỏ (đều) | tự viết, trên mục tiêu đã chuẩn hoá |
| SC(A, B) (set coverage) | tỉ lệ điểm của B bị ít nhất một điểm của A trội, công thức (31) | SC(A, B) lớn hơn SC(B, A) thì A tốt hơn | tự viết, không cần chuẩn hoá |
| DM | căn của tổng bình phương độ trải từng mục tiêu, chia cho độ trải của mọi điểm, công thức (32) | lớn (trải rộng), tối đa √3 | tự viết |

**Vì sao HV và IGD dùng pymoo.** HV trong không gian 3 chiều rất dễ viết sai, và sai thì vẫn ra một
con số trông hợp lý, trong khi toàn bộ phần so sánh của báo cáo dựa trên nó.

**Reference set.** Gộp front cuối của **mọi cấu hình và mọi run** trên cùng một instance, rồi lọc lấy
phần không bị trội. Phải gộp cả baseline chứ không chỉ bản tốt nhất, nếu không IGD của bản tốt nhất gần
bằng 0 và vô nghĩa. Hệ quả: **thêm cấu hình mới thì phải tính lại chỉ số của mọi cấu hình cũ**, vì
reference set đổi. Vì vậy runner lưu front thô, còn chỉ số được tính sau cùng.

**Chuẩn hoá.** Mỗi mục tiêu được đưa về [0, 1] theo min và max của **mọi điểm trong mọi front** (mọi
cấu hình, mọi run trên cùng instance), không chỉ reference set. Không chuẩn hoá thì f1 (cỡ vài nghìn)
lấn át hẳn f3 (nhỏ hơn 1) trong mọi phép tính khoảng cách và thể tích.

Lúc đầu nhóm chuẩn hoá theo min-max của reference set, nhưng bỏ cách đó vì hai lỗi thấy trong thí
nghiệm loại cá thể trùng:

- Reference set chỉ gồm điểm tốt nhất nên nằm trong một vùng hẹp. Front của cấu hình kém hơn nằm hẳn
  ngoài vùng đó, sau chuẩn hoá vượt điểm tham chiếu 1.1, nên HV = 0. C102-25 không loại trùng ra HV = 0
  ở cả 10 run, nên không so được gì.
- DM vượt √3 (lên tới 2.17), trái với định nghĩa. Công thức (32) của bài báo chuẩn hoá theo cực trị của
  mọi lời giải của mọi thuật toán, đúng như cách nhóm dùng bây giờ.

HV của các thế hệ đầu vẫn có thể bằng 0 vì front lúc đó nằm ngoài cận chuẩn hoá. Đường hội tụ HV vì
vậy bắt đầu từ 0, và điều này là bình thường.

**Front được làm sạch trước khi tính:** bỏ các điểm trùng nhau và các điểm bị trội. Điểm trùng làm SP
sai, vì khoảng cách tới điểm gần nhất bằng 0.

**Không so số HV với bài báo.** Bài báo không ghi cách chuẩn hoá và điểm tham chiếu của họ, nên số HV
hai bên không so trực tiếp được. Chỉ so thứ hạng giữa các cấu hình của nhóm.

## Chạy thí nghiệm

Code ở `src/runner.py`, test ở `tests/test_runner.py`. Có hai bước tách riêng:

1. **`run`**: chạy một cấu hình trên một instance với nhiều seed. Mỗi seed lưu một file kết quả **thô**
   (quần thể cuối, front, front qua từng thế hệ, số lần đánh giá, thời gian chạy), kèm bản config đã
   dùng (`config_used.yaml`).
2. **`analyze`**: đọc mọi cấu hình của một thí nghiệm trên một instance, dựng reference set và cận chuẩn
   hoá chung, tính chỉ số, so từng cặp cấu hình, rồi xuất CSV.

Hai bước phải tách nhau vì reference set đổi mỗi khi có thêm cấu hình. Thêm cấu hình thì chỉ cần
`analyze` lại, mất vài giây, không phải chạy lại thuật toán.

```powershell
# Chạy cấu hình mặc định, 10 seed lấy từ config
python -m src.runner run --exp ops_arrival --config ox --instance C102 --n 25

# Ghi đè config cho riêng lần chạy này (không sửa config.yaml), dùng --set nhiều lần được
python -m src.runner run --exp ops_arrival --config obx --instance C102 --n 25 --set nsga2.crossover=obx

# Chỉ chạy vài seed
python -m src.runner run --exp thu --config ox --instance case29 --n 29 --seeds 0,1,2

# Phân tích: tên instance viết như tên thư mục, ví dụ C102-25, case29-29
python -m src.runner analyze --exp ops_arrival --instance C102-25
```

Kết quả nằm ở:

```
results/<thí nghiệm>/<instance>/<cấu hình>/seed_00.pkl ... seed_09.pkl, config_used.yaml
results/<thí nghiệm>/<instance>/per_run.csv       chỉ số của từng run
results/<thí nghiệm>/<instance>/summary.csv       trung bình ± độ lệch chuẩn, tương quan giữa 3 mục tiêu
results/<thí nghiệm>/<instance>/pairwise.csv      từng cặp cấu hình: HV, p-value rank-sum, SC hai chiều
results/<thí nghiệm>/<instance>/convergence.csv   HV trung bình qua các thế hệ
```

**Quy tắc quan trọng: mọi cấu hình trong cùng một thí nghiệm phải giải cùng một bài toán.** Chúng chỉ
được khác nhau ở phần thuật toán: toán tử, loại trùng, cách cắt tuyến (`split_rule`), các cải tiến.
Đổi `satisfaction_time`, tham số chi phí, khí thải hay dữ liệu là đổi cách tính mục tiêu, tức đổi bài
toán, nên kết quả không còn so được với nhau. Những thay đổi đó phải chạy ở **thí nghiệm khác**
(`--exp` khác). `analyze` sẽ báo lỗi nếu bị trộn.

`split_rule` thuộc về thuật toán chứ không thuộc về bài toán: f1, f2, f3 được tính trên các tuyến, còn
cách cắt hoán vị thành tuyến chỉ là cách thuật toán tìm ra các tuyến đó. Vì vậy so `capacity` với
`capacity_time`, hay sau này so `dp_split` với baseline, là hợp lệ.

`run` bỏ qua seed nào đã có file, nên chạy dở bị ngắt thì chạy lại lệnh cũ là được. Muốn chạy lại từ đầu
thì thêm `--overwrite`.

`results/` không đưa lên git. Mỗi người tự chạy lại từ cùng config và cùng seed sẽ ra cùng kết quả.

### Quan sát đầu tiên: hai cách tính hài lòng trên case thực tế (13/11)

Chạy baseline 10 seed trên case29 với mỗi cách, ở hai thí nghiệm riêng:

| | `arrival` | `service_start` |
|---|---|---|
| f3 lớn nhất (các seed) | 0.86–0.90 | **1.0000 ở mọi seed** |
| Tương quan f1–f2 trên front | 0.931 | 0.764 |
| Tương quan f1–f3, f2–f3 | 0.577, 0.671 | không tính được: f3 bằng nhau trên cả front |
| DM (độ trải) | 0.93 ± 0.26 | 0.27 ± 0.18 |

Với `service_start`, f3 trên case thực tế gần như luôn bằng 1.0, nên front gần như chỉ còn hai mục
tiêu, đúng như rủi ro đã nêu ở phần giả định. Với `arrival`, f1 và f2 tương quan rất mạnh (0.93), khớp
với lỗi số 2 của bài báo (f2 tỉ lệ với quãng đường). Kết quả đầy đủ ở mục dưới.

## Kết quả baseline giai đoạn 1 (13/11)

**Thiết lập.** NSGA-II baseline với cấu hình mặc định: OX, đột biến `standard`, loại cá thể trùng,
`split_rule: capacity_time`, 80 cá thể, 200 thế hệ. Chạy 10 instance × 10 seed (0–9), với **mỗi** cách
tính hài lòng ở một thí nghiệm riêng: `baseline_arrival` và `baseline_service_start` trong `results/`.
Bảng tổng hợp ở `results/baseline_summary.csv`.

Ghi chú về cột:

- **HV:** trung bình ± độ lệch chuẩn qua 10 seed. HV chuẩn hoá theo các run của chính thí nghiệm đó, nên
  chỉ dùng để xem độ ổn định, không so giữa các instance.
- **f1 ngẫu nhiên:** f1 nhỏ nhất của quần thể ban đầu (hoán vị ngẫu nhiên), trung bình 10 seed.
- **f1, f2, f3 cuối:** giá trị tốt nhất trên front cuối, trung bình 10 seed.

### `satisfaction_time: arrival`

| Instance | HV | HV thế hệ 100 → 200 | f1 ngẫu nhiên → cuối (± std) | f2 cuối | f3 ngẫu nhiên → cuối | Tương quan f1–f2 | Thời gian/run |
|---|---|---|---|---|---|---|---|
| C102-25 | 0.55 ± 0.31 | 0.23 → 0.55 | 3804 → 1349 (± 105) | 167.3 | 0.56 → 0.958 | 0.90 | 2 s |
| R201-25 | 0.86 ± 0.19 | 0.57 → 0.86 | 5133 → 2653 (± 140) | 354.6 | 0.39 → 0.818 | 0.60 | 2 s |
| RC202-25 | 0.87 ± 0.10 | 0.65 → 0.87 | 5334 → 2384 (± 117) | 306.4 | 0.60 → 0.921 | 0.97 | 2 s |
| C102-50 | 0.66 ± 0.24 | 0.18 → 0.66 | 9688 → 4125 (± 256) | 527.8 | 0.48 → 0.860 | 0.88 | 3.5 s |
| R201-50 | 0.78 ± 0.20 | 0.23 → 0.78 | 11146 → 5768 (± 256) | 786.6 | 0.38 → 0.793 | 0.81 | 3.4 s |
| RC202-50 | 0.80 ± 0.14 | 0.42 → 0.80 | 12626 → 6286 (± 296) | 893.5 | 0.60 → 0.901 | 0.98 | 3.4 s |
| C102-100 | 0.85 ± 0.25 | 0.27 → 0.85 | 65559 → 15499 (± 1517) | 1970.3 | 0.33 → 0.641 | 0.10 | 6.5 s |
| R201-100 | 0.91 ± 0.14 | 0.32 → 0.91 | 39287 → 13565 (± 538) | 1731.8 | 0.24 → 0.644 | −0.17 | 6.4 s |
| RC201-100 | 0.76 ± 0.13 | 0.29 → 0.76 | 45377 → 16338 (± 763) | 2152.5 | 0.26 → 0.674 | 0.54 | 6.4 s |
| case29 | 0.79 ± 0.21 | 0.44 → 0.79 | 2920 → 2383 (± 46) | 216.7 | 0.79 → 0.883 | 0.93 | 2.4 s |

Không run nào vượt số xe tối đa.

### `satisfaction_time: service_start`

| Instance | HV | f1 cuối | f3 ngẫu nhiên → cuối | Số điểm trên front |
|---|---|---|---|---|
| C102-25 | 0.47 ± 0.31 | 1507 | 1.000 → 1.000 | 7.7 |
| R201-25 | 0.92 ± 0.27 | 2636 | 1.000 → 1.000 | 6.4 |
| RC202-25 | 0.76 ± 0.54 | 2220 | 1.000 → 1.000 | 3.9 |
| C102-50 | 0.66 ± 0.37 | 4152 | 1.000 → 1.000 | 5.6 |
| R201-50 | 0.63 ± 0.32 | 5497 | 1.000 → 1.000 | 7.3 |
| RC202-50 | 0.57 ± 0.44 | 4987 | 1.000 → 1.000 | 4.6 |
| C102-100 | 0.84 ± 0.22 | 15585 | 0.680 → 0.990 | 11.9 |
| R201-100 | 0.91 ± 0.29 | 13092 | 0.728 → 1.000 | 14.8 |
| RC201-100 | 0.90 ± 0.33 | 15229 | 0.710 → 1.000 | 15.6 |
| case29 | 0.58 ± 0.42 | 2363 | 1.000 → 1.000 | 5.0 |

### Kiểm tra cổng giai đoạn 1

| Điều kiện | Kết quả |
|---|---|
| Test decoder pass | **Đạt.** 87 test, gồm test tính tay và test bất biến |
| Baseline hội tụ (HV tăng qua các thế hệ) | **Đạt.** HV tăng đều ở cả 20 thí nghiệm. Nhưng **chưa hội tụ hẳn**: HV vẫn tăng mạnh từ thế hệ 150 đến 200 ở mọi instance |
| Tốt hơn hẳn lời giải ngẫu nhiên | **Đạt.** f1 nhỏ nhất giảm còn 24–82% so với quần thể ngẫu nhiên ban đầu (C102-100: 65559 → 15499); f3 tăng ở mọi instance với `arrival` |
| Ổn định qua 10 seed | **Đạt ở mức mục tiêu:** độ lệch chuẩn của f1 tốt nhất chỉ 2–10% giá trị trung bình. HV dao động mạnh hơn (độ lệch chuẩn 0.10–0.31) vì front chỉ có 10–30 điểm |

**Kết luận: giai đoạn 1 đạt cổng.**

### Những điều rút ra cho báo cáo và giai đoạn 2

1. **`service_start` làm f3 gần như vô nghĩa.** Với cách cắt tuyến `capacity_time`, ngay cả hoán vị ngẫu
   nhiên cũng đạt f3 = 1.000 trên 7/10 instance. Front chỉ còn 4–15 điểm và HV dao động rất mạnh. Đề
   xuất: **dùng `arrival` cho mọi thí nghiệm chính**, còn `service_start` chỉ đưa vào báo cáo như một
   phân tích độ nhạy. Đã chốt ngày 27/11.
2. **Tương quan f1–f2 phụ thuộc vào phần phạt đến muộn.** Trên 25 và 50 khách, f1 và f2 tương quan rất
   mạnh (0.60–0.98), đúng như lỗi số 2 của bài báo (f2 tỉ lệ với quãng đường). Trên 100 khách, tương quan
   gần 0 hoặc âm (C102-100: 0.10, R201-100: −0.17), vì ở đó f1 bị phần phạt đến muộn F4 chi phối, nên
   không còn đi theo quãng đường.
3. **200 thế hệ chưa đủ để hội tụ.** Các cải tiến ở giai đoạn 2 sẽ dễ cho thấy hiệu quả, nhưng phải so ở
   cùng số lần đánh giá chứ không chỉ cùng số thế hệ (xem phần giai đoạn 3).
4. **So với bài báo** (`data/paper/paper_objectives.csv`, cột NSGA-II): f1 của nhóm thấp hơn nhiều, ví dụ
   C102-100 là 15499 so với 158598 của họ. Nhưng mô hình hai bên khác nhau (cách cắt tuyến, đơn vị thời
   gian, các chỗ sửa công thức), nên chỉ đặt cạnh nhau trong báo cáo, không kết luận "tốt hơn bài báo".

## Kết quả giai đoạn 3: tuning, ablation và cấu hình cuối (27/11)

Số liệu đầy đủ, bảng HV/IGD từng cấu hình và lệnh tái hiện ở **`docs/ablation_results.md`** (bản PDF:
`docs/ablation_results.pdf`). Mục này chỉ ghi các quyết định và lý do.

### Cách làm

- **Năm nhóm cải tiến** được ablation, mỗi nhóm là một bộ ghi đè config trong `scripts/ablation.py`:
  I (`init_smart`, TV2), L (`local_search`, TV2), D (`diversity`, TV3), P (`dp_split` chế độ polish, TV4),
  A (`adaptive_rates`, TV4). `dp_split` và `adaptive_rates` tách thành hai nhóm vì là hai cơ chế độc lập.
- **12 cấu hình**: baseline, chỉ bật từng nhóm (5), bật hết (1), tắt đúng một nhóm (5).
- **Bốn instance**: C102-25, R201-50, RC201-100, case29.
- **Hai ngân sách**, lưu ở hai thí nghiệm riêng (`abl5_g200`, `abl5_g1000`):

  | Ngân sách | Seed | Lý do |
  |---|---|---|
  | 200 thế hệ | 0–19 | bằng bài báo; ở mức này độ lệch chuẩn giữa các seed lớn (HV ± 0.1–0.25), 10 seed chỉ phát hiện được chênh lệch cỡ 1.3 lần độ lệch chuẩn, 20 seed phát hiện được cỡ 0.9 lần; chạy rẻ |
  | 1000 thế hệ | 0–9 | gần hội tụ hơn (200 thế hệ chưa hội tụ, xem giai đoạn 1); độ lệch chuẩn nhỏ đi khoảng một nửa nên 10 seed đủ; gấp đôi seed thì tốn thêm vài giờ |

  Seed 0–9 nằm trong 0–19 nên vẫn so được với kết quả cũ.
- **Tuning dùng seed 100–104**, tách khỏi seed báo cáo, để tham số không bị chỉnh vừa khít với chính các
  seed dùng để báo kết quả.
- Chạy song song 16 tiến trình: 200 thế hệ mất 36 phút, 1000 thế hệ mất 85 phút.

### Các quyết định

| Quyết định | Giá trị | Lý do ngắn |
|---|---|---|
| Thời điểm tính hài lòng | `arrival` | `service_start` làm f3 gần như luôn bằng 1 (xem mục `satisfaction_time`) |
| Số seed | 20 seed ở 200 thế hệ, 10 seed ở 1000 thế hệ | xem bảng ngân sách ở trên |
| I, `init_smart` | **bật**, tỉ lệ nn/tw/random 20/20/60 | đóng góp lớn nhất, không tốn thêm lần đánh giá; tỉ lệ giữ mặc định vì tuning của TV2 không tìm được tỉ lệ thắng đều |
| D, `diversity` | **bật**, `density: sde`, `k: 1`, `archive: false` | không tốn thêm; giúp rõ trên RC201-100 khi chạy lâu, trung tính ở chỗ khác; k và kiểu mật độ chọn bằng tuning (mình và TV4 tuning độc lập, cùng kết luận); archive không đổi gì khi `archive_size` = `n_pop` |
| P, `dp_split` | **bật**, `mode: polish`, `polish_k: 10` | mọi seed trên 3 instance Solomon đều tăng HV (kiểm định cặp), tốn thêm khoảng 5% số lần đánh giá, khoảng 2 lần thời gian; K = 30 không đáng (tuning của TV4) |
| `every_eval` | **không dùng** | trên RC201-100 tốt hơn polish chưa có ý nghĩa (p = 0.055) nhưng chậm hơn khoảng 9 lần |
| A, `adaptive_rates` | **tắt** | không giúp, có chỗ hại (C102-25, 1000 thế hệ: ΔHV −0.151, p = 0.023); tắt A trong tổ hợp gần như luôn tốt hơn; TV4 cũng khuyên tắt |
| L, `local_search` | **tắt** | so cùng số thế hệ thì có ích, nhưng tốn 3.4–7.8 lần số lần đánh giá; so **cùng số lần đánh giá** thì thua việc cho thuật toán chạy thêm thế hệ ở 3/4 instance |

**Cấu hình cuối cho giai đoạn 4: I + D + P, tắt A và L**, khoảng 1.05 lần số lần đánh giá của baseline.
*(Cập nhật 10/12: sau phần làm thêm, cấu hình cuối đổi thành **I + D + P + B**, thêm lai ghép BCRC của TV3, cùng
số lần đánh giá với I + D + P; xem mục "Kết quả giai đoạn 4" và phần kết quả của TV3.)*
Nếu cần báo cấu hình mạnh nhất theo số thế hệ cố định (như cách bài báo so), thì đó là I + L + D + P, nhưng
phải ghi rõ nó tốn 3.4–7.7 lần số lần đánh giá.

### Kết quả tóm tắt

| Nhóm | Đứng riêng so với baseline | Bỏ khỏi tổ hợp thì sao |
|---|---|---|
| I | tốt hơn có ý nghĩa trên 4/4 instance (200 thế hệ) và 3/4 (1000 thế hệ); RC201-100 +0.40 / +0.29 HV | tụt mạnh nhất (200 thế hệ, RC201-100: +0.58 còn +0.21) |
| L | có ý nghĩa trên 3/4 ở 200 thế hệ, mất ý nghĩa ở 1000 thế hệ | tụt vừa; rõ nhất trên case29 |
| D | chỉ có ý nghĩa trên RC201-100 ở 1000 thế hệ (+0.055, p = 0.049) | gần như không đổi (±0.015) |
| P | tăng ở mọi seed (kiểm định cặp), +0.02 đến +0.14 HV trên Solomon; case29 gần như không đổi | tụt nhẹ |
| A | không giúp; hại trên C102-25 ở 1000 thế hệ | bỏ A thì tốt hơn hoặc ngang |

**So cùng chi phí** (thí nghiệm `eqcost`): cấu hình có L chạy 200 thế hệ được so với cấu hình không L chạy
1000 thế hệ, hai bên có số lần đánh giá gần bằng nhau. L đứng riêng thua baseline chạy thêm thế hệ trên cả
4 instance (ΔHV −0.16 đến −0.25); trong tổ hợp, thêm L chỉ thắng trên C102-25 và thua có ý nghĩa ở ba
instance còn lại. Đó là lý do tắt L.

**Số lần đánh giá** (`n_evals`) là số lần gọi decoder để chấm một hoán vị, là thước đo chi phí chuẩn vì
không phụ thuộc máy. Baseline: 80 + 80 × số thế hệ. I, D, A không chấm thêm; P chấm thêm 80 × K = 800 lần
sau thế hệ cuối; L chấm mọi bước đi thử, kể cả bước bị loại. Hạn chế: một lần DP (P, `every_eval`) đắt hơn
một lần split thường, nên với P và `every_eval` phải nhìn thêm thời gian chạy.

### Lỗi phát hiện khi tuning

`diversity.truncate` báo lỗi `np.lexsort` khi `k ≥ 3` và front cuối chỉ cần giữ rất ít cá thể (không đủ k
láng giềng). Với `k = 1` (cấu hình đã chọn) lỗi không xảy ra, nên mọi kết quả ablation không bị ảnh hưởng.
Đã sửa bằng bản của TV4 (merge `feat/tv4-phase4` ngày 27/11): khi không đủ k láng giềng thì mọi cá thể
hoà nhau và bỏ chỉ số nhỏ nhất; với `k = 1, 2` kết quả giữ nguyên như trước.

Cùng lần merge đó, mặc định `dp_split_params.mode` đổi từ `every_eval` sang `polish`, đúng với quyết định
ở bảng trên. Việc này không đổi kết quả baseline vì `dp_split` vẫn mặc định tắt.

### Chạy cấu hình cuối ở giai đoạn 4

`config.yaml` vẫn để mọi cờ cải tiến **tắt** (đúng quy tắc "mặc định là baseline"). Giai đoạn 4 chạy cấu
hình cuối bằng ghi đè, ví dụ:

  ```powershell
  python -m src.runner run --exp final --config IDP --instance C102 --n 25 `
    --set improvements.init_smart=true `
    --set improvements.diversity=true --set improvements.diversity_params.archive=false `
    --set improvements.dp_split=true --set improvements.dp_split_params.mode=polish
  ```

  Bản đầy đủ cho cả 10 instance là `scripts/final_runs.py` (mục dưới).

## Kết quả giai đoạn 4: chạy đầy đủ và so với bài báo (27/11, cập nhật 10/12)

**Cấu hình cuối hiện tại là I+D+P+B** (10/12). Số liệu đầy đủ ở **`docs/final_results_idpb.md`**, hình ở
`docs/figures/final_idpb/`. Bản 27/11 với cấu hình cuối I+D+P giữ nguyên ở `docs/final_results.md` (bản PDF:
`docs/final_results.pdf`), hình ở `docs/figures/final/`; các mục "Cách làm" và "Kết luận chính" bên dưới là của
bản 27/11. Mục này chỉ ghi cách làm và kết luận chính.

### Cập nhật 10/12: cấu hình cuối I+D+P+B

I+D+P+B = I+D+P cộng lai ghép giữ nguyên tuyến BCRC (`route_crossover`, `p_route` = 0.5) của TV3. Các run cũ
của baseline, I+D+P, I+L+D+P giữ nguyên; HV và IGD tính lại vì chuẩn hoá và reference set gộp mọi cấu hình trong
cùng thí nghiệm (ví dụ HV baseline C102-25 ở 200 thế hệ: 0.865 thành 0.838).

- **I+D+P+B hơn NSGA-II gốc có ý nghĩa trên 10/10 instance ở cả 200 và 1000 thế hệ** (HV và IGD, p < 0.005);
  I+D+P chỉ đạt 7/10 ở 1000 thế hệ.
- **So với I+D+P, cùng seed, cùng số lần đánh giá:** HV cao hơn trên 10/10 instance ở 200 thế hệ (p < 0.001),
  7/10 ở 1000 thế hệ (không có ý nghĩa: R201-25, R201-50, RC201-100).
- **Đổi lại một phần f3 trên R và RC:** f2 nhỏ nhất giảm trên mọi instance (R201-100: 1127 → 686 kg ở 1000 thế
  hệ), nhưng f3 lớn nhất giảm có ý nghĩa trên R201-50, R201-100 ở 1000 thế hệ (R201-100: 0.851 → 0.764). Trên
  C102, f3 không giảm.
- **Chi phí:** cùng số lần đánh giá với I+D+P; thời gian 1.2–1.6 lần (đo có đối chứng của TV3).
- **So với bài báo:** mức tăng HV so với NSGA-II của chính mình lớn hơn mức INSGA-III tăng so với NSGA-II của bài
  báo trên 10/10 instance ở 200 thế hệ. case29: f1 nhỏ nhất 2133 (200 thế hệ) so với 2262 của INSGA-III. Vẫn chỉ
  đặt cạnh, không kết luận "tốt hơn bài báo".

Chạy lại (thêm I+D+P+B vào hai thí nghiệm sẵn có, seed đã có thì bỏ qua):

```powershell
python -m scripts.final_runs run --exp final_g200 --seeds 0-19 --configs baseline,IDP,IDPB,ILDP
python -m scripts.final_runs run --exp final_g1000 --seeds 0-9 --configs baseline,IDP,IDPB --set nsga2.n_gen=1000
python -m scripts.final_runs summarize final_g200 final_g1000
python -m scripts.plot_final
```

### Cách làm

| Mục | Giá trị |
|---|---|
| Instance | đủ 9 instance Solomon bài báo dùng (C102, R201, RC202 ở 25 và 50 khách; C102, R201, RC201 ở 100 khách) và case29 |
| Cấu hình | baseline (NSGA-II gốc), **I+D+P** (cấu hình cuối), I+L+D+P (chỉ để tham khảo, chỉ chạy 200 thế hệ) |
| Ngân sách | `final_g200`: 200 thế hệ, seed 0–19 (bằng ngân sách bài báo); `final_g1000`: 1000 thế hệ, seed 0–9 |
| Chạy | `scripts/final_runs.py`: `run` chạy, `summarize` xuất `results/final_summary.csv` |
| Hình | `scripts/plot_final.py`, 11 hình: 5 hình trực quan bài toán (bản đồ, hàm hài lòng, sơ đồ thuật toán, bộ tuyến, lịch giao) và 6 hình kết quả |

```powershell
python -m scripts.final_runs run --exp final_g200 --seeds 0-19 --configs baseline,IDP,ILDP
python -m scripts.final_runs run --exp final_g1000 --seeds 0-9 --configs baseline,IDP --set nsga2.n_gen=1000
python -m scripts.final_runs summarize final_g200 final_g1000
python -m scripts.plot_final
```

800 run trên 16 tiến trình mất khoảng 1 giờ. Mọi lời giải trên front của mọi run đều không vượt đội xe.

### Kết luận chính

- **I+D+P tốt hơn NSGA-II gốc có ý nghĩa thống kê trên 10/10 instance ở 200 thế hệ** (p < 0.001 cả HV và
  IGD) **và 7/10 ở 1000 thế hệ**. Ba instance còn lại (R201-25, RC202-25, case29) là nơi baseline chạy lâu
  cũng gần hội tụ; I+D+P vẫn có HV cao hơn ở cả ba.
- **Càng nhiều khách, cải tiến càng rõ:** ở 200 thế hệ HV tăng 8–37% với 25 khách, 42–100% với 50 khách,
  115–300% với 100 khách. Để đạt HV của baseline chạy 1000 thế hệ, I+D+P chỉ cần 15 thế hệ (C102-100) đến
  493 thế hệ (case29).
- **Chi phí thêm nhỏ:** 5% số lần đánh giá, 1.1–2.3 lần thời gian ở 200 thế hệ (phần polish).
- **So với bài báo, chỉ đặt cạnh, không kết luận "tốt hơn bài báo":**
  - Mức tăng HV của nhóm so với NSGA-II của chính mình cùng chiều với mức INSGA-III tăng so với NSGA-II
    trong bài báo, và lớn hơn trên 7/10 instance. Hai bên chuẩn hoá HV khác nhau nên không so số HV trực tiếp.
  - f1 của nhóm thấp hơn bài báo trên Solomon: 2–6 lần so với INSGA-III, 4–26 lần so với cột NSGA-II của bài
    báo (I+D+P). Nguyên nhân chính là mô hình khác: cách cắt tuyến
    `capacity_time` mở thêm xe để tránh đến muộn, nên tiền phạt F4 nhỏ hơn nhiều.
  - case29 so được sát nhất: f1 nhỏ nhất của nhóm (2224) ngang INSGA-III (2262). f2 nhỏ nhất của nhóm (197)
    cao hơn 140.65 của bài báo, đúng chỗ bài báo tự mâu thuẫn về hệ số phát thải. f3 lớn nhất của nhóm 0.931
    so với 1.000, do nhóm tính hài lòng tại giờ xe đến nên đến sớm cũng bị trừ điểm.

## Bốn cải tiến

| Cải tiến | Ý tưởng | Tác động vào |
|---|---|---|
| Khởi tạo thông minh | trộn nearest-neighbor, sắp theo khung giờ và ngẫu nhiên | quần thể ban đầu |
| Local search | 2-opt và Or-opt trên từng tuyến | sau đột biến |
| Cơ chế đa dạng | SDE hoặc kNN density thay crowding distance, thêm external archive | bước chọn lọc |
| DP split | cắt tuyến tối ưu bằng quy hoạch động, Pc/Pm thích nghi | decoder và toán tử |

Mỗi cải tiến bật tắt bằng một cờ trong `config.yaml` và mặc định tắt. Tắt hết cờ thì chương trình
phải cho đúng kết quả của NSGA-II gốc với cùng seed, để tách được đóng góp của từng cải tiến.

### Hướng dẫn thêm một cải tiến (bàn giao cho TV2, TV3, TV4)

**Những gì đã đóng băng, không được đổi chữ ký:**

```python
load_instance(name, n, cfg=None) -> Instance          # src/instance.py
evaluate(perm, inst) -> (f1, f2, f3)                  # src/decoder.py
evaluate_detail(perm, inst) -> dict                   # src/decoder.py
evaluate_routes_detail(routes, inst) -> dict          # src/decoder.py, tính thẳng từ bộ tuyến
nsga2.run(inst, cfg, seed) -> dict                    # src/nsga2.py
```

Cần thêm thông tin thì thêm trường vào `Instance`, thêm khoá vào kết quả trả về, hoặc viết hàm mới.

**Chỗ gắn từng cải tiến trong code hiện tại:**

| Cải tiến | File riêng | Gắn vào đâu |
|---|---|---|
| `init_smart` | `src/improvements/init_smart.py` | `nsga2.run`, dòng tạo quần thể đầu `pop = [rng.permutation(...) ...]`. Cờ bật thì gọi hàm khởi tạo của mình thay cho dòng đó |
| `local_search` | `src/improvements/local_search.py` | `nsga2.make_offspring`, ngay sau `mutate(c, ...)`, trước khi đưa con vào danh sách |
| `diversity` | `src/improvements/diversity.py` | `nsga2.rank_and_crowding` (thay crowding distance) và `nsga2.select_survivors`. Archive giữ trong vòng lặp của `run`, trả về thêm trong kết quả |
| `dp_split` | `src/improvements/dp_split.py` | `decoder.split`: thêm một cách cắt mới. Pc/Pm thích nghi gắn vào `nsga2.make_offspring` và `nsga2.mutate` |

Mẫu gắn một cải tiến, ví dụ `local_search`:

```python
# trong nsga2.make_offspring
for c in (c1, c2):
    mutate(c, pm, p["mutation"], rng)
    if cfg["improvements"]["local_search"]:
        c = local_search(c, inst, cfg, rng)      # hàm nằm trong src/improvements/local_search.py
    children.append(c)
```

**Bốn quy tắc bắt buộc:**

1. **Cờ tắt thì không đụng tới `rng`.** Mọi lệnh bốc số ngẫu nhiên của cải tiến phải nằm bên trong
   `if cfg["improvements"][...]`. Bốc thừa dù chỉ một lần thì dãy số phía sau lệch đi, và kết quả không
   còn giống baseline với cùng seed.
2. **Chỉ dùng `rng` mà `nsga2.run` truyền vào.** Không tạo `random.Random()` hay
   `np.random.default_rng()` mới.
3. **Tham số mới đặt trong `config.yaml`**, dưới mục `improvements`, ví dụ:

   ```yaml
   improvements:
     local_search: false
     local_search_params:
       p_ls: 0.2
       max_iter: 50
   ```
4. **Mọi đánh giá thêm phải được đếm vào `n_evals`.** `local_search` và `dp_split` gọi decoder nhiều
   lần hơn baseline; không đếm thì phép so sánh ở giai đoạn 3 không công bằng.

**Kiểm tra trước khi push:**

```powershell
python -m pytest tests -v                       # mọi test cũ vẫn phải pass
```

Viết thêm `tests/test_<tên cải tiến>.py`, trong đó có một test so `nsga2.run` với cờ tắt và kết quả
baseline cùng seed, phải giống hệt nhau.

**Chạy so với baseline:**

```powershell
python -m src.runner run --exp tv2_ls --config baseline --instance C102 --n 25
python -m src.runner run --exp tv2_ls --config ls --instance C102 --n 25 --set improvements.local_search=true
python -m src.runner analyze --exp tv2_ls --instance C102-25
```

## Quy ước làm việc

- Mỗi người làm trên một branch riêng, không commit thẳng vào `main`.
- Mọi tham số nằm trong `config.yaml`, không viết cứng số vào code.
- Sửa gì liên quan đến decoder thì chạy `pytest tests/test_decoder.py` trước khi push.
- Báo kết quả luôn dựa trên 10 run, kèm trung bình và độ lệch chuẩn. Khi so hai cấu hình thì dùng
  cùng bộ seed và kiểm định Wilcoxon rank-sum.

## Làm thêm sau giai đoạn 4 (30/11 – 5/12)

Hạn nộp được nới tới 5/12, nên nhóm làm thêm một số hướng cải thiện. Mỗi người có **một việc chính** và
**một thử nghiệm thêm**. Mọi ý dưới đây đều xuất phát từ kết quả nhóm đã chạy: dòng "Căn cứ" ghi rõ số liệu
nào dẫn tới ý đó. Không đặt mục tiêu "phải thắng": thử mà không tốt hơn thì vẫn ghi lại kết quả.

| Thành viên | Việc chính | Thử nghiệm thêm |
|---|---|---|
| TV1 | phân tích, viết báo cáo | độ bền của lời giải khi thời gian chạy bị lệch |
| TV2 | local search giữa các xe | local search một lần ở cuối, như polish |
| TV3 | lai ghép giữ nguyên tuyến | archive lớn hơn quần thể |
| TV4 | vận tốc thay đổi theo giờ trong ngày | chạy DP định kỳ trong quá trình tiến hoá |

### Quy tắc chung

- Mỗi ý có **một cờ trong `config.yaml`, mặc định tắt**. Tắt cờ phải ra **đúng** kết quả cũ với cùng seed,
  giống quy tắc ở giai đoạn 2.
- **Đổi thuật toán** (việc của TV2, TV3 và các thử nghiệm thêm): so với **cấu hình cuối I+D+P** (không phải
  baseline), cùng bộ seed (20 seed ở 200 thế hệ, hoặc 10 seed ở 1000 thế hệ), kiểm định Wilcoxon. Luôn báo kèm
  **số lần đánh giá và thời gian chạy**, để không lặp lại trường hợp local search: thắng khi so cùng số thế hệ
  nhưng thua khi so cùng chi phí.
- **Đổi mô hình** (việc của TV4): chạy ở **thí nghiệm riêng** (`--exp` riêng), thêm khoá mới vào `MODEL_KEYS`
  trong `src/runner.py`. Không thay kết quả chính, vì kết quả chính là mô hình bài báo, dùng để so với bài báo.
- Code mới có test riêng; sửa gì đụng tới decoder thì chạy `pytest tests/test_decoder.py`.

### TV1: phân tích và báo cáo

**Việc chính.**

1. **Nói rõ rằng bài toán gốc thực chất chỉ có khoảng hai chiều.**
   Căn cứ: với vận tốc cố định, f2 = 0.679 kg/km × tổng km, tức chỉ là một phần của f1 (F1 và F3 cũng tỉ lệ
   với km). Tương quan f1–f2 trên front baseline là 0.60–0.98 ở 25 và 50 khách, 0.93 trên case29; ở 100 khách
   gần 0 chỉ vì tiền phạt sai giờ F4 lấn át f1 (mục "Kết quả baseline giai đoạn 1"). Khi TV4 làm xong vận tốc
   theo giờ, đặt hai con số "trước và sau" cạnh nhau.
2. **Ghi các lỗi của bài Wang 2026** (bài mở rộng của cùng nhóm tác giả, xem "Tài liệu tham khảo thêm" bên dưới):
   công thức khí thải vẫn dùng v³ như bài gốc; Table 5 có số của hai biến thể trùng y hệt cột NSGA-III và NSGA-II
   ở Table 8; cùng thuật toán mà Table 6 và Table 9 cho số khác nhau; Table 14 thiếu khách 9 (tuyến 2 đúng ra là
   0-17-29-9-0, dài 54.28 km); Table 15 cột độ dài bị lệch dòng từ tuyến 8. Table 16 khớp hoàn toàn với dữ liệu
   case29 của nhóm.
3. Sau khi TV4 xong: kiểm tra I+D+P còn tốt hơn baseline trên mô hình vận tốc theo giờ không.

**Thử nghiệm thêm: độ bền của lời giải.**

- *Ý tưởng:* giữ nguyên bộ tuyến của các lời giải trên front cuối (lấy từ `results/`, không chạy lại thuật
  toán), mô phỏng nhiều lần với thời gian chạy và thời gian dỡ hàng lệch ngẫu nhiên, rồi đo chi phí, mức hài lòng
  và tỉ lệ khách bị giao muộn.
- *Căn cứ:* mọi kết quả hiện tại tính với thời gian cố định. Lời giải chi phí nhỏ nhất trên case29 dùng đúng
  8 xe, bằng số xe tối thiểu theo tải trọng (hình f04), tức lịch giao không có chỗ dư.
- *Câu hỏi:* lời giải rẻ nhất có phải mong manh nhất không; front của I+D+P có kém bền hơn baseline không.

#### Kết quả TV1 (11/12)

**Báo cáo.** Bản Word được viết lại bằng LaTeX theo quy chuẩn trình bày của trường, ở `docs/bao_cao/` (mở
`main.tex`, biên dịch XeLaTeX + biber; bản đã biên dịch là `main.pdf`). Cấu trúc: chương 1–2 giới thiệu và cơ sở
lý thuyết; Phần I (chương 3–8) bài toán gốc và cấu hình I+D+P; Phần II (chương 9–11) cải tiến thêm, cấu hình cuối
I+D+P+B, vận tốc theo giờ, độ bền; chương 12 kết luận. Số liệu lấy từ các file trong `docs/` và `results/`.

**Vận tốc theo giờ có thêm I+D+P+B** (case29; HV chuẩn hoá trong riêng từng thí nghiệm, nên số baseline và I+D+P
khác bảng của TV4 ở trên vì giờ chuẩn hoá gộp thêm I+D+P+B).

| Thí nghiệm | baseline | I+D+P | I+D+P+B | p: I+D+P+B / baseline | p: I+D+P+B / I+D+P |
|---|---|---|---|---|---|
| vận tốc hằng, 200 thế hệ | 0.612 ± 0.095 | 0.765 ± 0.066 | 0.939 ± 0.090 | <0.001 | <0.001 |
| theo giờ, 200 thế hệ | 0.557 ± 0.078 | 0.754 ± 0.069 | 0.893 ± 0.093 | <0.001 | <0.001 |
| theo giờ, rời muộn nhất, 200 thế hệ | 0.366 ± 0.112 | 0.705 ± 0.125 | 0.912 ± 0.140 | <0.001 | <0.001 |
| vận tốc hằng, 1000 thế hệ | 0.683 ± 0.117 | 0.724 ± 0.080 | 0.916 ± 0.108 | 0.0015 | 0.0009 |
| theo giờ, 1000 thế hệ | 0.629 ± 0.076 | 0.720 ± 0.101 | 0.885 ± 0.114 | <0.001 | 0.008 |

I+D+P+B hơn cả baseline và I+D+P ở cả năm thí nghiệm. I+D+P so với baseline ở 1000 thế hệ: p = 0.33 (vận tốc
hằng), 0.049 (theo giờ). Tương quan f1–f2 gộp của I+D+P+B thấp hơn hẳn I+D+P ngay cả khi vận tốc hằng (0.787 so
với 0.957), tức tương quan phụ thuộc cả hình dạng front thuật toán tìm được; khi so trước và sau đổi mô hình phải
giữ cùng một cấu hình. Với luật rời muộn nhất, tương quan gộp của I+D+P+B là −0.211.

Chạy lại: dùng đúng các lệnh `tdsp_*` ở phần kết quả TV4, đổi `--configs baseline,IDP` thành
`--configs baseline,IDP,IDPB` (seed đã có thì bỏ qua).

**Thử nghiệm độ bền** (`scripts/robustness.py`, kết quả ở `results/robust/`, báo cáo chương 11).

- *Cách làm:* lấy front cuối của `final_g1000` (baseline, I+D+P, I+D+P+B; 10 instance; khoảng 17 000 bộ tuyến
  khác nhau). Thời gian chạy vào khách c và thời gian dỡ hàng tại c nhân với hệ số ngẫu nhiên đều trên
  [1 − σ, 1 + σ], σ ∈ {0.1, 0.2, 0.3}, 200 lần mô phỏng, mọi lời giải dùng chung một bộ số ngẫu nhiên. Tuyến giữ
  nguyên nên chỉ F4 (trong f1) và f3 đổi. Kiểm tra: với hệ số 1, mô phỏng cho lại đúng F4, f3 của decoder.
- *Kết quả* (Δ = mức mất trung bình trên front, σ = 0.2, rank-sum qua 10 seed so với baseline):
  - **C102-50, C102-100:** front của I+D+P và I+D+P+B mất nhiều hơn baseline ở mọi σ (p ≤ 0.02); C102-100:
    Δf1 292 so với 117, Δf3 0.075 so với 0.043. Lý do: lời giải của cải tiến rẻ hơn nhờ xếp lịch sát khung giờ.
    Dù vậy sau khi nhiễu vẫn rẻ hơn nhiều: min f1 của I+D+P+B 4315 → 4669, của baseline 10 396 → 10 497.
  - **R201-50, R201-100, RC202-50, RC201-100:** I+D+P+B bền hơn baseline (p ≤ 0.023); R201-100 Δf3 0.0025 so
    với 0.0072. f3 của I+D+P+B trên R/RC thấp hơn, nên ít khách nằm sát mép khung.
  - **25 khách và case29:** phần lớn không khác có ý nghĩa.
  - Trong một front, Δf3 tương quan mạnh với f3 danh định (Spearman trung vị 0.75–0.89 tuỳ cấu hình và σ):
    lời giải càng nhiều khách đúng giờ càng có nhiều thứ để mất.
  - Thứ hạng giữa ba cấu hình theo f1 không đổi dưới nhiễu ở mọi instance. Theo f3 có hai chỗ đảo trên C102,
    nơi f3 danh định chỉ chênh dưới 0.01 (C102-25 max f3: I+D+P+B 0.992 → 0.915, baseline 0.985 → 0.919).
- *Hạn chế:* nhiễu đều, đối xứng, độc lập giữa các chặng; tuyến cố định, không điều phối lại; không có giờ đóng
  cửa kho; chỉ đánh giá sau tối ưu, chưa tối ưu bền vững.

Chạy lại (cần có `results/final_g1000` với ba cấu hình baseline, IDP, IDPB; khoảng 2.5 phút trên 10 tiến trình):

```powershell
$env:PYTHONUTF8=1
python -m scripts.robustness run
python -m scripts.robustness report > results/robust/report.txt
python -m scripts.robustness plot     # hình docs/bao_cao/hinh/robust_df3.png
```

Chạy lại ngày 11/12 từ repo: bốn file CSV trùng hoàn toàn với lần chạy đầu, hình trùng từng byte.

### TV2: local search giữa các xe

**Việc chính: local search thao tác trực tiếp trên bộ tuyến**, chuyển hoặc đổi khách giữa hai xe (relocate,
swap, 2-opt\*), thay vì chỉ đảo thứ tự trong một tuyến như cải tiến L hiện tại.

- *Căn cứ:* bản `reject` của L bị loại 71–88% bước đi, vì nối tuyến lại rồi cắt lại thì ra bộ tuyến khác. So cùng
  chi phí (thí nghiệm `eqcost`), L đứng riêng thua baseline chạy thêm thế hệ, ΔHV −0.16 đến −0.25. L hiện chỉ sửa
  bên trong một tuyến; chưa có toán tử nào chia lại khách giữa các xe.

**Thử nghiệm thêm: local search một lần ở cuối, như cách polish làm.**

- *Ý tưởng:* không chạy L ở mọi thế hệ, chỉ chạy một lần trên quần thể cuối.
- *Căn cứ:* L chạy mọi thế hệ tốn 3.4–7.8 lần số lần đánh giá của baseline. P chỉ chạy một lần ở cuối, tốn thêm
  khoảng 5% số lần đánh giá, và tăng HV ở mọi seed. Trong ablation, bỏ L khỏi tổ hợp vẫn làm HV giảm, tức L vẫn tìm
  được cải thiện; vấn đề nằm ở chi phí.
- *Câu hỏi:* có giữ được phần lợi của L mà bỏ được phần chi phí không.

#### Kết quả TV2 (nhánh `feat/tv2-inter-route`, 1/12; TV1 chạy lại kiểm tra 9/12)

Chi tiết đầy đủ ở `docs/tv2_extra_results.md`, số theo từng seed ở `docs/tv2_extra/`.

**Đã làm gì.**

- `route_ls` (cờ `improvements.route_ls`, tham số `route_ls_params`, code `src/improvements/route_ls.py`):
  - sau đột biến, mỗi con có xác suất `p_ls` = 0.2 được chạy local search trên **bộ tuyến**, với ba toán tử giữa
    hai xe: relocate, swap, 2-opt\*;
  - mỗi lần thử chỉ tính lại hai tuyến bị đổi (`dp_split.route_cost_terms`); lời giải cuối vẫn được chấm lại đầy
    đủ bằng `evaluate_routes_detail`;
  - lời giải được cải thiện **giữ bộ tuyến mới** (`R[i]`), không nối lại rồi cắt lại, nên không còn bị loại vì
    cắt lại ra bộ tuyến khác như L;
  - không bật cùng `local_search` hay archive của TV3 được (code báo lỗi).
- `final_ls` (cờ `improvements.final_ls`): chạy cùng local search đó một lần trên front cuối (sau polish), như
  cách P làm. Hai biến thể: `IDP_F2` (3 toán tử giữa xe) và `IDP_F5` (thêm 2-opt và Or-opt trong tuyến).
- Cách đếm số lần đánh giá **bảo thủ**: mỗi ứng viên tính là một lần, dù chỉ tính lại hai tuyến. Vì vậy với
  `route_ls` phải nhìn thêm thời gian chạy.

**Kiểm tra (TV1, 9/12).**

- `pytest` 501 test pass.
- Tắt cả hai cờ: kết quả trùng từng bit với `results/final_g200` (case29, R201-50, C102-25; baseline và I+D+P;
  seed 0–1).
- Chạy lại toàn bộ thí nghiệm `tv2x_g200` (800 lượt chạy, 36 phút trên máy 20 luồng, lưu ở `results/tv2x_g200`):
  mọi cấu hình có số thế hệ cố định **trùng từng seed** với số TV2 nộp (f1 nhỏ nhất, f2 nhỏ nhất, f3 lớn nhất, số
  điểm front, số lần đánh giá). Chỉ hai cấu hình "cùng thời gian" khác, vì số thế hệ của chúng tính theo thời gian
  đo trên từng máy.

**So với I+D+P ở cùng 200 thế hệ** (20 seed). Ô ghi ΔHV, số seed thắng trên 20, p (rank-sum). Số của lần chạy lại.

| Instance | I+D+P (HV) | `IDP_R` | `IDP_Rp005` | `IDP_F2` | `IDP_F5` | `ILDP` (L cũ) |
|---|---|---|---|---|---|---|
| C102-25 | 1.043 | +0.098 (20, p<0.001) | +0.074 (19, p<0.001) | +0.009 (18, p=0.10) | +0.013 (20, p=0.23) | +0.074 (20, p<0.001) |
| R201-50 | 0.863 | +0.139 (20, p<0.001) | +0.045 (16, p=0.009) | +0.022 (20, p=0.18) | +0.020 (20, p=0.18) | +0.124 (19, p<0.001) |
| RC201-100 | 0.673 | +0.091 (17, p<0.001) | +0.036 (13, p=0.035) | +0.012 (20, p=0.42) | +0.014 (20, p=0.36) | +0.102 (18, p<0.001) |
| case29-29 | 0.729 | +0.142 (18, p<0.001) | +0.112 (16, p<0.001) | +0.010 (20, p=0.48) | +0.006 (19, p=0.58) | +0.069 (15, p=0.008) |
| Số lần đánh giá / I+D+P | 1 | 8.1–8.6 | 2.8–2.9 | 1.03–1.17 | 1.03–1.17 | 3.2–6.6 |
| Thời gian / I+D+P (máy TV1) | 1 | 1.6–3.3 | 1.2–1.6 | 1.01–1.06 | 0.98–1.06 | 2.4–5.4 |

`IDP_Rp005` là `route_ls` với `p_ls` = 0.05.

**So cùng chi phí**: I+D+P được chạy thêm thế hệ cho tới khi bằng chi phí của `IDP_R`. Ô ghi ΔHV của `IDP_R`,
số seed thắng, p.

| Instance | cùng số lần đánh giá (`IDP_eqR`) | cùng thời gian, máy TV2 | cùng thời gian, máy TV1 |
|---|---|---|---|
| C102-25 | thắng: +0.062, 20/20, p<0.001 | thắng: +0.076, 20/20, p<0.001 | thắng: +0.073, 20/20, p<0.001 |
| R201-50 | **thua**: −0.102, 1/20, p<0.001 | thắng: +0.074, 17/20, p<0.001 | thắng: +0.038, 15/20, p=0.005 |
| RC201-100 | **thua**: −0.127, 0/20, p<0.001 | thắng: +0.079, 17/20, p<0.001 | thắng: +0.046, 16/20, p=0.010 |
| case29-29 | **thua**: −0.050, 5/20, p=0.027 | thắng: +0.068, 14/20, p=0.008 | thắng: +0.075, 14/20, p=0.003 |

Với `IDP_Rp005`, phép so cùng thời gian **không tái lập được** trên 2/4 instance: máy TV2 thắng ở R201-50
(p=0.025) và RC201-100 (p=0.002), máy TV1 thì ngang (p=0.15 và p=0.98).

**Kết luận.**

1. So cùng số thế hệ, `route_ls` tốt hơn I+D+P rõ trên cả 4 instance (ΔHV +0.09 đến +0.14, p<0.001), ngang hoặc
   hơn L cũ mà chạy nhanh hơn L cũ (RC201-100: 67 s so với 232 s).
2. So cùng số lần đánh giá, `route_ls` lặp lại đúng vấn đề của L: thắng C102-25, thua ba instance còn lại.
3. So cùng thời gian, `route_ls` thắng cả 4 instance, nhưng biên độ phụ thuộc máy (R201-50 +0.074 trên máy TV2,
   +0.038 trên máy TV1), và với `p_ls` = 0.05 thì kết luận đổi theo máy. Thời gian đo khi 16 tiến trình chạy song
   song, nên đây là bằng chứng yếu hơn phép so theo số lần đánh giá.
4. `final_ls` tăng HV ít (+0.006 đến +0.022). Hầu như seed nào cũng tăng (kiểm định ghép cặp signed-rank
   p<0.001, hợp lý vì là cùng một run trước và sau), nhưng rank-sum không có ý nghĩa ở instance nào. Tốn thêm 3–17%
   số lần đánh giá, thời gian gần như không đổi.
5. Trên case29, 68% bước đi của `route_ls` bị loại vì vượt tải: xe đã gần đầy (8–9 xe cho 31.32 tấn, tối thiểu 8).

**Quyết định.** Cấu hình cuối **giữ I+D+P**, `route_ls` và `final_ls` để tắt. Lý do: giai đoạn 3 đã tắt L vì thua
khi so cùng số lần đánh giá, nên `route_ls` phải theo cùng quy ước; còn phép so cùng thời gian không ổn định giữa
hai máy. Báo cáo ghi `route_ls` như thí nghiệm thêm, đặt cả ba cách so (cùng thế hệ, cùng số lần đánh giá, cùng
thời gian) cạnh nhau và nói rõ kết luận đổi theo cách tính chi phí.

Chạy lại:

```powershell
$env:OMP_NUM_THREADS=1; $env:PYTHONUTF8=1
python -m scripts.tv2_extra_runs run --exp tv2x_g200 --seeds 0-19 --configs IDP,IDP_R,IDP_Rp005,IDP_F2,IDP_F5,ILDP
python -m scripts.tv2_extra_runs eqcost --exp tv2x_g200 --seeds 0-19 --like IDP_R
python -m scripts.tv2_extra_runs eqcost --exp tv2x_g200 --seeds 0-19 --like IDP_Rp005
python -m scripts.tv2_extra_runs eqtime --exp tv2x_g200 --seeds 0-19 --like IDP_R
python -m scripts.tv2_extra_runs eqtime --exp tv2x_g200 --seeds 0-19 --like IDP_Rp005
python -m scripts.tv2_extra_runs summarize tv2x_g200 --ref IDP
```

### TV3: lai ghép giữ nguyên tuyến

**Việc chính: lai ghép theo tuyến**, ví dụ BCRC (best cost route crossover): con nhận nguyên một số tuyến của
cha mẹ, rồi chèn các khách còn lại.

- *Căn cứ:* OX thắng OBX rõ rệt (HV C102-25 0.890 so với 0.542; R201-50 0.980 so với 0.401; mục "Thí nghiệm:
  chọn toán tử lai ghép và đột biến"). Lý do nhóm đã nêu là OX giữ nguyên một đoạn liền của cha mẹ. Lai ghép theo
  tuyến giữ cấu trúc ở mức cả tuyến. Đây là giả thuyết suy từ kết quả đó, thí nghiệm sẽ trả lời.

**Thử nghiệm thêm: archive lớn hơn quần thể.**

- *Ý tưởng:* bật archive mà TV3 đã viết, với sức chứa lớn hơn `n_pop` (ví dụ 160 hoặc 240); kết quả cuối lấy từ
  archive.
- *Căn cứ:* với I+D+P (1000 thế hệ), front trước bước polish gần như lấp đầy quần thể: case29 trung bình 77.8/80,
  R201-50 65.6, R201-100 63.1; cả sáu instance đã đo đều có run đạt đủ 80/80. Khi đó mỗi thế hệ thuật toán phải
  bỏ bớt lời giải không bị trội chỉ vì hết chỗ. Archive cùng sức chứa 80 thì không đổi gì (mục "Kết quả giai đoạn
  3"); sức chứa lớn hơn chưa được thử.
- *Câu hỏi:* giữ thêm lời giải có làm front đầy đủ hơn không, nhất là trên case29.

**Kết quả** (`docs/tv3_extra_results.md`):

- BCRC (`route_crossover`, `p_route` = 0.5) hơn I+D+P trên 4/4 instance ở 200 thế hệ (ΔHV +0.09 đến +0.18,
  p < 10⁻⁴) và 3/4 ở 1000 thế hệ, với cùng số lần đánh giá. Thời gian chạy tăng 1.2–1.6 lần.
- Archive 160/240 không đổi gì. Trên case29, front 77.8/80 chỉ có 23.8 vector mục tiêu khác nhau.

**Quyết định (10/12).** BCRC được đưa vào cấu hình cuối, thành **I+D+P+B**: thắng I+D+P khi so cùng số lần đánh
giá (khác `route_ls` của TV2, vốn chỉ thắng khi so cùng số thế hệ). Đã chạy I+D+P+B trên đủ 10 instance ở cả hai
ngân sách, kết quả ở mục "Kết quả giai đoạn 4". Archive lớn để tắt.

### TV4: vận tốc thay đổi theo giờ trong ngày

**Việc chính: cho vận tốc phụ thuộc giờ**, theo hàm θ(t) của bài Wang 2026 (trời nắng): v = (1 − θ(t)) × 40 km/h,
khoảng 40 km/h lúc 6:00, 22 km/h lúc 8:00, 30 km/h lúc 12:00.

- *Căn cứ:* với vận tốc cố định, f2 trùng với số km (mục TV1 ở trên). Theo công thức MEET đã sửa, hệ số phát thải
  là 679 g/km ở 40 km/h nhưng 1033 g/km ở 22 km/h. Khi vận tốc đổi theo giờ, cùng một quãng đường chạy giờ cao điểm
  thải nhiều hơn, trong khi f1 không đổi (F1 của bài gốc không phụ thuộc vận tốc), nên f2 trở thành mục tiêu riêng.
  Bài Wang 2026 dùng đúng dữ liệu case29 của nhóm.
- *Cách làm gợi ý:*
  - Gom việc tính "đi từ i sang j, xuất phát lúc t, thì đến lúc nào và thải bao nhiêu" vào **một hàm**. Ba chỗ
    đang tự tính giờ đến bằng `c / v` phải cùng gọi hàm đó: `evaluate_routes_detail`, `split_capacity_time` và
    trạng thái tuyến trong `dp_split`. `local_search` chấm qua decoder nên tự theo, không phải sửa.
  - Chia ngày thành các ô ngắn (ví dụ 15 phút), trong mỗi ô vận tốc cố định; chặng nào vắt qua nhiều ô thì tính
    từng đoạn. Cách này đảm bảo xe xuất phát muộn hơn không bao giờ đến sớm hơn, và tính tay kiểm được.
  - Giữ nguyên f1, f2, f3 của bài gốc và các chỉnh sửa ở mục 3 của nhóm; chỉ thay vận tốc.
  - Làm case29 trước (giờ là giờ thật, xe rời kho 6:00). Solomon cần tự quy ước phút 0 ứng với mấy giờ, nên để sau.
  - Chạy baseline và I+D+P (20 seed ở 200 thế hệ, 10 seed ở 1000 thế hệ). Đo tương quan f1–f2 (hiện là 0.93),
    và xem lời giải ít khí thải có né giờ cao điểm không.
- *Các bước tiếp theo, nếu còn thời gian:*
  - **Cho xe chọn giờ xuất phát.** Căn cứ: lời giải hài lòng lớn nhất trên case29 mất điểm vì đúng 2 khách bị
    xe đến trước giờ mở khung (xe rời kho 6:00, khung của họ mở 7:30 và 8:00), nên f3 = 0.931 (hình f05).
  - Kịch bản thời tiết khác (mưa, sương mù): chỉ đổi bảng θ trong config.

**Thử nghiệm thêm: chạy DP định kỳ trong quá trình tiến hoá.**

- *Ý tưởng:* hiện có hai thái cực: polish (DP một lần ở cuối) và `every_eval` (DP ở mọi lần chấm). Thử mức ở
  giữa: DP mỗi N thế hệ, hoặc chỉ cho cá thể thuộc front 1.
- *Căn cứ:* trên RC201-100, `every_eval` hơn polish +0.061 HV, p = 0.055 (gần có ý nghĩa), nhưng tốn khoảng 9
  lần thời gian của polish (`docs/ablation_results.md` mục 7).
- *Câu hỏi:* có mức nào giữ được phần lợi của `every_eval` với chi phí gần polish không.

#### Kết quả TV4 (nhánh `feat/tv4-time-speed`, 2/12; TV1 chạy lại kiểm tra 9/12)

Chi tiết đầy đủ ở `docs/tv4_time_speed.md` và `docs/tv4_periodic_dp.md`.

**Đã làm gì.**

- **Vận tốc theo giờ** (khoá `speed_model` trong config, mặc định `type: constant`; code `src/speed.py`):
  - v(t) = (1 − θ(t)) × 40 km/h, θ(t) của Wang 2026, trời nắng;
  - ngày chia thành ô 15 phút, trong ô vận tốc bằng v tại giữa ô, chặng vắt qua nhiều ô thì tính từng đoạn
    (quy ước của nhóm, bài Wang không nói); xe rời muộn hơn không bao giờ đến sớm hơn;
  - một hàm `travel()` duy nhất tính giờ đến và khí thải của một chặng, dùng chung cho `evaluate_routes_detail`,
    `split_capacity_time` và `dp_split`;
  - f1, f3 và các chỉnh sửa ở mục "Chỉnh sửa bài báo" giữ nguyên, chỉ vận tốc đổi; khí thải cộng theo từng đoạn;
  - `speed_model` đã thêm vào `MODEL_KEYS`, mỗi thí nghiệm có `--exp` riêng; mới chạy case29 (Solomon cần chọn
    phút 0 ứng với mấy giờ, khoá `speed_model.day_start_hour`, hiện để trống thì báo lỗi).
- **Luật giờ rời kho** (`speed_model.depart_rule`, chỉ dùng được với vận tốc theo giờ):
  - `fixed` (mặc định): mọi xe rời kho lúc 6:00 như trước;
  - `latest_feasible`: mỗi xe rời kho **muộn nhất** sao cho đến khách đầu không sau ETa, nhưng không sớm hơn 6:00.
    Đây là một luật cố định, thuật toán không được chọn giờ rời. Giờ rời chỉ phụ thuộc khách đầu, nên DP vẫn chính xác.
- **DP định kỳ** (`dp_split_params.mode: periodic`, `dp_period`, `dp_scope`): tiến hoá như baseline, mỗi N thế hệ
  chạy bước polish trên front 1 và thêm các lời giải DP vào quần thể trước bước chọn lọc.

**Kiểm tra (TV1, 9/12).**

- `pytest` 490 test pass trên nhánh; sau khi merge với TV2 là 554 test pass.
- Tắt cờ (vận tốc hằng, `fixed`, polish): trùng từng bit với `results/final_g200` (case29, R201-50, C102-25;
  baseline và I+D+P; seed 0–1), cả trước và sau khi merge với TV2.
- Chạy lại toàn bộ thí nghiệm (`tdsp_*` và `dp_periodic`, lưu ở `results/`): mọi số trong hai file tài liệu của
  TV4 **trùng đến chữ số cuối**, trừ cột thời gian chạy (khác máy).
- Bật cùng lúc cờ của TV2 và TV4 (`route_ls` + periodic, `route_ls` + `final_ls` + vận tốc theo giờ, periodic +
  `final_ls` + rời muộn nhất): chạy được, mọi cá thể cuối chấm lại ra đúng F đã lưu.
- TV4 không có `results/final_g200` nên đã chạy lại bản vận tốc hằng để so (`tdsp_const_*`). TV1 đối chiếu: tương
  quan f1–f2 gộp của bản chạy lại (0.944 baseline, 0.957 I+D+P) trùng với `final_g200`. Số 0.93 ghi ở mục TV1 phía
  trên là của baseline giai đoạn 1 (code và seed khác).

**1. I+D+P vẫn hơn baseline trên mô hình vận tốc theo giờ** (case29; HV chuẩn hoá trong riêng từng thí nghiệm).

| Thí nghiệm | baseline (HV) | I+D+P (HV) | p (HV) | p (IGD) |
|---|---|---|---|---|
| 200 thế hệ, 20 seed | 0.691 ± 0.099 | 0.940 ± 0.087 | <0.001 | <0.001 |
| 1000 thế hệ, 10 seed | 0.671 ± 0.085 | 0.776 ± 0.112 | 0.041 | 0.059 |
| rời muộn nhất, 200 thế hệ, 20 seed | 0.471 ± 0.147 | 0.917 ± 0.166 | <0.001 | <0.001 |

**2. Tương quan f1–f2 trên front cuối** (200 thế hệ, 20 seed). "Gộp": Pearson trên điểm front của mọi seed gộp lại.
"Theo run": tính trong từng run rồi lấy trung bình, phản ánh đánh đổi bên trong một front.

| Cấu hình | vận tốc hằng: gộp / theo run | theo giờ, rời 6:00: gộp / theo run | theo giờ, rời muộn nhất: gộp / theo run |
|---|---|---|---|
| baseline | 0.944 / 0.917 ± 0.099 | 0.919 / 0.739 ± 0.428 | 0.176 / −0.580 ± 0.368 |
| I+D+P | 0.957 / 0.727 ± 0.258 | 0.925 / 0.708 ± 0.410 | 0.170 / −0.729 ± 0.132 |

**3. Giá trị tốt nhất** (I+D+P, 200 thế hệ, trung bình qua 20 seed).

| Mô hình | min f1 | min f2 (kg) | max f3 |
|---|---|---|---|
| vận tốc hằng | 2309.9 | 204.2 | 0.866 |
| theo giờ, rời 6:00 | 2292.0 | 257.6 | 0.890 |
| theo giờ, rời muộn nhất | 2196.3 | 261.3 | 1.000 (mọi seed) |

**4. DP định kỳ** (vận tốc hằng, nền I+D, 20 seed; ΔHV và p so với P, rank-sum; thời gian là tỉ lệ so với P).

| Instance | EE (DP mọi lần chấm) | N10 | N25 | N50 |
|---|---|---|---|---|
| RC201-100 | +0.146, p<0.001, 15–21× | −0.032, p=0.08, 8.1–11.8× | −0.029, p=0.13, 3.6–5.6× | −0.024, p=0.23, 2.1–2.5× |
| R201-50 | +0.069, p<0.001, 10–14× | +0.000, p=0.85, 5.6–7.1× | +0.003, p=0.91, 2.6–3.0× | +0.004, p=0.57, 1.6–1.9× |

(Cột thời gian ghi khoảng giữa máy TV4 và máy TV1.)

**Kết luận.**

1. **Chỉ đổi vận tốc theo giờ thì f2 chưa tách khỏi f1.** Khi mọi xe rời kho 6:00, tương quan gộp chỉ giảm
   0.03 (0.957 → 0.925); gần như mọi km nằm trong 6h–12h nên mọi tuyến chịu cùng một dải vận tốc, và km vẫn quyết
   định cả f1 lẫn f2. Lời giải min f2 có né giờ chậm nhưng rất ít: thấp hơn min f1 khoảng 1% g CO2/km (6.6–9.5
   g/km, p<0.005). Vì vậy câu "đổi vận tốc thì bài toán về đúng ba mục tiêu" (mục TV1 ở trên) **không đúng** ở
   dạng này.
2. **f2 tuyệt đối tăng khoảng 25%** (204 → 258 kg) vì xe chạy ở 22–30 km/h, nơi hệ số phát thải cao hơn ở 40 km/h;
   f1 gần như không đổi vì F1 (nhiên liệu) của bài gốc không phụ thuộc vận tốc.
3. **Với luật rời muộn nhất, tương quan theo run chuyển sang âm** (−0.73 với I+D+P): trong một front, f1 và f2
   đánh đổi nhau thật. Nhưng phần lớn thay đổi đến từ chính luật: min f1 giảm 4% chủ yếu vì phạt đến sớm giảm từ
   91 xuống 4.4 CNY, f3 = 1.0 ở mọi seed nên mục tiêu f3 bão hoà. Luật này chưa chạy được với vận tốc hằng, nên
   **chưa tách được** phần nào do luật, phần nào do vận tốc. Trong mô hình này xe chờ không tốn nhiên liệu hay
   khí thải, nên rời muộn không bị tính chi phí gì.
4. **I+D+P vẫn hơn baseline** trên cả ba mô hình. Ở 1000 thế hệ khoảng cách nhỏ hơn và chỉ 10 seed (p = 0.041).
5. **DP định kỳ không giữ được phần lợi của `every_eval`**: trên RC201-100 cả ba mức N còn thấp hơn P (không có ý
   nghĩa thống kê), trên R201-50 giữ được 1–6% phần lợi; chi phí tăng gần tuyến tính theo số lần gọi DP. Cấu hình
   cuối giữ P (polish).

**Quyết định.**

- Mô hình chính **giữ vận tốc hằng** (để so với bài báo). Vận tốc theo giờ là thí nghiệm riêng trong báo cáo.
- DP vẫn ở chế độ polish. (Lúc đó cấu hình cuối là I+D+P; từ 10/12 là I+D+P+B, và các thí nghiệm `tdsp_*` đã
  chạy thêm I+D+P+B, xem kết quả ở mục TV1.)
- Luật `latest_feasible` là một thay đổi mô hình, **nhóm chưa chốt** có đưa vào báo cáo không. Nếu đưa vào thì
  phải gọi đúng là "một luật giờ rời cố định", không phải "xe chọn giờ rời tối ưu", và nên chạy thêm bản đối chứng
  vận tốc hằng + rời muộn nhất (khi vận tốc hằng, giờ rời muộn nhất là ETa − d/v·60) để tách tác dụng của luật khỏi
  tác dụng của vận tốc.

Chạy lại (PowerShell, đặt `$env:OMP_NUM_THREADS=1; $env:PYTHONUTF8=1` trước):

```powershell
python -m scripts.final_runs run --exp tdsp_g200  --seeds 0-19 --configs baseline,IDP --instances case29-29 --set speed_model.type=time_dependent
python -m scripts.final_runs run --exp tdsp_g1000 --seeds 0-9  --configs baseline,IDP --instances case29-29 --set speed_model.type=time_dependent --set nsga2.n_gen=1000
python -m scripts.final_runs run --exp tdsp_const_g200  --seeds 0-19 --configs baseline,IDP --instances case29-29
python -m scripts.final_runs run --exp tdsp_const_g1000 --seeds 0-9  --configs baseline,IDP --instances case29-29 --set nsga2.n_gen=1000
python -m scripts.final_runs run --exp tdsp_late_g200 --seeds 0-19 --configs baseline,IDP --instances case29-29 --set speed_model.type=time_dependent --set speed_model.depart_rule=latest_feasible
python -m scripts.tv4_time_speed_report
python -m scripts.tv4_periodic_dp run --seeds 0-19
python -m scripts.tv4_periodic_dp report
```

### Lịch gợi ý

| Ngày | Việc |
|---|---|
| 30/11 – 3/12 | code, test, chạy thí nghiệm |
| 4/12 | gửi kết quả cho TV1 đưa vào báo cáo (bảng HV, p-value, số lần đánh giá, thời gian) |
| 5/12 | nộp |

### Tài liệu tham khảo thêm

- Wang, J.; Huang, W.; Liu, C.; Dong, G.; Yuan, F.; Yang, Y.; Ma, Y. *Multi-Objective Optimization for the
  Time-Dependent Green Vehicle Routing Problem with Time Windows*. Sustainability 2026, 18, 5319.
  https://doi.org/10.3390/su18115319. Cùng nhóm tác giả với bài gốc; thêm vận tốc phụ thuộc giờ và thời tiết;
  dùng lại case 29 điểm.
- Gao, Z.; Xu, X.; Hu, Y.; Wang, H.; Zhou, C.; Zhang, H. *Based on Improved NSGA-II Algorithm for Solving
  Time-Dependent Green Vehicle Routing Problem of Urban Waste Removal with the Consideration of Traffic
  Congestion: A Case Study in China*. Systems 2023, 11, 173. https://doi.org/10.3390/systems11040173. Bài toán
  thu gom rác; có vận tốc hai mức theo giờ cao điểm và cho từng xe xuất phát vào giờ khác nhau.
