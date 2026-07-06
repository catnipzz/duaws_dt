import os
import re
from translation_rules import apply_grammar_rules
from reg_title import translate_chapters

class TrieNode:
    def __init__(self):
        self.children = {}
        self.is_end_of_word = False
        self.translation = None
        self.priority = 0  # SỬA TẠI ĐÂY: Lưu mức độ ưu tiên của từ (Số càng lớn càng ưu tiên)

class Dictionary:
    def __init__(self):
        self.root = TrieNode()
        self.phien_am_dict = {}

    def insert(self, key: str, value: str, priority: int):
        """Chèn cụm từ vào Trie kèm mức độ ưu tiên"""
        node = self.root
        for char in key:
            node = node.children.setdefault(char, TrieNode())
            
        # Nếu từ chưa tồn tại HOẶC từ mới có độ ưu tiên cao hơn từ cũ thì mới ghi đè
        if not node.is_end_of_word or priority >= node.priority:
            node.is_end_of_word = True
            node.translation = value
            node.priority = priority

    def search(self, key: str) -> str | None:
        node = self.root
        for char in key:
            node = node.children.get(char)
            if not node:
                return None
        return node.translation if node.is_end_of_word else None

    def load_trie_from_folders(self, root_dir: str, folder_priority: list[str]):
        """
        Quét qua các thư mục con theo đúng thứ tự ưu tiên.
        Tính toán trọng số priority dựa trên vị trí trong mảng.
        """
        total_folders = len(folder_priority)
        
        for index, folder_name in enumerate(folder_priority):
            folder_path = os.path.join(root_dir, folder_name)
            if not os.path.isdir(folder_path):
                continue
                
            # Thư mục đứng đầu mảng (index=0) sẽ có priority cao nhất
            current_priority = total_folders - index
            print(f"-> Nạp thư mục: {folder_name} (Mức ưu tiên: {current_priority})")
            
            for file_name in os.listdir(folder_path):
                if file_name.endswith('.txt'):
                    file_path = os.path.join(folder_path, file_name)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            for line in f:
                                line = line.strip()
                                if not line or '=' not in line:
                                    continue
                                key, value = map(str.strip, line.split('=', 1))
                                # Chèn vào Trie kèm theo mức ưu tiên của thư mục hiện tại
                                self.insert(key, value, current_priority)
                    except Exception as e:
                        print(f"Lỗi khi đọc file cụm từ {file_path}: {e}")

    def load_phien_am(self, file_path: str):
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and '=' in line:
                            key, value = map(str.strip, line.split('=', 1))
                            self.phien_am_dict[key] = value
            except Exception as e:
                print(f"Lỗi khi đọc file phiên âm {file_path}: {e}")

    def is_chinese_character(self, char: str) -> bool:
        return '\u4e00' <= char <= '\u9fff' or char == '\n'

    def convert_punctuation(self, text: str) -> str:
        mapping = {
            "。": ".", "，": ",", "、": ",", "；": ";", "！": "!", "？": "?",
            "：": ":", "（": "(", "）": ")", "〔": "[", "〕": "]", "【": "[",
            "】": "]", "｛": "{", "｝": "}", "『": "“", "』": "”", "～": "~",
            "〖": "[", "〗": "]", "〘": "[", "〙": "]", "〚": "[", "〛": "]", 
            " ": " ", '「': '“', '」': '”',
        }
        return text.translate(str.maketrans(mapping))

    def tokenize(self, text: str) -> list[str]:
        output = []
        current_index = 0
        length = len(text)

        while current_index < length:
            current_node = self.root
            last_found_index = -1

            for i in range(current_index, length):
                char = text[i]
                if char in current_node.children:
                    current_node = current_node.children[char]
                    if current_node.is_end_of_word:
                        last_found_index = i
                else:
                    break

            if last_found_index != -1:
                output.append(text[current_index:last_found_index + 1])
                current_index = last_found_index + 1
            else:
                char = text[current_index]
                if self.is_chinese_character(char):
                    output.append(char)
                    current_index += 1
                else:
                    non_chinese = [char]
                    while current_index + 1 < length and not self.is_chinese_character(text[current_index + 1]):
                        current_index += 1
                        non_chinese.append(text[current_index])
                    output.append("".join(non_chinese))
                    current_index += 1
        return output

    def process_text(self, text: str) -> str:
        """Xử lý khoảng trắng và viết hoa cho từng dòng riêng biệt"""
        trimmed = text.strip()
        
        # 1. Xóa khoảng trắng đứng trước dấu câu (ĐÃ SỬA: Xóa chữ Hán lỗi 毁灭)
        trimmed = re.sub(r' +([,.\?!;:\)\]\>\}])', r'\1 ', trimmed)
        trimmed = re.sub(r' +([”’])', r'\1', trimmed)
        
        # 2. Xóa khoảng trắng đứng sau dấu mở ngoặc
        trimmed = re.sub(r'([<\[\(“‘{]) +', r' \1', trimmed)
        
        # 3. Viết hoa chữ cái đầu câu (Sử dụng Regex Unicode)
        trimmed = re.sub(r'(^\s*|[“‘”’.!?\[-]\s*)(\w)', lambda m: m.group(1) + m.group(2).upper(), trimmed)
        
        # 4. Thu gọn nhiều dấu cách liền nhau
        return re.sub(r' +', ' ', trimmed).strip()
    
    def translate(self, text: str) -> str:
        """Dịch toàn bộ văn bản hỗ trợ chạy song song không giới hạn số lượng luật nhân trên cùng 1 dòng"""
        translated_lines = []
        text = translate_chapters(text)  
        
        # SỬA TẠI ĐÂY: Import module để lấy danh sách luật trực tiếp theo thời gian thực
        import _old.luat_nhan_old4 as luat_nhan_old4
        
        def translate_sub_variable(sub_text: str) -> str:
            if not sub_text.strip():
                return ""
            sub_clean = self.convert_punctuation(sub_text)
            sub_words = [w for w in self.tokenize(sub_clean)]
            sub_processed = apply_grammar_rules(sub_words, self.search)
            
            sub_translated = []
            for w in sub_processed:
                res = self.search(w)
                mean = res.split('/')[0].split('|')[0] if res else w
                sub_translated.append(self.phien_am_dict.get(mean, mean))
            return " ".join(sub_translated)

        for line in text.splitlines():
            if not line.strip():
                translated_lines.append("")
                continue
            
            # Chuẩn hóa dấu câu của dòng gốc trước khi đưa vào mảng Token quét luật
            line_normalized = self.convert_punctuation(line)
            tokens = [{"text": line_normalized, "is_translated": False}]
            
            # Quét qua danh sách luật thông qua module luat_nhan trực tiếp
            for pattern, template, placeholders in luat_nhan_old4.DYNAMIC_LUAT_NHAN:
                new_tokens = []
                for token in tokens:
                    if token["is_translated"]:
                        new_tokens.append(token)
                        continue
                    
                    current_text = token["text"]
                    last_end = 0
                    has_match = False
                    
                    for match in pattern.finditer(current_text):
                        has_match = True
                        start, end = match.span()
                        
                        if start > last_end:
                            new_tokens.append({"text": current_text[last_end:start], "is_translated": False})
                        
                        full_match_string = match.group(0)
                        if match.groups():
                            captured_groups = match.groups()
                            translated_values = [translate_sub_variable(g) for g in captured_groups]
                            
                            param_map = {}
                            for idx, ph_num in enumerate(placeholders):
                                if idx < len(translated_values):
                                    param_map[ph_num] = translated_values[idx]
                            
                            max_param_idx = max([int(p) for p in param_map.keys()]) if param_map else -1
                            format_args = [param_map.get(str(i), "") for i in range(max_param_idx + 1)]
                            
                            viet_phrase = template.format(*format_args)
                        else:
                            viet_phrase = template
                        
                        new_tokens.append({"text": viet_phrase, "is_translated": True})
                        last_end = end
                    
                    if has_match:
                        if last_end < len(current_text):
                            new_tokens.append({"text": current_text[last_end:], "is_translated": False})
                    else:
                        new_tokens.append(token)
                        
                tokens = new_tokens

            # --- TIẾN HÀNH DỊCH THÔ CÁC MẢNH CHỨA CHỮ HÁN SÓT LẠI ---
            final_parts = []
            for token in tokens:
                if token["is_translated"]:
                    # MẢNH ĐÃ ĂN LUẬT NHÂN: Chỉ làm sạch nhẹ khoảng trắng, TUYỆT ĐỐI không chạy qua process_text để tránh bị biến thành dịch thô
                    clean_token = token["text"].strip()
                    final_parts.append(clean_token)
                else:
                    chunk = token["text"]
                    if not chunk.strip():
                        final_parts.append(chunk)
                        continue
                    
                    words = [w for w in self.tokenize(chunk)]
                    processed_words = apply_grammar_rules(words, self.search)
                    
                    translated_words = []
                    for word in processed_words:
                        res = self.search(word)
                        mean = res.split('/')[0].split('|')[0] if res else word
                        translated_words.append(self.phien_am_dict.get(mean, mean))
                        
                    # Chỉ những mảnh dịch thô từ chữ Hán sang mới cần đi qua process_text để chuẩn hóa từ điển
                    final_parts.append(self.process_text(" ".join(translated_words)))
            
            # Nối các mảnh lại với nhau một cách tự nhiên bằng khoảng trắng hợp lý
            # Bản thân các dấu câu như dấu phẩy đã nằm sẵn trong final_parts hoặc được giữ nguyên
            combined_line = ""
            for idx, part in enumerate(final_parts):
                if not part.strip():
                    combined_line += part
                    continue
                if idx > 0 and part in [',', '.', '!', '?', ';', ':', '”', ']', ')']:
                    combined_line = combined_line.rstrip() + part + " "
                else:
                    if idx > 0 and combined_line and not combined_line.endswith(" "):
                        combined_line += " "
                    combined_line += part
            
            # Thu gọn khoảng trắng thừa cuối cùng
            combined_line = re.sub(r'\s+', ' ', combined_line).strip()
            # Viết hoa chữ cái đầu tiên của toàn bộ dòng câu dịch hoàn chỉnh
            combined_line = re.sub(r'(^\s*)(\w)', lambda m: m.group(1) + m.group(2).upper(), combined_line)
            # Viết hoa sau các dấu chấm, hỏi, than nếu có nhiều câu trên một dòng
            combined_line = re.sub(r'([\.\!\?]\s*)(\w)', lambda m: m.group(1) + m.group(2).upper(), combined_line)
            
            final_line = append_line_with_original_indent(line, combined_line)
            translated_lines.append(final_line)
            
        return "\n".join(translated_lines)
 
