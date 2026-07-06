import os
import re

from translation_rules import apply_grammar_rules
from reg_title import translate_chapters
import luat_nhan


# ---------------------------------------------------------------------------
# Trie
# ---------------------------------------------------------------------------

class TrieNode:
    __slots__ = ("children", "is_end_of_word", "translation", "priority")

    def __init__(self):
        self.children: dict[str, "TrieNode"] = {}
        self.is_end_of_word = False
        self.translation: str | None = None
        self.priority: int = 0


class Dictionary:
    def __init__(self):
        self.root = TrieNode()
        self.phien_am_dict: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Nạp dữ liệu
    # ------------------------------------------------------------------

    def insert(self, key: str, value: str, priority: int) -> None:
        node = self.root
        for char in key:
            node = node.children.setdefault(char, TrieNode())
        if not node.is_end_of_word or priority >= node.priority:
            node.is_end_of_word = True
            node.translation = value
            node.priority = priority

    def load_trie_from_folders(self, root_dir: str, folder_priority: list[str]) -> None:
        total = len(folder_priority)
        for idx, folder_name in enumerate(folder_priority):
            folder_path = os.path.join(root_dir, folder_name)
            if not os.path.isdir(folder_path):
                continue
            current_priority = total - idx
            print(f"-> Nạp: {folder_name} (ưu tiên: {current_priority})")
            for file_name in os.listdir(folder_path):
                if not file_name.endswith(".txt"):
                    continue
                file_path = os.path.join(folder_path, file_name)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line and "=" in line:
                                key, value = map(str.strip, line.split("=", 1))
                                self.insert(key, value, current_priority)
                except Exception as e:
                    print(f"Lỗi đọc {file_path}: {e}")

    def load_phien_am(self, file_path: str) -> None:
        if not os.path.exists(file_path):
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and "=" in line:
                        key, value = map(str.strip, line.split("=", 1))
                        self.phien_am_dict[key] = value
        except Exception as e:
            print(f"Lỗi đọc phiên âm {file_path}: {e}")

    # ------------------------------------------------------------------
    # Tiện ích
    # ------------------------------------------------------------------

    _PUNCT_MAP: dict[str, str] = {
        "。": ".", "，": ",", "、": ",", "；": ";", "！": "!", "？": "?",
        "：": ":", "（": "(", "）": ")", "〔": "[", "〕": "]", "【": "[",
        "】": "]", "｛": "{", "｝": "}", "『": '"', "』": '"', "～": "~",
        "〖": "[", "〗": "]", "〘": "[", "〙": "]", "〚": "[", "〛": "]",
        " ": " ", "「": '"', "」": '"',
    }

    def convert_punctuation(self, text: str) -> str:
        return text.translate(str.maketrans(self._PUNCT_MAP))

    @staticmethod
    def _is_chinese(char: str) -> bool:
        return "\u4e00" <= char <= "\u9fff" or char == "\n"

    def search(self, key: str) -> str | None:
        node = self.root
        for char in key:
            node = node.children.get(char)  # type: ignore[assignment]
            if node is None:
                return None
        return node.translation if node.is_end_of_word else None

    # ------------------------------------------------------------------
    # Tokenize
    # ------------------------------------------------------------------

    def tokenize(self, text: str) -> list[str]:
        output: list[str] = []
        i = 0
        length = len(text)

        while i < length:
            node = self.root
            last_found = -1

            for j in range(i, length):
                child = node.children.get(text[j])
                if child is None:
                    break
                node = child
                if node.is_end_of_word:
                    last_found = j

            if last_found != -1:
                output.append(text[i : last_found + 1])
                i = last_found + 1
            elif self._is_chinese(text[i]):
                output.append(text[i])
                i += 1
            else:
                # Gom chuỗi ký tự không phải Hán liền nhau
                j = i
                while j < length and not self._is_chinese(text[j]):
                    j += 1
                output.append(text[i:j])
                i = j

        return output

    # ------------------------------------------------------------------
    # Dịch từng từ (dùng cho biến trong luật nhân và dịch thô)
    # ------------------------------------------------------------------

    def _word_to_viet(self, word: str) -> str:
        if word in {"的", "了"}:
            return ""
        
        res = self.search(word)
        mean = res.split("/")[0].split("|")[0] if res else word
        return self.phien_am_dict.get(mean, mean)

    def _translate_chunk(self, chunk: str) -> str:
        """Dịch thô một đoạn chữ Hán chưa khớp luật nhân."""
        if not chunk.strip():
            return chunk
        words = self.tokenize(chunk)
        words = apply_grammar_rules(words, self.search)
        translated = [self._word_to_viet(w) for w in words]
        return self._post_process(" ".join(translated))

    def _translate_sub_variable(self, sub: str) -> str:
        """Dịch nội dung bắt được bên trong placeholder của luật nhân."""
        if not sub.strip():
            return ""
        sub_clean = self.convert_punctuation(sub)
        words = self.tokenize(sub_clean)
        words = apply_grammar_rules(words, self.search)
        return " ".join(self._word_to_viet(w) for w in words)

    # ------------------------------------------------------------------
    # Hậu xử lý văn bản
    # ------------------------------------------------------------------

    @staticmethod
    def _post_process(text: str) -> str:
        t = text.strip()
        # Dấu câu: xóa khoảng trắng trước
        t = re.sub(r" +([,.\?!;:\)\]\>}])", r"\1 ", t)
        t = re.sub(r" +([\"'])", r"\1", t)
        # Xóa khoảng trắng sau dấu mở
        t = re.sub(r"([<\[(\"\'{]) +", r" \1", t)
        # Thu gọn nhiều dấu cách
        t = re.sub(r" +", " ", t).strip()
        return t

    # ------------------------------------------------------------------
    # Áp dụng luật nhân trên một dòng — FIX: theo vị trí, không theo luật
    # ------------------------------------------------------------------

    def _extract_boundary_token(self, raw_group: str, flag: str) -> tuple[str, str]:
        """
        Với group leading/trailing, tokenize bằng Trie và trả về:
        - (token_dùng_cho_luật, phần_thừa_trả_lại)

        leading : regex ăn từ đầu đến anchor → token đúng là token CUỐI cùng trong group.
                  Phần trước token đó là "thừa" → trả lại làm untranslated.
        trailing: regex ăn từ anchor đến cuối → token đúng là token ĐẦU TIÊN trong group.
                  Phần sau token đó là "thừa" → trả lại làm untranslated.
        """
        if not raw_group.strip():
            return raw_group, ""
        tokens = self.tokenize(raw_group)
        if flag == "leading":
            # Lấy token cuối, phần thừa ở đầu
            used_token = tokens[-1]
            leftover = raw_group[: raw_group.rfind(used_token)]
            return used_token, leftover
        else:  # trailing
            # Lấy token đầu, phần thừa ở cuối
            used_token = tokens[0]
            leftover = raw_group[len(used_token):]
            return used_token, leftover

    def _apply_luat_nhan(self, line: str) -> list[dict]:
        """
        Tìm TẤT CẢ match từ mọi luật, sắp xếp theo vị trí xuất hiện trong câu.
        Luật dài hơn ưu tiên khi chồng lấp. Trả về danh sách token.
        Dùng prefix index để chỉ chạy luật CÓ THỂ match → ~446x nhanh hơn naive.

        Với placeholder leading/trailing: dùng Trie lấy đúng 1 token, phần thừa
        được trả lại làm untranslated token để dịch thô bình thường.
        """
        all_matches: list[tuple[int, int, re.Match, str, list[str], list[str]]] = []
        for pattern, template, placeholders, boundary_flags in luat_nhan.get_candidate_rules(line):
            for m in pattern.finditer(line):
                all_matches.append((m.start(), m.end(), m, template, placeholders, boundary_flags))

        if not all_matches:
            return [{"text": line, "is_translated": False}]

        # Sắp xếp: vị trí bắt đầu tăng dần; nếu trùng vị trí → match dài hơn trước
        all_matches.sort(key=lambda x: (x[0], -(x[1] - x[0])))

        # Lọc chồng lấp: chỉ giữ match không đè lên match đã chọn trước
        selected: list[tuple[int, int, re.Match, str, list[str], list[str]]] = []
        last_end = 0
        for item in all_matches:
            if item[0] >= last_end:
                selected.append(item)
                last_end = item[1]

        # Xây danh sách token từ các match đã chọn
        tokens: list[dict] = []
        cursor = 0
        for start, end, m, template, placeholders, boundary_flags in selected:
            # Phần trước match (chưa dịch)
            prefix_untranslated = line[cursor:start]

            if m.groups():
                translated_values = []
                # Với leading group: có thể regex đã ăn thêm text trước token đúng.
                # Ta tách ra: leading_leftover sẽ được prepend vào prefix_untranslated.
                leading_leftover = ""
                trailing_leftover = ""

                for i, g in enumerate(m.groups()):
                    flag = boundary_flags[i] if i < len(boundary_flags) else "middle"
                    if flag == "leading":
                        used_token, leftover = self._extract_boundary_token(g, "leading")
                        leading_leftover = leftover  # phần thừa trước token đúng
                        translated_values.append(self._translate_sub_variable(used_token))
                    elif flag == "trailing":
                        used_token, leftover = self._extract_boundary_token(g, "trailing")
                        trailing_leftover = leftover  # phần thừa sau token đúng
                        translated_values.append(self._translate_sub_variable(used_token))
                    else:
                        translated_values.append(self._translate_sub_variable(g))

                param_map = {ph: translated_values[i] for i, ph in enumerate(placeholders) if i < len(translated_values)}
                max_idx = max(int(p) for p in param_map) if param_map else -1
                args = [param_map.get(str(i), "") for i in range(max_idx + 1)]
                viet_phrase = template.format(*args)

                # Đẩy phần thừa của leading vào trước match
                full_prefix = prefix_untranslated + leading_leftover
                if full_prefix:
                    tokens.append({"text": full_prefix, "is_translated": False})
                tokens.append({"text": viet_phrase, "is_translated": True})
                # Đẩy phần thừa của trailing vào sau match
                if trailing_leftover:
                    tokens.append({"text": trailing_leftover, "is_translated": False})
            else:
                viet_phrase = template
                if prefix_untranslated:
                    tokens.append({"text": prefix_untranslated, "is_translated": False})
                tokens.append({"text": viet_phrase, "is_translated": True})

            cursor = end

        if cursor < len(line):
            tokens.append({"text": line[cursor:], "is_translated": False})

        return tokens

    # ------------------------------------------------------------------
    # Ghép token thành dòng hoàn chỉnh
    # ------------------------------------------------------------------

    @staticmethod
    def _join_tokens(tokens: list[dict]) -> str:
        parts: list[str] = []
        for tok in tokens:
            if tok["is_translated"]:
                parts.append(tok["text"].strip())
            else:
                parts.append(tok["text"])  # dịch thô sẽ xử lý sau
        return parts  # trả danh sách thô, ghép ngoài

    # ------------------------------------------------------------------
    # Dịch toàn bộ văn bản
    # ------------------------------------------------------------------

    def translate(self, text: str) -> str:
        text = translate_chapters(text)
        translated_lines: list[str] = []

        for raw_line in text.splitlines():
            if not raw_line.strip():
                translated_lines.append("")
                continue

            line_norm = self.convert_punctuation(raw_line)
            tokens = self._apply_luat_nhan(line_norm)

            final_parts: list[str] = []
            for tok in tokens:
                if tok["is_translated"]:
                    final_parts.append(tok["text"].strip())
                else:
                    final_parts.append(self._translate_chunk(tok["text"]))

            # --- ÁP DỤNG LOGIC PROCESSTEXT TẠI ĐÂY ---
            
            # 1. Ghép các token lại với nhau bằng dấu cách cơ bản trước
            combined = " ".join(final_parts)
            
            # 2. Xóa khoảng trắng trước các dấu câu và đảm bảo có khoảng trắng phía sau
            # (Ví dụ: "xin chào , thế giới" -> "xin chào, thế giới ")
            combined = re.sub(r"\s+([,.?!\]\>:};)])", r"\1 ", combined)
            
            # 3. Xóa khoảng trắng trước các dấu nháy đóng
            combined = re.sub(r"\s+([”’])", r"\1", combined)
            
            # 4. Thêm khoảng trắng trước các dấu mở ngoặc/nháy và xóa khoảng trắng phía sau
            combined = re.sub(r"([<\[(“‘{])\s+", r" \1", combined)
            
            # 5. Viết hoa ký tự đầu dòng hoặc ký tự đứng sau các dấu kết thúc, dấu nháy, dấu gạch ngang
            def uppercase_match(match):
                p1 = match.group(1) or ""
                p2 = match.group(2)
                # Nếu là đầu dòng (^\s*) thì giữ nguyên, nếu là dấu câu (.!?) thì tự động thêm 1 khoảng trắng phía sau
                if p1.strip() == "" and p1 != "": 
                    return p1 + p2.upper()  # Giữ lại khoảng trắng đầu dòng gốc
                elif p1 in [".", "!", "?", "“", "‘", "”", "’", "[", "-"]:
                    # Đảm bảo sau các dấu kết thúc câu luôn có 1 khoảng trắng rồi mới đến chữ viết hoa
                    if p1 in [".", "!", "?"]:
                        return p1 + " " + p2.upper()
                    return p1 + p2.upper()
                return p1 + p2.upper()

            # Regex này bắt đầu dòng (^\s*) HOẶC sau các ký tự đặc biệt, đi kèm khoảng trắng (nếu có) và một chữ cái thường
            combined = re.sub(
                r"(^\s*|[“‘”’.!?\[-])\s*([a-zàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ])",
                uppercase_match,
                combined
            )
            
            # 6. Chuẩn hóa khoảng trắng dư thừa
            combined = re.sub(r"\s+", " ", combined).strip()
            
            # Giữ lại khoảng trắng thụt lề đầu dòng gốc nếu có
            leading = re.match(r"^\s*", raw_line).group(0)
            translated_lines.append(leading + combined)

        return "\n".join(translated_lines)


