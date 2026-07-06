import re

# Danh sách chứa các tuple dạng: (Regex_Pattern, Chuỗi_Template_Việt)
# Sẽ được nạp đầy sau khi đọc file LuatNhan.txt
DYNAMIC_LUAT_NHAN = []

def load_luat_nhan_file(file_path: str):
    """Đọc file LuatNhan.txt và biên dịch sang Regex"""
    global DYNAMIC_LUAT_NHAN
    DYNAMIC_LUAT_NHAN = [] # Reset lại danh sách
    
    import os
    if not os.path.exists(file_path):
        print(f"⚠️ Không tìm thấy file Luật Nhân tại: {file_path}")
        return

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or '=' not in line:
                    continue
                
                # Tách hai vế (Ví dụ: 应该付给{0}多少钱 = phải trả cho {0} bao nhiêu tiền)
                zh_pattern, vi_template = map(str.strip, line.split('=', 1))
                
                # CHUYỂN ĐỔI SANG REGEX AN TOÀN:
                # 1. Escape các ký tự đặc biệt của Regex có trong câu gốc (nếu có) ngoại trừ dấu {0}
                # Thay vì dùng re.escape trực tiếp làm hỏng dấu {}, ta làm thủ công bằng cách tạm ẩn {0} đi
                placeholder = "___PLACEHOLDER_ZERO___"
                escaped_zh = zh_pattern.replace("{0}", placeholder)
                escaped_zh = re.escape(escaped_zh)
                
                # 2. Thay thế placeholder thành cụm bắt giữ (.*?) của Regex
                regex_string = f"^{escaped_zh}$".replace(placeholder, r"(.*?)")
                # Nếu muốn bắt khớp cụm từ linh hoạt ở giữa câu thay vì bắt nguyên dòng, bỏ dấu ^ và $ ra:
                regex_string = escaped_zh.replace(placeholder, r"(.*?)")
                
                # Biên dịch sẵn Regex Pattern để tối ưu hiệu năng chạy lại nhiều lần
                compiled_pattern = re.compile(regex_string)
                
                DYNAMIC_LUAT_NHAN.append((compiled_pattern, vi_template))
        print(f"-> Đã nạp thành công {len(DYNAMIC_LUAT_NHAN)} quy tắc Luật Nhân từ file.")
    except Exception as e:
        print(f"Lỗi khi đọc file Luật Nhân {file_path}: {e}")


def apply_luat_nhan(text: str, translate_fn) -> str:
    """Xử lý quét Luật Nhân dựa trên dữ liệu đã nạp động từ file"""
    global DYNAMIC_LUAT_NHAN
    
    for pattern, template in DYNAMIC_LUAT_NHAN:
        # Tìm tất cả các đoạn khớp trong chuỗi văn bản
        matches = list(re.finditer(pattern, text))
        
        # Duyệt ngược từ cuối chuỗi lên đầu chuỗi để tránh việc thay thế làm lệch vị trí index của các match sau
        for match in reversed(matches):
            full_match_string = match.group(0)
            
            # Nếu trong mẫu không có nhóm bắt (do file luật không chứa {0}), match.groups() sẽ rỗng
            if match.groups():
                inner_chinese_text = match.group(1)
                # Dịch đệ quy thành phần nằm trong {0}
                inner_vietnamese = translate_fn(inner_chinese_text)
                # Đút vào template tiếng Việt
                final_viet_phrase = template.format(inner_vietnamese)
            else:
                # Trường hợp dòng luật nhân khớp chính xác 100% không chứa tham số biến
                final_viet_phrase = template
                
            text = text.replace(full_match_string, final_viet_phrase)
            
    return text
