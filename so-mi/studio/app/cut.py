"""Cắt trên proxy 10 hình/giây. Chỉ mã hóa lại một lần từ nguồn gốc."""

from pathlib import Path
import csv, json, math, os, shutil, subprocess as sp, tempfile, time
from dataclasses import dataclass
import cv2
import numpy as np
import sys
from scenedetect import AdaptiveDetector, detect

FROZEN = getattr(sys, "frozen", False)
APP = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[1]
DATA = Path.home() / "PhoiDoNam" if FROZEN else APP
CLIPS = DATA / "Clip"
EXPORT = DATA / "ThanhPham"
VIDEO = {".mp4", ".mov", ".mkv", ".m4v", ".webm", ".avi"}
FLAGS = getattr(sp, "CREATE_NO_WINDOW", 0)
cv2.setNumThreads(2)


def run(args, cwd=None):
    p = sp.run(
        [str(a) for a in args],
        cwd=cwd,
        stdin=sp.DEVNULL,
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        creationflags=FLAGS,
    )
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf8", "replace")[-750:] or "Không đọc được tệp.")
    return p.stdout


def probe(src):
    data = json.loads(
        run(["ffprobe", "-loglevel", "error", "-show_streams", "-show_format", "-of", "json", src])
    )
    v = next(
        (
            s
            for s in data["streams"]
            if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    if v is None:
        raise ValueError(f"Không có hình trong {Path(src).name}")
    w, h = int(v["width"]), int(v["height"])
    rot = next((d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d), 0)
    if rot % 180:
        w, h = h, w
    dur = float(v.get("duration") or data["format"].get("duration") or 0)
    return w, h, dur


@dataclass
class Cut:
    path: Path
    start: float
    end: float
    score: float
    sig: np.ndarray
    note: str = ""

    @property
    def seconds(self):
        return self.end - self.start


def proxy(src, folder):
    p = Path(folder) / "proxy.mp4"
    run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            src,
            "-map",
            "0:v:0",
            "-an",
            "-vf",
            "fps=10,scale=192:320:flags=area,setsar=1",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "15",
            p,
        ]
    )
    scenes = detect(
        str(p),
        AdaptiveDetector(adaptive_threshold=2.8, min_scene_len=5, min_content_val=14),
        start_in_scene=True,
    )
    frames = []
    cap = cv2.VideoCapture(str(p))
    prev = None
    while True:
        ok, img = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(g, (5, 5), 1.1)
        diff = 0.0 if prev is None else cv2.absdiff(gray, prev).mean()
        frames.append(
            (
                float(g.mean()),
                float(g.std()),
                float(cv2.Laplacian(g[32:-32, 16:-16], cv2.CV_32F).var()),
                float(diff),
                cv2.resize(img, (12, 20), interpolation=cv2.INTER_AREA),
            )
        )
        prev = gray
    cap.release()
    return [(a.frame_num, b.frame_num) for a, b in scenes] or [(0, len(frames))], frames


