# -*- coding: utf-8 -*-
"""
run_epub.py
-------------
Script chạy để đóng gói (các) file .txt đã dịch thành .epub.
Chỉnh phần CONFIG rồi chạy:

    python run_epub.py
"""

from __future__ import annotations
import os

from epub_builder import convert_txt_to_epub, convert_folder_to_epub

# ============================== CONFIG ==============================
SINGLE_TXT = ""  # ví dụ: "./data/output/Ten sach [ten goc].txt"; để trống nếu dùng chế độ thư mục
SINGLE_EPUB_OUT = ""  # đường dẫn .epub xuất ra tương ứng với SINGLE_TXT

INPUT_DIR = "./data/output"   # thư mục chứa các file .txt đã dịch
OUTPUT_DIR = "./data/epub"    # thư mục xuất file .epub
AUTHOR = "Unknown"
# ======================================================================


if __name__ == "__main__":
    if SINGLE_TXT:
        base_name = os.path.splitext(os.path.basename(SINGLE_TXT))[0]
        out_path = SINGLE_EPUB_OUT or os.path.join(OUTPUT_DIR, f"{base_name}.epub")
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        convert_txt_to_epub(SINGLE_TXT, out_path, base_name, AUTHOR)
    else:
        convert_folder_to_epub(INPUT_DIR, OUTPUT_DIR, AUTHOR)
