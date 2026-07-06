import os
import cn2an


def tao_bien_the_chu(so_chu):
    """Tạo ra các biến thể chữ khẩu ngữ từ chữ chuẩn."""
    bien_the = {so_chu}

    # 1. Thay thế số 20, 30 (二十 -> 廿, 三十 -> 卅)
    if "二十" in so_chu:
        bien_the.add(so_chu.replace("二十", "廿"))
    if "三十" in so_chu:
        bien_the.add(so_chu.replace("三十", "卅"))

    # 2. Thay thế số 2 (二 -> 两) cho hàng trăm, hàng nghìn
    # Ví dụ: 二百 -> 两百, 二千 -> 两千
    if "二百" in so_chu:
        bien_the.add(so_chu.replace("二百", "两百"))
    if "二千" in so_chu:
        bien_the.add(so_chu.replace("二千", "两千"))

    # 3. Nuốt số 1 ở đầu hàng trăm, hàng nghìn (一百 -> 百, 一千 -> 千)
    # Ví dụ: 第一百一十章 -> 第百一十章
    if so_chu.startswith("一百"):
        bien_the.add(so_chu[1:])  # Bỏ chữ '一' đầu tiên
    if so_chu.startswith("一千"):
        bien_the.add(so_chu[1:])

    return bien_the


def tao_vietphrase_chuong_nang_cao(limit=5000, file_output="chuong_vietphrase.txt"):
    vietphrase_set = set()
    print(f"🔄 Đang tạo dữ liệu nâng cao (bao gồm biến thể chữ) từ 1 đến {limit}...")

    for i in range(1, limit + 1):
        so_arab = str(i)
        so_han_thuong = cn2an.an2cn(i, "low")  # "一", "一百一十一"
        so_han_phuc_tap = cn2an.an2cn(i, "up")  # "壹"

        # Tập hợp tất cả các kiểu viết số có thể có của số i này
        tap_hop_so = {so_arab, so_han_phuc_tap}

        # Lấy số chữ thường và sinh thêm các biến thể viết tắt/khẩu ngữ của nó
        cac_kieu_chu_thuong = tao_bien_the_chu(so_han_thuong)
        tap_hop_so.update(cac_kieu_chu_thuong)

        # Tạo tổ hợp từ với từ "Chương" cho từng kiểu số
        for so in tap_hop_so:
            # Các tiền tố/hậu tố phổ biến
            vietphrase_set.add(f"第{so}章=Chương {i}")
            vietphrase_set.add(f"第{so}回=Hồi {i}")
            vietphrase_set.add(f"第{so}节=Tiết {i}")
            vietphrase_set.add(f"第{so}卷=Quyển {i}")

            # Dạng rút gọn không có "第" hoặc không có "章"
            vietphrase_set.add(f"{so}章=Chương {i}")
            if not so.isdigit():  # Chỉ giữ dạng "第 + Chữ" (ví dụ: 第一), không giữ "第 + Số" (第1) để tránh lỗi QT
                vietphrase_set.add(f"第{so}=Chương {i}")

    print("💾 Đang sắp xếp dữ liệu theo độ dài giảm dần...")
    danh_sach_sap_xep = sorted(vietphrase_set, key=len, reverse=True)

    with open(file_output, "w", encoding="utf-8") as f:
        for line in danh_sach_sap_xep:
            f.write(line + "\n")

    print(f"🎉 Hoàn thành! Đã tạo xong {len(danh_sach_sap_xep)} dòng Vietphrase chất lượng cao.")


if __name__ == "__main__":
    tao_vietphrase_chuong_nang_cao(limit=5000)