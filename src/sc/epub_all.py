import os
import re
from ebooklib import epub


def convert_txt_to_epub(txt_file_path, epub_file_path, book_title, author="Unknown"):
    # 1. Đọc nội dung file TXT với mã hóa UTF-8
    if not os.path.exists(txt_file_path):
        print(f"Lỗi: Không tìm thấy file {txt_file_path}")
        return

    with open(txt_file_path, "r", encoding="utf-8") as f:
        full_text = f.read()

    # 2. Định nghĩa Regex để tìm tiêu đề chương
    chapter_pattern = re.compile(
        r"^\s*(Chương|Chuong|Hồi|Hoi|Tập|Tap|Quyển|Quyen)\s+\d+.*$",
        re.IGNORECASE | re.MULTILINE,
    )

    # Tìm vị trí tất cả các tiêu đề chương
    matches = list(chapter_pattern.finditer(full_text))

    chapters = []

    # Nếu không tìm thấy chương nào theo nhận diện tự động
    if not matches:
        print(
            "Cảnh báo: Không tự động tìm thấy tiêu đề chương dạng 'Chương X'. Toàn bộ file sẽ được gộp vào 1 chương duy nhất."
        )
        chapters.append(("Phần mở đầu", full_text))
    else:
        # Xử lý đoạn văn bản TRƯỚC chương 1 (nếu có lời mở đầu, giới thiệu...)
        first_chap_start = matches[0].start()
        intro_text = full_text[:first_chap_start].strip()
        if intro_text:
            chapters.append(("Lời Giới Thiệu", intro_text))

        # Tách nội dung từng chương dựa vào vị trí các tiêu đề tìm được
        for i in range(len(matches)):
            start_pos = matches[i].start()
            end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)

            # Lấy dòng tiêu đề chương
            chap_title = matches[i].group(0).strip()
            # Lấy nội dung chương (bỏ dòng tiêu đề đi)
            chap_content = full_text[start_pos:end_pos].replace(chap_title, "", 1).strip()

            chapters.append((chap_title, chap_content))

    # 3. Khởi tạo sách EPUB
    book = epub.EpubBook()
    book.set_identifier("txt_converted_book_" + os.path.basename(txt_file_path).replace(".", "_"))
    book.set_title(book_title)
    book.set_language("vi")
    book.add_author(author)

    epub_chapters = []
    toc_links = []

    # 4. Duyệt qua danh sách chương đã tách để tạo file HTML nội dung
    for idx, (title, content) in enumerate(chapters):
        file_name = f"chapter_{idx+1}.xhtml"

        # Định dạng các đoạn văn bản bằng thẻ <p> để hiển thị đẹp trên app đọc sách
        paragraphs = content.split("\n")
        html_paragraphs = ""
        for p in paragraphs:
            p_clean = p.strip()
            if p_clean:  # Bỏ qua dòng trống
                html_paragraphs += f"    <p>{p_clean}</p>\n"

        # Tạo file EpubHtml
        epub_chap = epub.EpubHtml(title=title, file_name=file_name, lang="vi")
        epub_chap.content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: sans-serif; padding: 10px; line-height: 1.5; }}
                h1 {{ text-align: center; color: #333333; margin-bottom: 20px; }}
                p {{ text-indent: 1.5em; margin-bottom: 0.8em; text-align: justify; }}
            </style>
        </head>
        <body>
            <h1>{title}</h1>
            {html_paragraphs}
        </body>
        </html>
        """

        book.add_item(epub_chap)
        epub_chapters.append(epub_chap)

        # Tạo liên kết cho mục lục (TOC)
        toc_links.append(epub.Link(file_name, title, f"chap_{idx+1}"))

    # 5. Cấu hình Mục lục và Điều hướng cho file EPUB
    book.toc = tuple(toc_links)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    # Spine xác định thứ tự đọc, bắt đầu bằng trang mục lục hệ thống 'nav'
    book.spine = ["nav"] + epub_chapters

    # 6. Ghi ra file EPUB hoàn chỉnh
    epub.write_epub(epub_file_path, book, {})
    print(f"🎉 Thành công! Đã chuyển đổi sang '{epub_file_path}' ({len(epub_chapters)} chương).")


# ---------------------------------------------------------------------------
# Khối điều khiển quét đa file
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Khai báo thư mục đầu vào và đầu ra
    INPUT_DIR = "./src/text/output"   # Thư mục chứa các file .txt gốc
    OUTPUT_DIR = "./src/text/output"  # Thư mục xuất file .epub (có thể đổi sang thư mục khác nếu muốn tách biệt)
    TAC_GIA = "Unknown"               # Tên tác giả mặc định

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    if not os.path.isdir(INPUT_DIR):
        print(f"❌ Không tìm thấy thư mục đầu vào: {INPUT_DIR}")
    else:
        # Tìm và lọc tất cả các file có đuôi .txt trong thư mục
        txt_files = [f for f in os.listdir(INPUT_DIR) if f.endswith(".txt")]

        if not txt_files:
            print(f"📭 Không tìm thấy file .txt nào trong thư mục: {INPUT_DIR}")
        else:
            print(f"📂 Tìm thấy {len(txt_files)} file .txt cần xử lý sang định dạng EPUB.\n")

            for file_name in txt_files:
                input_txt_path = os.path.join(INPUT_DIR, file_name)
                
                # Trích xuất tên file (loại bỏ extension .txt)
                base_name_without_ext = os.path.splitext(file_name)[0]
                
                # Thiết lập tên file và đường dẫn cho file EPUB đầu ra
                output_filename = f"{base_name_without_ext}.epub"
                output_epub_path = os.path.join(OUTPUT_DIR, output_filename)
                
                # --- THUẬT TOÁN BỎ QUA FILE ĐÃ XỬ LÝ ---
                if os.path.exists(output_epub_path):
                    print(f"⏩ Bỏ qua (File EPUB đã tồn tại): {output_filename}")
                    continue

                # Lấy tên file gốc làm tiêu đề hiển thị trong sách (Book Title)
                ten_sach = base_name_without_ext

                print(f"🚀 Đang xử lý convert: {file_name} -> {output_filename} ...")
                try:
                    convert_txt_to_epub(input_txt_path, output_epub_path, ten_sach, TAC_GIA)
                except Exception as e:
                    print(f"❌ Có lỗi xảy ra với file {file_name}: {e}")

            print("\n🏁 Hoàn tất quá trình quét và convert thư mục hoàn chỉnh!")