# ---------------------------------------------------------------------------
# Tiện ích tên file
# ---------------------------------------------------------------------------

def sanitize_filename(filename: str) -> str:
    filename = filename.replace(":", "-").replace("：", "-")
    filename = re.sub(r'[\\/*?"<>|《》«»]', "", filename)
    return re.sub(r"\s+", " ", filename).strip()


# ---------------------------------------------------------------------------
# Entry point - Xử lý đa file trong thư mục
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    ROOT_FOLDER = "./src/test_dic"
    FOLDER_PRIORITY = ["Name", "VietPhrase"]
    PHIEN_AM_FILE = os.path.join(ROOT_FOLDER, "phien_am.txt")
    LUAT_NHAN_FILE = os.path.join(ROOT_FOLDER, "LuatNhan.txt")
    
    INPUT_DIR = "./src/text/input"
    OUTPUT_DIR = "./src/text/output"

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Khởi tạo từ điển & nạp quy tắc luật nhân
    dic = Dictionary()
    print("--- ĐANG NẠP TỪ ĐIỂN ---")
    dic.load_trie_from_folders(ROOT_FOLDER, FOLDER_PRIORITY)
    dic.load_phien_am(PHIEN_AM_FILE)

    from luat_nhan import load_luat_nhan_file
    load_luat_nhan_file(LUAT_NHAN_FILE)

    print("-> Hệ thống sẵn sàng!\n")

    # Kiểm tra thư mục input
    if not os.path.isdir(INPUT_DIR):
        print(f"❌ Không tìm thấy thư mục đầu vào: {INPUT_DIR}")
    else:
        # Lọc danh sách tất cả các file .txt trong thư mục đầu vào
        input_files = [f for f in os.listdir(INPUT_DIR) if f.endswith(".txt")]
        
        if not input_files:
            print(f"📭 Không có file .txt nào trong thư mục: {INPUT_DIR}")
        else:
            print(f"📂 Tìm thấy {len(input_files)} file .txt cần xử lý.\n")
            
            for file_name in input_files:
                input_file_path = os.path.join(INPUT_DIR, file_name)
                
                # Tách tên thô của file (không chứa extension)
                filename_raw, ext = os.path.splitext(file_name)
                
                # Tính toán trước tên file đầu ra sau dịch và clean ký tự đặc biệt
                translated_filename = sanitize_filename(dic.translate(filename_raw))
                clean_raw = sanitize_filename(filename_raw)
                output_file_name = f"{translated_filename} [{clean_raw}]{ext}"
                output_path = os.path.join(OUTPUT_DIR, output_file_name)
                
                # Kiểm tra nếu file output này ĐÃ TỒN TẠI -> Bỏ qua
                if os.path.exists(output_path):
                    print(f"⏩ Bỏ qua (Đã xử lý): {file_name}")
                    continue
                
                print(f"🚀 Đang dịch: {file_name} -> {output_file_name} ...")
                try:
                    with open(input_file_path, "r", encoding="utf-8") as f:
                        content = f.read()

                    result = dic.translate(content)

                    with open(output_path, "w", encoding="utf-8", newline="") as f:
                        f.write(result)

                    print(f"   🎉 Xong!")
                except Exception as e:
                    print(f"   ❌ Lỗi khi dịch file {file_name}: {e}")
            
            print("\n🏁 Hoàn thành việc quét và xử lý toàn bộ thư mục!")