def analyze(src, folder, limit=3.2):
    src = Path(src)
    w, h, duration = probe(src)
    if duration < 0.6:
        return []
    scenes, frames = proxy(src, folder)
    if not frames:
        return []
    lum, contrast, sharp, delta = np.array([f[:4] for f in frames]).T
    usable = (lum > 9) & (lum < 247) & (contrast > 5)
    motion = (delta > 0.55) & (delta < 32) & usable
    out = []
    for a, b in scenes:
        b = min(len(frames), b)
        # Split even short interruptions. Never cross black frames.
        good = np.flatnonzero(usable[a:b]) + a
        for span in np.split(good, np.where(np.diff(good) > 1)[0] + 1):
            if len(span) < 6:
                continue
            lo, hi = int(span[0]), int(span[-1]) + 1
            active = np.flatnonzero(motion[lo + 1 : hi]) + lo + 1
            if len(active) >= 3:
                lo = max(lo, int(active[0]) - 1)
                hi = min(hi, int(active[-1]) + 2)
            if hi - lo < 6:
                continue
            if hi - lo >= 14:
                lo += 1
                hi -= 1
            n = min(int(round(limit * 10)), hi - lo)
            if len(active) < 3:
                n = min(14, n)
            focus = np.sqrt(sharp[lo:hi] / max(1, np.percentile(sharp[lo:hi], 75))).clip(0, 1.15)
            move = delta[lo:hi].copy()
            move[0] = 0
            quality = (
                0.52 * focus
                + 0.32 * np.clip(move / 2.5, 0, 1)
                + 0.16 * (move > 0.55)
                - 0.55 * np.clip((move - 15) / 15, 0, 1)
            )
            rolling = np.convolve(quality, np.ones(n) / n, "valid")
            begin = int(np.argmax(rolling))
            i = lo + begin
            j = i + n
            sig = np.stack([frames[k][4] for k in (i + n // 4, i + n // 2, i + 3 * n // 4)]).astype(
                np.float32
            )
            out.append(
                Cut(
                    src,
                    round(i / 10, 2),
                    min(duration, round(j / 10, 2)),
                    float(rolling[begin]),
                    sig,
                    "ít chuyển động" if len(active) < 3 else "",
                )
            )
    return out


def choose(cuts, target):
    keep = []
    for c in cuts:
        if c.seconds < 0.55:
            continue
        if any(np.mean(np.abs(c.sig - k.sig)) < 3.2 for k in keep):
            continue
        keep.append(c)
    # Keep the original ordering. Drop low-quality takes first if very crowded.
    while len(keep) > 1 and sum(min(c.seconds, 1.25) for c in keep) > target:
        loser = min(range(len(keep)), key=lambda i: keep[i].score + 0.08 * keep[i].seconds)
        keep.pop(loser)
    if not keep:
        raise ValueError("Chưa thấy cảnh đủ sáng và dài trên 0,6 giây. Hãy thử clip khác.")
    # Water filling without slowing or padding short clips.
    total = sum(c.seconds for c in keep)
    if total > target:
        left = target
        counts = {}
        for j, c in enumerate(sorted(keep, key=lambda q: q.seconds)):
            length = min(c.seconds, left / (len(keep) - j))
            left -= length
            counts[id(c)] = length
        for c in keep:
            length = counts[id(c)]
            c.start += (c.seconds - length) / 2
            c.end = c.start + length
    return keep


def export(cuts, out, music=None):
    out = Path(out)
    args = ["ffmpeg", "-v", "error", "-n", "-filter_complex_threads", "3"]
    graph = []
    bars = []
    total = 0
    rows = []
    for i, c in enumerate(cuts):
        nf = round(c.seconds * 30 + total) - round(total)
        start = round(total)
        total += c.seconds * 30
        w, h, dur = probe(c.path)
        args += ["-ss", f"{c.start:.5f}", "-t", f"{c.seconds + 0.10:.5f}", "-i", c.path]
        pre = f"[{i}:v:0]setpts=PTS-STARTPTS,fps=30,tpad=stop_mode=clone:stop_duration=0.12,trim=end_frame={nf},setpts=PTS-STARTPTS,setsar=1,format=yuv420p"
        if 0.51 <= w / h <= 0.63:
            pre += ",scale=1080:1920:force_original_aspect_ratio=increase:force_divisible_by=2:flags=lanczos,crop=1080:1920"
        else:
            pre += f",split=2[fg{i}][bg{i}];[bg{i}]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=sigma=18,eq=brightness=-0.13,scale=1080:1920[b{i}];[fg{i}]scale=1080:1920:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos[f{i}];[b{i}][f{i}]overlay=(W-w)/2:(H-h)/2:shortest=1"
        graph.append(pre + f",setsar=1,settb=AVTB[v{i}]")
        bars.append(f"[v{i}]")
        rows.append(
            (
                c.path.name,
                round(c.start, 3),
                round(c.end, 3),
                round(start / 30, 3),
                round((start + nf) / 30, 3),
                c.note,
            )
        )
    graph.append("".join(bars) + f"concat=n={len(bars)}:v=1:a=0[cut]")
    if music:
        args += ["-i", music]
    args += [
        "-filter_complex",
        ";".join(graph),
        "-map",
        "[cut]",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        "-crf",
        "16",
        "-preset",
        "fast",
    ]
    if music:
        args += [
            "-map",
            f"{len(cuts)}:a:0",
            "-af",
            f"apad,atrim=end={round(total) / 30:.5f},afade=t=out:st={max(0, round(total) / 30 - 0.3):.5f}:d=0.3",
            "-ar",
            "48000",
            "-b:a",
            "224k",
            "-c:a",
            "aac",
        ]
    else:
        args += ["-an"]
    args += ["-movflags", "+faststart", out]
    run(args)
    w, h, duration = probe(out)
    if (w, h) != (1080, 1920) or abs(duration - round(total) / 30) > 0.13:
        raise RuntimeError("Kiểm tra lại độ dài hoặc kích thước tệp xuất.")
    with out.with_suffix(".csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ("Clip gốc", "Bắt đầu gốc (s)", "Kết thúc gốc (s)", "Vào phim (s)", "Ra phim (s)", "Lưu ý")
        )
        writer.writerows(rows)
    return out


def edit(files, target=15, music=None, report=print, output=None):
    EXPORT.mkdir(exist_ok=True)
    cuts = []
    with tempfile.TemporaryDirectory(prefix="PhoiDo_") as tmp:
        for i, src in enumerate(files):
            report(f"Đọc {i + 1}/{len(files)}   ·   {Path(src).name}")
            cuts += analyze(src, tmp)
    selected = choose(cuts, target)
    report(f"Giữ {len(selected)}/{len(cuts)} đoạn hợp lệ. Đang xuất 1080 × 1920…")
    return export(selected, output or EXPORT / time.strftime("PhoiDo_%Y%m%d_%H%M%S.mp4"), music)
