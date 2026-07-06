import os


def lay_ky_tu_tieng_trung(dong):
    """Tách lấy phần tiếng Trung trước dấu '=' để tiến hành so sánh mã Unicode."""
    if "=" in dong:
        return dong.split("=")[0].strip()
    return dong.strip()


def sap_xep_folder_theo_unicode(thu_muc_goc):
    print(f"📁 Đang quét cấu trúc thư mục: {thu_muc_goc}\n" + "-" * 50)

    # Quét toàn bộ thư mục cha và các thư mục con sâu nhất
    for dirpath, _, filenames in os.walk(thu_muc_goc):
        for filename in filenames:
            if filename.lower().endswith(".txt"):
                duong_dan_file = os.path.join(dirpath, filename)
                print(f"🔄 Đang sắp xếp file: {duong_dan_file}")

                try:
                    # 1. Đọc nội dung file Vietphrase
                    with open(duong_dan_file, "r", encoding="utf-8") as f:
                        cac_dong = f.readlines()

                    # Lọc dòng trống
                    cac_dong = [d.strip() for d in cac_dong if d.strip()]

                    # 2. Sắp xếp thuần túy theo mã thứ tự của ký tự tiếng Trung
                    # Python mặc định sẽ so sánh chuỗi theo thứ tự bảng mã Unicode từ thấp đến cao
                    cac_dong_da_sap_xep = sorted(cac_dong, key=lay_ky_tu_tieng_trung)

                    # 3. Ghi ngược lại vào file
                    with open(duong_dan_file, "w", encoding="utf-8") as f:
                        for dong in cac_dong_da_sap_xep:
                            f.write(dong + "\n")

                    print(f"✅ Sắp xếp Unicode thành công: {filename}")

                except Exception as e:
                    print(f"❌ Thất bại khi xử lý file {filename}: {e}")

    print("-" * 50 + "\n🎉 Đã hoàn thành sắp xếp toàn bộ file TXT theo ký tự!")


if __name__ == "__main__":
    # Điền "." để quét ngay thư mục hiện tại hoặc điền đường dẫn thư mục của bạn
    THU_MUC_CAN_QUET = "./src/dict_new/main/"  # Thay bằng đường dẫn thư mục chứa các file Vietphrase cần sắp xếp

    sap_xep_folder_theo_unicode(THU_MUC_CAN_QUET)