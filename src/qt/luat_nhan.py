import re
import os
from collections import defaultdict

# ---------------------------------------------------------------------------
# Storage: tuple (compiled_pattern, vi_template, placeholders, boundary_flags)
# boundary_flags: list[str] — mỗi phần tử là "leading", "trailing", hoặc "middle"
# tương ứng với từng capturing group theo thứ tự xuất hiện trong pattern
# ---------------------------------------------------------------------------
DYNAMIC_LUAT_NHAN: list[tuple[re.Pattern, str, list[str], list[str]]] = []

# Index nhanh: trigram cố định → list luật; luật không có anchor chạy mọi dòng
_PREFIX_INDEX: dict[str, list] = defaultdict(list)
_NO_PREFIX_RULES: list[tuple[re.Pattern, str, list[str], list[str]]] = []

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
    Dùng làm bigram key để lọc nhanh (bigram thay vì trigram để bắt được
    anchor 2 chữ như 因为, 所以, ...).
    """
    before_group = pat_str.split("(")[0] if "(" in pat_str else pat_str
    m = re.search(r"[\u4e00-\u9fff]{2,}", before_group)
    return m.group(0)[:2] if m else None

def _compute_boundary_flags(zh_normalized: str, placeholders: list[str]) -> list[str]:
    """
    Với mỗi placeholder (theo thứ tự xuất hiện trong pattern), xác định:
    - "leading"  : không có ký tự Hán nào trước placeholder này trong pattern
    - "trailing" : không có ký tự Hán nào sau placeholder này trong pattern
    - "middle"   : có anchor Hán cả trước lẫn sau

    Thông tin này được dùng trong _apply_luat_nhan (main.py) để post-process
    group bằng Trie: leading → lấy token cuối; trailing → lấy token đầu.
    """
    flags: list[str] = []
    parts = re.split(r"\{\d+\}", zh_normalized)
    # parts[i] = đoạn trước placeholder i, parts[i+1] = đoạn sau placeholder i

    for i, _ph in enumerate(placeholders):
        before = parts[i] if i < len(parts) else ""
        after  = parts[i + 1] if i + 1 < len(parts) else ""

        has_han_before = bool(re.search(r"[\u4e00-\u9fff]", before))
        has_han_after  = bool(re.search(r"[\u4e00-\u9fff]", after))

        if not has_han_before:
            flags.append("leading")
        elif not has_han_after:
            flags.append("trailing")
        else:
            flags.append("middle")

    return flags

def _rebuild_index() -> None:
    """Xây lại PREFIX_INDEX từ DYNAMIC_LUAT_NHAN sau mỗi lần load."""
    global _PREFIX_INDEX, _NO_PREFIX_RULES
    _PREFIX_INDEX = defaultdict(list)
    _NO_PREFIX_RULES = []
    for rule in DYNAMIC_LUAT_NHAN:
        pat, tmpl, phs, bflags = rule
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

        rules: list[tuple[re.Pattern, str, list[str], list[str], int]] = []

        for line in lines:
            line = line.strip()
            if not line or "=" not in line:
                continue

            zh_raw, vi_template = map(str.strip, line.split("=", 1))
            zh_normalized = _normalize_punct(zh_raw)
            placeholders = re.findall(r"\{(\d+)\}", zh_normalized)

            # Tính boundary flags trước khi escape
            bflags = _compute_boundary_flags(zh_normalized, placeholders)

            escaped = _escape_for_regex(zh_normalized)
            for i, ph in enumerate(placeholders):
                flag = bflags[i] if i < len(bflags) else "middle"
                if flag in ("leading", "trailing"):
                    # Dùng + (bắt buộc có nội dung), không qua dấu câu.
                    # Việc giới hạn 1 token sẽ được Trie thực hiện trong main._apply_luat_nhan.
                    group_pat = r"([^,\uff0c\u3002\uff01\uff1f\uff1b\n.!?;]+)"
                else:
                    group_pat = r"([^,\uff0c\u3002\uff01\uff1f\uff1b\n.!?;]*)"
                escaped = escaped.replace(f"{{{ph}}}", group_pat, 1)

            try:
                compiled = re.compile(escaped)
            except re.error as e:
                print(f"⚠️  Regex lỗi ở luật '{zh_raw}': {e}")
                continue

            rules.append((compiled, vi_template, placeholders, bflags, len(zh_raw)))

        # Luật dài hơn ưu tiên hơn khi có chồng lấp
        rules.sort(key=lambda x: x[4], reverse=True)
        DYNAMIC_LUAT_NHAN = [(pat, tmpl, phs, bflags) for pat, tmpl, phs, bflags, _ in rules]

        # Xây index nhanh
        _rebuild_index()

        anchored = sum(len(v) for v in _PREFIX_INDEX.values())
        print(f"-> Đã nạp {len(DYNAMIC_LUAT_NHAN)} luật nhân "
              f"({anchored} có anchor, {len(_NO_PREFIX_RULES)} chạy mọi dòng).")

    except Exception as e:
        print(f"❌ Lỗi khi đọc file Luật Nhân: {e}")


def get_candidate_rules(line: str) -> list[tuple[re.Pattern, str, list[str], list[str]]]:
    """
    Trả về chỉ những luật CÓ THỂ match dòng này.
    Luật không có anchor cố định → luôn được đưa vào.
    Luật có anchor → chỉ đưa vào nếu bigram anchor xuất hiện trong dòng.
    """
    candidates = list(_NO_PREFIX_RULES)
    seen: set[str] = set()
    length = len(line)
    for i in range(length - 1):
        bigram = line[i:i+2]
        if bigram in _PREFIX_INDEX and bigram not in seen:
            seen.add(bigram)
            candidates.extend(_PREFIX_INDEX[bigram])
    return candidates