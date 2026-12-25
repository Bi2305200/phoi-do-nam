"""Two columns above a lower third. Human motion must come from real input clips."""

from cut import APP, EXPORT, run, probe, analyze
from cloud import still
from pathlib import Path
import tempfile, time, textwrap

CAPTIONS = [
    "Cùng một chiếc sơ mi sọc, mặc thế nào để đi cà phê rồi đi làm?",
    "Đi cà phê, mình khoác ngoài áo thun trắng. Quần kaki be làm bộ đồ sáng hơn.",
    "Xắn tay áo hai nếp cho gọn. Một chiếc vòng bạc mảnh là đủ.",
    "Đi làm, mình cài cúc, sơ vin với quần tây xám và thêm thắt lưng đen.",
    "Bạn thích khoác ngoài hay sơ vin hơn?",
]


def ass_time(f):
    n = round(f * 100 / 30)
    return "0:00:%02d.%02d" % (n // 100, n % 100)


def make(replacements, music, report=print, output=None, copy=None):
    EXPORT.mkdir(exist_ok=True)
    out = Path(output).resolve() if output else EXPORT / time.strftime("ChiaDoi_%Y%m%d_%H%M%S.mp4")
    lines = (APP / "app/chu.ass").read_text(encoding="utf-8-sig").split("Dialogue:")[0]

    def add(a, b, text, z=1):
        nonlocal lines
        lines += (
            "Dialogue: "
            + str(z)
            + ","
            + ass_time(a)
            + ","
            + ass_time(b)
            + ",Basic,,0,0,0,,"
            + text
            + "\n"
        )

    add(0, 510, r"{\pos(65,1335)\1c&HE8F1FD&\p1}m 0 0 l 4 0 4 208 0 208", 0)
    marks = [0, 96, 208, 309, 420, 510]
    for i, (a, b) in enumerate(zip(marks, marks[1:])):
        words = (copy or {}).get(CAPTIONS[i], CAPTIONS[i])
        words = " ".join(words.replace("\\", "").replace("{", "").replace("}", "").split())
        wrapped = textwrap.wrap(words, 32)
        if len(wrapped) > 1:
            possible = [textwrap.wrap(words, w) for w in range(16, 33)]
            wrapped = min(
                (r for r in possible if len(r) == len(wrapped)),
                key=lambda r: max(map(len, r)) - min(map(len, r)),
            )
        if len(wrapped) > 4:
            raise ValueError(f"Rút ngắn đoạn chữ thứ {i + 1} xuống khoảng 100 ký tự.")
        for j, line in enumerate(wrapped):
            y = 1324 + 58 * j
            add(
                a + j * 2,
                b,
                rf"{{\move(99,{y + 14},99,{y},0,125)\fad(100,0)\fnSegoe UI\fs53\b1}}" + line,
            )
        for n in range(5):
            x = 97 + n * 58
            col = "E8F1FD" if n == i else "584DB3"
            add(a, b, rf"{{\pos({x},1584)\1c&H{col}&\p1}}m 0 0 l 44 0 44 5 0 5")
    with tempfile.TemporaryDirectory(prefix="PhoiDo_") as folder:
        tmp = Path(folder)
        (tmp / "titres.ass").write_text(lines, encoding="utf-8-sig")
        args = ["ffmpeg", "-v", "error", "-n", "-filter_complex_threads", "3"]
        vids = {}
        for i in range(1, 5):
            src = Path(replacements.get(i) or still(i)).resolve()
            if src.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                args += ["-framerate", "30", "-i", src]
            else:
                report(f"Chọn chuyển động trong cảnh {i}…")
                takes = analyze(src, tmp, limit=4.1)
                if not takes:
                    raise ValueError("Không đọc được cảnh trong " + src.name)
                take = max(takes, key=lambda c: c.score + min(3.5, c.seconds) * 0.4)
                vids[i] = take.seconds
                args += ["-ss", str(take.start), "-t", str(take.seconds), "-i", src]
        graph = []
        labels = []

        # Fit the hanging product, then show a closer detail. Keep bodies undistorted.
        def part(i, dur, scale, y=0.5, freeze=False):
            idx = "a" + str(len(graph))
            if i in vids:
                pre = "setpts=PTS-STARTPTS,fps=30,"
                if freeze:
                    pre += "trim=end_frame=1,"
                ext = f"tpad=stop_mode=clone:stop_duration=5,trim=end_frame={dur}"
            else:
                pre = ""
                ext = f"loop=loop={dur - 1}:size=1:start=0"
            graph.append(
                f"[{i - 1}:v]{pre}scale={scale}:{round(scale * 8 / 9) * 2}:force_original_aspect_ratio=increase:flags=lanczos,crop=538:1276:(iw-ow)*0.50:(ih-oh)*{y},setsar=1,format=yuv420p,{ext},setpts=N/(30*TB)[{idx}]"
            )
            return "[" + idx + "]"

        for j, (right, detail, zoom) in enumerate(
            [(2, 744, 732), (2, 915, 824), (3, 1130, 782), (4, 804, 742), (4, 758, 740)]
        ):
            dur = marks[j + 1] - marks[j]
            left = 1 if j < 4 else 2
            x = part(left, dur, detail, 0.40, j > 0)
            y = part(right, dur, zoom, 0.35 if j != 2 else 0.5, j in [0, 4])
            graph.append(
                f"{x}{y}hstack=2,pad=1080:1920:2:0:color=0x781425,drawbox=x=537:y=0:w=6:h=1276:color=0xfdf1e8:t=fill,drawbox=x=0:y=1275:w=1080:h=6:color=0xfdf1e8:t=fill[s{j}]"
            )
            labels.append(f"[s{j}]")
        graph.append("".join(labels) + "concat=n=5:v=1:a=0,ass=titres.ass,format=yuv420p[v]")
        (tmp / "edit.txt").write_text(";\n".join(graph), encoding="utf8")
        if music:
            args += ["-i", Path(music).resolve()]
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
                "4:a:0",
                "-af",
                "apad,atrim=end=17,afade=t=out:st=16.77:d=0.23",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-b:a",
                "256k",
            ]
        else:
            args += ["-an"]
        report("Đang ghép hai cột và chữ giới thiệu…")
        run(args + ["-movflags", "+faststart", out], cwd=tmp)
        if abs(probe(out)[2] - 17) > 0.08:
            raise RuntimeError("Cần kiểm tra độ dài tệp xuất.")
        return out
