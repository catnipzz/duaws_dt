import re

# Danh sách các từ chỉ số lượng trong tiếng Việt để dùng chung cho các rule
SO_LUONG_TU = [
    'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín', 'mười', 
    'vài', 'mấy', 'những', 'các', 'mỗi', 'từng', 'nhiều', 'ít'
]

def rule_dao_ngu_chi_dinh(words: list[str], search_fn) -> tuple[list[str], int] | None:
    """
    QUY TẮC 1: Đảo ngữ cấu trúc Chỉ định '这' (Này) hoặc '那' (Kia)
    Trả về: (mảng các cụm từ đã đảo, số bước i cần nhảy qua) hoặc None nếu không khớp rule
    """
    if not words or words[0] not in ['这', '那']:
        return None
        
    idx_chi_dinh = 0
    word_chi_dinh = words[idx_chi_dinh] == '这' and 'này' or 'kia'
    
    # TH1: Có cụm từ tiếp theo
    if len(words) > 1:
        res_next = search_fn(words[1])
        next_word_meaning = res_next.split('/')[0].split('|')[0].lower() if res_next else ""
        
        is_numeric = any(sl in next_word_meaning for sl in SO_LUONG_TU)
        is_pure_number = bool(re.match(r'^[0-9]+$', words[1]))
        
        # Nếu từ tiếp theo là số lượng từ và có danh từ đứng sau nữa (Ví dụ: 这 + 四个 + 少年)
        if (is_numeric or is_pure_number) and len(words) > 2:
            # return [words[1], words[2], words[idx_chi_dinh]], 3
            return [words[1], words[2], word_chi_dinh], 3
            
        # Nếu từ tiếp theo là từ thường (Ví dụ: 这 + 少年)
        else:
            # return [words[1], words[idx_chi_dinh]], 2
            return [words[1], word_chi_dinh], 2
            
    return None

# ==========================================
# NƠI THÊM CÁC RULE MỚI TRONG TƯƠNG LAI
# ==========================================
# def rule_cau_truc_bi_dong(words: list[str], search_fn):
#     ...
#     return processed_words, steps

# Danh sách quản lý tất cả các quy tắc chạy tự động
ALL_RULES = [
    # rule_dao_ngu_chi_dinh,
    # Sau này thêm rule mới thì chỉ cần khai báo tên hàm vào đây:
    # rule_cau_truc_bi_dong,
]

def apply_grammar_rules(words: list[str], search_fn) -> list[str]:
    """Hàm chạy qua tất cả các bộ quy tắc ngữ pháp"""
    i = 0
    processed_words = []
    length = len(words)
    
    while i < length:
        match_found = False
        
        # Thử áp dụng từng rule trong danh sách
        for rule in ALL_RULES:
            # Gửi phần mảng còn lại từ vị trí i vào rule để check
            result = rule(words[i:], search_fn)
            if result:
                new_segments, steps = result
                processed_words.extend(new_segments)
                i += steps
                match_found = True
                break # Nếu đã khớp 1 rule thì bỏ qua các rule khác tại vị trí này
                
        if not match_found:
            # Nếu không khớp quy tắc nào, giữ nguyên từ tại vị trí i
            processed_words.append(words[i])
            i += 1
            
    return processed_words