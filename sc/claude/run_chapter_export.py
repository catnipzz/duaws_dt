# -*- coding: utf-8 -*-
"""
run_chapter_export.py
------------------------
Script chạy để tách 1 file truyện (.txt) thành từng chương riêng (đặt tên
theo số chương) + xuất kèm 1 file JSON mô tả volume/chương (50 chương/volume).

Chỉnh phần CONFIG rồi chạy:

    python run_chapter_export.py

Có 2 chế độ input:
    - INPUT_IS_TRANSLATED = True  : file input đã là tiếng Việt (vd file xuất
      ra từ run_translate.py, tiêu đề đã có dạng "Chương 12 ...").
    - INPUT_IS_TRANSLATED = True : file input là chữ Hán gốc (tiêu đề dạng
      "第12章 ..." hoặc "第十二章 ..."). Script sẽ tự dịch toàn bộ (dùng cùng
      bộ từ điển/luật nhân ở run_translate.py) trước khi tách chương.
"""

from __future__ import annotations
import os

from sc.claude.chapter_export1 import export_chapters, export_volumes_json

# ============================== CONFIG ==============================
INPUT_FILE = "./data/input/《神国之上》作者：见异思剑（精校全本_番外21章）.txt"

# True  = input đã là văn bản tiếng Việt đã dịch sẵn
# False = input là chữ Hán gốc, script sẽ dịch (dùng dict/ cùng cấu hình run_translate.py)
INPUT_IS_TRANSLATED = False

# Chỉ dùng khi INPUT_IS_TRANSLATED = True (cấu hình từ điển, xem run_translate.py)
DICT_ROOT = "./dict"
FOLDER_PRIORITY = ["Name", "VietPhrase"]
LUAT_NHAN_FILE = os.path.join(DICT_ROOT, "LuatNhan.txt")
PHIEN_AM_FILE = os.path.join(DICT_ROOT, "phien_am.txt")

OUTPUT_CHAPTERS_DIR = "./data/chapters"
OUTPUT_JSON_PATH = "./data/chapters/volumes.json"
CHAPTERS_PER_VOLUME = 50
FILENAME_PADDING = 4  # số chữ số đệm 0 cho tên file, vd 4 -> "0001.txt"
# ======================================================================


if __name__ == "__main__":
    if not os.path.exists(INPUT_FILE):
        print(f"\u274c Kh\u00f4ng t\u00ecm th\u1ea5y file \u0111\u1ea7u v\u00e0o: {INPUT_FILE}")
        raise SystemExit(1)

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if not INPUT_IS_TRANSLATED:
        from translator import build_translator

        translator = build_translator(
            dict_root=DICT_ROOT,
            folder_priority=FOLDER_PRIORITY,
            luat_nhan_file=LUAT_NHAN_FILE if os.path.exists(LUAT_NHAN_FILE) else None,
            phien_am_file=PHIEN_AM_FILE if os.path.exists(PHIEN_AM_FILE) else None,
        )
        content = translator.translate(content)

    chapters = export_chapters(
        content,
        output_dir=OUTPUT_CHAPTERS_DIR,
        chapters_per_volume=CHAPTERS_PER_VOLUME,
        filename_padding=FILENAME_PADDING,
    )

    if chapters:
        export_volumes_json(chapters, OUTPUT_JSON_PATH, CHAPTERS_PER_VOLUME)
