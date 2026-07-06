import re
import cn2an

print("Đang xử lý dữ liệu, vui lòng đợi...")

noi_dung = "朝三暮四, 十几万, 两百, 八百零五"

def chuyen_doi_so_lon(match):
    chu_so_cn = match.group(0)
    try:
        # Chuyển thử chữ số Trung Quốc sang số hệ thập phân
        so_tu_nhien = cn2an.cn2an(chu_so_cn, "normal")
        # Kiểm tra điều kiện lớn hơn 100
        if so_tu_nhien > 100:
            return str(so_tu_nhien)
    except ValueError:
        # Nếu không phải là số hợp lệ (hoặc một phần của thành ngữ) thì giữ nguyên
        pass
    return chu_so_cn

# Regex này tìm các ký tự biểu thị số trong tiếng Trung (bao gồm cả 拾, 佰, 仟, 万, 亿, v.v.)
pattern = r'[零一二三四五六七八九十百千万亿拾佰仟]+'

# Thay thế các chuỗi thỏa mãn điều kiện
noi_dung_moi = re.sub(pattern, chuyen_doi_so_lon, noi_dung)

print(f"Thành công: {noi_dung_moi}")