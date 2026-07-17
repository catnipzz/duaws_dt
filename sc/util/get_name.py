import jieba.posseg as pseg

def load_han_viet_dict(dict_path):
    """
    Nạp file phiên âm Hán Việt thành một từ điển {chữ_trung: chữ_việt}
    """
    han_viet_dict = {}
    try:
        with open(dict_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if '=' in line:
                    trung, viet = line.split('=', 1)
                    # Lưu chữ Trung làm key, chữ Việt làm value
                    han_viet_dict[trung.strip()] = viet.strip()
    except FileNotFoundError:
        print(f"Lỗi: Không tìm thấy file phiên âm tại {dict_path}")
    return han_viet_dict

def translate_to_han_viet(chinese_name, han_viet_dict):
    """
    Chuyển đổi một tên tiếng Trung sang Hán Việt bằng cách tra từng chữ đơn
    """
    viet_words = []
    for char in chinese_name:
        # Tra từ điển, nếu không thấy thì giữ nguyên chữ Trung đó
        viet_word = han_viet_dict.get(char, char)
        # Viết hoa chữ cái đầu cho giống tên riêng (tùy chọn)
        viet_word = viet_word.capitalize() 
        viet_words.append(viet_word)
    
    # Nối các từ lại bằng khoảng trắng (Ví dụ: "Mao" "Trạch" "Đông" -> "Mao Trạch Đông")
    return " ".join(viet_words)

def extract_and_convert_names(input_txt_path, dict_path, output_txt_path):
    # 1. Nạp từ điển Hán Việt
    print("Mọi người đợi chút, đang nạp từ điển Hán Việt...")
    han_viet_dict = load_han_viet_dict(dict_path)
    
    # 2. Đọc file văn bản tiếng Trung và trích xuất tên người
    unique_names = set() # Dùng set để tự động loại bỏ các tên trùng lặp
    
    print(f"Đang đọc file tiếng Trung và trích xuất tên từ {input_txt_path}...")
    try:
        with open(input_txt_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                # Sử dụng jieba.posseg để phân tích từ và từ loại
                words = pseg.cut(line)
                for word, flag in words:
                    # 'nr' là nhãn từ loại dành cho Tên người (Person's name) trong jieba
                    if flag == 'nr' and len(word) >= 2: 
                        unique_names.add(word)
    except FileNotFoundError:
        print(f"Lỗi: Không tìm thấy file văn bản đầu vào tại {input_txt_path}")
        return

    # 3. Dịch sang Hán Việt và ghi ra file kết quả
    print(f"Đang dịch và lưu kết quả vào {output_txt_path}...")
    with open(output_txt_path, 'w', encoding='utf-8') as f_out:
        # Sắp xếp lại danh sách tên cho đẹp (tùy chọn)
        for cn_name in sorted(unique_names):
            vn_name = translate_to_han_viet(cn_name, han_viet_dict)
            # Ghi theo định dạng tiếng trung=tiếng việt
            f_out.write(f"{cn_name}={vn_name}\n")
            
    print(f"Hoàn thành! Đã trích xuất được {len(unique_names)} tên người.")

# --- CẤU HÌNH ĐƯỜNG DẪN FILE ---
if __name__ == "__main__":
    file_tieng_trung = "./src/text/input/妻欲公与媳.txt"    # File chứa truyện hoặc văn bản tiếng Trung
    file_phien_am = "./src/test_dic/phien_am.txt"      # File chứa dữ liệu Trung=Việt của bạn
    file_ket_qua = "ket_qua_ten.txt"    # File sẽ lưu kết quả sau khi chạy
    
    extract_and_convert_names(file_tieng_trung, file_phien_am, file_ket_qua)