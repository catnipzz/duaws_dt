# -*- coding: utf-8 -*-
"""
chapter_export.py
--------------------
Tách 1 file truyện (.txt) thành từng chương riêng (mỗi chương 1 file .txt,
đặt tên theo số chương) và xuất kèm 1 file JSON mô tả cấu trúc volume/chương,
dạng:

    [
      {
        "title": "Chương 1 - 46",
        "volume_num": 1,
        "chapters": [
          {"title": "Chương 1: Tiềm ẩn nguy cơ", "chapter_num": 1},
          ...
        ]
      },
      ...
    ]

Hỗ trợ input là:
    - Văn bản ĐÃ dịch sang tiếng Việt (dòng tiêu đề dạng "Chương 12 ...")
    - Văn bản CHỮ HÁN gốc (dòng tiêu đề dạng "第12章 ..." hoặc "第十二章 ...")
      -> tự động chuẩn hóa số qua chapter_titles.py trước khi tách.

Số chương mỗi volume mặc định là 50, có thể tùy chỉnh.
"""

from __future__ import annotations
import os
import re
import json

from chapter_titles import translate_chapters, UNIT_MAP

# Dòng tiêu đề chương sau khi đã được chuẩn hóa bởi chapter_titles.translate_chapters
# có dạng: "<Chương|Hồi|Tiết|Quyển> <số> <phần còn lại của tiêu đề (nếu có)>"
_HEADER_UNITS = "|".join(sorted(set(UNIT_MAP.values())))
_HEADER_LINE_PATTERN = re.compile(rf"^\s*({_HEADER_UNITS})\s+(\d+)\s*(.*)$")


def normalize_chapter_headers(text: str) -> str:
    """Chuẩn hóa mọi dòng tiêu đề chương (Hán hoặc đã dịch) về dạng thống nhất
    "Chương/Hồi/Tiết/Quyển <số> <tiêu đề còn lại>". An toàn khi gọi nhiều lần
    (idempotent) vì chỉ thay thế khi còn ký tự đơn vị Hán 章/节/回/卷."""
    return translate_chapters(text)


def split_into_chapters(text: str) -> tuple[str, list[dict]]:
    """
    Tách văn bản (đã chuẩn hóa tiêu đề) thành các chương.

    Trả về:
        (intro_text, chapters)
        - intro_text: phần nội dung đứng TRƯỚC chương đầu tiên (lời tựa...),
          rỗng nếu không có.
        - chapters: list[dict] mỗi phần tử gồm:
            {
                "chapter_num": int,
                "header": str,     # dòng tiêu đề gốc, vd "Chương 1 Tiềm ẩn nguy cơ"
                "unit": str,       # "Chương" | "Hồi" | "Tiết" | "Quyển"
                "title_text": str, # phần tiêu đề sau số chương (có thể rỗng)
                "content": str,    # toàn bộ nội dung chương (không gồm dòng tiêu đề)
            }
    """
    text = normalize_chapter_headers(text)
    lines = text.splitlines()

    header_indices: list[tuple[int, re.Match]] = []
    for i, line in enumerate(lines):
        m = _HEADER_LINE_PATTERN.match(line)
        if m:
            header_indices.append((i, m))

    def _clean_title_text(raw: str) -> str:
        # Bỏ dấu ':'/'-'/'.' thừa còn sót lại ngay sau số chương (vd input
        # gốc đã có sẵn "Chương 1: Tiêu đề" thì group(3) sẽ là ": Tiêu đề").
        return re.sub(r"^[:\-\.\s]+", "", raw).strip()

    if not header_indices:
        return text.strip(), []

    intro_text = "\n".join(lines[: header_indices[0][0]]).strip()

    chapters: list[dict] = []
    for idx, (line_no, m) in enumerate(header_indices):
        unit, num_str = m.group(1), m.group(2)
        title_text = _clean_title_text(m.group(3))
        start = line_no + 1
        end = header_indices[idx + 1][0] if idx + 1 < len(header_indices) else len(lines)
        content = "\n".join(lines[start:end]).strip()

        chapters.append(
            {
                "chapter_num": int(num_str),
                "header": lines[line_no].strip(),
                "unit": unit,
                "title_text": title_text,
                "content": content,
            }
        )

    return intro_text, chapters


def format_chapter_title(chapter: dict) -> str:
    """Ghép lại tiêu đề hiển thị dạng 'Chương 1: Tiềm ẩn nguy cơ' (có dấu ':'
    nếu có phần tiêu đề, không có thì chỉ 'Chương 1')."""
    unit = chapter["unit"]
    num = chapter["chapter_num"]
    title_text = chapter["title_text"]
    if title_text:
        return f"{unit} {num}: {title_text}"
    return f"{unit} {num}"


def build_volumes_json(chapters: list[dict], chapters_per_volume: int = 50) -> list[dict]:
    """Nhóm danh sách chương thành các volume, mỗi volume tối đa `chapters_per_volume` chương."""
    volumes: list[dict] = []
    total = len(chapters)

    for start in range(0, total, chapters_per_volume):
        chunk = chapters[start:start + chapters_per_volume]
        volume_num = start // chapters_per_volume + 1
        first_num = chunk[0]["chapter_num"]
        last_num = chunk[-1]["chapter_num"]
        unit = chunk[0]["unit"]

        volumes.append(
            {
                "title": f"{unit} {first_num} - {last_num}",
                "volume_num": volume_num,
                "chapters": [
                    {"title": format_chapter_title(c), "chapter_num": c["chapter_num"]}
                    for c in chunk
                ],
            }
        )

    return volumes


def export_chapters(
    text: str,
    output_dir: str,
    chapters_per_volume: int = 50,
    filename_padding: int = 4,
    save_intro: bool = True,
) -> list[dict]:
    """
    Tách text thành từng chương, ghi mỗi chương ra 1 file .txt riêng (tên đặt
    theo số chương, đệm số 0 phía trước cho dễ sắp xếp), trả về danh sách
    chapters (dùng để build JSON).
    """
    os.makedirs(output_dir, exist_ok=True)
    intro_text, chapters = split_into_chapters(text)

    if not chapters:
        print("\u26a0\ufe0f  Kh\u00f4ng t\u00ecm th\u1ea5y d\u00f2ng ti\u00eau \u0111\u1ec1 ch\u01b0\u01a1ng n\u00e0o trong file.")
        return []

    if save_intro and intro_text:
        with open(os.path.join(output_dir, "0000_intro.txt"), "w", encoding="utf-8") as f:
            f.write(intro_text)

    for chapter in chapters:
        file_name = f"{chapter['chapter_num']:0{filename_padding}d}.txt"
        file_path = os.path.join(output_dir, file_name)
        full_content = chapter["header"] + "\n\n" + chapter["content"]
        with open(file_path, "w", encoding="utf-8", newline="") as f:
            f.write(full_content.strip() + "\n")

    print(f"\u2705 \u0110\u00e3 t\u00e1ch {len(chapters)} ch\u01b0\u01a1ng v\u00e0o th\u01b0 m\u1ee5c: {output_dir}")
    return chapters


def export_volumes_json(chapters: list[dict], json_path: str, chapters_per_volume: int = 50) -> None:
    volumes = build_volumes_json(chapters, chapters_per_volume)
    os.makedirs(os.path.dirname(json_path) or ".", exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(volumes, f, ensure_ascii=False, indent=2)
    print(f"\u2705 \u0110\u00e3 xu\u1ea5t JSON ({len(volumes)} volume): {json_path}")
