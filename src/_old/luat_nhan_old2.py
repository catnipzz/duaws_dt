import re

# Danh sách chứa các tuple dạng: (Regex_Pattern, Chuỗi_Template_Việt)
DYNAMIC_LUAT_NHAN = []

def load_luat_nhan_file(file_path: str):
    """Đọc file LuatNhan.txt và biên dịch sang Regex hỗ trợ đa tham số"""
    global DYNAMIC_LUAT_NHAN
    DYNAMIC_LUAT_NHAN = [] # Reset lại danh sách
    
    import os
    if not os.path.exists(file_path):
        print(f"⚠️ Không tìm thấy file Luật Nhân tại: {file_path}")
        return

    try:
        # Thử đọc bằng utf-8 trước, nếu lỗi chuyển sang utf-16
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='utf-16') as f:
                lines = f.readlines()

        for line in lines:
            line = line.strip().replace('\r', '').replace('\n', '')
            if not line or '=' not in line:
                continue
            
            # Tách hai vế
            zh_pattern, vi_template = map(str.strip, line.split('=', 1))
            
            # --- CƠ CHẾ REGEX ĐA THAM SỐ TỰ ĐỘNG ---
            # Tìm tất cả các kí hiệu dạng {0}, {1}, {2} ở vế tiếng Trung
            placeholders = re.findall(r'\{(\d+)\}', zh_pattern)
            
            escaped_zh = re.escape(zh_pattern)
            # Vì re.escape sẽ biến "{0}" thành "\\{0\\}", ta cần thay thế nó thành cụm bắt giữ (.*?) của Regex
            # Nhưng để sau này format đúng thứ tự, chúng ta chỉ cần đổi cụm đó thành (.*?)
            for ph in placeholders:
                escaped_zh = escaped_zh.replace(f'\\{{{ph}\\}}', r'(.*?)')
            
            # Tạo Regex Pattern linh hoạt (bỏ bớt ^ và $ cứng nhắc để khớp giữa câu)
            regex_string = escaped_zh
            compiled_pattern = re.compile(regex_string)
            
            # Lưu thêm danh sách thứ tự các biến xuất hiện ở vế Trung để map chính xác sang vế Việt
            DYNAMIC_LUAT_NHAN.append((compiled_pattern, vi_template, placeholders))
            
        print(f"-> Đã nạp thành công {len(DYNAMIC_LUAT_NHAN)} quy tắc Luật Nhân đa tham số.")
    except Exception as e:
        print(f"Lỗi khi đọc file Luật Nhân {file_path}: {e}")


def apply_luat_nhan(text: str, translate_fn) -> str:
    """Xử lý quét Luật Nhân đa tham số đa biến"""
    global DYNAMIC_LUAT_NHAN
    
    text = text.replace('\r', '').replace('\n', '')
    
    for pattern, template, placeholders in DYNAMIC_LUAT_NHAN:
        matches = list(re.finditer(pattern, text))
        
        for match in reversed(matches):
            full_match_string = match.group(0)
            
            if match.groups():
                # Lấy ra tất cả các cụm từ tiếng Trung tương ứng với các nhóm bắt
                captured_groups = match.groups()
                
                # Dịch từng cụm từ tiếng Trung đó sang tiếng Việt
                translated_values = [translate_fn(g.strip()) for g in captured_groups]
                
                # Tạo một dictionary để mapping (Ví dụ: {'0': 'tiêu viêm', '1': 'huân nhi'})
                param_map = {}
                for idx, ph_num in enumerate(placeholders):
                    if idx < len(translated_values):
                        param_map[ph_num] = translated_values[idx]
                
                # Xây dựng mảng tham số xếp đúng thứ tự từ 0, 1, 2... để nhét vào hàm .format() của vế Việt
                # Phòng trường hợp vế Việt đảo vị trí (Ví dụ vế Trung là {0}...{1} nhưng vế Việt là {1}...{0})
                max_param_idx = max([int(p) for p in param_map.keys()]) if param_map else -1
                format_args = []
                for i in range(max_param_idx + 1):
                    format_args.append(param_map.get(str(i), ""))
                
                # Đút mảng đã sắp xếp vào template tiếng Việt
                final_viet_phrase = template.format(*format_args)
            else:
                final_viet_phrase = template
                
            text = text.replace(full_match_string, final_viet_phrase)
            
    return text