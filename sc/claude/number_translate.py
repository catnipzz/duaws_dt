# -*- coding: utf-8 -*-
"""
number_translate.py
---------------------
Tìm và dịch các cụm số chữ Hán (kèm từ ước lượng 多/余/来/几) trong câu văn
sang tiếng Việt có định dạng dấu phẩy ngăn cách hàng nghìn.
Thay thế tran_number.py cũ, dùng chung bộ máy số ở chinese_numbers.py.

Ví dụ:
    一千七十四万多      -> hơn 10,740,000
    三亿五千万余人      -> hơn 350,000,000 người
    二十来个            -> khoảng 20 cái
"""

from __future__ import annotations
import re

from chinese_numbers import chinese_to_int

APPROX_MAP: dict[str, str] = {
    "多": "hơn ",
    "余": "hơn ",
    "来": "khoảng ",
    "几": "mấy ",
}

# "两" chỉ được tính là chữ số (giá trị 2) khi đứng ngay trước 1 hàng số
# (十/百/千/万/亿) — ví dụ "两千", "两万". Khi đứng một mình hoặc trước danh từ
# khác (như "两" = lượng, đơn vị cân bạc) thì KHÔNG được gộp vào cụm số.
_NUMBER_CORE = r"(?:两(?=[十百千万亿])|[一二三四五六七八九十百千万亿零〇])"

# Cụm số chữ Hán dài (đủ hàng chục/trăm/nghìn/vạn/ức) + từ ước lượng tùy chọn
_NUMBER_PATTERN = re.compile(rf"({_NUMBER_CORE}+)([多余来几]?)")


def _replace_number(match: re.Match) -> str:
    ch_num, approx_char = match.group(1), match.group(2)

    arabic_num = chinese_to_int(ch_num)
    formatted = f"{arabic_num:,}"

    if approx_char:
        return f"{APPROX_MAP.get(approx_char, '')}{formatted}"
    return formatted


def translate_numbers(text: str) -> str:
    """Thay mọi cụm số chữ Hán trong text bằng số Ả Rập (kèm từ ước lượng nếu có)."""
    return _NUMBER_PATTERN.sub(_replace_number, text)


if __name__ == "__main__":
    sample = (
        "Trận chiến này tiêu hao 一万二千多 lượng bạc, "
        "mang về hơn 三千万 tiền cổ. 二十来个 người, 三亿五千万余人."
    )
    print(translate_numbers(sample))
