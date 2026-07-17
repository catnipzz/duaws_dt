# -*- coding: utf-8 -*-
"""
chinese_numbers.py
-------------------
Module DUY NHẤT xử lý chuyển đổi số chữ Hán -> số Ả Rập.
Gộp và thay thế logic trùng lặp trước đây nằm rải rác ở reg_number.py,
reg_title.py và tran_number.py.

Hỗ trợ:
  - Số liệt kê / đọc rời từng chữ số:  一一一 -> "111", 二零 -> "20", 〇五 -> "05"
    (giữ nguyên số 0 ở đầu vì đây là cách đọc số thứ tự chương/hồi)
  - Số đúng ngữ pháp Hán:  十五 -> 15, 八百零五 -> 805, 一千七十四 -> 1074
  - Số lớn theo hệ Vạn/Ức: 万 (10^4), 亿 (10^8)
    Ví dụ: 一千七十四万 -> 10740000,  三亿五千万 -> 350000000
  - Chữ 两 được hiểu như 二 (giá trị 2) khi đứng trong cụm số.
"""

from __future__ import annotations

CN_DIGITS: dict[str, int] = {
    "零": 0, "〇": 0,
    "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
    "六": 6, "七": 7, "八": 8, "九": 9,
}

CN_SMALL_UNITS: dict[str, int] = {"十": 10, "百": 100, "千": 1000}
CN_BIG_UNITS: dict[str, int] = {"万": 10_000, "亿": 100_000_000}

ALL_UNIT_CHARS = set(CN_SMALL_UNITS) | set(CN_BIG_UNITS)
ALL_NUMBER_CHARS = set(CN_DIGITS) | ALL_UNIT_CHARS


def is_chinese_number_string(s: str) -> bool:
    """True nếu toàn bộ ký tự trong s đều là ký tự số Hán (chữ số hoặc hàng)."""
    return bool(s) and all(c in ALL_NUMBER_CHARS for c in s)


def _is_listing_form(s: str) -> bool:
    """Số liệt kê / đọc rời: không chứa bất kỳ ký tự hàng nào (十百千万亿)."""
    return not any(c in ALL_UNIT_CHARS for c in s)


def _parse_section(s: str) -> int:
    """
    Phân giải một đoạn số nhỏ (0 - 9999), chỉ dùng chữ số + 十/百/千.
    Xử lý đúng: 十五 -> 15 (ngầm định "một mười"), 八百零五 -> 805 (零 chỉ là điểm dừng).
    """
    if not s:
        return 0

    result = 0
    tmp = 0  # giá trị chữ số đang chờ nhân với hàng kế tiếp

    for ch in s:
        if ch in CN_DIGITS:
            tmp = CN_DIGITS[ch]
        elif ch in CN_SMALL_UNITS:
            unit = CN_SMALL_UNITS[ch]
            if tmp == 0 and unit == 10:
                # "十五" ngầm định là "一十五"
                tmp = 1
            result += tmp * unit
            tmp = 0
        # ký tự lạ (nếu có) bị bỏ qua

    result += tmp  # chữ số lẻ còn dư ở cuối (vd "805" phần "五" sau khi qua "零")
    return result


def chinese_to_int(s: str) -> int:
    """
    Phân giải đầy đủ một cụm số chữ Hán (hỗ trợ tới hàng Ức) thành int.
    Dùng cho các trường hợp số nằm trong câu văn, không cần giữ số 0 ở đầu.
    """
    s = s.strip()
    if not s:
        return 0

    # Số liệt kê / đọc rời (không có hàng chục/trăm/nghìn/vạn/ức)
    if _is_listing_form(s):
        digits = "".join(str(CN_DIGITS.get(c, "")) for c in s)
        return int(digits) if digits else 0

    total = 0
    remainder = s

    if "亿" in remainder:
        before, remainder = remainder.split("亿", 1)
        total += _parse_section(before) * CN_BIG_UNITS["亿"]

    if "万" in remainder:
        before, remainder = remainder.split("万", 1)
        total += _parse_section(before) * CN_BIG_UNITS["万"]

    total += _parse_section(remainder)
    return total


def chinese_to_display_str(s: str) -> str:
    """
    Dùng cho tiêu đề chương/hồi: giữ nguyên số 0 ở đầu khi là số liệt kê
    (vd "〇五" -> "05"), còn lại trả về số đã tính như chinese_to_int.
    """
    s = s.strip()
    if not s:
        return ""
    if _is_listing_form(s):
        return "".join(str(CN_DIGITS.get(c, c)) for c in s)
    return str(chinese_to_int(s))


if __name__ == "__main__":
    tests = [
        "十五", "八百零五", "一千一百一十", "一千七十四万",
        "三亿五千万", "一一一", "二零", "〇五", "两千", "一万一千",
    ]
    for t in tests:
        print(f"{t} -> {chinese_to_int(t)}  (display: {chinese_to_display_str(t)})")
