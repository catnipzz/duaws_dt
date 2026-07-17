# -*- coding: utf-8 -*-
"""
translator.py
--------------
Bộ dịch chính: ghép các thành phần
    1. chapter_titles.py    - chuẩn hóa tiêu đề chương/hồi
    2. number_translate.py  - số chữ Hán lớn/ước lượng -> số Ả Rập
    3. grammar_rules.py     - luật nhân (mẫu câu có placeholder)
    4. word_order_rules.py  - quy tắc đảo ngữ đơn giản (这/那 ...)
    5. dictionary.py         - từ điển VietPhrase (Trie) dịch thô từng từ

Thay thế toàn bộ pipeline main.py / main_all.py cũ, giữ nguyên chức năng
dịch nhưng tách module rõ ràng, dễ mở rộng và test độc lập.
"""

from __future__ import annotations
import os
import re

from dictionary import Dictionary
from grammar_rules import GrammarRuleEngine
from chapter_titles import translate_chapters
from number_translate import translate_numbers
from word_order_rules import apply_word_order_rules


class Translator:
    def __init__(
        self,
        dictionary: Dictionary,
        grammar_engine: GrammarRuleEngine | None = None,
        convert_large_numbers: bool = True,
        apply_word_order: bool = True,
    ) -> None:
        self.dic = dictionary
        self.grammar = grammar_engine
        self.convert_large_numbers = convert_large_numbers
        self.apply_word_order = apply_word_order

    # ------------------------------------------------------------------
    # Dịch thô 1 đoạn chữ Hán chưa khớp luật nhân
    # ------------------------------------------------------------------

    def _translate_chunk(self, chunk: str) -> str:
        if not chunk.strip():
            return chunk
        words = self.dic.tokenize(chunk)
        if self.apply_word_order:
            words = apply_word_order_rules(words, self.dic.search)
        translated = [self.dic.word_to_viet(w) for w in words]
        return self._basic_post_process(" ".join(translated))

    def _translate_sub_variable(self, sub: str) -> str:
        """Dịch nội dung bên trong 1 placeholder {n} của luật nhân."""
        if not sub.strip():
            return ""
        sub_clean = self.dic.convert_punctuation(sub)
        words = self.dic.tokenize(sub_clean)
        if self.apply_word_order:
            words = apply_word_order_rules(words, self.dic.search)
        return " ".join(self.dic.word_to_viet(w) for w in words)

    @staticmethod
    def _basic_post_process(text: str) -> str:
        t = text.strip()
        t = re.sub(r" +([,.\?!;:\)\]\>}])", r"\1 ", t)
        t = re.sub(r" +([\"'])", r"\1", t)
        t = re.sub(r"([<\[(\"'{]) +", r" \1", t)
        t = re.sub(r" +", " ", t).strip()
        return t

    # ------------------------------------------------------------------
    # Áp dụng luật nhân trên 1 dòng
    # ------------------------------------------------------------------

    def _extract_boundary_token(self, raw_group: str, flag: str) -> tuple[str, str]:
        """
        Với group "leading"/"trailing" (không có neo Hán 1 phía), regex có thể
        đã ăn dư văn bản không thuộc về biến. Dùng tokenizer cắt lại đúng 1
        token hợp lệ, phần dư trả về để dịch thô riêng.
        """
        if not raw_group.strip():
            return raw_group, ""
        tokens = self.dic.tokenize(raw_group)
        if not tokens:
            return raw_group, ""
        if flag == "leading":
            used_token = tokens[-1]
            leftover = raw_group[: raw_group.rfind(used_token)]
            return used_token, leftover
        else:  # trailing
            used_token = tokens[0]
            leftover = raw_group[len(used_token):]
            return used_token, leftover

    def _apply_grammar_rules(self, line: str) -> list[dict]:
        """Tìm tất cả các luật nhân khớp trong dòng, giải quyết chồng lấp
        theo vị trí xuất hiện, trả về danh sách token {"text", "is_translated"}."""
        if self.grammar is None:
            return [{"text": line, "is_translated": False}]

        all_matches: list[tuple[int, int, re.Match, str, list[str], list[str]]] = []
        for rule in self.grammar.get_candidate_rules(line):
            for m in rule.pattern.finditer(line):
                all_matches.append(
                    (m.start(), m.end(), m, rule.template, rule.placeholders, rule.boundary_flags)
                )

        if not all_matches:
            return [{"text": line, "is_translated": False}]

        # Ưu tiên vị trí bắt đầu nhỏ hơn; khi trùng vị trí thì match dài hơn thắng
        all_matches.sort(key=lambda x: (x[0], -(x[1] - x[0])))

        selected: list[tuple[int, int, re.Match, str, list[str], list[str]]] = []
        last_end = 0
        for item in all_matches:
            if item[0] >= last_end:
                selected.append(item)
                last_end = item[1]

        tokens: list[dict] = []
        cursor = 0
        for start, end, m, template, placeholders, boundary_flags in selected:
            prefix_untranslated = line[cursor:start]

            if m.groups():
                translated_values = []
                leading_leftover = ""
                trailing_leftover = ""

                for i, g in enumerate(m.groups()):
                    flag = boundary_flags[i] if i < len(boundary_flags) else "middle"
                    if flag == "leading":
                        used_token, leftover = self._extract_boundary_token(g, "leading")
                        leading_leftover = leftover
                        translated_values.append(self._translate_sub_variable(used_token))
                    elif flag == "trailing":
                        used_token, leftover = self._extract_boundary_token(g, "trailing")
                        trailing_leftover = leftover
                        translated_values.append(self._translate_sub_variable(used_token))
                    else:
                        translated_values.append(self._translate_sub_variable(g))

                param_map = {ph: translated_values[i] for i, ph in enumerate(placeholders) if i < len(translated_values)}
                max_idx = max((int(p) for p in param_map), default=-1)
                args = [param_map.get(str(i), "") for i in range(max_idx + 1)]
                viet_phrase = template.format(*args)

                full_prefix = prefix_untranslated + leading_leftover
                if full_prefix:
                    tokens.append({"text": full_prefix, "is_translated": False})
                tokens.append({"text": viet_phrase, "is_translated": True})
                if trailing_leftover:
                    tokens.append({"text": trailing_leftover, "is_translated": False})
            else:
                if prefix_untranslated:
                    tokens.append({"text": prefix_untranslated, "is_translated": False})
                tokens.append({"text": template, "is_translated": True})

            cursor = end

        if cursor < len(line):
            tokens.append({"text": line[cursor:], "is_translated": False})

        return tokens

    # ------------------------------------------------------------------
    # Hậu xử lý: khoảng trắng quanh dấu câu + viết hoa đầu câu
    # ------------------------------------------------------------------

    @staticmethod
    def _finalize_line(combined: str, leading_indent: str) -> str:
        combined = re.sub(r"\s+([,.?!\]\>:};)])", r"\1 ", combined)
        combined = re.sub(r"\s+([\u201d\u2019])", r"\1", combined)
        combined = re.sub(r"([<\[(\u201c\u2018{])\s+", r" \1", combined)

        def uppercase_match(match: re.Match) -> str:
            p1 = match.group(1) or ""
            p2 = match.group(2)
            if p1.strip() == "" and p1 != "":
                return p1 + p2.upper()
            if p1 in [".", "!", "?"]:
                return p1 + " " + p2.upper()
            return p1 + p2.upper()

        combined = re.sub(
            r"(^\s*|[\u201c\u2018\u201d\u2019.!?\[-])\s*"
            r"([a-z\u00e0\u00e1\u1ea1\u1ea3\u00e3\u00e2\u1ea7\u1ea5\u1ead\u1ea9\u1eab"
            r"\u0103\u1eb1\u1eaf\u1eb7\u1eb3\u1eb5\u00e8\u00e9\u1eb9\u1ebb\u1ebd\u00ea"
            r"\u1ec1\u1ebf\u1ec7\u1ec3\u1ec5\u00ec\u00ed\u1ecb\u1ec9\u0129\u00f2\u00f3"
            r"\u1ecd\u1ecf\u00f5\u00f4\u1ed3\u1ed1\u1ed9\u1ed5\u01a1\u1edd\u1edb\u1ee3"
            r"\u1edf\u1ee1\u00f9\u00fa\u1ee5\u1ee7\u0169\u01b0\u1eeb\u1ee9\u1ef1\u1eed"
            r"\u1ef3\u00fd\u1ef5\u1ef7\u1ef9\u0111])",
            uppercase_match,
            combined,
        )
        combined = re.sub(r"\s+", " ", combined).strip()
        return leading_indent + combined

    # ------------------------------------------------------------------
    # Dịch toàn bộ văn bản
    # ------------------------------------------------------------------

    def translate(self, text: str) -> str:
        text = translate_chapters(text)
        if self.convert_large_numbers:
            text = translate_numbers(text)

        translated_lines: list[str] = []
        for raw_line in text.splitlines():
            if not raw_line.strip():
                translated_lines.append("")
                continue

            line_norm = self.dic.convert_punctuation(raw_line)
            tokens = self._apply_grammar_rules(line_norm)

            final_parts: list[str] = []
            for tok in tokens:
                if tok["is_translated"]:
                    final_parts.append(tok["text"].strip())
                else:
                    final_parts.append(self._translate_chunk(tok["text"]))

            combined = " ".join(final_parts)
            leading_indent = re.match(r"^\s*", raw_line).group(0)
            translated_lines.append(self._finalize_line(combined, leading_indent))

        return "\n".join(translated_lines)


