"""Run an image-to-video pass entirely on this machine."""

from pathlib import Path
import os, sys, time, secrets, subprocess, shutil

work = Path(__file__).resolve().parent
base = work.parent / "phim"
outdir = base / "Canh-moi"


def main():
    if "--check" in sys.argv:
        for f in (
            "ltx.gguf",
            "text.gguf",
            "spiece.model",
            "vae.safetensors",
            "run.py",
            "fast.py",
            "codec.py",
            "block.cu",
            "block.py",
            "text.py",
        ):
            assert (work / f).is_file(), f
        assert shutil.which("ffmpeg")
        import torch, gguf, sentencepiece

        print("OK", torch.__version__)
        return
    if len(sys.argv) > 1:
        photo = Path(sys.argv[1]).resolve()
    else:
        from tkinter import Tk, filedialog

        t = Tk()
        t.withdraw()
        name = filedialog.askopenfilename(
            title="Chọn ảnh dọc", filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.webp")]
        )
        t.destroy()
        if not name:
            return
        photo = Path(name).resolve()
    if not photo.is_file():
        raise FileNotFoundError(photo)
    outdir.mkdir(exist_ok=True)
    accelerated = (work / "gpu").is_dir() and (work / "rtc").is_dir()
    prompt = (base / "Chuyen-dong.txt").read_text("utf-8-sig").strip()
    assert prompt
    key = "shot" + time.strftime("%Y%m%d_%H%M%S") + "_" + secrets.token_hex(2)
    dst = key + "_video"
    cfg = dict(os.environ, LTX_PHOTO=str(photo), LTX_INSTRUCTION=prompt)

    def call(step, script, *args, gpu=False, block=False):
        print(step, flush=True)
        gpu = gpu and accelerated
        block = block and gpu
        env = dict(cfg, FAST=str(int(gpu)), BLOCK=str(int(block)))
        command = [sys.executable, script, *args]
        r = subprocess.run(command, env=env, cwd=work)
        if r.returncode and gpu:
            print("GPU unavailable. Retrying on the CPU.", flush=True)
            subprocess.run(command, env=dict(cfg, FAST="0", BLOCK="0"), cwd=work, check=True)
        else:
            r.check_returncode()

    call("1/4  Text", "text.py", key)
    call("2/4  Image", "codec.py", "encode", "416", "736", key, gpu=True)
    seed = secrets.randbelow(100000)
    call("3/4  LTX Video", "run.py", f"{key},{dst},{seed},6,20,416", gpu=True, block=True)
    call("4/4  Decode", "codec.py", "decode", dst, gpu=True)
    out = outdir / (key + ".mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-n",
            "-v",
            "error",
            "-i",
            str(work / (dst + ".mp4")),
            "-vf",
            "setpts=1.2*PTS,fps=20,scale=720:1280:force_original_aspect_ratio=increase:flags=lanczos,crop=720:1280,setsar=1",
            "-an",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )
    out.with_suffix(".txt").write_text(prompt + "\nSeed " + str(seed), encoding="utf-8-sig")
    print(out)


if __name__ == "__main__":
    main()
