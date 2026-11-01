# Dữ liệu

## Bố trí

| Thư mục | Commit? | Nội dung |
|---|---|---|
| `data/raw/vihorec/` | Không | ViHoRec tải bằng `scripts/01` |
| `data/raw/wiki/` | Không | Trang wiki dạng JSON, tải bằng `scripts/02` |
| `data/processed/` | Không | `chunks.jsonl`, cache embedding |
| `data/eval/` | **Có** | Bộ câu hỏi đánh giá RAG |
| `data/logs/` | Không | Log mỗi lần chạy script |

Dữ liệu thô không commit vì giấy phép và dung lượng; ai cũng tạo lại được bằng `bin/pipeline`.

## 1. ViHoRec (phần gợi ý)

- Nguồn: <https://github.com/MinhNguyenDS/ViHoRec>, commit `1c491474` (27/09/2026), cố định trong config.
- Bài báo: Nguyen (2026), arXiv:2607.12946. Giấy phép CC BY-NC 4.0.
- Dùng bản GitHub (có train/val/test), không dùng bản Hugging Face (cũ hơn, chỉ có train/test).

| File | Cột | Ghi chú |
|---|---|---|
| `train.csv` / `val.csv` / `test.csv` | userID, itemID, rating, timestamp | 8.645 / 798 / 798 dòng |
| `item_map.csv` | hotel_id, itemID | 535 khách sạn có trong benchmark |
| `hotels.csv` | hotel_id, name, location | 560 khách sạn, 9 thành phố |

- 798 người dùng × 535 khách sạn, thưa 97,6%. Mỗi người có ít nhất 2 khách sạn trong train.
- Tách theo thời gian từng người: khách sạn cuối → test, áp chót → val.
- Mọi lượt đánh giá coi là tín hiệu dương, bất kể điểm (theo protocol của bài báo).
- **Hạn chế:** khách sạn chỉ có tên và thành phố; tác giả không công bố tiện ích, giá, nội dung review.
- 56,6% khách sạn trong test nằm ở thành phố người dùng đã từng ở.

| Thành phố | Số khách sạn (benchmark) |
|---|---|
| Đà Lạt | 88 |
| Nha Trang | 75 |
| Đà Nẵng | 69 |
| Vũng Tàu | 68 |
| Phan Thiết | 57 |
| Phú Quốc | 50 |
| Hội An | 46 |
| Huế | 41 |
| Quy Nhơn | 41 |

## 2. Kho tài liệu RAG

- Nguồn: Wikivoyage tiếng Việt, Wikivoyage tiếng Anh, Wikipedia tiếng Việt; mỗi thành phố một trang mỗi nguồn
  (danh sách trong `backend/configs/default.yaml`, mục `cities`). Giấy phép CC BY-SA.
- Lấy qua MediaWiki API (TextExtracts), lưu kèm `revid` để biết chính xác phiên bản đã dùng.
- Chia đoạn theo mục (`== Tiêu đề ==`), mục dài cắt cửa sổ 250 từ, chồng 50 từ, bỏ đoạn dưới 30 từ,
  bỏ các mục "Tham khảo", "Liên kết ngoài"…

Bản ghi trong `chunks.jsonl`:

```json
{"id": "wikivoyage:vi:Đà Lạt#3", "city": "Đà Lạt", "site": "wikivoyage", "lang": "vi",
 "title": "Đà Lạt", "section": "Đến > Đường bộ", "url": "...", "revid": 123, "text": "..."}
```

Độ phủ hiện tại (1.021 đoạn):

| Thành phố | Wikipedia vi | Wikivoyage en | Wikivoyage vi |
|---|---|---|---|
| Đà Lạt | 70 | 26 | 28 |
| Nha Trang | 8 | 62 | 19 |
| Đà Nẵng | 131 | 73 | 24 |
| Vũng Tàu | 10 | 37 | 21 |
| Phan Thiết | 1 | 9 | 4 |
| Phú Quốc | 42 | 33 | 17 |
| Hội An | 62 | 55 | 17 |
| Huế | 75 | 44 | 25 |
| Quy Nhơn | 1 | 115 | 12 |

Phan Thiết quá mỏng; trang Wikipedia của Phan Thiết và Quy Nhơn chỉ khoảng 100 từ (có thể do sắp xếp lại đơn vị
hành chính). Cần thêm trang ở giai đoạn 3.

## 3. Bộ câu hỏi đánh giá (`data/eval/`)

| File | Tạo bởi | Ghi chú |
|---|---|---|
| `qa_generated.jsonl` | `scripts/04` (Gemini) | Câu hỏi sinh từ một đoạn văn |
| `qa_verified.jsonl` | Nhóm duyệt từ file trên | Thêm trường `verified_by` |
| `qa_manual.jsonl` | Thành viên tự viết | Gồm cả câu ngoài phạm vi (`gold_chunk` = null) |

```json
{"gold_chunk": "wikivoyage:vi:Huế#12", "city": "Huế", "source": "gemini",
 "question": "Ở Huế nên ăn món gì vào buổi sáng?", "answer": "Bún bò Huế"}
```

Câu hỏi đánh giá **không bao giờ** được đưa vào kho tài liệu.
