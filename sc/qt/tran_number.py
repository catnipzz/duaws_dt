import re

def chinese_to_arabic_advanced(chn_str):
    """
    Chuyển đổi chuỗi chữ Hán số nâng cao (hỗ trợ đến hàng Vạn, Ức).
    Ví dụ: '一千七十四万' -> 17040000
    """
    chn_md = {'零':0, '〇':0, '一':1, '二':2, '两':2, '三':3, '四':4, '五':5, '六':6, '七':7, '八':8, '九':9}
    chn_unit = {'十':10, '百':100, '千':1000}
    
    # Xử lý trường hợp đọc số vẹt (ví dụ: 一一一 -> 111)
    if all(c in chn_md for c in chn_str):
        return int(''.join(str(chn_md[c]) for c in chn_str))
        
    def parse_section(section_str):
        """Tính giá trị cho các cụm nhỏ dưới 10,000"""
        res = 0
        section_str = section_str.strip()
        if not section_str:
            return 0
        
        # Trường hợp đặc biệt: "十几" hoặc "十" ở đầu (ví dụ: 十四 -> 14 thay vì 0)
        if section_str[0] == '十':
            section_str = '一' + section_str
            
        i = 0
        while i < len(section_str):
            char = section_str[i]
            if char in chn_md:
                val = chn_md[char]
                if i + 1 < len(section_str) and section_str[i+1] in chn_unit:
                    res += val * chn_unit[section_str[i+1]]
                    i += 2
                else:
                    res += val
                    i += 1
            elif char in chn_unit:
                res += chn_unit[char]
                i += 1
            else:
                i += 1 # Bỏ qua ký tự lạ nếu có
        return res

    # Tách theo 亿 (10^8) và 万 (10^4)
    total = 0
    # Xử lý hàng Ức (亿)
    if '亿' in chn_str:
        parts = chn_str.split('亿')
        total += parse_section(parts[0]) * 100000000
        chn_str = parts[1]
        
    # Xử lý hàng Vạn (万)
    if '万' in chn_str:
        parts = chn_str.split('万')
        # Phần trước '万' có thể chứa cả hàng nghìn/trăm/chục của vạn (Ví dụ: 一千七十四万)
        total += parse_section(parts[0]) * 10000
        chn_str = parts[1]
        
    # Phần còn lại cuối cùng
    total += parse_section(chn_str)
    return total


def translate_numbers(text):
    """
    Tìm và dịch các cụm số chữ Hán kèm từ ước lượng (多, 余, 来, 几) sang tiếng Việt.
    """
    # Map các từ ước lượng sang tiếng Việt
    approx_map = {'多': 'hơn ', '余': 'hơn ', '来': 'khoảng ', '几': 'mấy '}
    
    # Pattern: Tìm cụm chữ Hán số dài, có thể kết thúc bằng [多余来几]
    # Thêm '两' (lưỡng - hai) và '零〇' vào bộ số
    num_pattern = r'([一二两三四五六七八九十百千千万亿零〇]+)([多余来几]?)'
    
    def replace_number(match):
        ch_num = match.group(1)
        approx_char = match.group(2)
        
        # Convert số sang định dạng số thông thường
        arabic_num = chinese_to_arabic_advanced(ch_num)
        # Định dạng thêm dấu phẩy phân cách hàng nghìn cho dễ đọc (Ví dụ: 17,040,000)
        formatted_num = f"{arabic_num:,}" 
        
        # Nếu có từ ước lượng đi kèm
        if approx_char:
            viet_approx = approx_map.get(approx_char, '')
            # Trả về kiểu: "hơn 17,040,000"
            return f"{viet_approx}{formatted_num}"
        
        return formatted_num

    return re.sub(num_pattern, replace_number, text)


# --- THỬ NGHIỆM CÁC TRƯỜNG HỢP ---
test_cases = """
1. Kiểu của bạn: 一千七十四万多
2. Số lớn hơn: 三亿五千万余人
3. Số nhỏ có ước lượng: 二十来个
4. Số vẹt / Số thường: Thống kê có khoảng 三四五00 người.
5. Kết hợp văn bản: Trận chiến này tiêu hao 一万二千多 lượng bạc, mang về hơn 三千 vạn tiền cổ.
7. 一千七十八亿多
8. 一千七百一十多
9. 一千三十四亿多
10. 3602 万多
11. 一万万两
12. 一万一千余人左右
"""

print(translate_numbers(test_cases))