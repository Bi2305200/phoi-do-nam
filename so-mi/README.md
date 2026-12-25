# Sơ mi sọc · Xưởng video dọc

**[Tải ứng dụng Windows](https://github.com/Bi2305200/phoi-do-nam/releases/download/so-mi-v1.0.0/PhoiDoNam.exe)** · **[Tải dự án có tư liệu](https://github.com/Bi2305200/phoi-do-nam/releases/download/so-mi-v1.0.0/PhoiDo-Windows.zip)** · **[Xem video 9,1 giây](https://github.com/Bi2305200/phoi-do-nam/releases/download/so-mi-v1.0.0/SoMi.mp4)**

## Mở ứng dụng

Trên Windows x64, cài FFmpeg có FFprobe, libass và libx264. Nếu cần, chạy `winget install --id Gyan.FFmpeg -e` rồi mở lại cửa sổ dòng lệnh. Mở **PhoiDoNam.exe**. Bản này đóng gói Python, ảnh mẫu và phim minh họa. Tệp EXE chưa ký số.

- **Dựng theo mẫu** cho phép thay ảnh hoặc clip, sửa câu chữ và xuất video dọc.
- **Tự cắt clip** chọn cảnh dựa trên độ nét, độ sáng và chuyển động. Mốc cắt được lưu trong CSV. Tiếng gốc của đoạn phim bị bỏ khi dựng.
- **Tạo chuyển động** có tùy chọn Kling qua fal. Chỉ dùng khi bạn đồng ý gửi tư liệu, có khóa riêng và đã xem chi phí trên fal. Không có khóa đi kèm. Hai mục đầu chạy cục bộ.
- Mở thư mục thành phẩm trong ứng dụng để xem kết quả. Tệp EXE lưu dữ liệu trong `%USERPROFILE%\PhoiDoNam`.

## Dựng lại video sơ mi

Giải nén **PhoiDo-Windows.zip**. Gói này gồm mã và tư liệu cho cả ba thư mục. Bản sao Git chỉ chứa mã và văn bản. Tệp hình và âm thanh thuộc gói phát hành.

1. Cài Python 3.12 có Tk và FFmpeg. Mở thư mục `phim` rồi chạy `Dung-lai.cmd`. Chương trình ghi lại `SoMi.mp4`, bản sạch `SoMi-Sach.mp4` và phụ đề. Sao chép bản cần giữ trước khi chạy lại.
2. Sửa [DuAn.json](phim/DuAn.json) để đổi mốc cắt. `start` và `frames` là số khung hình bỏ qua và số khung hình giữ lại, tính theo nhịp xuất 20 hình mỗi giây.
3. Để ghép giọng đã thu, đặt `Loi-doc.wav` cạnh tệp JSON. Chương trình hạ nhạc và cắt lời ở cuối phim. Mẫu đi kèm có nhạc, tiếng quán cà phê và [phụ đề](phim/Loi-review.srt), không có giọng đọc.

Bản 720 × 1280 dùng sáu đoạn cắt từ năm clip AI. Một cảnh chia đôi giữa đầu và cuối phim để nối bước đi khi phát lặp. Khuôn mặt, bàn tay và sọc vải đôi khi thay đổi. Hình dùng để minh họa cách phối đồ.

## Tạo video từ ảnh bằng LTX

Phần này chạy riêng ngoài ứng dụng EXE. Mở PowerShell trong thư mục `ltx`. Cần Python 3.12, FFmpeg và kết nối Internet cho lượt cài. Tệp mô hình chiếm khoảng 6,65 GB, chưa tính thư viện và dữ liệu tạm.

```powershell
.\Cai-LTX.cmd
.\Tao-clip.cmd
```

Với NVIDIA RTX 3050, có thể chạy `Cai-LTX.cmd --gpu` để cài thêm cuBLAS và NVRTC. Mã GPU là bản thử nghiệm cho Windows, có đường chạy CPU dự phòng. [Trình tải](ltx/get.py) kiểm tra SHA-256 của từng mô hình. Mở [Chuyen-dong.txt](phim/Chuyen-dong.txt) để mô tả một động tác ngắn, rồi chọn ảnh dọc trong `Tao-clip.cmd`. Phim mới nằm trong `phim/Canh-moi`.

Nguồn mô hình gồm [LTX Video của Lightricks](https://huggingface.co/Lightricks/LTX-Video), [LTX 0.9.6 Distilled GGUF](https://huggingface.co/city96/LTX-Video-0.9.6-distilled-gguf) và [T5 XXL GGUF](https://huggingface.co/city96/t5-v1_1-xxl-encoder-gguf). Xem điều kiện sử dụng tại từng nguồn. Gói tải không chứa trọng số.

## Chạy từ mã nguồn

Trong gói đã giải nén, chạy `studio\MoStudio.cmd` để cài thư viện vào môi trường riêng. Dùng `studio\MoStudio.cmd --test` để kiểm tra giao diện. Tệp [HuongDan.txt](studio/HuongDan.txt) mô tả cách chọn clip và dùng fal. Để đóng gói lại bản EXE, chạy `studio\Dong-goi.cmd` với bộ tư liệu trong gói phát hành.