# ---------------------------------------------------------------------------
# Tiện ích
# ---------------------------------------------------------------------------

def sanitize_filename(filename: str) -> str:
    filename = filename.replace(":", "-").replace("\uff1a", "-")
    filename = re.sub(r'[\\/*?"<>|\u300a\u300b\u00ab\u00bb]', "", filename)
    return re.sub(r"\s+", " ", filename).strip()


def build_translator(
    dict_root: str,
    folder_priority: list[str],
    luat_nhan_file: str | None = None,
    phien_am_file: str | None = None,
    convert_large_numbers: bool = True,
) -> Translator:
    """Nạp từ điển + luật nhân từ thư mục và trả về 1 Translator sẵn sàng dùng."""
    dic = Dictionary()
    print("--- \u0110ANG N\u1eaeP T\u1eea \u0110I\u1ec2N ---")
    dic.load_trie_from_folders(dict_root, folder_priority)
    if phien_am_file:
        dic.load_phien_am(phien_am_file)

    grammar = GrammarRuleEngine()
    if luat_nhan_file:
        grammar.load(luat_nhan_file)

    print("-> H\u1ec7 th\u1ed1ng s\u1eb5n s\u00e0ng!\n")
    return Translator(dic, grammar, convert_large_numbers=convert_large_numbers)
