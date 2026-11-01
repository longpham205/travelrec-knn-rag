# Kiểm thử

Chạy: `bin\test.bat` (ruff + pytest). Test nằm trong `backend/tests/`, chạy trong vài giây, không cần mạng hay
dữ liệu thật.

| File | Kiểm tra |
|---|---|
| `test_recsys.py` | Độ đo tương đồng, top-k, UserKNN/ItemKNN trên ma trận nhỏ, chỉ số xếp hạng, lọc theo thành phố, gợi ý cho người dùng mới |
| `test_rag.py` | Slugify giữ chữ "đ", chia mục và cửa sổ, tách âm tiết, BM25, gộp RRF, nhận diện thành phố, chỉ số RAG, prompt |
| `test_api.py` | Các endpoint với dữ liệu giả và advisor giả (không gọi Gemini) |

## Cần test gì

- Mỗi hàm thuật toán mới: ít nhất một test với dữ liệu nhỏ tự tính được kết quả bằng tay.
- Sửa lỗi: viết test tái hiện lỗi trước, sửa xong test phải pass.
- Không test bằng dữ liệu thật hoặc gọi API ngoài trong `backend/tests/`.

## Kiểm tra bằng dữ liệu thật

Ngoài pytest, mỗi thay đổi ở phần gợi ý phải chạy lại `scripts/05_eval_recsys.py` và so với
`docs/results/recsys_results.csv` cũ. Refactor thì số phải giữ nguyên; đổi thuật toán thì ghi số mới vào
`docs/tracking/log.md`.
