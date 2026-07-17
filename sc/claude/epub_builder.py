# -*- coding: utf-8 -*-
"""
epub_builder.py
-----------------
Chuyển 1 file .txt (đã dịch sang tiếng Việt) thành file .epub, tự động
tách chương dựa trên các dòng tiêu đề dạng "Chương X", "Hồi X", "Tập X",
"Quyển X". Thay thế epub.py / epub_all.py cũ, gộp chung logic 1-file và
xử-lý-hàng-loạt vào 1 module.

Yêu cầu thư viện: EbookLib (pip install EbookLib --break-system-packages)
"""

from __future__ import annotations
import os
import re
from ebooklib import epub

_CHAPTER_PATTERN = re.compile(
    r"^\s*(Ch\u01b0\u01a1ng|Chuong|H\u1ed3i|Hoi|T\u1eadp|Tap|Quy\u1ec3n|Quyen|Ti\u1ebft|Tiet)\s+\S+.*$",
    re.IGNORECASE | re.MULTILINE,
)

_STYLE = """
body { font-family: sans-serif; padding: 10px; line-height: 1.5; }
h1 { text-align: center; color: #333333; margin-bottom: 20px; }
p { text-indent: 1.5em; margin-bottom: 0.8em; text-align: justify; }
"""


def split_chapters(full_text: str) -> list[tuple[str, str]]:
    """Tách văn bản thành list (tiêu_đề, nội_dung) dựa theo dòng tiêu đề chương."""
    matches = list(_CHAPTER_PATTERN.finditer(full_text))
    chapters: list[tuple[str, str]] = []

    if not matches:
        return [("Phần mở đầu", full_text)]

    first_start = matches[0].start()
    intro = full_text[:first_start].strip()
    if intro:
        chapters.append(("Lời Giới Thiệu", intro))

    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        title = m.group(0).strip()
        content = full_text[start:end].replace(title, "", 1).strip()
        chapters.append((title, content))

    return chapters


def _content_to_html(title: str, content: str) -> str:
    paragraphs = [p.strip() for p in content.split("\n") if p.strip()]
    html_paragraphs = "\n".join(f"    <p>{p}</p>" for p in paragraphs)
    return f"""
    <html>
    <head><style>{_STYLE}</style></head>
    <body>
        <h1>{title}</h1>
        {html_paragraphs}
    </body>
    </html>
    """


def convert_txt_to_epub(
    txt_file_path: str,
    epub_file_path: str,
    book_title: str,
    author: str = "Unknown",
    language: str = "vi",
) -> None:
    if not os.path.exists(txt_file_path):
        print(f"L\u1ed7i: Kh\u00f4ng t\u00ecm th\u1ea5y file {txt_file_path}")
        return

    with open(txt_file_path, "r", encoding="utf-8") as f:
        full_text = f.read()

    chapters = split_chapters(full_text)
    if len(chapters) == 1 and chapters[0][0] == "Phần mở đầu":
        print("Cảnh báo: Không tìm thấy tiêu đề chương, gộp toàn bộ vào 1 chương.")

    book = epub.EpubBook()
    book.set_identifier("book_" + os.path.basename(txt_file_path).replace(".", "_"))
    book.set_title(book_title)
    book.set_language(language)
    book.add_author(author)

    epub_chapters = []
    toc_links = []

    for idx, (title, content) in enumerate(chapters):
        file_name = f"chapter_{idx + 1}.xhtml"
        epub_chap = epub.EpubHtml(title=title, file_name=file_name, lang=language)
        epub_chap.content = _content_to_html(title, content)

        book.add_item(epub_chap)
        epub_chapters.append(epub_chap)
        toc_links.append(epub.Link(file_name, title, f"chap_{idx + 1}"))

    book.toc = tuple(toc_links)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav"] + epub_chapters

    epub.write_epub(epub_file_path, book, {})
    print(f"\U0001f389 \u0110\u00e3 t\u1ea1o '{epub_file_path}' ({len(epub_chapters)} ch\u01b0\u01a1ng).")


def convert_folder_to_epub(input_dir: str, output_dir: str, author: str = "Unknown") -> None:
    """Chuyển toàn bộ .txt trong input_dir sang .epub trong output_dir, bỏ qua file đã có."""
    os.makedirs(output_dir, exist_ok=True)
    if not os.path.isdir(input_dir):
        print(f"\u274c Kh\u00f4ng t\u00ecm th\u1ea5y th\u01b0 m\u1ee5c: {input_dir}")
        return

    txt_files = [f for f in os.listdir(input_dir) if f.endswith(".txt")]
    if not txt_files:
        print(f"\U0001f4ed Kh\u00f4ng c\u00f3 file .txt n\u00e0o trong: {input_dir}")
        return

    for file_name in txt_files:
        input_path = os.path.join(input_dir, file_name)
        base_name = os.path.splitext(file_name)[0]
        output_path = os.path.join(output_dir, f"{base_name}.epub")

        if os.path.exists(output_path):
            print(f"\u23e9 B\u1ecf qua (\u0111\u00e3 t\u1ed3n t\u1ea1i): {file_name}")
            continue

        print(f"\U0001f680 \u0110ang chuy\u1ec3n: {file_name} -> {base_name}.epub ...")
        try:
            convert_txt_to_epub(input_path, output_path, base_name, author)
        except Exception as e:
            print(f"\u274c L\u1ed7i v\u1edbi file {file_name}: {e}")
