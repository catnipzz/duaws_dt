import re

# Bảng map các buổi và từ chỉ trạng thái thời gian
TIME_WORDS = {
    '凌晨': 'Rạng sáng', '早上': 'Sáng', '上午': 'Sáng', 
    '中午': 'Trưa', '下午': 'Chiều', '晚上': 'Tối', '深夜': 'Đêm muộn',
    '半': 'rưỡi', '整': 'đúng'
}

def translate_time(text):
    # Dịch nghĩa các từ buổi trước nếu chúng đứng độc lập hoặc bổ nghĩa
    # Pattern: (Buổi)? (Số) 点 (Số)? 分? (半/整)?
    # Ví dụ bắt được: "下午 2 点 30 分" hoặc "6点半" hoặc "中午12点整"
    
    time_pattern = r'(凌晨|早上|上午|中午|下午|晚上|深夜)?\s*(\d+)\s*点\s*(?:(\d+)\s*分)?\s*(半|整)?'

    def replace_time(match):
        period = match.group(1)   # Buổi (Ví dụ: 下午)
        hour = match.group(2)     # Giờ (Ví dụ: 2)
        minute = match.group(3)   # Phút (Ví dụ: 30) - Có thể None
        modifier = match.group(4) # Rưỡi / Đúng (Ví dụ: 半) - Có thể None
        
        result = []
        
        # 1. Xử lý Giờ và Phút trước
        if minute:
            result.append(f"{hour} giờ {minute} phút")
        elif modifier:
            viet_mod = TIME_WORDS.get(modifier, '')
            result.append(f"{hour} giờ {viet_mod}")
        else:
            result.append(f"{hour} giờ")
            
        # 2. Ghép Buổi vào phía sau cho thuận Việt ngữ (Ví dụ: 2 giờ chiều chứ không ai nói chiều 2 giờ)
        if period:
            viet_period = TIME_WORDS.get(period, '').lower()
            result.append(viet_period)
            
        return " ".join(result)

    # Chạy Regex thay thế
    return re.sub(time_pattern, replace_time, text)

# --- THỬ NGHIỆM ---
test_text = """
Hẹn gặp nhau vào 下午2点30分 tại quán cà phê.
Sự kiện sẽ bắt đầu lúc 早上6点半.
Bên ngoài trời đã là 深夜11点.
"""

print(translate_time(test_text))