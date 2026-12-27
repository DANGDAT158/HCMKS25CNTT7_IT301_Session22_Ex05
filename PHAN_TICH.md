# Phân tích và thiết kế: sao kê BIDV

## 1. Input / Output

| **Chức năng** | **Dữ liệu nhập (kiểu)** | **Kết quả in ra khi hợp lệ** | **Thông báo trong các bẫy** |
|---|---|---|---|
| 1. Xem sao kê | Không nhập thêm; dùng `Statement.rows` (list tuple) | In từng giao dịch theo dạng `ngày | mã | số tiền | nội dung` | Sổ rỗng: không có dòng giao dịch; chương trình vẫn tiếp tục. |
| 2. Thêm giao dịch | Ngày (str `YYYY-MM-DD`), số tiền (str biểu diễn số nguyên), nội dung (str) | Chèn giao dịch đúng ngày; cùng ngày đứng sau giao dịch cũ; in `Đã thêm GDxxxx ở vị trí i` | Ngày sai: `Ngày phải có dạng YYYY-MM-DD`; tiền bằng 0, không nguyên hoặc ngoài giới hạn: `Số tiền phải là số nguyên khác 0, từ -500000000 đến 500000000`; nội dung rỗng hoặc dài hơn 30 ký tự: `Nội dung phải có từ 1 đến 30 ký tự`. Lỗi không thêm dữ liệu và không tăng mã. |
| 3. Tra theo khoảng ngày | Hai chuỗi ngày bắt đầu và kết thúc | In các giao dịch thuộc khoảng đóng `[từ, đến]`, sau đó in số giao dịch, tổng tiền vào và tổng tiền ra | Ngày sai: `Ngày phải có dạng YYYY-MM-DD`; ngày bắt đầu sau ngày kết thúc: `Khoảng ngày không hợp lệ: <từ> - <đến>`; khoảng rỗng hoặc sổ rỗng: `Có 0 giao dịch | tiền vào 0đ | tiền ra 0đ`. |
| 4. Đo so sánh | Không nhập; kích thước mặc định 20.000, 40.000, 80.000 và 200 khoảng ngày | In bảng thời gian duyệt cả sổ và dùng bisect (ms) | Không có dữ liệu người dùng nhập; dùng cùng các khoảng truy vấn cho hai phương pháp. |
| 5. Thoát | Lựa chọn `5` | In `Sổ có <n> giao dịch. Tạm biệt!` và kết thúc | Lựa chọn khác `1` đến `5`: `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.` |

**Bẫy dữ liệu cần chú ý:**
- Khoảng `2026-12-01` đến `2026-12-05` lấy đủ 6 giao dịch, bao gồm cả hai giao dịch ngày đầu và ba giao dịch ngày cuối.
- Khoảng `2026-12-06` đến `2026-12-07`, hoặc tháng 11, không có giao dịch nên danh sách kết quả rỗng và ba giá trị tổng hợp đều bằng 0.
- Khoảng ngược phải báo lỗi trước khi lấy lát cắt.
- Thêm giao dịch vào ngày cũ phải giữ thứ tự ngày; thêm vào ngày trùng phải đặt sau các giao dịch cùng ngày.
- Mọi lỗi khi thêm đều được kiểm tra trước khi chèn và tăng `next_no`.

## 2. Luồng chương trình

**Luồng tổng quát:**
1. Khởi tạo `Statement(make_rows())`; lớp tạo `rows`, `dates` song song và đặt `next_no` bằng số giao dịch hiện có cộng 1.
2. Hiển thị menu chính, nhận lựa chọn.
3. Nếu chọn 1, gọi `show_rows(statement.rows)` để in toàn bộ sao kê.
4. Nếu chọn 2, lần lượt nhận ngày, số tiền, nội dung; gọi `statement.add()`. Nếu hợp lệ thì in mã và vị trí; nếu phát sinh `ValueError` thì in `Lỗi: ...` rồi quay lại menu.
5. Nếu chọn 3, nhận hai ngày; gọi `period()` để lấy lát cắt, in giao dịch và gọi `summary()` để tính số lượng, tiền vào, tiền ra. Nếu dữ liệu ngày sai hoặc khoảng ngược thì in lỗi, không in danh sách giao dịch.
6. Nếu chọn 4, gọi `benchmark()` và in bảng so sánh.
7. Nếu chọn 5, in số giao dịch hiện tại rồi thoát. Lựa chọn không hợp lệ chỉ báo lỗi và tiếp tục vòng lặp.

**Mã giả cho tra khoảng ngày:**
```text
kiểm tra định dạng ngày bắt đầu và ngày kết thúc
nếu ngày bắt đầu > ngày kết thúc:
    báo lỗi khoảng ngày
ngược lại:
    left  = bisect_left(dates, ngày bắt đầu)
    right = bisect_right(dates, ngày kết thúc)
    trả rows[left:right]
```

**Mã giả cho thêm giao dịch:**
```text
kiểm tra ngày
kiểm tra số tiền
kiểm tra nội dung
position = bisect_right(dates, ngày mới)
tạo mã từ next_no
chèn tuple giao dịch vào rows tại position
chèn ngày vào dates tại position
tăng next_no
trả mã và position
```

