from pathlib import Path
import os, subprocess as sp

os.chdir(Path(__file__).resolve().parent)
dur = 788 / 60


def run(*a):
    sp.run(["ffmpeg", "-hide_banner", "-y", "-loglevel", "error", *a], check=True)


def make():
    voice = []
    clips = [
        (11.525, 12.79, 0.005, 0.94, 1.24),
        (1.365, 1.751, 1.297, 0.957, 0.77),
        (1.755, 2.701, 1.737, 0.973, 1.04),
        (2.934, 3.945, 3.673, 1.055, 0.96),
        (4.012, 5.082, 4.59, 1.06, 1.02),
        (9.007, 9.607, 9.259, 0.98, 1.07),
        (9.851, 11.102, 9.791, 1, 1),
    ]
    for i, (a, b, start, rate, vol) in enumerate(clips):
        voice.append(
            f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.009,afade=t=out:st={b - a - 0.026}:d=.025,asetrate={round(48000 * rate)},aresample=48000,volume={vol},adelay={round(1000 * start)}:all=1[v{i}]".replace(
                "d=.025", "d=0.025"
            )
        )
    voice.append(
        "".join(f"[v{i}]" for i in range(len(clips)))
        + f"amix=inputs={len(clips)}:duration=longest:normalize=0,highpass=f=82,equalizer=f=195:t=q:w=1.2:g=1.7,equalizer=f=6700:t=q:w=1.6:g=-1.3,acompressor=threshold=0.1:ratio=2.6:attack=10:release=100,loudnorm=I=-15.0:LRA=8:TP=-2,aresample=48000[vo]"
    )
    run(
        "-i",
        "talk.wav",
        "-filter_complex",
        ";".join(voice),
        "-map",
        "[vo]",
        "-ar",
        "48000",
        "voice.wav",
    )
    music = f"[0:a]atrim=end=11.37,asetpts=PTS-STARTPTS[b];[0:a]atrim=start=14.908,asetpts=PTS-STARTPTS[c];[b][c]acrossfade=d=0.12,atrim=end={dur},afade=t=out:st=12.76:d=0.36,volume='0.42+0.52*between(t,2.9,3.54)+0.51*between(t,5.54,9.2)+0.52*gte(t,11.04)':eval=frame[bg]"
    run("-i", "night.wav", "-filter_complex", music, "-map", "[bg]", "-ar", "48000", "music.wav")
    run(
        "-i",
        "music.wav",
        "-i",
        "voice.wav",
        "-filter_complex",
        f"[0:a][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14.1:LRA=8:TP=-1.4,aresample=48000,apad,atrim=duration={dur}[a]",
        "-map",
        "[a]",
        "-ar",
        "48000",
        "mix.wav",
    )


if __name__ == "__main__":
    make()
