# -*- coding: utf-8 -*-
"""
dictionary.py
--------------
Từ điển VietPhrase dạng Trie (khớp cụm từ dài nhất) + bộ tokenizer +
dịch thô từng từ. Thay thế phần Dictionary/Trie trong main.py cũ,
tách riêng khỏi phần luật nhân và số để dễ bảo trì / test độc lập.
"""

from __future__ import annotations
import os
import re

_PUNCT_MAP = {
    "。": ".", "，": ",", "、": ",", "；": ";", "！": "!", "？": "?",
    "：": ":", "（": "(", "）": ")", "〔": "[", "〕": "]", "【": "[",
    "】": "]", "｛": "{", "｝": "}", "『": '"', "』": '"', "～": "~",
    "〖": "[", "〗": "]", "〘": "[", "〙": "]", "〚": "[", "〛": "]",
    "「": '"', "」": '"',
}
_PUNCT_TABLE = str.maketrans(_PUNCT_MAP)


class TrieNode:
    __slots__ = ("children", "is_end_of_word", "translation", "priority")

    def __init__(self) -> None:
        self.children: dict[str, "TrieNode"] = {}
        self.is_end_of_word = False
        self.translation: str | None = None
        self.priority: int = 0


class Dictionary:
    """
    Từ điển Trie: nạp các file .txt dạng "hán=việt" (dùng "/" hoặc "|" để
    liệt kê nhiều nghĩa, nghĩa đầu tiên được ưu tiên sử dụng).
    """

    def __init__(self) -> None:
        self.root = TrieNode()
        self.phien_am_dict: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Nạp dữ liệu
    # ------------------------------------------------------------------

    def insert(self, key: str, value: str, priority: int = 0) -> None:
        node = self.root
        for char in key:
            node = node.children.setdefault(char, TrieNode())
        if not node.is_end_of_word or priority >= node.priority:
            node.is_end_of_word = True
            node.translation = value
            node.priority = priority

    def load_folder(self, folder_path: str, priority: int = 0) -> int:
        """Nạp toàn bộ file .txt trong 1 thư mục. Trả về số dòng đã nạp."""
        count = 0
        if not os.path.isdir(folder_path):
            return count
        for file_name in sorted(os.listdir(folder_path)):
            if not file_name.endswith(".txt"):
                continue
            file_path = os.path.join(folder_path, file_name)
            count += self.load_file(file_path, priority)
        return count

    def load_file(self, file_path: str, priority: int = 0) -> int:
        count = 0
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and "=" in line and not line.startswith("#"):
                        key, value = map(str.strip, line.split("=", 1))
                        if key:
                            self.insert(key, value, priority)
                            count += 1
        except Exception as e:
            print(f"Lỗi đọc {file_path}: {e}")
        return count

    def load_trie_from_folders(self, root_dir: str, folder_priority: list[str]) -> None:
        """
        Nạp nhiều thư mục con theo thứ tự ưu tiên tăng dần độ quan trọng.
        Thư mục đứng SAU trong danh sách sẽ có priority thấp hơn (dùng làm
        nền), thư mục đứng TRƯỚC có priority cao hơn (ghi đè khi trùng khóa).
        """
        total = len(folder_priority)
        for idx, folder_name in enumerate(folder_priority):
            folder_path = os.path.join(root_dir, folder_name)
            current_priority = total - idx
            n = self.load_folder(folder_path, current_priority)
            if n:
                print(f"-> Nạp: {folder_name} ({n} mục, ưu tiên {current_priority})")

    def load_phien_am(self, file_path: str) -> None:
        if not os.path.exists(file_path):
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and "=" in line:
                        key, value = map(str.strip, line.split("=", 1))
                        self.phien_am_dict[key] = value
        except Exception as e:
            print(f"Lỗi đọc phiên âm {file_path}: {e}")

    # ------------------------------------------------------------------
    # Tra cứu / tokenize
    # ------------------------------------------------------------------

    @staticmethod
    def convert_punctuation(text: str) -> str:
        return text.translate(_PUNCT_TABLE)

    @staticmethod
    def is_chinese(char: str) -> bool:
        return "\u4e00" <= char <= "\u9fff"

    def search(self, key: str) -> str | None:
        node = self.root
        for char in key:
            node = node.children.get(char)
            if node is None:
                return None
        return node.translation if node.is_end_of_word else None

    def tokenize(self, text: str) -> list[str]:
        """Tách text thành các token: khớp cụm từ Hán dài nhất có trong từ điển
        trước, nếu không khớp gì thì tách từng chữ Hán đơn, còn ký tự khác
        (số, chữ Latin, dấu câu, khoảng trắng...) được gom thành 1 cụm."""
        output: list[str] = []
        i = 0
        length = len(text)

        while i < length:
            node = self.root
            last_found = -1

            for j in range(i, length):
                child = node.children.get(text[j])
                if child is None:
                    break
                node = child
                if node.is_end_of_word:
                    last_found = j

            if last_found != -1:
                output.append(text[i:last_found + 1])
                i = last_found + 1
            elif self.is_chinese(text[i]):
                output.append(text[i])
                i += 1
            else:
                j = i
                while j < length and not self.is_chinese(text[j]):
                    j += 1
                output.append(text[i:j])
                i = j

        return output

    def word_to_viet(self, word: str) -> str:
        """Dịch 1 token sang tiếng Việt, dùng nghĩa đầu tiên trong danh sách nghĩa."""
        res = self.search(word)
        if res is None:
            return word
        mean = res.split("/")[0].split("|")[0].strip()
        return self.phien_am_dict.get(mean, mean)
