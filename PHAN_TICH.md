# Phân tích và thiết kế: sổ lên xe điện tử

Ký hiệu: k là số máy quét (`len(sources)`), N là tổng số bản ghi của mọi máy, m là số vé đã bán (số mã khác nhau trong `manifest`). Một bản ghi là `(thời điểm, mã vé)`.

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `merge_scans` | `sources`: list gồm k list bản ghi `(str, str)`, mỗi list đã xếp theo thời điểm | list mới gồm N bản ghi theo thời điểm, ví dụ `[("21:40:05","V101"), ("21:40:05","V102"), ("21:41:10","V104"), ("21:41:10","V103"), ...]` | Bẫy 1: cùng thời điểm thì máy đứng trước trong `sources` trước. Bẫy 4: `[]` hoặc mọi máy rỗng trả `[]`; một máy trả bản sao của máy đó. Không sửa `sources` (kể cả list con) |
| `boarding_report` | `sources` như trên; `manifest`: list mã vé đã bán theo thứ tự bán | list các `str`: `Lên xe: 5/6`, `Thứ tự lên xe: ...`, `Chưa lên xe: ...`, `Quét lặp: 1 lần`, `Vé không thuộc chuyến: ...`; dòng nào không có nội dung thì bỏ (trừ dòng đầu) | Bẫy 1: thứ tự lên xe theo thứ tự trộn. Bẫy 2: quét lại không đổi thứ tự lên xe, chỉ tăng `Quét lặp`. Bẫy 3: vé ngoài manifest không tính lên xe, mỗi mã ghi một lần theo thứ tự gặp. Bẫy 4: `[]`, hoặc mọi máy rỗng, không báo lỗi; chuyến không bán vé nào chỉ có `['Lên xe: 0/0']`. Bẫy 5: 64 máy x 3.000 bản ghi, manifest 100.000 vé xong trong khoảng 0,5 giây |

Quy ước mình chọn: mẫu số của `Lên xe: x/m` là số mã vé khác nhau trong `manifest` (đề không nói manifest có mã trùng hay không; khi không trùng thì bằng `len(manifest)`). Thời điểm so sánh bằng chuỗi nên các thời điểm phải cùng định dạng, có đủ số 0 đầu.

## 2. Thiết kế merge_scans

**Cách trộn k máy.** Trộn từng đôi máy **liền kề** bằng `merge_two`, lặp đến khi còn một list (như các mức của merge sort):

- B1: `level` = bản sao của các máy (để không sửa `sources`); nếu không có máy thì trả `[]`.
- B2: khi `level` còn nhiều hơn một list: trộn (list 0, list 1), (list 2, list 3), ... bằng `merge_two(trước, sau)`; nếu số list lẻ thì list cuối đi thẳng lên mức sau.
- B3: trả list duy nhất còn lại.

**Vì sao giữ đúng quy định cùng thời điểm.** `merge_two(left, right)` cho bản ghi của `left` đi trước khi bằng thời điểm (điều kiện `<=`). Mình luôn đưa máy đứng trước vào `left`, máy đứng sau vào `right`. Vì chỉ trộn hai khối liền kề nên mỗi khối là một đoạn liên tiếp các máy theo thứ tự trong `sources`; khối bên trái luôn chứa các máy đứng trước khối bên phải. Do đó ở mọi mức, với hai bản ghi cùng thời điểm, bản của máy đứng trước luôn nằm bên trái và được lấy trước. Nếu trộn các cặp không liền kề (ví dụ máy 0 với máy 2 rồi mới trộn máy 1) thì máy 1 có thể bị xếp sau máy 2 và sai thứ tự.

**So số phần tử được chép** (mỗi lần `merge_two` chép đúng bằng số phần tử của kết quả):

| Cách | Số phần tử chép | Với N = 192.000, k = 64 (mỗi máy 3.000) |
|---|---|---|
| Trộn lần lượt từng máy vào kết quả | lần trộn thứ i chép toàn bộ kích thước tích lũy sau i máy; khi các máy bằng nhau là N/k · (2 + 3 + ... + k) = N(k + 1)/2 - N/k, tức O(N·k) | 3.000 · (2 + 3 + ... + 64) = 3.000 · 2.079 = 6.237.000 |
| Trộn từng đôi theo mức (cách chọn) | mỗi mức chép đủ N phần tử, có ceil(log2 k) mức: N · ceil(log2 k), tức O(N log k) | 192.000 · 6 = 1.152.000 |

