# coding: utf-8
"""Dựng lại video sản phẩm từ các đoạn phim dọc và mốc cắt đã chọn."""

import subprocess as sp, json, os, sys
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
cfg = json.loads(Path("DuAn.json").read_text("utf-8-sig"))
fps = cfg["fps"]


def timecode(f, ass=False):
    ms = round(f * 1000 / fps)
    if ass:
        return f"0:{ms // 60000:02d}:{ms // 1000 % 60:02d}.{ms % 1000 // 10:02d}"
    return f"00:{ms // 60000:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


total = sum(item["frames"] for item in cfg["shots"])
length = total / fps
srt = []
ass = [
    """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
WrapStyle: 2

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Talk,Segoe UI,74,&H00FAFBFF,&H00FFFFFF,&H360E0B08,&H820A0705,-1,0,0,0,100,100,0,0,1,4,3,5,0,0,0,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"""
]
for i, row in enumerate(cfg["captions"]):
    f, lines, emphasis = row
    end = cfg["captions"][i + 1][0] if i + 1 < len(cfg["captions"]) else total
    srt += ["%d\n%s --> %s\n%s\n" % (i + 1, timecode(f), timecode(end), lines)]
    caption = lines.replace("\n", r"\N")
    if emphasis:
        caption = caption.replace(emphasis, r"{\c&H8DE3FF&}" + emphasis + r"{\c&HFAFBFF&}")
    effects = r"{\an5\pos(506,1305)\blur0.62\bord4.3\shad2.6\fad(40,0)}"
    ass += [
        "Dialogue: 0,%s,%s,Talk,,0,0,0,,%s%s"
        % (timecode(f, True), timecode(end, True), effects, caption)
    ]
Path("Loi-review.srt").write_text("\n".join(srt), encoding="utf-8-sig")
Path("Chu.ass").write_text("\n".join(ass) + "\n", encoding="utf-8-sig")
ff = ["ffmpeg", "-y", "-nostdin", "-hide_banner", "-loglevel", "error"]
filters = []
inps = []
for i, item in enumerate(cfg["shots"]):
    file = item["file"]
    start = item["start"]
    end = start + item["frames"]
    n = int(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames",
                "-of",
                "csv=p=0",
                file,
            ]
        )
    )
    assert end <= n and 0 <= start < end, (file, start, end, n)
    inps += ["-i", file]
    framing = item.get("crop", "")
    if framing:
        framing += ","
    filters.append(
        f"[{i}:v]trim=start_frame={start}:end_frame={end},setpts=N/({fps}*TB),{framing}scale=720:1280:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709,crop=720:1280,setsar=1,fps={fps},format=yuv420p[v{i}]"
    )
n = len(cfg["shots"])
filters += [
    "".join(f"[v{i}]" for i in range(n))
    + f"concat=n={n}:v=1:a=0,eq=contrast=1.015:saturation=0.965:brightness=-0.006,unsharp=5:5:0.40:3:3:0,noise=c0s=3:c0f=t+u,split=2[raw][sub]",
    "[sub]ass=Chu.ass[txt]",
]
voice = Path("Loi-doc.wav")
inps += ["-i", "Nhac.wav", "-i", "Quan.wav"]
vbg = -5.5 if voice.is_file() else 3.4
filters += [
    f"[{n}:a]atrim=duration={length},asetpts=PTS-STARTPTS,volume={vbg}dB,afade=t=out:st={length - 0.45}:d=0.45[m]",
    f"[{n + 1}:a]atrim=duration={length},asetpts=PTS-STARTPTS,highpass=f=90,volume=27dB,afade=t=out:st={length - 0.28}:d=0.28[room]",
]
mix = "[m][room]"
if voice.is_file():
    inps += ["-i", str(voice)]
    filters.append(
        f"[{n + 2}:a]aresample=48000,apad=whole_dur={length},atrim=duration={length},asetpts=PTS-STARTPTS,volume=0dB[speech]"
    )
    mix += "[speech]"
filters += [
    mix
    + f"amix=inputs={3 if voice.is_file() else 2}:duration=first:normalize=0,alimiter=limit=0.93:latency=1[a]"
]
outopts = [
    "-c:v",
    "libx264",
    "-preset",
    "fast",
    "-crf",
    "15",
    "-threads:v",
    "4",
    "-pix_fmt",
    "yuv420p",
    "-colorspace",
    "bt709",
    "-color_primaries",
    "bt709",
    "-color_trc",
    "bt709",
    "-movflags",
    "+faststart",
]
sp.run(
    ff
    + inps
    + [
        "-filter_complex_threads",
        "3",
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[txt]",
        "-map",
        "[a]",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
    ]
    + outopts
    + ["SoMi.mp4", "-map", "[raw]", "-an"]
    + outopts
    + ["SoMi-Sach.mp4"],
    check=True,
)
print(f"OK  {total} frames  {length:.2f} s")
