import os

def loc_file_vietphrase(file_goc, file_chu_thuong, file_viet_hoa):
    lines_thuong = []
    lines_hoa = []

    # Đọc file gốc
    with open(file_goc, 'r', encoding='utf-8') as f:
        for line in f:
            line_strip = line.strip()
            if not line_strip or '=' not in line_strip:
                continue
            
            # Tách phần tiếng Trung và phần tiếng Việt qua dấu '='
            _, tieng_viet = line_strip.split('=', 1)
            
            # KIỂM TRA ĐIỀU KIỆN TÁCH:
            # Nếu phần tiếng Việt có chứa bất kỳ ký tự viết hoa nào -> Đưa vào nhóm viết hoa
            # .islower() trả về True nếu toàn bộ chữ cái trong chuỗi là chữ thường
            if any(c.isupper() for c in tieng_viet):
                lines_hoa.append(line_strip)
            else:
                lines_thuong.append(line_strip)

    # Ghi ra các dòng thuần chữ thường (giữ nguyên gốc)
    with open(file_chu_thuong, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines_thuong) + '\n')

    # Ghi ra các dòng có chứa chữ viết hoa (giữ nguyên gốc)
    with open(file_viet_hoa, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines_hoa) + '\n')

    print("--- LỌC VÀ TÁCH HOÀN TẤT ---")
    print(f"Tổng số dòng chữ thường lọc được: {len(lines_thuong)} -> Lưu tại: {file_chu_thuong}")
    print(f"Tổng số dòng có viết hoa lọc được: {len(lines_hoa)} -> Lưu tại: {file_viet_hoa}")

# --- GIỮ NGUYÊN CẤU HÌNH ĐƯỜNG DẪN CỦA BẠN ---
FILE_GOC = './src/test_dic/Name/Names.txt' 
FILE_CHU_THUONG = './src/test_dic/Name/nghia_chu_thuong.txt'
FILE_VIET_HOA = './src/test_dic/Name/nghia_viet_hoa.txt'

if __name__ == '__main__':
    # Tạo dữ liệu giả lập có cả viết hoa lẫn viết thường để test logic
    if not os.path.exists(FILE_GOC):
        # Đảm bảo có thư mục trước khi ghi file test
        os.makedirs(os.path.dirname(FILE_GOC), exist_ok=True)
        with open(FILE_GOC, 'w', encoding='utf-8') as f:
            f.write("显圣=hiển thánh/hiển linh\n")            # Chữ thường
            f.write("显学=học thuyết nổi tiếng/hiển học\n")   # Chữ thường
            f.write("北京=Bắc Kinh\n")                         # Có viết hoa
            f.write("诸葛亮=Gia Cát Lượng\n")                  # Có viết hoa

    loc_file_vietphrase(FILE_GOC, FILE_CHU_THUONG, FILE_VIET_HOA)