Cách chọn chép ít hơn khoảng 5,4 lần ở bẫy 5, và khoảng cách càng lớn khi k càng nhiều. Với k = 3 như ví dụ thì hai cách chép như nhau (6 + 7 = 13 phần tử).

## 3. Thiết kế boarding_report và lưu đồ

**Cấu trúc dữ liệu** (kiến thức Session 13: set và dict):

- `sold = set(manifest)`: biết một vé đã bán trong O(1).
- `boarded` là dict (mã vé -> True): biết vé đã lên xe trong O(1); dict giữ thứ tự thêm vào nên các khóa theo thứ tự chính là "Thứ tự lên xe".
- `strangers` cũng là dict: ghi mỗi vé lạ một lần, giữ thứ tự gặp.
- `repeats`: số lần quét lại.

**Giải thuật.**

- B1: `sold = set(manifest)`; `boarded = {}`, `strangers = {}`, `repeats = 0`.
- B2: với mỗi `(thời điểm, vé)` của `merge_scans(sources)`:
  - nếu vé thuộc `sold`: nếu đã có trong `boarded` thì `repeats += 1`, ngược lại thêm vào `boarded` (lên xe);
  - nếu vé không thuộc `sold`: thêm vào `strangers`.
- B3: dòng đầu `Lên xe: <len(boarded)>/<len(sold)>`.
- B4: nếu `boarded` không rỗng thêm `Thứ tự lên xe: ...`.
- B5: duyệt `manifest` theo thứ tự, lấy các vé chưa có trong `boarded` (mỗi mã một lần); nếu có thì thêm `Chưa lên xe: ...`.
- B6: nếu `repeats > 0` thêm `Quét lặp: <repeats> lần`.
- B7: nếu `strangers` không rỗng thêm `Vé không thuộc chuyến: ...`.

**Lưu đồ.**

```
          [Bắt đầu]
              |
   sold = set(manifest); boarded = {}; strangers = {}; repeats = 0
              |
   records = merge_scans(sources)
              |
        +---> còn bản ghi? --- không ---> [Ghép các dòng báo cáo] --> [Kết thúc]
        |         | có
        |    lấy (thời điểm, vé)
        |         |
        |    vé trong sold? --- không ---> strangers[vé] = True
        |         | có                              |
        |    vé trong boarded? --- chưa ---> boarded[vé] = True
        |         | rồi                             |
        |    repeats += 1                            |
        +--------------------------------------------+
```

## 4. Chạy tay kịch bản

Ba máy: cửa trước (FRONT), cửa sau (BACK), phụ xe (COND). `merge_scans` trộn (FRONT, BACK) trước rồi mới trộn kết quả với COND; ở lần trộn thứ hai V104 (cửa trước, đã ở bên trái) đứng trước V103 (phụ xe) vì cùng 21:41:10.

Bản ghi sau khi trộn (7 bản ghi): `(21:40:05, V101)`, `(21:40:05, V102)`, `(21:41:10, V104)`, `(21:41:10, V103)`, `(21:42:30, V909)`, `(21:43:00, V105)`, `(21:44:00, V101)`. Manifest: V101 đến V106 (m = 6).

| Bản ghi | Lên xe | Quét lặp | Vé lạ |
|---|---|---|---|
| (21:40:05, V101) | V101 | 0 | không có |
| (21:40:05, V102) | V101, V102 | 0 | không có |
| (21:41:10, V104) | V101, V102, V104 | 0 | không có |
| (21:41:10, V103) | V101, V102, V104, V103 | 0 | không có |
| (21:42:30, V909) | V101, V102, V104, V103 | 0 | V909 |
| (21:43:00, V105) | V101, V102, V104, V103, V105 | 0 | V909 |
| (21:44:00, V101) | V101, V102, V104, V103, V105 | 1 | V909 |

Kết thúc: lên xe 5 trên 6; chưa lên xe: V106 (vé duy nhất trong manifest chưa có trong `boarded`); quét lặp 1; vé lạ V909. Đúng với kịch bản của đề.

## 5. Bộ dữ liệu thử

Kết quả mong đợi được tính tay trước khi chạy, rồi so với kết quả chạy thật; các dòng báo cáo được nối bằng ` / `.

