# Phối Đồ Nam

**[Tải ứng dụng Windows](https://github.com/Bi2305200/phoi-do-nam/releases/download/so-mi-v1.0.0/PhoiDoNam.exe)** · **[Dự án kèm tư liệu](https://github.com/Bi2305200/phoi-do-nam/releases/download/so-mi-v1.0.0/PhoiDo-Windows.zip)** · **[Video mẫu](https://github.com/Bi2305200/phoi-do-nam/releases/download/so-mi-v1.0.0/SoMi.mp4)**

## Sơ mi sọc và LTX Video

[Bản mới trong thư mục so-mi](so-mi) có trình tự cắt clip, hai mẫu dựng dọc và công cụ tạo chuyển động từ ảnh bằng LTX. Bản EXE chạy trên Windows x64 và cần FFmpeg cùng FFprobe trong PATH. Phần LTX chạy riêng. Xem [hướng dẫn cài và dựng lại](so-mi/README.md).

## Trình dựng hai khung và các thử nghiệm trước

Công cụ dựng video dọc 9:16 trên Windows bằng Python, Tkinter và FFmpeg. Ghép ảnh hoặc clip sản phẩm với cảnh đeo, thêm chữ tiếng Việt, căn thời lượng và trộn giọng đọc với nhạc nền. Ứng dụng chính xuất MP4 H.264 ở 1080 × 1920, 30 fps. Phần thử nghiệm 3D và VieNeu-TTS chạy riêng ở 60 fps khi dựng video.

**[Đọc nhật ký 5 bản dựng và kế hoạch sửa 10 giây đầu](docs/nhat-ky.txt)** · [Cách dựng bản 3D và thử giọng](docs/thu-nghiem.md)

Repo chỉ chứa mã nguồn và văn bản. Ảnh, video, giọng đọc, nhạc, trọng số mô hình và bản cài đặt được giữ ngoài Git. Có thể kiểm tra ứng dụng bằng bảng màu của FFmpeg mà không cần tài khoản hay khóa API.

## Đã thử gì và cần sửa ở đâu?

| Lần thử | Kết quả | Điểm cần sửa | Tệp liên quan |
| --- | --- | --- | --- |
| 1 · Hai bản 17 giây | Ảnh đôi, dải chữ đỏ và nhạc | Chuyển động chỉ là phóng ảnh. Thử thay bằng cảnh đeo thật ngay từ đầu. | [phoi.py](phoi.py), [hai mẫu JSON](examples) |
| 2 · Hai bản 13,13 giây | Vòng 3D xoay, giọng nam AI, bản toàn màn hình và bản hai khung | Chữ “khoan” bị gằn. Cổ tay cứng và kim loại quá bóng. | [Lời](studio3d/loi-doc.srt), [chuyển động](studio3d/jewel.py), [vật liệu](studio3d/metal.frag) |
| 3 · Một bản 11,25 giây | Thử 8 giọng VieNeu-TTS, chọn Xuân Vĩnh, giảm nhạc, ghép ảnh với cảnh 3D | Câu đầu vẫn nghe như đọc kịch bản. Cảm giác giả còn rõ khi chuyển cảnh. | [Giọng và lời](vieneu/cast.py), [phụ đề](vieneu/loi.srt), [nhịp dựng](vieneu/dung.py) |

**Ưu tiên cho lần sửa tới** là quay chiếc vòng thật trên tay với sơ mi trắng, thu một câu nói tự nhiên rồi so sánh riêng 3 giây đầu khi bật và tắt tiếng. Đây là đề xuất chưa quay. Nguồn tham khảo là [video của @phodonam](https://www.tiktok.com/@phodonam/video/7706813835167943954). Chỉ xem được phần xem trước nên chưa đối chiếu trực tiếp giọng và chuyển động gốc.

## Chạy trên Windows

Cần Python 3.12 có Tkinter và FFmpeg có `libx264`, `ffprobe` trên PATH. Nếu thiếu FFmpeg, chạy `winget install --id Gyan.FFmpeg -e` rồi mở lại PowerShell.

```powershell
git clone https://github.com/Bi2305200/phoi-do-nam.git
Set-Location phoi-do-nam
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py demo.py
& $py phoi.py
```

`demo.py` tạo bảng màu và hai dự án mẫu trong `Mau/`, bỏ qua tệp đã có. Nếu bỏ qua bước này, ứng dụng mở dự án trống. Có thể đặt ảnh nền tùy chọn `nen.png` cạnh `phoi.py`.

1. Chọn **Tạo mới**, đặt clip sản phẩm ở **Ảnh trái / clip**. Thêm cảnh đeo ở **Ảnh phải / clip** để chia đôi hình.
2. Nhập số giây và lời. **Giữ trọn ảnh** đặt ảnh trên nền mờ. **Ẩn dải chữ** mở rộng hình ra toàn khung.
3. Chọn tệp **Giọng đọc** và **Nhạc nền** nếu cần. Ứng dụng bỏ tiếng gốc của clip. Muốn dùng lời đã quay, tách tiếng trước bằng `ffmpeg -i quay.mp4 -vn -ar 48000 giong.wav` và chọn tệp đó.
4. Chọn **Xem khung** → **Lưu bản mới** → **Xuất MP4**. JSON lưu đường dẫn tới tư liệu, hãy giữ các tệp cùng dự án.

## Chạy từ dòng lệnh

Dùng biến `$py` ở trên. Chọn tên đầu ra mới mỗi lần xuất.

```powershell
& $py phoi.py Mau/mau.json --preview 1 -o khung.png
& $py phoi.py Mau/mau.json -o demo.mp4
& $py -m unittest discover -s tests -v
& $py phoi.py --smoke
```

Ví dụ dự án khi đã có ảnh và clip trong cùng thư mục với JSON

```json
{
  "scenes": [
    {"left": "vong.jpg", "right": "deo.mp4", "seconds": 3, "text": "Đeo với sơ mi trắng, có điệu quá không?"},
    {"left": "deo.mp4", "seconds": 2.5, "full": true}
  ],
  "music": "",
  "voice": "",
  "level": 0.3
}
```

- `left` bắt buộc, `right` tùy chọn. `seconds` từ 0,3 đến 300. `full` ẩn cả dải chữ. `fit` giữ trọn hình. `motion: false` tắt zoom ảnh tĩnh.
- `left_rect` và `right_rect` là vùng cắt theo pixel gốc `[x, y, rộng, cao]`. Khi thay ảnh thủ công trong JSON, bỏ vùng cắt cũ hoặc tính lại.
- `level` là âm lượng nhạc từ 0 đến 1. Hình clip và nhạc ngắn sẽ lặp. Giọng đọc chạy một lần từ đầu và dừng ở cuối video.

## Sửa và đóng gói

- [SKILL.md](SKILL.md) mô tả cách dùng dự án trong Codex. [Prompts.txt](examples/Prompts.txt) lưu mô tả ảnh minh họa của bản đầu.
- Tạo bản Windows bằng `& $py -m pip install pyinstaller` rồi `& $py -m PyInstaller --onefile --windowed --name PhoiDoNam phoi.py`. Máy chạy file EXE vẫn cần FFmpeg. Đặt thư mục `Mau` cạnh EXE nếu muốn mở dự án mẫu.
- Khi [báo lỗi](https://github.com/Bi2305200/phoi-do-nam/issues), ghi tên bản dựng, mốc giây, điều bạn thấy hoặc nghe và thay đổi mong muốn. Tránh đưa đường dẫn cá nhân hoặc thông tin đăng nhập vào báo lỗi.
