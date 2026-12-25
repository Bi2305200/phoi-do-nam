"""fal / Kling 3.0. No API keys on disk. One explicit submission per shot."""

from cut import APP, CLIPS, run, probe
from pathlib import Path
import tempfile, time, json, uuid, re
import fal_client, httpx
from PIL import Image

I2V = "fal-ai/kling-video/v3/pro/image-to-video"
MOTION = "fal-ai/kling-video/v3/pro/motion-control"
SHOTS = [
    "The hanger is fixed. A light breeze moves the very bottom of the hanging shirt a few millimeters. Single steady shot, no people.",
    "He shifts his weight once to his back foot, keeps his left hand in his trouser pocket, breathes naturally and glances down. Camera on tripod, full body with feet visible.",
    "Close detail. The resting wrist rotates slightly, the silver cuff catches the daylight, the sleeve settles. Fingers stay relaxed. Tripod, no cuts.",
    "He turns his shoulders slightly toward the window and settles. His shoes stay planted. Arms rest loosely. Static full length shot.",
]
SUFFIX = " Silent natural documentary shot. Keep exact original pinstripe spacing, buttons, pocket, cuff and hem, realistic skin and fabric, constant light and background. No new objects or text."
NEGATIVE = "stripe swimming, extra fingers, plastic skin, extra limbs, floating feet, drifting seams, flicker, logos, text, changing face, jump cuts, artificial slow motion"


def still(i):
    return next((APP / "Anh").glob(f"{i:02d}-*.png"))


def payload(pic_url, prompt, vid_url=None):
    if vid_url:
        return MOTION, dict(
            image_url=pic_url,
            video_url=vid_url,
            character_orientation="video",
            keep_original_sound=False,
            prompt=prompt,
        )
    return I2V, dict(
        start_image_url=pic_url,
        prompt=prompt,
        duration="4",
        generate_audio=False,
        negative_prompt=NEGATIVE,
    )


def cost(motion):
    return 0.672 if motion else 0.448


def submit(key, picture, prompt, slot, reference, report=print):
    client = fal_client.SyncClient(key=key.strip(), default_timeout=90)
    CLIPS.mkdir(exist_ok=True)
    if not prompt.strip():
        raise ValueError("Hãy nhập mô tả chuyển động.")
    with tempfile.TemporaryDirectory(prefix="PhoiDo_") as td:
        img = Path(td) / "look.png"
        vid = Path(td) / "move.mp4"
        with Image.open(picture) as im:
            from PIL import ImageOps

            im = ImageOps.exif_transpose(im)
            if not 0.51 <= im.width / im.height <= 0.63 or min(im.size) < 360:
                raise ValueError("Chọn ảnh dọc gần 9:16, cạnh ngắn từ 360 px.")
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                picture,
                "-map_metadata",
                "-1",
                "-vf",
                "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
                "-frames:v",
                "1",
                img,
            ]
        )
        if reference:
            w, h, d = probe(reference)
            if min(w, h) < 340 or d < 4 or not 0.51 <= w / h <= 0.63:
                raise ValueError("Dùng clip dọc gần 9:16, ít nhất 4 giây, rộng từ 340 px.")
            run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    reference,
                    "-map",
                    "0:v:0",
                    "-an",
                    "-map_metadata",
                    "-1",
                    "-vf",
                    "fps=30,scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1",
                    "-frames:v",
                    "120",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-crf",
                    "16",
                    vid,
                ]
            )
            if abs(probe(vid)[2] - 4) > 0.01:
                raise ValueError("Không đọc đủ bốn giây chuyển động.")
        report("Đang tải tư liệu đã chọn lên fal…")
        purl = client.upload_file(img)
        vurl = client.upload_file(vid) if reference else None
        model, args = payload(purl, prompt, vurl)
        handle = client.submit(model, arguments=args)
        job = CLIPS / (time.strftime(f"{slot:02d}_%Y%m%d_%H%M%S_") + uuid.uuid4().hex[:5] + ".json")
        job.write_text(json.dumps(dict(model=model, id=handle.request_id)), encoding="utf8")
    return receive(key, job, report)


def receive(key, job, report=print):
    job = Path(job)
    info = json.loads(job.read_text(encoding="utf8"))
    if info.get("model") not in (I2V, MOTION) or not re.fullmatch(r"[\w-]+", info.get("id", "")):
        raise ValueError("Mã tác vụ không hợp lệ.")
    dest = job.with_suffix(".mp4")
    if dest.exists():
        return dest
    handle = fal_client.SyncClient(key=key.strip(), default_timeout=90).get_handle(
        info["model"], info["id"]
    )
    for i in range(240):
        status = handle.status()
        if isinstance(status, fal_client.Completed):
            break
        report("Kling đang xử lý. Có thể tải lại bằng tệp JSON.   " + str(5 * i) + " s")
        time.sleep(5)
    else:
        raise RuntimeError("Hết thời gian chờ. Hãy tải lại kết quả từ JSON, tránh gửi lần hai.")
    url = handle.get()["video"]["url"]
    if not url.startswith("https://"):
        raise ValueError("Kết quả không có địa chỉ HTTPS.")
    report("Đang tải phim đã tạo…")
    with tempfile.TemporaryDirectory(dir=CLIPS) as td:
        path = Path(td) / "ketqua.mp4"
        with httpx.stream("GET", url, timeout=120, follow_redirects=True) as response:
            response.raise_for_status()
            with path.open("wb") as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)
        if probe(path)[2] < 0.6:
            raise ValueError("Clip trả về quá ngắn.")
        path.rename(dest)
    return dest
