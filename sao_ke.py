"""Sao kê tài khoản BIDV theo ngày: tra khoảng ngày bằng bisect và đo hiệu năng."""
from bisect import bisect_left, bisect_right
import random
import timeit


def make_rows():
    """Có sẵn. Dữ liệu mẫu: list (ngày, mã, số tiền, nội dung) xếp theo ngày."""
    return [("2026-12-01", "GD0001", 15000000, "Nhận lương"), ("2026-12-01", "GD0002", -350000, "Thanh toán điện"),
            ("2026-12-03", "GD0003", -1200000, "Chuyển khoản"), ("2026-12-05", "GD0004", -89000, "Mua sắm online"),
            ("2026-12-05", "GD0005", 2000000, "Nhận chuyển khoản"), ("2026-12-05", "GD0006", -45000, "Cà phê"),
            ("2026-12-08", "GD0007", -5000000, "Gửi tiết kiệm"), ("2026-12-10", "GD0008", -150000, "Nạp điện thoại")]


def money(value):
    """Có sẵn. -350000 -> "-350.000đ"."""
    return "{:,}".format(value).replace(",", ".") + "đ"


def check_date(text):
    """Có sẵn. Ngày dạng YYYY-MM-DD; trả chuỗi đã bỏ khoảng trắng."""
    t = text.strip()
    p = t.split("-")
    if len(t) != 10 or len(p) != 3 or not all(x.isdigit() for x in p) or len(p[0]) != 4 \
            or not 1 <= int(p[1]) <= 12 or not 1 <= int(p[2]) <= 31:
        raise ValueError("Ngày phải có dạng YYYY-MM-DD")
    return t


def period_scan(rows, start, end):
    """Có sẵn. Bản cũ: duyệt cả sổ, trả các giao dịch có start <= ngày <= end."""
    return [r for r in rows if start <= r[0] <= end]


class Statement:
    """Sổ giao dịch luôn xếp theo ngày; dates[i] luôn bằng rows[i][0]."""

    def __init__(self, rows=()):
        self.rows = list(rows)
        self.dates = [r[0] for r in self.rows]
        self.next_no = len(self.rows) + 1

    def add(self, date_text, amount_text, note):
        """Thêm giao dịch sau các giao dịch cùng ngày; trả (mã mới, vị trí chèn)."""
        date = check_date(date_text)

        amount_value = amount_text.strip()
        # Chỉ cho phép một dấu + hoặc - ở đầu chuỗi.
        digits = amount_value[1:] if amount_value[:1] in ("+", "-") else amount_value
        if not digits.isdigit():
            raise ValueError("Số tiền phải là số nguyên khác 0, từ -500000000 đến 500000000")
        amount = int(amount_value)
        if amount == 0 or not -500000000 <= amount <= 500000000:
            raise ValueError("Số tiền phải là số nguyên khác 0, từ -500000000 đến 500000000")

        content = note.strip()
        if not 1 <= len(content) <= 30:
            raise ValueError("Nội dung phải có từ 1 đến 30 ký tự")

        # bisect_right đặt giao dịch mới sau toàn bộ giao dịch cùng ngày.
        position = bisect_right(self.dates, date)
        code = "GD%04d" % self.next_no
        row = (date, code, amount, content)

        self.rows.insert(position, row)
        self.dates.insert(position, date)
        self.next_no += 1
        return code, position

    def bounds(self, start_text, end_text):
        """Trả hai mốc của khoảng ngày đóng [start, end], không duyệt danh sách."""
        start = check_date(start_text)
        end = check_date(end_text)
        if start > end:
            raise ValueError("Khoảng ngày không hợp lệ: %s - %s" % (start, end))

        # Mốc trái lấy phần tử đầu tiên >= ngày bắt đầu.
        left = bisect_left(self.dates, start)
        # Mốc phải lấy phần tử đầu tiên > ngày kết thúc.
        right = bisect_right(self.dates, end)
        return left, right

    def period(self, start_text, end_text):
        """Trả list mới chứa các giao dịch trong khoảng ngày, tính cả hai đầu."""
        left, right = self.bounds(start_text, end_text)
        return self.rows[left:right]

    def summary(self, start_text, end_text):
        """Trả (số giao dịch, tổng tiền vào, tổng tiền ra); tiền ra giữ số âm."""
        selected = self.period(start_text, end_text)
        count = len(selected)
        income = sum(row[2] for row in selected if row[2] > 0)
        expense = sum(row[2] for row in selected if row[2] < 0)
        return count, income, expense


def fake_rows(rng, count):
    """Có sẵn. Sổ giả: count giao dịch trong năm 2026, xếp theo ngày."""
    days = sorted("2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28)) for _ in range(count))
    return [(d, "GD%06d" % k, rng.choice((-1, 1)) * rng.randint(1, 500) * 1000, "x") for k, d in enumerate(days)]


def benchmark(sizes=(20000, 40000, 80000), queries=200):
    """Đo cùng các khoảng ngày ngẫu nhiên; trả list (n, ms duyệt, ms bisect)."""
    rng = random.Random(20)
    table = []

    for size in sizes:
        rows = fake_rows(rng, size)
        statement = Statement(rows)

        # Sinh trước truy vấn để cả hai cách dùng đúng cùng một tập khoảng ngày.
        pairs = []
        for _ in range(queries):
            first = "2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28))
            second = "2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28))
            pairs.append((min(first, second), max(first, second)))

        scan_seconds = timeit.timeit(
            lambda: [period_scan(rows, first, last) for first, last in pairs],
            number=1
        )
        bisect_seconds = timeit.timeit(
            lambda: [statement.bounds(first, last) for first, last in pairs],
            number=1
        )
        table.append((size, scan_seconds * 1000, bisect_seconds * 1000))

    return table
