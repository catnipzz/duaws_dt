import os
import time

def clean_vietphrase_with_logging(input_file, output_clean_file, output_removed_file):
    start_time = time.time()
    print("Đang đọc file và chuẩn bị dữ liệu...")
    
    if not os.path.exists(input_file):
        print(f"Không tìm thấy file đầu vào: {input_file}")
        return

    # 1. Đọc dữ liệu từ file gốc
    vp_dict = {}
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            if '=' in line:
                zh, vi = line.strip().split('=', 1)
                vp_dict[zh] = vi

    # 2. Sắp xếp từ ngắn đến dài
    sorted_zh = sorted(vp_dict.keys(), key=len)
    
    kept_zh_set = set()
    kept_vp = []
    removed_vp = []  # Danh sách lưu các từ bị loại bỏ
    
    total_words = len(sorted_zh)
    print(f"Tổng số dòng cần xử lý: {total_words:,}")
    print("Đang tiến hành lọc sạch (Quy hoạch động)...")

    # 3. Quét và phân tách từ bằng DP (Quy hoạch động)
    for index, zh in enumerate(sorted_zh):
        vi = vp_dict[zh]
        n = len(zh)
        
        dp = [False] * (n + 1)
        dp[0] = True
        vi_parts = [[] for _ in range(n + 1)]
        
        for i in range(n):
            if not dp[i]:
                continue
                
            # Thử các đoạn cắt có độ dài từ 2 đến 15 ký tự
            for length in range(2, min(16, n - i + 1)):
                sub_zh = zh[i:i+length]
                if sub_zh in kept_zh_set:
                    dp[i + length] = True
                    vi_parts[i + length].append(vp_dict[sub_zh].lower())

        # Nếu có thể tách thành các từ nhỏ hơn
        if dp[n]:
            target_vi = vi.lower()
            meaning_match = True
            
            for parts in vi_parts[n]:
                if not any(part in target_vi for part in parts):
                    meaning_match = False
                    break
                    
            if meaning_match:
                # LƯU LẠI DÒNG BỊ LOẠI BỎ
                removed_vp.append((zh, vi))
                
                if (index + 1) % 100000 == 0:
                    print(f"Đã xử lý {index + 1:,} / {total_words:,} từ...")
                continue

        # Giữ lại từ nếu không thể tách
        kept_zh_set.add(zh)
        kept_vp.append((zh, vi))

        if (index + 1) % 100000 == 0:
            print(f"Đã xử lý {index + 1:,} / {total_words:,} từ...")

    # 4. Ghi file kết quả sạch
    print(f"Đang ghi file sạch ra: {output_clean_file}...")
    with open(output_clean_file, 'w', encoding='utf-8') as f:
        for zh, vi in kept_vp:
            f.write(f"{zh}={vi}\n")

    # 5. Ghi file chứa các dòng bị loại bỏ
    print(f"Đang ghi file chứa từ bị xóa ra: {output_removed_file}...")
    with open(output_removed_file, 'w', encoding='utf-8') as f:
        for zh, vi in removed_vp:
            f.write(f"{zh}={vi}\n")

    end_time = time.time()
    print("---")
    print(f"Hoàn thành trong {end_time - start_time:.2f} giây!")
    print(f"Số dòng giữ lại (Clean): {len(kept_vp):,}")
    print(f"Số dòng loại bỏ (Removed): {len(removed_vp):,}")

# Cấu hình tên file của bạn tại đây
clean_vietphrase_with_logging('./src/dict_new/main/all.txt', 'cleaned_all.txt', 'removed_all.txt')