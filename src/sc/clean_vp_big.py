import os
import time

def clean_vietphrase_fast(input_file, output_file):
    start_time = time.time()
    print("Đang đọc file và chuẩn bị dữ liệu...")
    
    if not os.path.exists(input_file):
        print(f"Không tìm thấy file: {input_file}")
        return

    # 1. Đọc file nhanh
    vp_dict = {}
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            if '=' in line:
                zh, vi = line.strip().split('=', 1)
                vp_dict[zh] = vi

    # 2. Sắp xếp từ ngắn đến dài để xử lý từ nhỏ trước
    sorted_zh = sorted(vp_dict.keys(), key=len)
    
    # Dùng set để tra cứu từ tiếng Trung với tốc độ O(1)
    kept_zh_set = set()
    kept_vp = []
    
    removed_count = 0
    total_words = len(sorted_zh)
    
    print(f"Tổng số dòng cần xử lý: {total_words:,}")
    print("Đang tiến hành lọc sạch (Quy hoạch động)...")

    # 3. Quét và lọc bằng Thuật toán Quy hoạch động (DP)
    for index, zh in enumerate(sorted_zh):
        vi = vp_dict[zh]
        n = len(zh)
        
        # Mảng DP: dp[i] = True nếu chuỗi zh[0:i] có thể được ghép hoàn chỉnh
        # vi_parts[i] lưu các cụm từ tiếng Việt tương ứng để kiểm tra nghĩa cuối cùng
        dp = [False] * (n + 1)
        dp[0] = True
        vi_parts = [[] for _ in range(n + 1)]
        
        # Duyệt qua từng vị trí của chuỗi để tìm cách tách từ
        for i in range(n):
            if not dp[i]:
                continue
                
            # Thử các đoạn cắt từ độ dài 2 trở lên (theo yêu cầu của bạn)
            # Giới hạn max là 15 ký tự vì hiếm có từ ghép nào dài hơn thế
            for length in range(2, min(16, n - i + 1)):
                sub_zh = zh[i:i+length]
                if sub_zh in kept_zh_set:
                    dp[i + length] = True
                    # Lưu lại nghĩa tiếng Việt để kiểm tra tính hợp lệ
                    vi_parts[i + length].append(vp_dict[sub_zh].lower())

        # Nếu có thể tách thành các từ nhỏ hơn (dp[n] == True)
        if dp[n]:
            # Kiểm tra thêm xem nghĩa tiếng Việt có khớp không (tránh trùng chữ mà sai nghĩa)
            # Cách làm nhanh: Gom tất cả các từ dịch nhỏ lại xem có nằm trong cụm dịch lớn không
            target_vi = vi.lower()
            meaning_match = True
            
            # Kiểm tra nhanh: mọi từ nhỏ được dùng phải xuất hiện trong nghĩa tổng
            for parts in vi_parts[n]:
                if not any(part in target_vi for part in parts):
                    meaning_match = False
                    break
                    
            if meaning_match:
                removed_count += 1
                # Tiến độ mỗi 100,000 từ
                if (index + 1) % 100000 == 0:
                    print(f"Đã xử lý {index + 1:,} / {total_words:,} từ...")
                continue # Bỏ qua, không nạp từ này vào danh sách giữ lại

        # Nếu không thể tách, giữ lại từ này
        kept_zh_set.add(zh)
        kept_vp.append((zh, vi))

        # In tiến độ
        if (index + 1) % 100000 == 0:
            print(f"Đã xử lý {index + 1:,} / {total_words:,} từ...")

    # 4. Ghi kết quả ra file
    print("Đang ghi kết quả ra file mới...")
    with open(output_file, 'w', encoding='utf-8') as f:
        for zh, vi in kept_vp:
            f.write(f"{zh}={vi}\n")

    end_time = time.time()
    print("---")
    print(f"Hoàn thành xuất sắc trong {end_time - start_time:.2f} giây!")
    print(f"Đã loại bỏ: {removed_count:,} dòng thừa.")
    print(f"Số dòng còn lại: {len(kept_vp):,}")

# Chạy thử nghiệm
clean_vietphrase_fast('./src/test_dic/all.txt', 'cleaned_all.txt')