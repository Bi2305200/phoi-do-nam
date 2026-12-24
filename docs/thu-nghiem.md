# Hai nhánh thử nghiệm

Các lệnh PowerShell dưới đây chạy từ thư mục gốc sau khi cài theo [README](../README.md). Cần FFmpeg có bộ lọc `ass` và `subtitles`. Các script thử nghiệm dùng tên đầu ra cố định và có thể ghi đè bản xuất cũ. Lưu riêng bản muốn giữ.

## Dựng vòng 3D

Cần OpenGL 3.3 hỗ trợ khử răng cưa 4 mẫu. [jewel.py](../studio3d/jewel.py) dựng vòng hở, cánh hoa, nhụy, nụ và cổ tay. Sửa `jewelry()` để đổi hình học, `stage_main()` để đổi góc quay và [metal.frag](../studio3d/metal.frag) để chỉnh ánh sáng phản chiếu.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r studio3d/requirements.txt
& $py studio3d/jewel.py test 288 0.35 2.6
```

Xem `studio3d/test0.png` và `test1.png`. Khi thiếu `arm.png`, cổ tay dùng bề mặt xám để kiểm tra mô hình. Khi thiếu `nen.png`, bản hai khung dùng nền đỏ trơn. Mô tả hai ảnh ban đầu nằm ở [Prompts.txt](../studio3d/Prompts.txt).

Dựng đủ ba góc, sau đó ghép chữ và xuất hai video dài khoảng 13,13 giây

```powershell
$oldAngle = $env:ANGLE
try {
    $env:ANGLE = "main"
    & $py studio3d/jewel.py reel.mp4 1440 60 13.133333
    $env:ANGLE = "left"
    & $py studio3d/jewel.py left.mp4 900 60 13.133333
    $env:ANGLE = "right"
    & $py studio3d/jewel.py right.mp4 900 60 13.133333
} finally {
    $env:ANGLE = $oldAngle
}
& $py studio3d/edit.py preview
& $py studio3d/edit.py
```

Các tệp nằm trong `studio3d/`. Sửa chữ tại [studio.ass](../studio3d/studio.ass) và [do.ass](../studio3d/do.ass). Tùy chọn `styles` khôi phục phụ đề mặc định và ghi đè bản sửa. Bỏ âm thanh hoặc đặt tệp phối riêng `treated_mix.wav` tại giây 0. Kết quả là `Vong-hoa-3D.mp4` và `Hai-khung.mp4`.

[sound.py](../studio3d/sound.py) cắt bản thu `talk.wav` và nhạc `night.wav` theo mốc cố định của lần thử cũ. [clarify.py](../studio3d/clarify.py) dùng `praat-parselmouth` để chỉnh cao độ của `voice.wav` rồi ghép với `music.wav`. Các mốc này chỉ phù hợp với tệp gốc. Với giọng mới, nên tự căn lại theo lời hoặc dùng thẳng bản phối đã chuẩn bị.

## Thử giọng VieNeu-TTS

[cast.py](../vieneu/cast.py) chứa 8 giọng thử và 10 câu mở đầu. Chạy không đối số để liệt kê, chưa tải mô hình. Dùng môi trường riêng nếu cần tổng hợp lời. Lần chạy đầu có thể tải mô hình từ nhà cung cấp.

```powershell
python vieneu/cast.py
python -m venv .venv-tts
$tts = ".\.venv-tts\Scripts\python.exe"
& $tts -m pip install -r vieneu/requirements.txt
& $tts vieneu/cast.py 370
```

Mã `370` dùng giọng số 3, câu số 7 và lần thử số 0. Tệp ra là `vieneu/370.wav`. Đây là mẫu để so sánh. Bản thu thô chưa được cắt khoảng nghỉ, ghép nhạc hay căn lại phụ đề.

## Dựng lại bản 11,25 giây

Đặt tư liệu trong `vieneu/`. File [loi.srt](../vieneu/loi.srt) chứa lời 6,7 giây đầu. Đổi thời gian cho khớp giọng mới.

| Tệp cần có | Nội dung |
| --- | --- |
| `canh-dong.mp4` | Cảnh mở đầu từ 134 khung trở lên ở 60 fps, tối thiểu 674 × 1600 |
| `xoay.mp4` | Cảnh vòng xoay từ 76 khung trở lên ở 60 fps, dọc 9:16 |
| `so-mi.png`, `ca-phe.png`, `vong.png` | Ảnh dọc, xem [mô tả](../vieneu/Prompts.txt) |
| `nen.png` | Nền ngang cho dải phụ đề |
| `mix.wav` | Bản phối riêng dài 11,25 giây |

```powershell
python vieneu/dung.py preview
python vieneu/dung.py
```

Đầu ra nằm trong `vieneu/`, gồm `Kiem-tra.png` và `Vong-hoa-Xuan-Vinh.mp4`. Tên tệp kết quả giữ theo lần thử ban đầu. Repo không chứa tư liệu gốc nên kết quả sẽ phụ thuộc vào hình và âm thanh thay thế.
