import jieba
import jieba.posseg as pseg
from collections import Counter
import csv
import os

def mine_rules_by_frequency(file_path, top_n=100):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        with open(file_path, 'r', encoding='gbk', errors='ignore') as f:
            content = f.read()

    # Tách đoạn văn thành các câu nhỏ dựa trên dấu câu để xử lý chính xác
    sentences = re.split(r'[。！?？\n]', content)
    
    pattern_counter = Counter()
    
    # Nhãn từ loại được coi là "Biến" {0}, {1} (Danh từ, tên riêng, đại từ ngôi thứ)
    VARIABLE_FLAGS = {'n', 'nr', 'ns', 'nt', 'nz', 'r'}

    print("正在 tự động phân tích tần suất cấu trúc (không dùng từ khóa mồi)...")

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        words = list(pseg.cut(sentence))
        length = len(words)
        
        # --- THUẬT TOÁN 1: Tìm cấu trúc TRIPLETS (3 từ liên tiếp) ---
        # Ví dụ: [A(Danh từ)] + [B(Từ nối/Hành động)] + [C(Danh từ)]
        # Hoặc:  [A(Danh từ)] + [B(Từ nối)] + [C(Hành động/Tính từ)]
        for i in range(length - 2):
            w1, f1 = words[i]
            w2, f2 = words[i+1]
            w3, f3 = words[i+2]
            
            # Trường hợp 1: Biến nằm ở đầu. Ví dụ: {0}的肉棒, {0}比{1}
            if f1 in VARIABLE_FLAGS:
                if f3 in VARIABLE_FLAGS:
                    # Dạng 2 biến: {0} + từ_giữa + {1} (Ví dụ: {0}比{1}, {0}和{1})
                    # Loại trừ trường hợp từ giữa cũng là danh từ
                    if f2 not in VARIABLE_FLAGS and len(w2) <= 3:
                        pattern_counter[f"{{0}}{w2}{{1}}"] += 1
                else:
                    # Dạng 1 biến ở đầu: {0} + từ_giữa + từ_cuối (Ví dụ: {0}的身体, {0}哭了出来)
                    if f2 not in VARIABLE_FLAGS and len(w2 + w3) <= 5:
                        pattern_counter[f"{{0}}{w2}{w3}"] += 1
                        
            # Trường hợp 2: Biến nằm ở giữa. Ví dụ: 给{0}口交, 对{0}说
            elif f2 in VARIABLE_FLAGS:
                if f1 not in VARIABLE_FLAGS and f3 not in VARIABLE_FLAGS:
                    if len(w1 + w3) <= 5:
                        pattern_counter[f"{w1}{{0}}{w3}"] += 1

        # --- THUẬT TOÁN 2: Tìm cấu trúc LIÊN TỪ ĐÔI (Cửa sổ rộng hơn, từ 4-8 từ) ---
        # Nhận diện các cấu trúc lặp như: "因为...所以...", "如果...就..." dựa vào tần suất từ nối
        for i in range(length - 3):
            w_start, f_start = words[i]
            # Chỉ xét các từ hư từ/liên từ ngắn ở đầu (nhãn 'c' hoặc 'd')
            if f_start in {'c', 'd'} and len(w_start) >= 2:
                for j in range(i + 2, min(i + 7, length)):
                    w_end, f_end = words[j]
                    if f_end in {'c', 'd', 'v'} and w_start != w_end and len(w_end) >= 1:
                        # Kiểm tra xem khoảng giữa có chứa danh từ/đại từ không
                        # has_var = any(words[k][1] in VARIABLE_FLAGS for k in range(i+1, j))
                        has_var = any(words[k].flag in VARIABLE_FLAGS for k in range(i+1, j))
                        if has_var:
                            pattern_counter[f"{w_start}{{0}}{w_end}{{1}}"] += 1

    # Lọc bỏ các cấu trúc quá rác (ví dụ xuất hiện ít hơn 3 lần)
    filtered_patterns = [(k, v) for k, v in pattern_counter.items() if v >= 3]
    # Sắp xếp theo tần suất từ cao xuống thấp
    filtered_patterns.sort(key=lambda x: x[1], reverse=True)

    return filtered_patterns[:top_n]

import re
# --- CHẠY THỬ NGHIỆM ---
txt_file = "./src/text/input/妻欲：公与媳.txt" 
output_csv = "luat_tu_dong_theo_tan_suat.csv"

if os.path.exists(txt_file):
    discovered_rules = mine_rules_by_frequency(txt_file, top_n=150)
    
    with open(output_csv, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Cấu Trúc Tự Động Phát Hiện", "Tần Suất Xuất Hiện"])
        for rule, count in discovered_rules:
            writer.writerow([rule, count])
            
    print(f"\n🎉 Hoàn thành! Đã export {len(discovered_rules)} cấu trúc lặp lại nhiều nhất vào '{output_csv}'")
else:
    print(f"❌ Không tìm thấy file {txt_file}")