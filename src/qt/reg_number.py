import re

def chinese_to_arabic(ch_str):
    """
    Hàm nâng cấp toàn diện: Xử lý chính xác số liệt kê (一五 -> 15),
    số có chữ số 0 ở giữa (八百零五 -> 805) và hệ thống hàng Vạn (万).
    """
    cn_vals = {'零': 0, '〇': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
    cn_units = {'十': 10, '百': 100, '千': 1000, '万': 10000}
    
    # TRƯỜNG HỢP 1: Số liệt kê rời / Số lười (Ví dụ: "一一一" -> "111", "二零" -> "20")
    if not any(char in ch_str for char in cn_units):
        return "".join([str(cn_vals.get(char, char)) for char in ch_str])
        
    # TRƯỜNG HỢP 2: Số đúng ngữ pháp (Ví dụ: "八百零五", "十五", "一万零五")
    total = 0
    section_total = 0 # Tổng của phân đoạn nhỏ trước khi nhân với '万'
    r = 0             # Giá trị tạm thời của chữ số
    
    # Cờ đánh dấu nếu trước đó có chữ 零 (để xử lý một số ngữ cảnh đặc biệt nếu cần)
    has_zero = False 

    for char in ch_str:
        if char in cn_vals:
            if cn_vals[char] == 0:
                has_zero = True
            else:
                r = cn_vals[char]
                has_zero = False
        elif char in cn_units:
            unit = cn_units[char]
            if unit == 10000:
                # Nếu gặp '万' (Vạn), nhân toàn bộ cụm tích lũy phía trước với 10,000
                if r == 0 and section_total == 0: 
                    r = 1
                section_total += r
                total += section_total * unit
                section_total = 0 # Reset phân đoạn
                r = 0
            else:
                if r == 0 and unit == 10 and not has_zero:  # Xử lý dạng "十五" -> 15 thay vì "一十五"
                    r = 1
                section_total += r * unit
                r = 0
                
    section_total += r
    total += section_total
    
    return str(total)
  
# --- THỬ NGHIỆM CÁC TRƯỜNG HỢP ---
# 八百零一,
test_cases = """
一千一百一十多
3602 万多
"""

print(chinese_to_arabic(test_cases))