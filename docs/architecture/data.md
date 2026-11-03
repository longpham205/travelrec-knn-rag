# Dữ liệu

## Bố trí

| Thư mục | Commit? | Nội dung |
|---|---|---|
| `data/raw/vihorec/` | Không | ViHoRec tải bằng `scripts/01` |
| `data/raw/wiki/` | Không | Trang wiki dạng JSON, tải bằng `scripts/02` |
| `data/processed/` | Không | `chunks.jsonl`, cache embedding |
| `data/eval/` | **Có** | Bộ câu hỏi đánh giá RAG |
| `data/hotels/` | **Có** (trừ `parts/`) | Hồ sơ khách sạn tra từ web (`hotel_profiles.jsonl`) |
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

- 798 người dùng × 535 khách sạn. Mỗi người có ít nhất 2 **lượt** trong train.
- Tách theo thời gian từng người: khách sạn cuối → test, áp chót → val.
- Mọi lượt đánh giá coi là tín hiệu dương, bất kể điểm (theo protocol của bài báo). Điểm trên thang 1–10,
  trung bình 7,5.
- **Hạn chế:** khách sạn chỉ có tên và thành phố; tác giả không công bố tiện ích, giá, nội dung review.

Đặc điểm chính (chi tiết và hình trong [notebooks/01_eda_vihorec.ipynb](../../notebooks/01_eda_vihorec.ipynb),
hình lưu ở [results/figures/](../results/figures/)):

| Đặc điểm | Số liệu |
|---|---|
| Ở lại khách sạn cũ | 1.384 trong 8.645 lượt train là ở lại; 30% người dùng từng ở lại |
| Ma trận nhị phân (cặp người dùng, khách sạn khác nhau) | 7.261 cặp, thưa 98,3% |
| Độ dài lịch sử (số khách sạn khác nhau) | trung vị 4,5; 24% người dùng chỉ có 1–2 khách sạn |
| Khách sạn test là nơi đã ở trong train | 9,3% (74 người). Protocol loại khách sạn đã ở nên **Recall tối đa là 90,7%** |
| Độ phổ biến | Gini 0,61; 10% khách sạn chiếm 43% lượt ở; 27 khách sạn không có lượt nào trong train |
| Khách sạn test ở thành phố người dùng từng ở | 56,6% (đoán ngẫu nhiên: 11,1%) |
| Thời gian | đánh giá từ 2011 đến 2023, hơn một nửa nằm trong 2022–2023 |

| Thành phố | Khách sạn | Lượt train | Lượt test |
|---|---|---|---|
| Vũng Tàu | 68 | 1.628 | 187 |
| Đà Lạt | 88 | 1.309 | 108 |
| Đà Nẵng | 69 | 948 | 122 |
| Nha Trang | 75 | 821 | 103 |
| Phú Quốc | 50 | 662 | 61 |
| Phan Thiết | 57 | 619 | 83 |
| Quy Nhơn | 41 | 604 | 55 |
| Huế | 41 | 439 | 45 |
| Hội An | 46 | 231 | 34 |

## 2. Kho tài liệu RAG

- Nguồn: Wikivoyage tiếng Việt, Wikivoyage tiếng Anh, Wikipedia tiếng Việt; mỗi thành phố một trang mỗi nguồn
  (danh sách trong `backend/configs/default.yaml`, mục `cities`). Giấy phép CC BY-SA.
- Lấy qua MediaWiki API (TextExtracts), lưu kèm `revid` để biết chính xác phiên bản đã dùng.
- Cách chia đoạn chọn trong `rag.chunking` (section, fixed, sentence, semantic). Mặc định: theo mục
  (`== Tiêu đề ==`), mục dài cắt cửa sổ 250 từ, chồng 50 từ, bỏ đoạn dưới 30 từ, bỏ các mục "Tham khảo",
  "Liên kết ngoài"…

Bản ghi trong `chunks.jsonl`:

```json
{"id": "wikivoyage:vi:Đà Lạt#3", "city": "Đà Lạt", "site": "wikivoyage", "lang": "vi",
 "title": "Đà Lạt", "section": "Đến > Đường bộ", "url": "...", "revid": 123, "text": "..."}
```

Độ phủ hiện tại (34 trang, 1.267 đoạn):

| Thành phố | Wikipedia vi | Wikivoyage en | Wikivoyage vi |
|---|---|---|---|
| Đà Lạt | 70 | 26 | 28 |
| Nha Trang | 58 | 62 | 19 |
| Đà Nẵng | 131 | 73 | 24 |
| Vũng Tàu | 81 | 37 | 21 |
| Phan Thiết | 40 | 40 | 11 |
| Phú Quốc | 42 | 33 | 17 |
| Hội An | 62 | 55 | 17 |
| Huế | 75 | 44 | 25 |
| Quy Nhơn | 49 | 115 | 12 |

