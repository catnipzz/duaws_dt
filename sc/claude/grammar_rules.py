# -*- coding: utf-8 -*-
"""
grammar_rules.py
------------------
Nạp file LuatNhan.txt (dạng "mẫu_hán={0}...{1}...=mẫu_việt") và áp dụng lên
văn bản. Mỗi luật là một câu Hán có 1..n biến {0},{1}... ứng với các cụm từ
tự do, được dịch riêng rồi lắp vào khuôn tiếng Việt.

Ví dụ luật:
    给{0}口交=khẩu giao cho {0}
    比{0}还{1}=còn {1} hơn {0}
    因为{0}所以{1}=sở dĩ {1} là vì {0}

boundary flag của mỗi placeholder:
    "leading"  : không có neo Hán phía trước -> group có thể "ăn" dư văn bản phía trước,
                 cần cắt lại đúng 1 token cuối bằng bộ tokenizer của từ điển.
    "trailing" : không có neo Hán phía sau -> cần cắt lại đúng 1 token đầu.
    "middle"   : có neo Hán cả 2 phía -> group đã chính xác, dùng nguyên.
"""

from __future__ import annotations
import re
import os
from collections import defaultdict
from dataclasses import dataclass

_PUNCT_MAP = {
    "。": ".", "，": ",", "、": ",", "；": ";", "！": "!", "？": "?",
    "：": ":", "（": "(", "）": ")", "〔": "[", "〕": "]", "【": "[",
    "】": "]", "｛": "{", "｝": "}", "『": '"', "』": '"', "～": "~",
    "〖": "[", "〗": "]", "〘": "[", "〙": "]", "〚": "[", "〛": "]",
    "「": '"', "」": '"',
}

_FREE_TEXT_CHARS = r"[^,\uff0c\u3002\uff01\uff1f\uff1b\n.!?;]"


def _normalize_punct(text: str) -> str:
    for zh, vi in _PUNCT_MAP.items():
        text = text.replace(zh, vi)
    return text


def _escape_for_regex(pattern_str: str) -> str:
    special = r".*+?^$()[]|\\"
    return "".join(("\\" + c if c in special else c) for c in pattern_str)


@dataclass
class GrammarRule:
    pattern: re.Pattern
    template: str
    placeholders: list[str]
    boundary_flags: list[str]  # "leading" | "trailing" | "middle", theo thứ tự placeholder


def _get_fixed_prefix(pat_str: str) -> str | None:
    """Lấy 2 ký tự Hán cố định đầu tiên trong pattern (trước group đầu) để làm index tra nhanh."""
    before_group = pat_str.split("(")[0] if "(" in pat_str else pat_str
    m = re.search(r"[\u4e00-\u9fff]{2,}", before_group)
    return m.group(0)[:2] if m else None


def _compute_boundary_flags(zh_normalized: str, placeholders: list[str]) -> list[str]:
    flags: list[str] = []
    parts = re.split(r"\{\d+\}", zh_normalized)
    for i in range(len(placeholders)):
        before = parts[i] if i < len(parts) else ""
        after = parts[i + 1] if i + 1 < len(parts) else ""
        has_han_before = bool(re.search(r"[\u4e00-\u9fff]", before))
        has_han_after = bool(re.search(r"[\u4e00-\u9fff]", after))
        if not has_han_before:
            flags.append("leading")
        elif not has_han_after:
            flags.append("trailing")
        else:
            flags.append("middle")
    return flags


class GrammarRuleEngine:
    """Chứa toàn bộ luật nhân đã nạp + index tra nhanh theo bigram neo Hán."""

    def __init__(self) -> None:
        self.rules: list[GrammarRule] = []
        self._prefix_index: dict[str, list[GrammarRule]] = defaultdict(list)
        self._no_prefix_rules: list[GrammarRule] = []

    def load(self, file_path: str) -> None:
        self.rules.clear()
        if not os.path.exists(file_path):
            print(f"⚠️  Không tìm thấy file Luật Nhân: {file_path}")
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except UnicodeDecodeError:
            with open(file_path, "r", encoding="utf-16") as f:
                lines = f.readlines()

        raw_rules: list[tuple[re.Pattern, str, list[str], list[str], int]] = []

        for line in lines:
            line = line.strip()
            if not line or "=" not in line:
                continue

            zh_raw, vi_template = map(str.strip, line.split("=", 1))
            zh_normalized = _normalize_punct(zh_raw)
            placeholders = re.findall(r"\{(\d+)\}", zh_normalized)
            boundary_flags = _compute_boundary_flags(zh_normalized, placeholders)

            escaped = _escape_for_regex(zh_normalized)
            for i, ph in enumerate(placeholders):
                flag = boundary_flags[i] if i < len(boundary_flags) else "middle"
                if flag in ("leading", "trailing"):
                    group_pat = f"({_FREE_TEXT_CHARS}+)"
                else:
                    group_pat = f"({_FREE_TEXT_CHARS}*)"
                escaped = escaped.replace(f"{{{ph}}}", group_pat, 1)

            try:
                compiled = re.compile(escaped)
            except re.error as e:
                print(f"⚠️  Regex lỗi ở luật '{zh_raw}': {e}")
                continue

            raw_rules.append((compiled, vi_template, placeholders, boundary_flags, len(zh_raw)))

        # Luật dài hơn ưu tiên hơn khi có chồng lấp
        raw_rules.sort(key=lambda x: x[4], reverse=True)
        self.rules = [
            GrammarRule(pat, tmpl, phs, bflags) for pat, tmpl, phs, bflags, _ in raw_rules
        ]
        self._rebuild_index()

        anchored = sum(len(v) for v in self._prefix_index.values())
        print(
            f"-> Đã nạp {len(self.rules)} luật nhân "
            f"({anchored} có anchor, {len(self._no_prefix_rules)} chạy mọi dòng)."
        )

    def _rebuild_index(self) -> None:
        self._prefix_index = defaultdict(list)
        self._no_prefix_rules = []
        for rule in self.rules:
            prefix = _get_fixed_prefix(rule.pattern.pattern)
            if prefix:
                self._prefix_index[prefix].append(rule)
            else:
                self._no_prefix_rules.append(rule)

    def get_candidate_rules(self, line: str) -> list[GrammarRule]:
        """Trả về các luật có khả năng khớp dòng (dựa trên bigram neo Hán)."""
        candidates = list(self._no_prefix_rules)
        seen: set[str] = set()
        for i in range(len(line) - 1):
            bigram = line[i:i + 2]
            if bigram in self._prefix_index and bigram not in seen:
                seen.add(bigram)
                candidates.extend(self._prefix_index[bigram])
        return candidates
