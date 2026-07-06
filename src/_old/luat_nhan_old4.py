import re

# Mảng lưu trữ danh sách các luật nhân toàn cục
DYNAMIC_LUAT_NHAN = []

def normalize_punctuation_for_regex(text: str) -> str:
    """Đồng bộ dấu câu Trung Quốc về chuẩn Latinh để so khớp không bao giờ trượt"""
    mapping = {
        "。": ".", "，": ",", "、": ",", "；": ";", "！": "!", "？": "?",
        "：": ":", "（": "(", "）": ")", "〔": "[", "〕": "]", "【": "[",
        "】": "]", "｛": "{", "｝": "}", "『": "“", "』": "”", "～": "~",
        "〖": "[", "〗": "]", "〘": "[", "〙": "]", "〚": "[", "〛": "]", 
        '「': '“', '」': '”',
    }
    for zh_punc, vi_punc in mapping.items():
        text = text.replace(zh_punc, vi_punc)
    return text

def load_luat_nhan_file(file_path: str):
    """Đọc file LuatNhan.txt và biên dịch sang Regex"""
    global DYNAMIC_LUAT_NHAN
    
    # SỬA QUAN TRỌNG: Dùng .clear() thay vì gán bằng [] để giữ nguyên tham chiếu sang main.py
    DYNAMIC_LUAT_NHAN.clear() 
    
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
            
            # Chuẩn hóa dấu câu trong luật để khớp chuẩn với văn bản đầu vào
            zh_pattern = normalize_punctuation_for_regex(zh_pattern)
            
            # Bóc tách danh sách các tham số biến {0}, {1}...
            placeholders = re.findall(r'\{(\d+)\}', zh_pattern)
            
            # Escape các ký tự đặc biệt của regex, bảo vệ cấu trúc dấu câu
            special_chars = r".*+?^$()[]{}|\\"
            escaped_zh = ""
            for char in zh_pattern:
                if char in special_chars and char not in "{}":
                    escaped_zh += "\\" + char
                else:
                    escaped_zh += char
            
            # Biến đổi {0}, {1} thành nhóm bắt giữ mạnh mẽ (.*?)
            for ph in placeholders:
                escaped_zh = escaped_zh.replace(f'{{{ph}}}', r'(.*?)')
            
            compiled_pattern = re.compile(escaped_zh)
            DYNAMIC_LUAT_NHAN.append((compiled_pattern, vi_template, placeholders))
        DYNAMIC_LUAT_NHAN.sort(key=lambda x: len(x[3]), reverse=True)
        
        # Bỏ chuỗi gốc đi để giữ nguyên cấu trúc bộ 3 (pattern, template, placeholders) cho main.py
        DYNAMIC_LUAT_NHAN = [(item[0], item[1], item[2]) for item in DYNAMIC_LUAT_NHAN]    
        print(f"-> Đã nạp thành công {len(DYNAMIC_LUAT_NHAN)} quy tắc Luật Nhân.")
    except Exception as e:
        print(f"Lỗi khi đọc file Luật Nhân {file_path}: {e}")