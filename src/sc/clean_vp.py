def clean_vietphrase(input_file, output_file):
    # Đọc dữ liệu từ file
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    # Tách dữ liệu thành dict {tiếng_Trung: tiếng_Việt}
    vp_dict = {}
    for line in lines:
        if '=' in line:
            zh, vi = line.strip().split('=', 1)
            vp_dict[zh] = vi

    # Sắp xếp các từ khóa tiếng Trung theo độ dài tăng dần
    sorted_zh = sorted(vp_dict.keys(), key=len)
    
    kept_vp = {}  # Lưu trữ các cụm từ được giữ lại
    removed_count = 0

    # Hàm đệ quy để kiểm tra xem một từ có thể được ghép từ các từ nhỏ hơn không
    def can_be_split(zh_phrase, target_vi):
        # Điểm dừng: nếu cụm từ rỗng, việc ghép nối thành công
        if not zh_phrase:
            return True
            
        # Thử tìm các cụm từ nhỏ hơn (phải có độ dài từ 2 ký tự Trung Quốc trở lên)
        # và phải ngắn hơn cụm từ hiện tại để tránh đệ quy vô hạn
        for sub_zh in kept_vp:
            if len(sub_zh) >= 2 and zh_phrase.startswith(sub_zh):
                sub_vi = kept_vp[sub_zh].lower()
                # Kiểm tra xem nghĩa tiếng Việt có khớp trong cụm dịch tổng không
                if sub_vi in target_vi.lower():
                    # Tiếp tục kiểm tra phần còn lại của cụm từ
                    remaining_zh = zh_phrase[len(sub_zh):]
                    if can_be_split(remaining_zh, target_vi):
                        return True
        return False

    # Duyệt qua từng từ từ ngắn đến dài
    for zh in sorted_zh:
        vi = vp_dict[zh]
        
        # Kiểm tra xem cụm này có thể được ghép từ các cụm nhỏ hơn (đã giữ lại trước đó) không
        if can_be_split(zh, vi):
            print(f"[XÓA] {zh}={vi} (Có thể ghép từ các từ nhỏ hơn)")
            removed_count += 1
        else:
            # Nếu không thể ghép được, bắt buộc phải giữ lại
            kept_vp[zh] = vi

    # Ghi kết quả ra file mới
    with open(output_file, 'w', encoding='utf-8') as f:
        for zh, vi in kept_vp.items():
            f.write(f"{zh}={vi}\n")

    print("---")
    print(f"Hoàn thành! Đã xóa {removed_count} cụm từ thừa. File sạch được lưu tại: {output_file}")

# Thay đổi tên file tương ứng của bạn ở đây
clean_vietphrase('./src/test_dic/all.txt', 'cleaned_all.txt')