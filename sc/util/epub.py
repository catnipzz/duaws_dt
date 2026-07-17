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
    # Pattern này nhận diện các dòng bắt đầu bằng: Chương X, Chuong X, Hồi X, Tập X, Quyển X...
    # (Có thể có khoảng trắng hoặc dấu tab ở đầu dòng)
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
            # Chương này kéo dài từ vị trí của nó đến trước vị trí chương sau (hoặc đến hết file nếu là chương cuối)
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
    print(f"Thành công! Đã chuyển đổi '{txt_file_path}' thành '{epub_file_path}' với {len(epub_chapters)} chương.")


# --- HƯỚNG DẪN CHẠY CODE ---
if __name__ == "__main__":
    # Thay đổi các thông số bên dưới cho phù hợp với file của bạn:
    INPUT_TXT = "./src/text/output/vợ ta như nô (1-13 xong) tác giả- gzedleew [我妻如奴（1-13完）作者-gzedleew].txt"  # Tên hoặc đường dẫn file .txt đầu vào
    
    OUTPUT_DIR = "./src/text/epub/"  
    base_name = os.path.basename(INPUT_TXT)
    
    output_filename = f"{base_name.rsplit('.', 1)[0]}.epub"  # Tạo tên file EPUB từ tên file TXT
    OUTPUT_EPUB = os.path.join(OUTPUT_DIR, output_filename)  # Đ
    
    TEN_SACH = f"{base_name.rsplit('.', 1)[0]}.epub"   # Tiêu đề cuốn sách
    TAC_GIA = ""  # Tên tác giả

    # Gọi hàm thực thi
    convert_txt_to_epub(INPUT_TXT, OUTPUT_EPUB, TEN_SACH, TAC_GIA)