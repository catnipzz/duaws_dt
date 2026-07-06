import re
import os
from collections import defaultdict

# ---------------------------------------------------------------------------
# Storage: tuple (compiled_pattern, vi_template, placeholders)
# ---------------------------------------------------------------------------
DYNAMIC_LUAT_NHAN: list[tuple[re.Pattern, str, list[str]]] = []

# Index nhanh: trigram cố định → list luật; luật không có anchor chạy mọi dòng
_PREFIX_INDEX: dict[str, list] = defaultdict(list)
_NO_PREFIX_RULES: list[tuple[re.Pattern, str, list[str]]] = []

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_PUNCT_MAP = {
    "。": ".", "，": ",", "、": ",", "；": ";", "！": "!", "？": "?",
    "：": ":", "（": "(", "）": ")", "〔": "[", "〕": "]", "【": "[",
    "】": "]", "｛": "{", "｝": "}", "『": '"', "』": '"', "～": "~",
    "〖": "[", "〗": "]", "〘": "[", "〙": "]", "〚": "[", "〛": "]",
    "「": '"', "」": '"',
}

def _normalize_punct(text: str) -> str:
    for zh, vi in _PUNCT_MAP.items():
        text = text.replace(zh, vi)
    return text

def _escape_for_regex(pattern_str: str) -> str:
    special = r".*+?^$()[]|\\"
    return "".join(("\\" + c if c in special else c) for c in pattern_str)

def _get_fixed_prefix(pat_str: str) -> str | None:
    """
    Lấy chuỗi ký tự Hán cố định đầu tiên trong pattern (trước group đầu tiên).
    Dùng làm trigram key để lọc nhanh.
    """
    before_group = pat_str.split("(")[0] if "(" in pat_str else pat_str
    m = re.search(r"[\u4e00-\u9fff]{2,}", before_group)
    return m.group(0)[:3] if m else None

def _rebuild_index() -> None:
    """Xây lại PREFIX_INDEX từ DYNAMIC_LUAT_NHAN sau mỗi lần load."""
    global _PREFIX_INDEX, _NO_PREFIX_RULES
    _PREFIX_INDEX = defaultdict(list)
    _NO_PREFIX_RULES = []
    for rule in DYNAMIC_LUAT_NHAN:
        pat, tmpl, phs = rule
        prefix = _get_fixed_prefix(pat.pattern)
        if prefix:
            _PREFIX_INDEX[prefix].append(rule)
        else:
            _NO_PREFIX_RULES.append(rule)

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_luat_nhan_file(file_path: str) -> None:
    """Đọc LuatNhan.txt, compile regex, nạp vào DYNAMIC_LUAT_NHAN và build index."""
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

            escaped = _escape_for_regex(zh_normalized)
            for ph in placeholders:
                # Placeholder không được nuốt qua dấu phân cách câu
                escaped = escaped.replace(f"{{{ph}}}", r"([^,，。！？；\n.!?;]*)", 1)

            try:
                compiled = re.compile(escaped)
            except re.error as e:
                print(f"⚠️  Regex lỗi ở luật '{zh_raw}': {e}")
                continue

            rules.append((compiled, vi_template, placeholders, len(zh_raw)))

        # Luật dài hơn ưu tiên hơn khi có chồng lấp
        rules.sort(key=lambda x: x[3], reverse=True)
        DYNAMIC_LUAT_NHAN = [(pat, tmpl, phs) for pat, tmpl, phs, _ in rules]

        # Xây index nhanh
        _rebuild_index()

        anchored = sum(len(v) for v in _PREFIX_INDEX.values())
        print(f"-> Đã nạp {len(DYNAMIC_LUAT_NHAN)} luật nhân "
              f"({anchored} có anchor, {len(_NO_PREFIX_RULES)} chạy mọi dòng).")

    except Exception as e:
        print(f"❌ Lỗi khi đọc file Luật Nhân: {e}")


def get_candidate_rules(line: str) -> list[tuple[re.Pattern, str, list[str]]]:
    """
    Trả về chỉ những luật CÓ THỂ match dòng này.
    Luật không có anchor cố định → luôn được đưa vào.
    Luật có anchor → chỉ đưa vào nếu trigram anchor xuất hiện trong dòng.
    """
    candidates = list(_NO_PREFIX_RULES)
    seen: set[str] = set()
    length = len(line)
    for i in range(length - 2):
        trigram = line[i:i+3]
        if trigram in _PREFIX_INDEX and trigram not in seen:
            seen.add(trigram)
            candidates.extend(_PREFIX_INDEX[trigram])
    return candidates