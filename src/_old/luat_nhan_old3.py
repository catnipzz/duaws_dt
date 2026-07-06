import re

# Danh sách lưu trữ tuple cấu trúc: (compiled_regex, vi_template, placeholders_list)
DYNAMIC_LUAT_NHAN = []

def load_luat_nhan_file(file_path: str):
    """Đọc file LuatNhan.txt và biên dịch sang cấu trúc Regex nâng cấp, hỗ trợ đa tham số và dấu câu"""
    global DYNAMIC_LUAT_NHAN
    DYNAMIC_LUAT_NHAN = [] # Reset danh sách
    
    import os
    if not os.path.exists(file_path):
        print(f"⚠️ Không tìm thấy file Luật Nhân tại: {file_path}")
        return

    try:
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
            
            zh_pattern, vi_template = map(str.strip, line.split('=', 1))
            
            # 1. Tìm tất cả các biến tham số có mặt ở vế Trung (Ví dụ: {0}, {1})
            placeholders = re.findall(r'\{(\d+)\}', zh_pattern)
            
            # 2. Xây dựng chuỗi Regex mẫu bằng cách escape an toàn nhưng giữ các dấu câu hoạt động
            escaped_zh = re.escape(zh_pattern)
            
            # Vì re.escape biến '{0}' thành '\{0\}', ta cần hoàn tác nó về nhóm bắt mạnh mẽ (.*?) của Regex
            for ph in placeholders:
                escaped_zh = escaped_zh.replace(f'\\{{{ph}\\}}', r'(.*?)')
            
            # KHÔNG sử dụng ^ và $ để luật nhân thoải mái khớp ở bất kỳ vị trí nào trong câu
            compiled_pattern = re.compile(escaped_zh)
            
            DYNAMIC_LUAT_NHAN.append((compiled_pattern, vi_template, placeholders))
            
        print(f"-> Đã nạp thành công {len(DYNAMIC_LUAT_NHAN)} quy tắc Luật Nhân nâng cấp.")
    except Exception as e:
        print(f"Lỗi khi đọc file Luật Nhân {file_path}: {e}")


def apply_luat_nhan(text: str, translate_fn) -> str:
    """Xử lý quyét và thay thế Luật nhân đa biến, đa cấu trúc an toàn bằng Regex Match"""
    global DYNAMIC_LUAT_NHAN
    
    text = text.replace('\r', '').replace('\n', '')
    
    for pattern, template, placeholders in DYNAMIC_LUAT_NHAN:
        
        def regex_replacer(match):
            if match.groups():
                captured_groups = match.groups()
                # Dịch đệ quy các giá trị lõi nằm trong biến {0}, {1}
                translated_values = [translate_fn(g.strip()) for g in captured_groups]
                
                # Bản đồ ánh xạ giá trị dịch (Ví dụ: {'0': 'Tiêu Viêm'})
                param_map = {}
                for idx, ph_num in enumerate(placeholders):
                    if idx < len(translated_values):
                        param_map[ph_num] = translated_values[idx]
                
                # Sắp xếp các tham số đúng vị trí để truyền vào hàm .format()
                max_param_idx = max([int(p) for p in param_map.keys()]) if param_map else -1
                format_args = []
                for i in range(max_param_idx + 1):
                    format_args.append(param_map.get(str(i), ""))
                
                return template.format(*format_args)
            else:
                return template
        
        # Sử dụng re.sub để thay thế đúng vị trí khớp của Regex, triệt tiêu lỗi đè chuỗi thô
        text = re.sub(pattern, regex_replacer, text)
            
    return text