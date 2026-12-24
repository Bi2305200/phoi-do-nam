from pathlib import Path
import os, subprocess as sp, sys

os.chdir(Path(__file__).resolve().parent)


def run(*args):
    sp.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-filter_complex_threads",
            "3",
            *args,
        ],
        check=True,
    )


def sequence():
    # Each still is sampled once at high resolution, then reframed on the timeline.
    def cam(src, dst, n, z1, z2, x, y, width=1080, height=1920):
        rate = f"(on/{n - 1})"
        z = f"({z1}+({z2 - z1})*{rate}*(1.35-.35*{rate}))"
        return (
            f"[{src}:v]scale={width * 4}:{height * 4}:force_original_aspect_ratio=increase:flags=lanczos,crop={width * 4}:{height * 4},setsar=1,format=yuv444p,"
            + f"zoompan=z='{z}':x='(iw-iw/zoom)*{x}':y='(ih-ih/zoom)*{y}':d={n}:s={width}x{height}:fps=60,setsar=1,format=yuv420p,settb=1/60,setpts=N[{dst}]"
        )

    a = [
        "[0:v]trim=end_frame=134,crop=674:1600,scale=540:1280:flags=lanczos,setsar=1,format=yuv420p,settb=1/60,setpts=N[left]",
        cam(1, "right", 134, 1.16, 1.025, 0.38, 0.444, 540, 1280),
        "[left][right]hstack=shortest=1[first]",
        cam(2, "coffee", 119, 1.57, 1.19, 0.458, 0.528, 1080, 1280),
        cam(3, "shirt", 150, 1.04, 1.25, 0.46, 0.45, 1080, 1280),
        "[first][coffee][shirt]concat=n=3:v=1:a=0,setsar=1,fps=60[top]",
        "[4:v]scale=1080:640:force_original_aspect_ratio=increase,crop=1080:640,setsar=1,format=yuv420p,drawbox=w=iw:h=ih:color=0x810600@0.64:t=fill,drawbox=w=iw:h=6:color=0xffefd8:t=fill,drawbox=x=121:y=61:w=4:h=222:color=0xffefd8:t=fill,loop=loop=-1:size=1:start=0,setpts=N/(60*TB),fps=60[panel]",
        "[top][panel]vstack=shortest=1,trim=end_frame=403,subtitles=loi.srt:original_size=1080x1920:force_style='FontName=Segoe UI,FontSize=9.4,PrimaryColour=&H00FFFFFF,Bold=1,Outline=0,Shadow=0,Alignment=5,MarginL=61,MarginR=58,MarginV=200,WrapStyle=2',settb=1/60,setpts=N[part1]",
        cam(5, "velvet", 110, 1.19, 1.015, 0.395, 0.43),
        "[6:v]trim=end_frame=76,scale=1080:1920,setsar=1,format=yuv420p,settb=1/60,setpts=N[ring]",
        cam(7, "final", 86, 1.05, 1.20, 0.51, 0.50),
        "[part1][velvet][ring][final]concat=n=4:v=1:a=0,fps=60,setsar=1[out]",
    ]
    return ";".join(a)


cmd = []
for item in [
    "canh-dong.mp4",
    "so-mi.png",
    "ca-phe.png",
    "so-mi.png",
    "nen.png",
    "vong.png",
    "xoay.mp4",
    "so-mi.png",
    "mix.wav",
]:
    cmd.extend(["-i", item])
graph = sequence()
if "preview" in sys.argv:
    run(
        *cmd,
        "-filter_complex",
        graph
        + ";[out]select='eq(n,3)+eq(n,100)+eq(n,182)+eq(n,264)+eq(n,380)+eq(n,475)+eq(n,531)+eq(n,650)',scale=270:480,tile=4x2[z]",
        "-map",
        "[z]",
        "-frames:v",
        "1",
        "Kiem-tra.png",
    )
else:
    run(
        *cmd,
        "-filter_complex",
        graph,
        "-map",
        "[out]",
        "-map",
        "8:a",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "16",
        "-threads",
        "6",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-b:a",
        "224k",
        "-movflags",
        "+faststart",
        "Vong-hoa-Xuan-Vinh.mp4",
    )
