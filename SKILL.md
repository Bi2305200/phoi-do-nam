---
name: phoi-do-nam
description: Dựng video dọc phối đồ nam hoặc phụ kiện từ tư liệu sản phẩm bằng Python và FFmpeg. Dùng khi cần ghép hai khung, viết lời tiếng Việt hoặc xuất MP4 9:16.
---

# Phối đồ nam

Đọc [README.md](README.md) để cài và chạy. Các đường dẫn dưới đây tính từ thư mục chứa tệp này.

1. Ưu tiên tư liệu sản phẩm thật. Cho thấy cảnh đeo ngay trong ba giây đầu. Đối chiếu hình dáng, số chi tiết, kích thước, màu, khóa và độ dày giữa các góc. Ghi rõ nếu dùng minh họa. Không tự thêm thông tin về chất liệu, giá hay công dụng.
2. Tạo JSON UTF-8 cho dự án riêng theo [mẫu](examples/mau.json). Đặt đường dẫn tương đối với JSON. Khi thay ảnh, bỏ vùng cắt cũ. Có thể đặt ảnh sản phẩm bên trái và cảnh đeo bên phải. Chọn khung đầy đủ khi cần thấy cả bộ đồ.
3. Viết câu ngắn, tự nhiên, gắn với chi tiết nhìn thấy. Ưu tiên lời thu thật. Giữ cao độ và chỗ lấy hơi. Phần dựng chính bỏ tiếng gốc trong clip nên chọn tệp giọng riêng nếu cần giữ lời. Nhạc và giọng đều tùy chọn.
4. Dùng `python phoi.py du-an.json --preview 1 -o khung.png` để kiểm tra cảnh đầu, rồi `python phoi.py du-an.json -o ban-dung.mp4` với tên đầu ra mới. Kiểm tra bằng FFprobe, xem điểm cắt, dấu tiếng Việt và nghe phần lời khi có tiếng.
5. Trả video và JSON có thể sửa. Phân biệt tư liệu thật với bản minh họa. Nêu rõ nếu chỉ xem được ảnh bìa của clip tham khảo.
