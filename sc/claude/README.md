# Bộ script dịch Hán-Việt + đóng gói EPUB (bản viết lại)

Bộ này viết lại toàn bộ logic từ các file cũ (`main.py`, `main_all.py`,
`reg_number.py`, `reg_title.py`, `tran_number.py`, `translation_rules.py`,
`luat_nhan.py`, `epub.py`, `epub_all.py`) thành các module tách bạch, dễ đọc,
dễ mở rộng — nhưng **giữ nguyên toàn bộ chức năng dịch** (từ điển VietPhrase,
luật nhân, số chữ Hán, tiêu đề chương, đảo ngữ, xuất EPUB).

## Cấu trúc file

| File | Vai trò | Thay thế cho |
|---|---|---|
| `chinese_numbers.py` | Bộ máy số Hán -> Ả Rập DUY NHẤT (十/百/千/万/亿, số liệt kê, số có 0 giữa) | `reg_number.py`, `reg_title.py`, `tran_number.py` (phần số) |
| `chapter_titles.py` | Chuẩn hóa dòng "第X章/回/节/卷" -> "Chương/Hồi/Tiết/Quyển X" | `reg_title.py` |
| `number_translate.py` | Dịch số lớn/ước lượng (多/余/来/几) trong câu văn sang số Ả Rập có dấu phẩy | `tran_number.py` |
| `word_order_rules.py` | Quy tắc đảo ngữ (这/那 + số lượng + danh từ...), dễ thêm luật mới | `translation_rules.py` |
| `grammar_rules.py` | Nạp & áp dụng Luật Nhân (mẫu câu có `{0}{1}...`) | `luat_nhan.py` |
| `dictionary.py` | Từ điển VietPhrase dạng Trie + tokenizer + dịch từng từ | phần `Dictionary`/`Trie` trong `main.py` |
| `translator.py` | Ghép tất cả module trên thành 1 pipeline dịch hoàn chỉnh | `main.py` / `main_all.py` |
| `epub_builder.py` | Tách chương & đóng gói .txt đã dịch thành .epub | `epub.py` / `epub_all.py` |
| `run_translate.py` | **Script chạy** để dịch 1 file hoặc cả thư mục | entry point của `main.py`/`main_all.py` |
| `run_epub.py` | **Script chạy** để đóng gói .txt -> .epub (1 file hoặc cả thư mục) | entry point của `epub.py`/`epub_all.py` |

## Cách dùng

### 1. Chuẩn bị dữ liệu

```
dict/
    Name/                 # (tùy chọn) tên riêng, ưu tiên cao nhất
    VietPhrase/           # bắt buộc: các file .txt "hán=việt" (có thể nhiều nghĩa cách nhau bởi / hoặc |)
    LuatNhan.txt          # (tùy chọn) luật nhân dạng "hán{0}...=việt {0}..."
    phien_am.txt          # (tùy chọn) phiên âm dự phòng "hán=phiên_âm"
```

Ví dụ 1 dòng VietPhrase:
```
多少女=nhiều thiếu nữ/bao nhiêu thiếu nữ
```

Ví dụ 1 dòng LuatNhan:
```
给{0}口交=khẩu giao cho {0}
比{0}还{1}=còn {1} hơn {0}
```

### 2. Dịch văn bản

Mở `run_translate.py`, sửa phần `CONFIG`:

- Dịch **1 file**: đặt `SINGLE_FILE = "./data/input/ten_file.txt"`
- Dịch **cả thư mục**: để `SINGLE_FILE = ""` và chỉnh `INPUT_DIR` / `OUTPUT_DIR`

Chạy:
```bash
python run_translate.py
```

File dịch xong sẽ được lưu tại `OUTPUT_DIR`, tên file = `<tên đã dịch> [<tên gốc>].txt`.
Nếu file output đã tồn tại (chế độ thư mục), file đó sẽ được **bỏ qua** để tránh dịch lại.

Có thể tắt việc quy đổi số lớn (万/亿, kèm 多/余/来/几) bằng cách đặt
`CONVERT_LARGE_NUMBERS = False` trong `run_translate.py` nếu không cần.

### 3. Đóng gói EPUB

Mở `run_epub.py`, sửa `INPUT_DIR` (thư mục chứa các .txt đã dịch) và
`OUTPUT_DIR` (nơi xuất .epub), rồi chạy:

```bash
python run_epub.py
```

Việc tách chương dựa trên các dòng có dạng "Chương X", "Hồi X", "Tập X",
"Quyển X", "Tiết X" (không phân biệt hoa/thường) — khớp đúng định dạng do
`translator.py` sinh ra.

Cần cài thư viện EbookLib:
```bash
pip install EbookLib
```

## Những điểm đã cải thiện so với bản cũ

1. **Gộp 3 bộ xử lý số trùng lặp** (`reg_number.py`, `reg_title.py`,
   `tran_number.py`) thành 1 module `chinese_numbers.py` duy nhất, tránh
   sai lệch logic giữa các nơi.
2. **Sửa lỗi nhập nhằng chữ "两"**: chỉ được hiểu là số 2 khi đứng ngay
   trước một hàng số khác (十/百/千/万/亿, vd "两千"); khi đứng một mình
   hoặc trước danh từ khác (vd "两" = lượng bạc) sẽ không bị gộp nhầm vào
   số.
3. Tách rõ **luật nhân**, **từ điển**, **số**, **tiêu đề chương**, **đảo
   ngữ** thành các module độc lập — dễ viết unit test, dễ thêm luật mới mà
   không đụng vào phần còn lại.
4. `run_translate.py` / `run_epub.py` dùng chung 1 bộ CONFIG rõ ràng ở đầu
   file, không cần sửa code logic khi đổi đường dẫn.
