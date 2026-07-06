import re

def chinese_to_arabic(ch_str):
    """
    Hàm nâng cấp toàn diện: Xử lý chính xác cả số liệt kê (一五 -> 15)
    và số ngữ pháp chuẩn (Chữ Hán chính thống lên tới hàng nghìn như 百, 千).
    """
    # Bản đồ giá trị chữ Hán chuẩn
    cn_vals = {'零': 0, '〇': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
    cn_units = {'十': 10, '百': 100, '千': 1000}
    
    # TRƯỜNG HỢP 1: Số liệt kê rời / Số lười (Ví dụ: "一一一" -> "111", "二零" -> "20")
    if not any(char in ch_str for char in cn_units):
        return "".join([str(cn_vals.get(char, char)) for char in ch_str])
        
    # TRƯỜNG HỢP 2: Số đúng ngữ pháp (Ví dụ: "一百一十一", "一万零五", "十五")
    total = 0
    r = 0  # Giá trị tạm thời của hàng đơn vị trước khi nhân với hàng chục/trăm/ngàn
    
    for char in ch_str:
        if char in cn_vals:
            r = cn_vals[char]
        elif char in cn_units:
            unit = cn_units[char]
            if r == 0 and unit == 10:  # Xử lý trường hợp số mười dạng "十五" thay vì "一十五"
                r = 1
            total += r * unit
            r = 0  # Reset sau khi cộng vào tổng
    total += r  # Cộng nốt hàng đơn vị còn dư ở cuối (nếu có)
    
    return str(total)

def translate_chapters(text):
    # Map đơn vị sang tiếng Việt
    unit_map = {'章': 'Chương', '节': 'Tiết', '回': 'Hồi', '卷': 'Quyển'}
    
    # ---------------------------------------------------------------------
    # Pattern 1: Số La Tinh (Ví dụ: 第105章, 第 20 章, hoặc chỉ có 105章)
    # Dấu ? sau cụm (第\s*) nghĩa là chữ "第" có thể có hoặc không.
    arabic_pattern = r'(?:第\s*)?(\d+)\s*([章节回卷])'
    
    def replace_arabic(match):
        num = match.group(1)
        unit = match.group(2)
        viet_unit = unit_map.get(unit, 'Chương')
        return f"{viet_unit} {num}"

    text = re.sub(arabic_pattern, replace_arabic, text)
    
    # ---------------------------------------------------------------------
    # Pattern 2: Số chữ Hán (Ví dụ: 第一百章, 一一一章, 三十五节)
    # Dấu ? sau cụm (第\s*) áp dụng tương tự để bắt trường hợp thiếu chữ "第"
    chinese_pattern = r'(?:第\s*)?([一二三四五六七八九十百千零〇]+)\s*([章节回卷])'
    
    def replace_chinese(match):
        ch_num = match.group(1)
        unit = match.group(2)
        
        num = chinese_to_arabic(ch_num)
        viet_unit = unit_map.get(unit, 'Chương')
        return f"{viet_unit} {num}"
    
    text = re.sub(chinese_pattern, replace_chinese, text)
    
    return text

# --- THỬ NGHIỆM CÁC TRƯỜNG HỢP ---
test_cases = """
一一一章
第一百一十一章
第123章
二十五章
第〇五回

第一千二百五十二章

正文 999
"""

print(translate_chapters(test_cases))