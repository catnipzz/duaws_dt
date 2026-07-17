# -*- coding: utf-8 -*-
"""
word_order_rules.py
----------------------
Các quy tắc đảo ngữ áp dụng trên danh sách token đã tokenize, trước khi
dịch từng từ. Thay thế translation_rules.py cũ. Thêm quy tắc mới bằng cách
viết 1 hàm cùng chữ ký rồi khai báo vào ALL_RULES.

Chữ ký mỗi rule:
    rule(words: list[str], search_fn) -> tuple[list[str], int] | None
        - words:   danh sách token còn lại kể từ vị trí đang xét
        - search_fn: hàm tra từ điển (Dictionary.search)
        - trả về (danh sách token đã sắp xếp lại, số token đã tiêu thụ)
          hoặc None nếu không khớp quy tắc.
"""

from __future__ import annotations
import re

SO_LUONG_TU = [
    "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín", "mười",
    "vài", "mấy", "những", "các", "mỗi", "từng", "nhiều", "ít",
]


def rule_dao_ngu_chi_dinh(words: list[str], search_fn) -> tuple[list[str], int] | None:
    """
    Đảo ngữ cấu trúc chỉ định '这' (này) / '那' (kia):
        这 + số_lượng + danh_từ  ->  số_lượng danh_từ này
        这 + danh_từ             ->  danh_từ này
    """
    if not words or words[0] not in ("这", "那"):
        return None

    word_chi_dinh = "này" if words[0] == "这" else "kia"

    if len(words) <= 1:
        return None

    res_next = search_fn(words[1])
    next_word_meaning = res_next.split("/")[0].split("|")[0].lower() if res_next else ""

    is_numeric = any(sl in next_word_meaning for sl in SO_LUONG_TU)
    is_pure_number = bool(re.match(r"^[0-9]+$", words[1]))

    if (is_numeric or is_pure_number) and len(words) > 2:
        return [words[1], words[2], word_chi_dinh], 3

    return [words[1], word_chi_dinh], 2


# Danh sách các rule sẽ chạy tự động, theo đúng thứ tự khai báo.
# Thêm rule mới: viết hàm phía trên rồi thêm tên hàm vào đây.
ALL_RULES = [
    rule_dao_ngu_chi_dinh,
]


def apply_word_order_rules(words: list[str], search_fn) -> list[str]:
    """Chạy toàn bộ ALL_RULES qua danh sách token, trả về danh sách đã sắp lại."""
    i = 0
    processed: list[str] = []
    length = len(words)

    while i < length:
        matched = False
        for rule in ALL_RULES:
            result = rule(words[i:], search_fn)
            if result:
                new_segments, steps = result
                processed.extend(new_segments)
                i += steps
                matched = True
                break
        if not matched:
            processed.append(words[i])
            i += 1

    return processed