Sau đợt sắp xếp đơn vị hành chính, trang Wikipedia "Nha Trang", "Vũng Tàu", "Phan Thiết", "Quy Nhơn" chỉ còn mô tả
phường (khoảng 100–1.500 từ); bài đầy đủ về thành phố nằm ở "<tên> (thành phố)". Kho dùng cả hai (giữ trang phường
vì đã có câu hỏi đánh giá sinh từ đó). Phan Thiết thêm các trang Mũi Né (Wikipedia, Wikivoyage vi/en):
từ 14 lên 91 đoạn.

## 3. Bộ câu hỏi đánh giá (`data/eval/`)

| File | Tạo bởi | Ghi chú |
|---|---|---|
| `qa_generated.jsonl` | `scripts/04` (Gemini) | Câu hỏi sinh từ một đoạn văn |
| `qa_claude.jsonl` | Một phiên Claude riêng, không biết cách hệ thống được xây | Chi tiết và yêu cầu đã giao: `data/eval/README.md` |
| `qa_out_of_scope.jsonl` | Claude (phiên chính), bản khởi đầu 20 câu | Câu ngoài phạm vi để đo tỉ lệ từ chối đúng; nhóm nên bổ sung |
| `qa_verified.jsonl` | Nhóm duyệt từ file trên | Thêm trường `verified_by` |
| `qa_manual.jsonl` | Thành viên tự viết | Gồm cả câu ngoài phạm vi (`gold_chunk` = null) |

```json
{"gold_chunk": "wikivoyage:vi:Huế#12", "gold_page": "wikivoyage:vi:Huế", "gold_text": "<nội dung đoạn gốc>",
 "city": "Huế", "source": "llm", "generator": "gemini-3.5-flash",
 "question": "Ở Huế nên ăn món gì vào buổi sáng?", "answer": "Bún bò Huế"}
```

`generator` ghi model đã sinh câu hỏi (script xoay vòng nhiều model khi hết quota, xem `rag.qa_generation.rotate_models`).
`gold_page` và `gold_text` giúp chấm được với mọi cách chia đoạn: đoạn tìm được tính là đúng nếu cùng trang và
trùng ≥ 50% âm tiết với đoạn gốc (so với đoạn ngắn hơn). Câu ngoài phạm vi để `gold_text` rỗng.

Câu hỏi đánh giá **không bao giờ** được đưa vào kho tài liệu.

## 4. Hồ sơ khách sạn (`data/hotels/hotel_profiles.jsonl`)

ViHoRec chỉ có tên và thành phố, kho Wikivoyage/Wikipedia không nói về từng khách sạn, nên để chatbot giới thiệu được
một khách sạn, nhóm tra cứu web cho **30 khách sạn nhiều lượt đánh giá nhất mỗi thành phố (270 khách sạn)**, ngày
03/11/2026. Mỗi khách sạn tìm 1–2 lượt; đoạn giới thiệu được viết lại (không chép nguyên văn), không ghi giá phòng.
Làm thử 10 khách sạn Đà Lạt trước, phần còn lại do các phiên Claude con làm theo cùng mẫu; gộp và kiểm tra bằng
`tools/merge_hotel_profiles.py` (file trung gian ở `data/hotels/parts/`, không commit).

```json
{"hotel_id": "H0027", "name": "Hôtel Colline Dalat", "city": "Đà Lạt", "found": true, "confidence": "cao",
 "summary": "Khách sạn 4 sao mở cửa năm 2019 ở số 10 Phan Bội Châu…", "address": "10 Phan Bội Châu, Phường 1, Đà Lạt",
 "stars": "4", "highlights": ["…"], "suitable_for": "…", "notes": "…",
 "sources": [{"title": "Expedia", "url": "…"}], "accessed": "2026-11-03"}
```

| Độ tin cậy | Số hồ sơ | Nghĩa |
|---|---|---|
| cao | 121 | nhiều nguồn khớp, có địa chỉ |
| trung bình | 115 | ít nguồn hoặc thiếu chi tiết |
| thấp | 29 | không chắc đúng khách sạn (trùng/gần tên); web hiện cảnh báo |
| không tìm được | 5 | `found: false`; web nói rõ là chưa có thông tin |

- Khi các trang mâu thuẫn (hạng sao, số phòng, địa chỉ) thì ghi khoảng và nêu trong `notes`, không tự chọn.
- Phát hiện vài khách sạn có thể trùng trong ViHoRec (hai mã cho một cơ sở), ví dụ VinOasis / Wyndham Grand Phú Quốc,
  RAON Hotel / Nam Thu (Quy Nhơn), hai mã của Hôtel Colline và Dalat Wonder. Chỉ ghi chú, không sửa dữ liệu gốc.
- Hồ sơ là thông tin tham khảo tại ngày tra cứu, **nằm ngoài phần đánh giá định lượng**; chỉ dùng cho chatbot.
