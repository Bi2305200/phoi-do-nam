"""Template 9:16. Four independent takes + optional custom photos and copy."""

from cut import APP, EXPORT, run, probe, analyze
from cloud import still
from pathlib import Path
import time, tempfile, shutil


def make(replacements, music, report=print, output=None, copy=None):
    EXPORT.mkdir(exist_ok=True)
    out = Path(output).resolve() if output else EXPORT / time.strftime("SoMi_%Y%m%d_%H%M%S.mp4")
    if music:
        music = Path(music).resolve()
    frames = {1: 63, 2: 64, 3: 64, 4: 64}
    with tempfile.TemporaryDirectory(prefix="PhoiDo_") as folder:
        tmp = Path(folder)
        raw = (APP / "app/chu.ass").read_text(encoding="utf-8-sig")
        for old, new in (copy or {}).items():
            safe = str(new).replace("{", "").replace("}", "").replace("\\", "").replace("\n", " ")
            raw = raw.replace("}" + old + "\n", "}" + safe + "\n")
        (tmp / "chu.ass").write_text(raw, encoding="utf-8-sig")
        args = ["ffmpeg", "-v", "error", "-n", "-filter_complex_threads", "3"]
        stills = {}
        motion = {}
        for i in range(1, 5):
            src = Path(replacements.get(i) or still(i)).resolve()
            if Path(src).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                stills[i] = src
                continue
            report(f"Đang chọn đoạn dùng được cho cảnh {i}…")
            n = frames[i] / 30
            take = analyze(src, tmp, limit=2.4)
            viable = [c for c in take if c.seconds >= n - 0.04]
            if not viable:
                raise ValueError(
                    f"Cảnh {i} cần trên 2,2 giây liên tục có chuyển động. Chọn video khác hoặc dùng ảnh."
                )
            best = max(viable, key=lambda c: c.score)
            t = max(0, best.start + (best.seconds - n) / 2)
            stills[i] = tmp / f"{i}.png"
            run(
                ["ffmpeg", "-v", "error", "-ss", str(t + n / 2), "-i", src, "-frames:v", "1", stills[i]]
            )
            motion[i] = (src, t)
        for i in range(1, 5):
            args += ["-framerate", "30", "-i", stills[i]]
        indexes = {}
        for i, (src, t) in motion.items():
            indexes[i] = 4 + len(indexes)
            args += ["-ss", str(t), "-t", "2.32", "-i", src]
        if music:
            args += ["-i", music]
        graph = []
        labels = []

        def shot(pic, frames, scale=1080, x=0.5, y=0.5, fx="", width=1080, height=1920):
            i = len(graph)
            graph.append(
                f"[{pic - 1}:v]scale={scale}:{round(scale * 8 / 9) * 2}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height}:(iw-ow)*{x}:(ih-oh)*{y},setsar=1,format=yuv420p,loop=loop={frames - 1}:size=1:start=0,setpts=N/(30*TB)"
                + fx
                + f"[p{i}]"
            )
            return f"[p{i}]"

        def split(a, b, n, y, sc1, sc2, ht=1270):
            name = f"s{len(labels)}"
            x = shot(a, n, sc1, 0.5, y, width=538, height=ht)
            z = shot(b, n, sc2, 0.5, y, width=538, height=ht)
            graph.append(
                f"{x}{z}hstack=2,pad=1080:1920:2:0:color=0xfdf1e8,drawbox=x=537:y=0:w=6:h={ht}:color=0xfdf1e8:t=fill[{name}]"
            )
            labels.append(f"[{name}]")

        def main(i, *cuts):
            fx = ",eq=brightness=-0.10" if i == 1 else ""
            if i in indexes:
                graph.append(
                    f"[{indexes[i]}:v]setpts=PTS-STARTPTS,fps=30,tpad=stop_mode=clone:stop_duration=0.10,trim=end_frame={frames[i]},setpts=N/(30*TB),scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,format=yuv420p{fx}[m{i}]"
                )
                labels.append(f"[m{i}]")
            else:
                for c in cuts:
                    labels.append(shot(i, *c, fx=fx))

        main(1, (31, 1230, 0.5, 0.47), (16, 1860, 0.48, 0.34), (16, 2390, 0.54, 0.34))
        split(1, 2, 65, 0.48, 744, 730)
        main(2, (40,), (24, 1540, 0.52, 0.15))
        main(3, (41, 1188, 0.5, 0.48), (23, 1760, 0.56, 0.54))
        split(1, 4, 65, 0.43, 744, 724)
        main(4, (32, 1920, 0.5, 0.63), (32,))
        split(2, 4, 65, 0.44, 794, 794, 1406)
        graph.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0,ass=chu.ass,format=yuv420p[v]")
        (tmp / "edit.txt").write_text(";\n".join(graph), encoding="utf8")
        args += [
            "-/filter_complex",
            "edit.txt",
            "-map",
            "[v]",
            "-vcodec",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "16",
            "-r",
            "30",
        ]
        if music:
            args += [
                "-map",
                f"{4 + len(motion)}:a:0",
                "-af",
                "apad,atrim=end=15,afade=t=out:st=14.83:d=0.17",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-b:a",
                "256k",
            ]
        else:
            args += ["-an"]
        report("Đang dựng hai cách phối và ghép chữ…")
        run(args + ["-movflags", "+faststart", out], cwd=tmp)
        if abs(probe(out)[2] - 15) > 0.08:
            raise RuntimeError("Clip xuất chưa đủ 15 giây. Kiểm tra lại tư liệu.")
        return out