| Đầu vào | Kết quả mong đợi | Kết quả chạy thật |
|---|---|---|
| Kịch bản đề (bẫy 1, 2, 3) | `Lên xe: 5/6 / Thứ tự lên xe: V101, V102, V104, V103, V105 / Chưa lên xe: V106 / Quét lặp: 1 lần / Vé không thuộc chuyến: V909` | `Lên xe: 5/6 / Thứ tự lên xe: V101, V102, V104, V103, V105 / Chưa lên xe: V106 / Quét lặp: 1 lần / Vé không thuộc chuyến: V909` (khớp) |
| Bẫy 1: A (máy 1), B (máy 2) cùng 10:00:00 | `Lên xe: 2/2 / Thứ tự lên xe: A, B` | `Lên xe: 2/2 / Thứ tự lên xe: A, B` (khớp) |
| Bẫy 1: như trên nhưng đổi thứ tự hai máy | `Lên xe: 2/2 / Thứ tự lên xe: B, A` | `Lên xe: 2/2 / Thứ tự lên xe: B, A` (khớp) |
| Bẫy 2: A quét 3 lần | `Lên xe: 1/1 / Thứ tự lên xe: A / Quét lặp: 2 lần` | `Lên xe: 1/1 / Thứ tự lên xe: A / Quét lặp: 2 lần` (khớp) |
| Bẫy 3: Z quét 3 lần, X quét 1 lần, đều ngoài manifest | `Lên xe: 0/1 / Chưa lên xe: A / Vé không thuộc chuyến: Z, X` | `Lên xe: 0/1 / Chưa lên xe: A / Vé không thuộc chuyến: Z, X` (khớp) |
| Bẫy 4: không máy, manifest 1 vé | `Lên xe: 0/1 / Chưa lên xe: V201` | `Lên xe: 0/1 / Chưa lên xe: V201` (khớp) |
| Bẫy 4: hai máy rỗng, manifest rỗng | `Lên xe: 0/0` | `Lên xe: 0/0` (khớp) |
| Chưa lên xe theo thứ tự manifest | `Lên xe: 1/3 / Thứ tự lên xe: A / Chưa lên xe: C, B` | `Lên xe: 1/3 / Thứ tự lên xe: A / Chưa lên xe: C, B` (khớp) |
| Ba máy, máy giữa rỗng; máy cuối quét sớm hơn | `Lên xe: 2/2 / Thứ tự lên xe: Q, P` | `Lên xe: 2/2 / Thứ tự lên xe: Q, P` (khớp) |
| Bẫy 5: 64 máy x 3.000 bản ghi, máy s quét vé `V(s*3000+k)` ở thời điểm k; manifest `V000000` đến `V099999` | 100.000 vé của manifest đều lên xe (mỗi vé quét một lần), không quét lặp; có vé lạ (92.000 vé từ V100000 trở lên): 3 dòng, dòng đầu `Lên xe: 100000/100000`; thứ tự lên xe bắt đầu `V000000, V003000, V006000`; thời gian dưới 2 giây | `Lên xe: 100000/100000`, 3 dòng, thứ tự bắt đầu `V000000, V003000, V006000`, khoảng 0,5 giây |

Ngoài bảng, mỗi đầu vào đều được kiểm tra `sources` và `manifest` không bị sửa sau khi gọi hàm; `pytest -q` xanh cả 5 test có sẵn.

## 6. Độ phức tạp

| Hàm | Thời gian | Bộ nhớ phụ |
|---|---|---|
| `merge_scans` | O(N log k): ceil(log2 k) mức, mỗi mức chép N bản ghi | O(N): các list trung gian của mỗi mức (cộng bản sao các máy ban đầu) |
| `boarding_report` | O(N log k + m): trộn, rồi duyệt N bản ghi với tra set, dict O(1) trung bình, rồi duyệt `manifest` m vé | O(N + m): list đã trộn, set `sold` (m), dict `boarded` (tối đa m), `strangers` (tối đa N) |

Với bẫy 5 (N = 192.000, k = 64, m = 100.000): `boarding_report` xong khoảng 0,5 giây trên máy đo (phần lớn là thời gian trộn).

## 7. Nghiên cứu mở rộng: heapq.merge

