import re

# 1. Từ điển để chuyển đổi số chữ Hán sang số thường (cơ bản)
# Để làm chính xác hoàn toàn các số lớn như "第一百零五", bạn cần một hàm parse phức tạp hơn,
# nhưng đây là bảng map cơ bản cho các chương nhỏ hoặc số đơn lẻ.
CHINESE_NUMS = {
    '零': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
    '十': 10, '百': 100, '千': 1000
}

# def chinese_to_arabic(ch_str):
#     """Hàm phụ chuyển đổi số chữ Hán cơ bản thành số La Tinh"""
#     # Đây là logic đơn giản cho các số từ 1-99 thường gặp trong số chương
#     if len(ch_str) == 1:
#         return str(CHINESE_NUMS.get(ch_str, ch_str))
#     if len(ch_str) == 2 and ch_str[0] == '十': # 十一 -> 11
#         return str(10 + CHINESE_NUMS.get(ch_str[1], 0))
#     if len(ch_str) == 3 and ch_str[1] == '十': # 二十一 -> 21
#         return str(CHINESE_NUMS.get(ch_str[0], 0) * 10 + CHINESE_NUMS.get(ch_str[2], 0))
#     return ch_str # Trả về nguyên bản nếu quá phức tạp
def chinese_to_arabic(ch_str):
    """Hàm nâng cấp: Xử lý cả số Hán cấu trúc (Văn bản) và số Hán liệt kê (Số lười)"""
    CHINESE_NUMS = {
        '零': '0', '〇': '0', '一': '1', '二': '2', '三': '3', '四': '4', 
        '五': '5', '六': '6', '七': '7', '八': '8', '九': '9'
    }
    
    # TRƯỜNG HỢP 1: Tác giả viết số kiểu liệt kê rời (Ví dụ: 一五 -> 15, 二零 -> 20)
    # Dấu hiệu: Không chứa các từ hàng chục, hàng trăm, hàng nghìn
    if not any(char in ch_str for char in ['十', '百', '千']):
        # Đổi từng chữ thành số số thường rồi nối lại
        return "".join([CHINESE_NUMS.get(char, char) for char in ch_str])
        
    # TRƯỜNG HỢP 2: Tác giả viết đúng chuẩn ngữ pháp (Ví dụ: 二十一, 第一百零五)
    # (Giữ nguyên logic cũ hoặc dùng thư viện chuyên dụng nếu truyện quá dài)
    # Dưới đây là logic cơ bản cho số < 100 có chữ "十"
    MAP_VAL = {'零':0, '一':1, '二':2, '三':3, '四':4, '五':5, '六':6, '七':7, '八':8, '九':9, '十':10}
    if len(ch_str) == 1:
        return str(MAP_VAL.get(ch_str, ch_str))
    if len(ch_str) == 2 and ch_str[0] == '十': # 十五 -> 15
        return str(10 + MAP_VAL.get(ch_str[1], 0))
    if len(ch_str) == 3 and ch_str[1] == '十': # 二十五 -> 25
        return str(MAP_VAL.get(ch_str[0], 0) * 10 + MAP_VAL.get(ch_str[2], 0))
        
    return ch_str # Trả về nguyên bản nếu vượt quá khả năng xử lý cơ bản
# 2. Hàm xử lý chính bằng Regex
def translate_chapters(text):
    # Pattern 1: Số La Tinh (Ví dụ: 第105章, 第 20 章)
    # Bắt các từ: 章 (Chương), 节 (Tiết), 回 (Hồi), 卷 (Quyển)
    arabic_pattern = r'第\s*(\d+)\s*([章节回卷])'
    
    def replace_arabic(match):
        num = match.group(1)      # Lấy số chương (Group 1)
        unit = match.group(2)     # Lấy đơn vị phân loại (Group 2)
        
        # Map đơn vị sang tiếng Việt
        unit_map = {'章': 'Chương', '节': 'Tiết', '回': 'Hồi', '卷': 'Quyển'}
        viet_unit = unit_map.get(unit, 'Chương')
        
        return f"{viet_unit} {num}"

    # Thay thế cụm số La Tinh trước
    text = re.sub(arabic_pattern, replace_arabic, text)
    
    # Pattern 2: Số chữ Hán (Ví dụ: 第一百章, 第二十一章)
    chinese_pattern = r'第\s*([一二三四五六七八九十百千零]+)\s*([章节回卷])'
    
    def replace_chinese(match):
        ch_num = match.group(1)
        unit = match.group(2)
        
        # Chuyển chữ Hán thành số thường
        num = chinese_to_arabic(ch_num)
        
        unit_map = {'章': 'Chương', '节': 'Tiết', '回': 'Hồi', '卷': 'Quyển'}
        viet_unit = unit_map.get(unit, 'Chương')
        
        return f"{viet_unit} {num}"
    
    # Thay thế cụm số chữ Hán
    text = re.sub(chinese_pattern, replace_chinese, text)
    
    return text

# --- THỬ NGHIỆM ---
raw_text = """
一一一章
"""

translated_text = translate_chapters(raw_text)
print(translated_text)