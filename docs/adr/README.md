# Các quyết định kiến trúc (ADR)

Mỗi quyết định ảnh hưởng lâu dài ghi thành một file: bối cảnh, quyết định, hệ quả.
Không sửa ADR đã chấp nhận; muốn đổi thì viết ADR mới và ghi "Thay thế bởi ADR-xxxx" vào ADR cũ.

| Số | Quyết định | Trạng thái |
|---|---|---|
| [0001](0001-dung-du-lieu-that-vihorec.md) | Dùng dữ liệu thật ViHoRec, gợi ý khách sạn | Chấp nhận |
| [0002](0002-gioi-han-9-thanh-pho.md) | Giới hạn phạm vi ở 9 thành phố | Chấp nhận |
| [0003](0003-tu-cai-knn-bang-numpy.md) | Tự cài KNN bằng numpy | Chấp nhận |
| [0004](0004-hai-kich-ban-danh-gia.md) | Đánh giá ở hai kịch bản: toàn cục và theo thành phố | Chấp nhận |
| [0005](0005-kho-rag-tu-wikivoyage-wikipedia.md) | Kho RAG từ Wikivoyage và Wikipedia | Chấp nhận |
| [0006](0006-sinh-cau-tra-loi-bang-gemini.md) | Gemini sinh câu trả lời; giao diện HTML thuần | Phần Gemini thay bởi 0007 |
| [0007](0007-thanh-phan-rag-thay-duoc-bang-config.md) | Mọi thành phần RAG (LLM, embedding, retriever, chunking) thay được bằng config | Chấp nhận |
| [0008](0008-retriever-mac-dinh-dense-e5-base.md) | Retriever mặc định của web: dense multilingual-e5-base | Chấp nhận |
| [0009](0009-loc-thanh-pho-va-top10.md) | Lọc đoạn văn theo thành phố và đưa 10 đoạn cho LLM | Chấp nhận |

Mẫu cho ADR mới:

```markdown
# ADR-000X: <quyết định>

- Trạng thái: Đề xuất | Chấp nhận | Thay thế bởi ADR-xxxx
- Ngày: dd/mm/yyyy

## Bối cảnh
## Quyết định
## Hệ quả
```
