def xoa_dau_hai_cham(file_vao, file_ra):
    try:
        # Đọc nội dung từ file gốc
        with open(file_vao, "r", encoding="utf-8") as f:
            noi_dung = f.read()

        # Thay thế tất cả dấu : bằng chuỗi rỗng
        noi_dung_moi = noi_dung.replace(":", "")

        # Ghi nội dung mới vào file đầu ra (có thể trùng tên để ghi đè)
        with open(file_ra, "w", encoding="utf-8") as f:
            f.write(noi_dung_moi)

        print(f"🎉 Đã xử lý xong! Kết quả được lưu tại: {file_ra}")

    except FileNotFoundError:
        print(f"❌ Lỗi: Không tìm thấy file '{file_vao}'. Bạn kiểm tra lại đường dẫn nhé.")
    except Exception as e:
        print(f"❌ Có lỗi xảy ra: {e}")


# --- CẤU HÌNH ĐƯỜNG DẪN FILE Ở ĐÂY ---
FILE_GOC = "./src/dict_og/Names.txt"  # Thay bằng tên file của bạn
FILE_KET_QUA = "./src/dict_og/Names_no_colon.txt"  # File chứa kết quả sau khi xóa

# Chạy hàm
xoa_dau_hai_cham(FILE_GOC, FILE_KET_QUA)