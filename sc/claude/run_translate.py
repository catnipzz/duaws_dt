# -*- coding: utf-8 -*-
"""
run_translate.py
------------------
Script chạy chính để dịch truyện. Chỉnh các biến trong phần CONFIG bên dưới
cho phù hợp với cấu trúc thư mục của bạn rồi chạy:

    python run_translate.py

Cấu trúc thư mục từ điển gợi ý:
    dict/
        Name/            (tên riêng, ưu tiên cao nhất — tùy chọn)
        VietPhrase/       (từ điển chính, nhiều file .txt "hán=việt")
        LuatNhan.txt      (luật nhân, mỗi dòng "hán{0}...=việt {0}...")
        phien_am.txt      (phiên âm dự phòng khi 1 nghĩa không có nghĩa Việt — tùy chọn)

Có thể dịch:
    - 1 file duy nhất (đặt SINGLE_FILE)
    - hoặc toàn bộ thư mục .txt (đặt INPUT_DIR)
"""

from __future__ import annotations
import os

from translator import build_translator, sanitize_filename

# ============================== CONFIG ==============================
DICT_ROOT = "./dict"
FOLDER_PRIORITY = ["Name", "VietPhrase"]          # thư mục đứng trước có ưu tiên cao hơn
LUAT_NHAN_FILE = os.path.join(DICT_ROOT, "LuatNhan.txt")
PHIEN_AM_FILE = os.path.join(DICT_ROOT, "phien_am.txt")

# Chế độ 1: dịch 1 file duy nhất (để trống "" nếu muốn dùng chế độ thư mục)
SINGLE_FILE = ""  # ví dụ: "./data/input/test.txt"

# Chế độ 2: dịch toàn bộ thư mục .txt
INPUT_DIR = "./data/input"
OUTPUT_DIR = "./data/output"

CONVERT_LARGE_NUMBERS = True   # bật/tắt việc quy đổi số Hán lớn (万/亿, kèm 多/余/来/几) sang số Ả Rập
# ======================================================================


def translate_single_file(translator, input_path: str, output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.basename(input_path)
    filename_raw, ext = os.path.splitext(base_name)

    translated_filename = sanitize_filename(translator.translate(filename_raw))
    clean_raw = sanitize_filename(filename_raw)
    output_path = os.path.join(output_dir, f"{translated_filename} [{clean_raw}]{ext}")

    with open(input_path, "r", encoding="utf-8") as f:
        content = f.read()

    result = translator.translate(content)

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        f.write(result)

    print(f"\U0001f389 Xong! B\u1ea3n d\u1ecbch: {output_path}")


def translate_folder(translator, input_dir: str, output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)
    if not os.path.isdir(input_dir):
        print(f"\u274c Kh\u00f4ng t\u00ecm th\u1ea5y th\u01b0 m\u1ee5c \u0111\u1ea7u v\u00e0o: {input_dir}")
        return

    input_files = [f for f in os.listdir(input_dir) if f.endswith(".txt")]
    if not input_files:
        print(f"\U0001f4ed Kh\u00f4ng c\u00f3 file .txt n\u00e0o trong: {input_dir}")
        return

    print(f"\U0001f4c2 T\u00ecm th\u1ea5y {len(input_files)} file .txt c\u1ea7n x\u1eed l\u00fd.\n")
    for file_name in input_files:
        input_path = os.path.join(input_dir, file_name)
        filename_raw, ext = os.path.splitext(file_name)

        translated_filename = sanitize_filename(translator.translate(filename_raw))
        clean_raw = sanitize_filename(filename_raw)
        output_path = os.path.join(output_dir, f"{translated_filename} [{clean_raw}]{ext}")

        if os.path.exists(output_path):
            print(f"\u23e9 B\u1ecf qua (\u0111\u00e3 x\u1eed l\u00fd): {file_name}")
            continue

        print(f"\U0001f680 \u0110ang d\u1ecbch: {file_name} ...")
        try:
            with open(input_path, "r", encoding="utf-8") as f:
                content = f.read()
            result = translator.translate(content)
            with open(output_path, "w", encoding="utf-8", newline="") as f:
                f.write(result)
            print("   \U0001f389 Xong!")
        except Exception as e:
            print(f"   \u274c L\u1ed7i khi d\u1ecbch file {file_name}: {e}")

    print("\n\U0001f3c1 Ho\u00e0n th\u00e0nh to\u00e0n b\u1ed9 th\u01b0 m\u1ee5c!")


if __name__ == "__main__":
    translator = build_translator(
        dict_root=DICT_ROOT,
        folder_priority=FOLDER_PRIORITY,
        luat_nhan_file=LUAT_NHAN_FILE if os.path.exists(LUAT_NHAN_FILE) else None,
        phien_am_file=PHIEN_AM_FILE if os.path.exists(PHIEN_AM_FILE) else None,
        convert_large_numbers=CONVERT_LARGE_NUMBERS,
    )

    if SINGLE_FILE:
        if not os.path.exists(SINGLE_FILE):
            print(f"\u274c Kh\u00f4ng t\u00ecm th\u1ea5y file \u0111\u1ea7u v\u00e0o: {SINGLE_FILE}")
        else:
            translate_single_file(translator, SINGLE_FILE, OUTPUT_DIR)
    else:
        translate_folder(translator, INPUT_DIR, OUTPUT_DIR)