## 3. Chọn bisect_left / bisect_right; bảng hai mốc

Vì khoảng tra cứu tính cả ngày đầu và ngày cuối nên cần hai kiểu mốc khác nhau:

- **Ngày bắt đầu:** dùng `bisect_left(dates, start)`. Hàm trả vị trí đầu tiên có ngày **lớn hơn hoặc bằng** ngày bắt đầu. Nhờ vậy không bỏ sót giao dịch xảy ra đúng ngày đầu.
- **Ngày kết thúc:** dùng `bisect_right(dates, end)`. Hàm trả vị trí đầu tiên có ngày **lớn hơn hẳn** ngày kết thúc. Vì vậy mọi giao dịch trùng ngày cuối đều nằm trước mốc này và được lấy trong lát cắt.
- **Vị trí thêm:** dùng `bisect_right(dates, date)`. Mốc nằm sau nhóm ngày bằng nhau, bảo đảm giao dịch mới cùng ngày được thêm sau các giao dịch đã có.

Với 8 giao dịch mẫu, hai mốc và số phần tử được lấy như sau:

| Khoảng ngày | `left = bisect_left` | `right = bisect_right` | Số giao dịch |
|---|---:|---:|---:|
| `2026-12-01` đến `2026-12-05` | 0 | 6 | 6 |
| `2026-12-06` đến `2026-12-07` | 6 | 6 | 0 |
| `2026-11-01` đến `2026-11-30` | 0 | 0 | 0 |
| `2026-12-05` đến `2026-12-05` | 3 | 6 | 3 |

**Vì sao ngày cuối dùng `bisect_right`:** nếu dùng `bisect_left(dates, end)` cho mốc phải, vị trí trả về sẽ đứng trước nhóm giao dịch có ngày đúng bằng ngày kết thúc, làm mất toàn bộ giao dịch của ngày cuối. `bisect_right` đặt mốc sau tất cả phần tử bằng ngày kết thúc nên lát cắt `[left:right]` bao gồm đủ hai đầu.

## 4. List dates song song

`rows` chứa tuple có bốn trường, trong khi `bisect` cần một dãy đã sắp xếp theo đúng khóa muốn tìm. `dates` là list riêng chỉ chứa ngày, vì vậy có thể tìm kiếm trực tiếp mà không cần tạo list ngày mới hoặc trích xuất trường ngày trong mỗi lần tra.

Bất biến dữ liệu cần duy trì là:
- `len(rows) == len(dates)`.
- Với mọi vị trí `i`, `dates[i] == rows[i][0]`.
- `dates` luôn được xếp tăng dần.

Khi thêm giao dịch, chương trình tìm vị trí bằng `bisect_right`, sau đó chèn tuple vào `rows` và ngày vào `dates` tại cùng vị trí. Hai thao tác chèn có thể phải dịch chuyển các phần tử phía sau, nên chi phí thêm là **O(n)**. Đổi lại, mỗi truy vấn chỉ cần hai lần tìm kiếm nhị phân và một lát cắt, không phải quét toàn bộ sổ.

## 5. Số đo và Big-O

**Phiên bản Python:** `3.13.5`  
**Môi trường đo:** `Linux-6.18.64-x86_64-with-glibc2.41`

Các số dưới đây được đo trực tiếp trong môi trường chạy hiện tại. Mỗi kích thước dùng cùng 200 khoảng ngày ngẫu nhiên cho cả hai cách; thời gian là tổng thời gian thực hiện 200 truy vấn, đơn vị mili giây.

| n | duyệt cả sổ (ms) | bisect (ms) |
|---:|---:|---:|
| 20,000 | 832.10 | 0.95 |
| 40,000 | 2499.13 | 0.77 |
| 80,000 | 5081.01 | 0.88 |

**Phân tích Big-O:**

| Cách thực hiện | Độ phức tạp | Lý do |
|---|---|---|
| `period_scan` | O(n) | Mỗi truy vấn kiểm tra lần lượt toàn bộ n giao dịch. |
| `bounds` | O(log n) | Hai lần tìm kiếm nhị phân trên `dates`; mỗi lần O(log n). |
| `period` gồm `bounds` và lát cắt | O(log n + k) | Tìm hai mốc O(log n), sao chép k giao dịch trong lát cắt O(k). |
| `summary` | O(log n + k) | Lấy k giao dịch rồi tính tổng trên phần kết quả. |
| `add` | O(n) | Tìm vị trí O(log n), nhưng chèn vào list có thể dịch chuyển O(n) phần tử. |

Khi n tăng gấp đôi, số bước của `period_scan` tăng xấp xỉ gấp đôi. Với `bounds`, log₂(n) chỉ tăng thêm một bước khi n gấp đôi, nên thời gian tìm hai mốc tăng rất ít. Nếu lấy một khoảng chứa nhiều giao dịch, phần tạo lát cắt và tính tổng vẫn tăng theo số giao dịch k được trả về; đây là chi phí cần thiết để tạo kết quả.