**Cách `heapq.merge` trộn k list.** Tài liệu mô tả: "Merge multiple sorted inputs into a single sorted output... Returns an iterator over the sorted values", tương tự `sorted(itertools.chain(*iterables))` nhưng "returns an iterable, does not pull the data into memory all at once", và giả định mỗi đầu vào đã xếp sẵn. Đọc mã `heapq.merge` trong thư viện chuẩn (Python 3.13) thấy ý tưởng của **heap** (hàng đợi ưu tiên): giữ một min-heap có k phần tử, mỗi phần tử là phần tử đầu hiện tại của một list; lấy phần tử nhỏ nhất ở đỉnh (O(1)), trả ra, rồi thay bằng phần tử kế tiếp của đúng list đó và chỉnh heap (`heapreplace`, O(log k)). Mỗi bản ghi qua heap một lần: O(N log k) thời gian, bộ nhớ phụ chỉ O(k).

**Có giữ thứ tự nguồn khi khóa bằng nhau không?** Trong mã, với `key`, mỗi phần tử heap là `[khóa, order, giá trị, next]` trong đó `order` là chỉ số của list đầu vào, nên khi khóa bằng nhau thì list đứng trước được lấy trước: chạy thử cho đúng quy định "máy đứng trước tính trước" (kết quả giống `merge_scans` trên dữ liệu bẫy 5). **Nhưng trang tài liệu chính thức mình đọc không nói gì về tính ổn định** khi bằng nhau; trên diễn đàn Python, Tim Peters trả lời rằng tài liệu không nêu điều này, dù theo ông cả hai nghĩa "ổn định" (trong cùng một đầu vào, và giữa các đầu vào theo thứ tự đối số) đều đúng. Vì vậy nếu dùng `heapq.merge` cho quy định cùng thời điểm thì nên có test riêng cho trường hợp bằng nhau.

**Vì sao trả về iterator, không phải list.** Để trộn lười (lazy): chỉ trộn tới đâu người dùng lấy tới đó và không giữ N bản ghi kết quả trong bộ nhớ. Dùng cho luồng dữ liệu lớn như tệp nhật ký, hoặc khi chỉ cần vài bản ghi đầu thì không phải trộn hết.

**Kết quả `nghien_cuu.py`** (dữ liệu bẫy 5: 64 máy x 3.000 bản ghi = 192.000 bản ghi; `heapq.merge(*sources, key=lambda record: record[0])`; lần nhanh nhất trong 5 lần):

| Cách | Thời gian đo |
|---|---|
| Tự viết | khoảng 0,5 giây (507 đến 613 ms trong hai lần chạy) cho đủ 192.000 bản ghi |
| heapq.merge | khoảng 0,16 đến 0,18 giây (160 và 184 ms) khi `list()` đủ 192.000 bản ghi |
| heapq.merge, 10 bản ghi đầu | khoảng 0,02 ms (`itertools.islice`); cách tự viết lấy 10 bản ghi đầu vẫn mất khoảng 0,5 giây vì phải trộn hết trước |

Kết quả của hai cách trộn giống nhau (kiểm tra bằng `==` trên 192.000 bản ghi). Số đo trên máy ảo đám mây, Python 3.13.18; con số sẽ khác trên máy khác.

**Kết luận gửi nhóm.**

- Dùng `heapq.merge`: khi k lớn, dữ liệu lớn hoặc đến theo luồng, khi chỉ cần các bản ghi đầu (ví dụ 10 bản ghi đầu nhanh hơn hàng chục nghìn lần), và khi cần chạy nhanh: nhanh hơn bản tự viết khoảng 3 lần vì heap được viết bằng C. Cần kèm test cho trường hợp cùng thời điểm vì tài liệu không cam kết thứ tự.
- Dùng hàm tự viết (`merge_scans`): khi cần luôn có list đầy đủ để dùng lại nhiều lần, khi muốn quy tắc cùng thời điểm nằm rõ ràng trong mã chứ không dựa vào hành vi không được tài liệu cam kết, và khi dữ liệu nhỏ (khác biệt thời gian không đáng kể). Đề bài này cũng yêu cầu `merge_two` và cách trộn tự thiết kế.

Nguồn đã đọc (có dùng AI Claude hỗ trợ):

1. Python docs, `heapq.merge` (bản tiếng Rumani của tài liệu Python 3.14, phần mô tả vẫn bằng tiếng Anh): https://docs.python.org/ro/3.14/library/heapq.html
2. Diễn đàn Python, "Is heapq.merge stable?" (trả lời của Tim Peters): https://discuss.python.org/t/is-heapq-merge-stable/93521/3
3. Mã nguồn `heapq.merge` trong thư viện chuẩn Python 3.13.18 (đọc bằng `inspect.getsource(heapq.merge)` trên máy chạy bài).
