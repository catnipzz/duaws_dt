import re
import os

# Danh sách luật nhân toàn cục: mỗi phần tử là (compiled_pattern, vi_template, placeholders)
DYNAMIC_LUAT_NHAN: list[tuple[re.Pattern, str, list[str]]] = []

_PUNCT_MAP = {
    "。": ".", "，": ",", "、": ",", "；": ";", "！": "!", "？": "?",
    "：": ":", "（": "(", "）": ")", "〔": "[", "〕": "]", "【": "[",
    "】": "]", "｛": "{", "｝": "}", "『": '"', "』": '"', "～": "~",
    "〖": "[", "〗": "]", "〘": "[", "〙": "]", "〚": "[", "〛": "]",
    "「": '"', "」": '"',
}

def _normalize_punct(text: str) -> str:
    """Chuẩn hóa dấu câu Trung về Latin để regex không trượt."""
    for zh, vi in _PUNCT_MAP.items():
        text = text.replace(zh, vi)
    return text

def _escape_for_regex(pattern_str: str) -> str:
    """Escape ký tự đặc biệt regex, bảo toàn dấu ngoặc nhọn {} của placeholder."""
    special = r".*+?^$()[]|\\"
    return "".join(("\\" + c if c in special else c) for c in pattern_str)

def load_luat_nhan_file(file_path: str) -> None:
    """Đọc file LuatNhan.txt, biên dịch thành regex và nạp vào DYNAMIC_LUAT_NHAN."""
    global DYNAMIC_LUAT_NHAN
    DYNAMIC_LUAT_NHAN.clear()

    if not os.path.exists(file_path):
        print(f"⚠️  Không tìm thấy file Luật Nhân: {file_path}")
        return

    try:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except UnicodeDecodeError:
            with open(file_path, "r", encoding="utf-16") as f:
                lines = f.readlines()

        rules: list[tuple[re.Pattern, str, list[str], int]] = []

        for line in lines:
            line = line.strip()
            if not line or "=" not in line:
                continue

            zh_raw, vi_template = map(str.strip, line.split("=", 1))
            zh_normalized = _normalize_punct(zh_raw)

            placeholders = re.findall(r"\{(\d+)\}", zh_normalized)

            # Escape rồi thay placeholder thành nhóm bắt giữ.
            # QUAN TRỌNG: Dùng ([^,，。！？；\n.!?;]*) thay vì (.*?) để placeholder
            # không thể "nuốt" qua dấu phân cách câu sang cụm khác trên cùng dòng.
            escaped = _escape_for_regex(zh_normalized)
            for ph in placeholders:
                escaped = escaped.replace(f"{{{ph}}}", r"([^,，。！？；\n.!?;]*)", 1)

            try:
                compiled = re.compile(escaped)
            except re.error as e:
                print(f"⚠️  Regex lỗi ở luật '{zh_raw}': {e}")
                continue

            rules.append((compiled, vi_template, placeholders, len(zh_raw)))

        # Luật dài hơn (pattern gốc dài hơn) ưu tiên hơn → sort giảm dần theo độ dài
        rules.sort(key=lambda x: x[3], reverse=True)

        DYNAMIC_LUAT_NHAN = [(pat, tmpl, phs) for pat, tmpl, phs, _ in rules]
        print(f"-> Đã nạp {len(DYNAMIC_LUAT_NHAN)} luật nhân.")

    except Exception as e:
        print(f"❌ Lỗi khi đọc file Luật Nhân: {e}")