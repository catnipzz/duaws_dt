# -*- coding: utf-8 -*-
"""
chapter_titles.py
------------------
Nhận diện và chuẩn hóa dòng tiêu đề chương/hồi/quyển/tiết sang tiếng Việt.
Thay thế reg_title.py cũ, dùng chung bộ máy số ở chinese_numbers.py.

Ví dụ:
    第105章        -> Chương 105
    第一百一十一章  -> Chương 111
    二十五节        -> Tiết 25
    第〇五回        -> Hồi 05
"""

from __future__ import annotations
import re

from chinese_numbers import chinese_to_display_str

UNIT_MAP: dict[str, str] = {
    "章": "Chương",
    "节": "Tiết",
    "回": "Hồi",
    "卷": "Quyển",
}

_UNIT_CHARS = "".join(UNIT_MAP.keys())

# Số Ả Rập, có/không có chữ "第" phía trước
_ARABIC_PATTERN = re.compile(rf"(?:第\s*)?(\d+)\s*([{_UNIT_CHARS}])")

# Số chữ Hán, có/không có chữ "第" phía trước
_CHINESE_PATTERN = re.compile(
    rf"(?:第\s*)?([一二三四五六七八九十百千零〇两]+)\s*([{_UNIT_CHARS}])"
)


def _replace_arabic(match: re.Match) -> str:
    num, unit = match.group(1), match.group(2)
    return f"{UNIT_MAP.get(unit, 'Chương')} {num}"


def _replace_chinese(match: re.Match) -> str:
    ch_num, unit = match.group(1), match.group(2)
    num = chinese_to_display_str(ch_num)
    return f"{UNIT_MAP.get(unit, 'Chương')} {num}"


def translate_chapters(text: str) -> str:
    """Thay thế mọi dòng dạng '第X章' (Ả Rập hoặc chữ Hán) sang 'Chương X'."""
    text = _ARABIC_PATTERN.sub(_replace_arabic, text)
    text = _CHINESE_PATTERN.sub(_replace_chinese, text)
    return text


if __name__ == "__main__":
    sample = """
一一一章
第一百一十一章
第123章
二十五章
第〇五回
第一千二百五十二章
正文 999
"""
    print(translate_chapters(sample))