def append_line_with_original_indent(original_line: str, processed_line: str) -> str:
    # Mẹo nhỏ: Giữ lại khoảng trắng đầu dòng (như dấu thụt lề ô tập) nếu dòng gốc có sẵn
      leading_spaces = re.match(r'^\s*', original_line).group(0)
      return leading_spaces + processed_line


def sanitize_filename(filename: str) -> str:
    """Hàm loại bỏ các ký tự cấm đặt tên file trên Windows"""
    # Thay thế dấu hai chấm thành dấu gạch ngang
    filename = filename.replace(':', '-').replace('：', '-')
    # Loại bỏ các ký tự cấm khác: / \ * ? " < > | 《 》 « »
    invalid_chars = r'[\\/*?"<>|《》«»]'
    filename = re.sub(invalid_chars, '', filename)
    # Thu gọn khoảng trắng thừa nếu có
    filename = re.sub(r'\s+', ' ', filename)
    return filename.strip()


# --- KHỞI CHẠY VÀ XỬ LÝ FILE ĐẦU RA THEO TÊN ĐÃ DỊCH ---
if __name__ == "__main__":
    ROOT_FOLDER = "./src/test_dic" 
    FOLDER_PRIORITY = ["Name", "VietPhrase"] 
    PHIEN_AM_FILE = os.path.join(ROOT_FOLDER, "phien_am.txt")

    INPUT_FILE_PATH = "./src/text/input/test.txt"    
    OUTPUT_DIR = "./src/text/output"          
    
    LUAT_NHAN_FILE = os.path.join(ROOT_FOLDER, "LuatNhan.txt")         
    
    # Đảm bảo thư mục output tồn tại, nếu chưa có sẽ tự tạo mới
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Khởi tạo và nạp từ điển vào hệ thống Trie
    dic = Dictionary()
    print("--- ĐANG NẠP TỪ ĐIỂN ---")
    dic.load_trie_from_folders(ROOT_FOLDER, FOLDER_PRIORITY)
    dic.load_phien_am(PHIEN_AM_FILE)
    
    # NẠP LUẬT NHÂN: Gọi hàm nạp động từ file bên phía module translation_rules
    from _old.luat_nhan_old4 import load_luat_nhan_file
    load_luat_nhan_file(LUAT_NHAN_FILE)
    
    print("-> Hệ thống chuẩn bị hoàn tất!\n")
    
    if os.path.exists(INPUT_FILE_PATH):
        print(f"🚀 Đang xử lý file: {INPUT_FILE_PATH}...")
        try:
            # --- BƯỚC XỬ LÝ DỊCH TÊN FILE ---
            base_name = os.path.basename(INPUT_FILE_PATH)
            filename_raw, ext = os.path.splitext(base_name)
            
            translated_filename = dic.translate(filename_raw)
            
            clean_translated = sanitize_filename(translated_filename)
            clean_raw = sanitize_filename(filename_raw)
            
            output_filename = f"{clean_translated} [{clean_raw}]{ext}"
            
            final_output_path = os.path.join(OUTPUT_DIR, output_filename)
            
            # --- TIẾN HÀNH ĐỌC VÀ DỊCH NỘI DUNG ---
            with open(INPUT_FILE_PATH, "r", encoding="utf-8") as f_in:
                chinese_content = f_in.read()
            
            # Dịch dòng theo dòng toàn bộ nội dung văn bản
            vietnamese_content = dic.translate(chinese_content)
            
            # Ghi nội dung đã dịch vào file với tên file mới đã định dạng
            with open(final_output_path, "w", encoding="utf-8", newline="") as f_out:
                f_out.write(vietnamese_content)
                
            print(f"🎉 ĐÃ DỊCH XONG!")
            print(f"📂 Bản dịch được lưu tại: {final_output_path}")
            
        except Exception as e:
            print(f"❌ Lỗi trong quá trình xử lý: {e}")
    else:
        print(f"❌ Không tìm thấy file đầu vào tại: {INPUT_FILE_PATH}")