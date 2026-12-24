import os, subprocess as sp, sys
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Title,Segoe UI,88,&H00FBFAF7,&H00C0EEFF,&H600B0705,&H77080403,1,0,0,0,100,100,-1,0,1,1.8,3.5,5,0,0,0,1
Style: Italic,Georgia,123,&H0099D3FF,&H00C0EEFF,&H80000000,&H84000000,0,1,0,0,100,100,-2,0,1,0.7,2,5,0,0,0,1
Style: Note,Segoe UI,65,&H00FBFAF7,&H00C0EEFF,&H300D0705,&H64080403,1,0,0,0,100,100,0,0,1,2.4,3,5,0,0,0,1
Style: Red,Segoe UI,70,&H00F3F9FF,&H00C0EEFF,&H60000000,&H77080403,1,0,0,0,100,100,-1,0,1,0,0,4,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
gold = r"{\c&H98D8FF&}"
white = r"{\c&HFAFBFF&}"


def hh(t):
    a = round(t * 100)
    return "0:00:%02d.%02d" % (a // 100, a % 100)


def ass(split):
    events = []

    def line(a, b, x, y, text, sz, style="Note", move=14, fade=48):
        tag = r"{\move(%s,%s,%s,%s,0,142)\fs%s\fad(%s,52)\blur0.85}" % (x, y + move, x, y, sz, fade)
        events.append(f"Dialogue: 1,{hh(a)},{hh(b)},{style},,0,0,0,,{tag}{text}\n")

    if not split:
        line(0, 1.36, 512, 265, "Con trai đeo", 91, "Title", 0, 0)
        line(0, 1.36, 513, 377, "vòng hoa?", 133, "Italic", 16, 0)
        line(1.37, 1.87, 508, 1252, "Khoan…", 103, "Title")
        line(1.84, 3.27, 501, 1260, "Nhìn " + gold + "lên tay" + white + " đã.", 85, "Title")
        line(3.76, 4.66, 504, 1280, "Một bên là " + gold + "nụ.", 72)
        line(4.68, 5.63, 504, 1364, "Một bên là " + gold + "hoa.", 72)
        line(7.53, 9.26, 498, 1144, "Sơ mi trắng", 80, "Title")
        line(7.83, 9.26, 500, 1230, "Xắn nhẹ một nếp.", 70, "Note")
        line(9.34, 9.89, 497, 1267, "Đấy!", 94, "Title")
        line(9.86, 11.24, 511, 1264, "Còn thấy " + gold + "điệu" + white + " không?", 83, "Title")
    else:
        line(0, 1.37, 131, 1364, "Con trai đeo", 69, "Red", 0, 0)
        line(0, 1.37, 131, 1443, gold + "vòng hoa?", 79, "Red", 12, 0)
        line(1.37, 3.68, 131, 1364, "Khoan…", 66, "Red")
        line(1.8, 3.68, 131, 1443, "Nhìn " + gold + "lên tay" + white + " đã.", 74, "Red")
        line(3.74, 5.61, 131, 1364, "Một bên là " + gold + "nụ.", 66, "Red")
        line(4.66, 5.61, 131, 1442, "Một bên là " + gold + "hoa.", 66, "Red")
        line(5.64, 9.3, 131, 1364, "Sơ mi trắng", 67, "Red")
        line(6.34, 9.3, 131, 1442, "Xắn nhẹ " + gold + "một nếp.", 67, "Red")
        line(9.34, 11.25, 131, 1364, "Đấy!", 68, "Red")
        line(9.84, 11.25, 131, 1442, "Còn thấy " + gold + "điệu" + white + " không?", 68, "Red")
        line(11.32, 13.12, 131, 1364, "Vòng hoa", 64, "Red")
        line(11.52, 13.12, 131, 1443, gold + "hay vòng trơn?", 72, "Red")
    Path("do.ass" if split else "studio.ass").write_text(header + "".join(events), encoding="utf8")


def run(split, preview):
    f = ["ffmpeg", "-hide_banner", "-y", "-v", "error", "-filter_complex_threads", "4"]
    if split:
        f += ["-i", "left.mp4", "-i", "right.mp4"]
        if Path("nen.png").is_file():
            f += ["-i", "nen.png"]
        else:
            f += ["-f", "lavfi", "-i", "color=c=0x390c16:s=1080x640:r=25:d=0.04"]
        g = "[0:v]crop=674:1600,scale=540:1280:flags=lanczos,setsar=1[l];[1:v]crop=674:1600,scale=540:1280:flags=lanczos,setsar=1[r];[l][r]hstack[top];[2:v]scale=1080:640:force_original_aspect_ratio=increase,crop=1080:640,setsar=1,format=yuv420p,drawbox=w=iw:h=ih:color=0x8A0905@0.52:t=fill,drawbox=w=iw:h=4:color=0xffefd8:t=fill,drawbox=x=84:y=60:w=4:h=178:color=0xffefd8:t=fill,loop=loop=-1:size=1:start=0,setpts=N/(60*TB),fps=60[b];[top][b]vstack=shortest=1,ass=do.ass"
        ai = 3
    else:
        f += ["-i", "reel.mp4"]
        g = "[0:v]scale=1080:1920:flags=lanczos,setsar=1,ass=studio.ass"
        ai = 1
    if preview:
        f += [
            "-filter_complex",
            g
            + ",select='eq(n,24)+eq(n,90)+eq(n,135)+eq(n,239)+eq(n,303)+eq(n,370)+eq(n,490)+eq(n,580)+eq(n,620)+eq(n,739)',scale=265:472,tile=5x2[o]",
            "-map",
            "[o]",
            "-frames:v",
            "1",
            ("pair" if split else "base") + ".png",
        ]
    else:
        if Path("treated_mix.wav").is_file():
            f += [
                "-i",
                "treated_mix.wav",
                "-filter_complex",
                g + f"[v];[{ai}:a]apad,atrim=duration=13.133333[a]",
                "-map",
                "[v]",
                "-map",
                "[a]",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-b:a",
                "224k",
            ]
        else:
            f += ["-filter_complex", g + "[v]", "-map", "[v]", "-an"]
        f += [
            "-c:v",
            "libx264",
            "-threads",
            "6",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-profile:v",
            "high",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-movflags",
            "+faststart",
            ("Hai-khung" if split else "Vong-hoa-3D") + ".mp4",
        ]
    sp.run(f, check=True)


if __name__ == "__main__":
    for split in (False, True):
        if "styles" in sys.argv:
            ass(split)
        run(split, "preview" in sys.argv)
