"""Local editor for paired fashion shots. Python 3.12, Pillow and FFmpeg."""

import argparse, ctypes, json, math, os, shutil, sys, subprocess as sp, tempfile, threading, queue
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageTk
import tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox

BASE = Path(__file__).resolve().parent
HOME = Path(sys.executable).parent if getattr(sys, "frozen", False) else BASE
PAPER = "#f6f3ed"
WINE = "#821c2a"
INK = "#221e1c"
FPS = 30
FLAGS = getattr(sp, "CREATE_NO_WINDOW", 0)


def encoder():
    exe = shutil.which("ffmpeg")
    if not exe and os.name == "nt":
        folder = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WinGet/Packages"
        exe = next(folder.glob("Gyan.FFmpeg_*/ffmpeg*/bin/ffmpeg.exe"), None)
    if not exe:
        try:
            import imageio_ffmpeg

            exe = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            raise RuntimeError("Cần có FFmpeg trong PATH. Kiểm tra bản cài FFmpeg trên máy.")
    return str(exe)


def ff(args):
    p = sp.run(
        [encoder(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *map(str, args)],
        capture_output=True,
        creationflags=FLAGS,
    )
    if p.returncode:
        raise RuntimeError(p.stderr.decode("utf8", "replace")[-900:] or "Không dựng được video.")
    return p.stdout


def local(s, base):
    return str((base / Path(s)).resolve()) if s else ""


def project(file):
    file = Path(file).resolve()
    data = json.loads(file.read_text(encoding="utf-8-sig"))
    if not isinstance(data.get("scenes"), list) or not data["scenes"]:
        raise ValueError("Dự án phải có ít nhất một cảnh.")
    for c in data["scenes"]:
        for k in ("left", "right"):
            c[k] = local(c.get(k), file.parent)
    for k in ("voice", "music"):
        data[k] = local(data.get(k), file.parent)
    return data


def save_project(data, file):
    file = Path(file).resolve()
    obj = json.loads(json.dumps(data))

    def rel(s):
        if not s:
            return ""
        try:
            return Path(os.path.relpath(s, file.parent)).as_posix()
        except ValueError:
            return str(s)

    for c in obj["scenes"]:
        for k in ("left", "right"):
            c[k] = rel(c.get(k))
    for k in ("voice", "music"):
        obj[k] = rel(obj.get(k))
    file.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")


def frames(c):
    n = round(float(str(c["seconds"]).replace(",", ".")) * FPS)
    if not 9 <= n <= FPS * 300:
        raise ValueError("Thời lượng mỗi cảnh từ 0,3 đến 300 giây.")
    return n


def check_file(src):
    if not src or not Path(src).is_file():
        raise ValueError("Thiếu tệp đầu vào. " + str(src or "Hãy chọn ảnh hoặc video."))


def text_layer(text, out):
    # Typography for the lower panel, in output pixels. Preserve manual line breaks.
    im = Image.new("RGBA", (1080, 640))
    d = ImageDraw.Draw(im)
    if text.strip():
        fontdir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        fontpath = fontdir / "segoeuib.ttf"
        if not fontpath.exists():
            fontpath = fontdir / "arialbd.ttf"
        for size in range(43, 30, -1):
            f = ImageFont.truetype(str(fontpath), size)
            lines = []
            for para in text.strip().splitlines():
                line = ""
                for w in para.split():
                    cand = (line + " " + w).strip()
                    if line and f.getlength(cand) > 740:
                        lines.append(line)
                        line = w
                    else:
                        line = cand
                if line:
                    lines.append(line)
            if len(lines) <= 4 and max(map(f.getlength, lines), default=0) <= 740:
                break
        else:
            raise ValueError("Chữ quá dài. Hãy rút ngắn hoặc chia thành hai cảnh.")
        d.rectangle((120, 66, 124, 298), fill="#f8e4be")
        for j, s in enumerate(lines):
            d.text((177, 100 + j * round(size * 1.31)), s, font=f, anchor="ls", fill="#fff9f0")
    im.save(out)


def shot(c, dest, tmp, preview=False):
    n = frames(c)
    if not c.get("left"):
        raise ValueError("Thiếu ảnh hoặc video bên trái.")
    full = c.get("full", False)
    h = 1920 if full else 1280
    pair = bool(c.get("right"))
    w = 540 if pair else 1080
    args = []
    graphs = []
    for i, side in enumerate(["left", "right"] if pair else ["left"]):
        path = c[side]
        check_file(path)
        still = Path(path).suffix.lower() in (
            ".jpg",
            ".jpeg",
            ".png",
            ".webp",
            ".bmp",
            ".tiff",
            ".avif",
        )
        if not still:
            args += ["-stream_loop", "-1"]
        args += ["-i", path]
        s = f"[{i}:v]scale=iw:ih:flags=lanczos,setsar=1,format=gbrp,"
        box = c.get(side + "_rect")
        if box:
            x, y, bw, bh = [int(v) for v in box]
            if min(x, y) < 0 or min(bw, bh) < 1:
                raise ValueError("Vùng cắt không hợp lệ.")
            s += f"crop={bw}:{bh}:{x}:{y},"
        if c.get("fit", False):
            s += f"split=2[back{i}][front{i}];[back{i}]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},format=yuv444p,gblur=sigma=28,eq=brightness=-0.12[blur{i}];[front{i}]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,setsar=1[fg{i}];[blur{i}][fg{i}]overlay=(W-w)/2:(H-h)/2:format=yuv444,"
        else:
            s += f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},"
        s += "setsar=1,format=yuv444p,"
        if still:
            zoom = 0 if c.get("fit") or not c.get("motion", True) else 0.055
            frac = f"on/{n - 1}"
            if i == 1:
                frac = "(1-" + frac + ")"
            z = f"1+{zoom}*{frac}"
            # Oversample before zoom to avoid full-pixel jumps in the output.
            s += f"scale={w * 3}:{h * 3}:flags=bicubic,zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d={1 if preview else n}:s={w}x{h}:fps=30,"
        else:
            s += "fps=30,"
        graphs.append(
            s
            + f"trim=end_frame={1 if preview else n},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[p{i}]"
        )
    if pair:
        graphs.append("[p0][p1]hstack=shortest=1[top]")
    else:
        graphs.append("[p0]null[top]")
    if not full:
        k = 2 if pair else 1
        text_layer(c.get("text", ""), tmp / "caption.png")
        # Public source distributions ship without the optional background plate.
        backdrop = HOME / "nen.png"
        if not backdrop.exists():
            backdrop = BASE / "nen.png"
        if backdrop.exists():
            args += ["-i", backdrop]
        else:
            args += ["-f", "lavfi", "-i", "color=c=0x390c16:s=1080x640:r=25:d=0.04"]
        args += ["-i", tmp / "caption.png"]
        graphs += [
            f"[{k}:v]scale=1080:640:force_original_aspect_ratio=increase,crop=1080:640,setsar=1,format=yuv420p,drawbox=w=iw:h=ih:color=0x920701@0.60:t=fill[red]",
            f"[red][{k + 1}:v]overlay,drawbox=w=iw:h=6:color=0xffefd8:t=fill,loop=loop=-1:size=1:start=0,setpts=N/(30*TB),fps=30[panel]",
            "[top][panel]vstack=shortest=1[out]",
        ]
    else:
        graphs += ["[top]null[out]"]
    args += [
        "-filter_complex_threads",
        "3",
        "-filter_complex",
        ";".join(graphs),
        "-map",
        "[out]",
        "-an",
        "-frames:v",
        1 if preview else n,
    ]
    if preview:
        args += ["-c:v", "png", "-update", "1", dest]
    else:
        args += [
            "-c:v",
            "libx264",
            "-threads",
            "5",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "16",
            "-r",
            "30",
            "-video_track_timescale",
            "90000",
            dest,
        ]
    ff(args)


def render(data, dest, report=print):
    dest = Path(dest).resolve()
    if dest.suffix.lower() != ".mp4":
        raise ValueError("Hãy chọn tên tệp kết thúc bằng .mp4.")
    if dest.exists():
        raise FileExistsError("Tệp đã có sẵn. Hãy chọn tên khác để giữ bản cũ.")
    scenes = data["scenes"]
    if not scenes:
        raise ValueError("Cần ít nhất một cảnh.")
    total = sum(frames(c) for c in scenes) / FPS
    music = data.get("music")
    voice = data.get("voice")
    for f in (music, voice):
        if f:
            check_file(f)
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(prefix="phoi-") as td:
        tmp = Path(td)
        for i, c in enumerate(scenes):
            report(f"Đang dựng cảnh {i + 1} / {len(scenes)}")
            shot(c, tmp / f"{i}.mp4", tmp)
        (tmp / "list.txt").write_text(
            "".join(f"file '{i}.mp4'\n" for i in range(len(scenes))), encoding="ascii"
        )
        report("Đang ghép cảnh và âm thanh…")
        args = ["-f", "concat", "-safe", "1", "-i", tmp / "list.txt"]
        filters = []
        if voice:
            args += ["-i", voice]
            filters.append(
                "[1:a]aresample=48000,loudnorm=I=-15:TP=-2:LRA=8,aresample=48000,apad[vo]"
            )
        if music:
            args += ["-stream_loop", "-1", "-i", music]
            g = float(data.get("level", 0.26 if voice else 0.85))
            if not math.isfinite(g) or not 0 <= g <= 1:
                raise ValueError("Âm lượng nhạc cần nằm trong khoảng 0 đến 100%.")
            filters.append(
                f"[{2 if voice else 1}:a]atrim=duration={total},asetpts=PTS-STARTPTS,aresample=48000,volume={g},afade=t=out:st={max(0, total - 0.45)}:d=0.45[bg]"
            )
        args += ["-map", "0:v"]
        if filters:
            mix = (
                "[vo][bg]amix=inputs=2:duration=shortest:normalize=0,"
                if voice and music
                else ("[vo]" if voice else "[bg]")
            )
            filters.append(mix + f"alimiter=limit=0.90:latency=1,atrim=duration={total}[a]")
            args += [
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[a]",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-ac",
                "2",
            ]
        args += ["-c:v", "copy", "-t", total, "-movflags", "+faststart", tmp / "result.mp4"]
        ff(args)
        with open(tmp / "result.mp4", "rb") as src, open(dest, "xb") as out:
            shutil.copyfileobj(src, out)
    report(f"Đã xuất {total:g} giây • {dest.name}")


def gui(seed=None, smoke=False):
    if os.name == "nt":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    root.title("Phối đồ nam    /    Studio 9 × 16")
    root.configure(bg=PAPER)
    root.option_add("*Font", ("Segoe UI", 10))
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "TButton",
        font=("Segoe UI", 10),
        padding=(9, 6),
        background="#ffffff",
        foreground=INK,
        bordercolor="#e0dcd5",
        lightcolor="#ffffff",
        darkcolor="#ffffff",
    )
    style.map("TButton", background=[("active", "#f2e6e3")])
    style.configure(
        "Primary.TButton",
        background=WINE,
        foreground="white",
        bordercolor=WINE,
        lightcolor=WINE,
        darkcolor=WINE,
        font=("Segoe UI", 10, "bold"),
    )
    style.map("Primary.TButton", background=[("active", "#a22d39"), ("disabled", "#aaa")])
    style.configure("TCheckbutton", background=PAPER, foreground=INK, font=("Segoe UI", 10))
    style.configure("TEntry", fieldbackground="white", padding=5)
    bar = tk.Frame(root, bg="#221e1d", pady=12, padx=19)
    bar.pack(fill="x")
    tk.Label(
        bar, text="PHỐI ĐỒ NAM", bg="#221e1d", fg="#fcf6ec", font=("Segoe UI", 14, "bold")
    ).pack(side="left")
    tk.Label(bar, text="  /  9 × 16     •     1080p", bg="#221e1d", fg="#d9c9c0").pack(side="left")
    status = tk.StringVar(value="Chọn cảnh để thay ảnh hoặc sửa lời.")
    tk.Label(
        root, textvariable=status, bg="#eae4dd", fg="#593c36", anchor="w", padx=18, pady=7
    ).pack(side="bottom", fill="x")
    canvas = tk.Canvas(root, background=PAPER, highlightthickness=0)
    scroll = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    canvas.pack(fill="both", expand=True)
    box = tk.Frame(canvas, bg=PAPER, padx=18, pady=12)
    wid = canvas.create_window(0, 0, window=box, anchor="nw")

    def reflow(e):
        canvas.configure(scrollregion=canvas.bbox("all"))

    box.bind("<Configure>", reflow)
    canvas.bind(
        "<Configure>", lambda e: canvas.itemconfig(wid, width=max(e.width, box.winfo_reqwidth()))
    )

    def wheel(e):
        if box.winfo_reqheight() > canvas.winfo_height():
            canvas.yview_scroll(int(-e.delta / 120), "units")

    root.bind_all("<MouseWheel>", wheel)
    box.columnconfigure(1, weight=1)
    sidebar = tk.Frame(box, bg=PAPER)
    sidebar.grid(row=0, column=0, sticky="n", padx=(0, 22))
    panel = tk.Frame(box, bg=PAPER)
    panel.grid(row=0, column=1, sticky="nsew")

    def row(parent=panel, pad=4):
        f = tk.Frame(parent, bg=PAPER)
        f.pack(fill="x", pady=pad)
        return f

    def lab(parent, title, b=False):
        t = tk.Label(
            parent,
            text=title,
            bg=PAPER,
            fg=INK,
            font=("Segoe UI", 11, "bold" if b else "normal"),
            anchor="w",
        )
        t.pack(side="left")
        return t

    def button(parent, label, cmd, main=False, side="left"):
        b = ttk.Button(
            parent, text=label, command=cmd, style="Primary.TButton" if main else "TButton"
        )
        b.pack(side=side, padx=3)
        return b

    demo = HOME / "Mau" / "mau.json"

    def blank():
        return dict(
            scenes=[dict(seconds=4, left="", right="", text="", fit=True, motion=False)],
            voice="",
            music="",
            level=0.5,
        )

    data = blank()
    if not seed and demo.exists():
        seed = demo
    if seed:
        try:
            data = project(seed)
        except Exception as e:
            messagebox.showerror("Không mở được dự án", str(e))
    current = 0
    changes = False
    doing = False
    q = queue.Queue()
    controls = {}
    height = min(544, max(368, root.winfo_screenheight() - 295))
    width = round(height * 9 / 16)

    def active():
        return data["scenes"][current]

    def watch(*a):
        nonlocal changes
        changes = True

    def fault(e):
        messagebox.showerror("Phối đồ nam", str(e), parent=root)

    def set_title():
        try:
            total = sum(frames(c) for c in data["scenes"]) / 30
            timing.config(text=f"{total:.2f} giây")
        except Exception:
            timing.config(text="Kiểm tra thời gian")

    def commit():
        c = active()
        c.update(
            text=txt.get("1.0", "end-1c").strip(),
            seconds=duration.get().replace(",", "."),
            fit=fit.get(),
            full=full.get(),
            motion=motion.get(),
        )
        data["level"] = vol.get() / 100
        frames(c)
        set_title()

    def show(index):
        nonlocal current
        current = index
        c = active()
        picker["values"] = [
            f"{i + 1:02d}   {(v.get('text') or Path(v.get('left', '')).name or 'Cảnh mới')[:30]}"
            for i, v in enumerate(data["scenes"])
        ]
        picker.current(current)
        duration.set(str(c.get("seconds", 4)))
        txt.delete("1.0", "end")
        txt.insert("1.0", c.get("text", ""))
        fit.set(c.get("fit", False))
        motion.set(c.get("motion", True))
        full.set(c.get("full", False))
        for k, l in controls.items():
            v = (data if k in ("voice", "music") else c).get(k)
            l.config(text=Path(v).name[:32] if v else "Chưa chọn")
        vol.set(round(data.get("level", 0.5) * 100))
        set_title()
        preview()

    def change(idx):
        try:
            commit()
            show(idx)
        except Exception as e:
            picker.current(current)
            fault(e)

    def choose(k, clear=False):
        music = k in ("voice", "music")
        path = (
            ""
            if clear
            else fd.askopenfilename(
                filetypes=[
                    ("Âm thanh", "*.wav *.m4a *.aac *.mp3 *.flac *.ogg")
                    if music
                    else (
                        "Ảnh hoặc video",
                        "*.png *.jpg *.jpeg *.webp *.bmp *.mp4 *.mov *.mkv *.webm *.m4v *.avif",
                    ),
                    ("Tất cả", "*.*"),
                ]
            )
        )
        if not path and not clear:
            return
        try:
            commit()
        except Exception as e:
            fault(e)
            return
        obj = data if music else active()
        if k == "voice" and path and not obj.get(k) and data.get("level", 1) > 0.4:
            data["level"] = 0.30
        obj[k] = path
        obj.pop(k + "_rect", None)
        watch()
        show(current)

    def add(duplicate=False):
        try:
            commit()
        except Exception as e:
            fault(e)
            return
        rec = active().copy() if duplicate else blank()["scenes"][0]
        data["scenes"].insert(current + 1, rec)
        watch()
        show(current + 1)

    def remove():
        if not messagebox.askyesno(
            "Xóa cảnh", f"Bỏ cảnh {current + 1} khỏi dự án? Các tệp gốc sẽ được giữ."
        ):
            return
        if len(data["scenes"]) > 1:
            del data["scenes"][current]
        else:
            data["scenes"][0] = blank()["scenes"][0]
        watch()
        show(min(current, len(data["scenes"]) - 1))

    def move(delta):
        try:
            commit()
        except Exception as e:
            fault(e)
            return
        a = data["scenes"]
        j = current + delta
        if 0 <= j < len(a):
            a[current], a[j] = a[j], a[current]
            watch()
            show(j)

    def safe_leave():
        if doing:
            return False
        if changes:
            op = messagebox.askyesnocancel("Lưu dự án", "Bạn muốn lưu thay đổi trước khi tiếp tục?")
            if op is None:
                return False
            if op:
                return save()
        return True

    def load(mode):
        nonlocal data, changes
        if not safe_leave():
            return
        f = (
            demo
            if mode == "demo"
            else fd.askopenfilename(filetypes=[("Dự án", "*.json")])
            if mode == "file"
            else ""
        )
        if mode == "file" and not f:
            return
        try:
            data = project(f) if f else blank()
            show(0)
            changes = False
        except Exception as e:
            fault(e)

    def save():
        nonlocal changes
        try:
            commit()
            f = fd.asksaveasfilename(
                filetypes=[("Dự án", "*.json")],
                defaultextension=".json",
                initialfile="phoi-do.json",
            )
            if f:
                if Path(f).resolve() == demo.resolve():
                    raise ValueError("Chọn tên khác để giữ dự án mẫu.")
                save_project(data, f)
                changes = False
                status.set("Đã lưu " + f)
                return True
        except Exception as e:
            fault(e)
        return False

    def preview():
        try:
            commit()
            if not active().get("left"):
                display.delete("all")
                display.create_text(
                    width / 2,
                    height / 2,
                    text="Chọn ảnh sản phẩm",
                    fill="#e2d7ce",
                    font=("Segoe UI", 11),
                )
                return
            with tempfile.TemporaryDirectory() as td:
                p = Path(td) / "preview.png"
                shot(active(), p, p.parent, True)
                with Image.open(p) as im:
                    display.preview = ImageTk.PhotoImage(
                        im.resize((width, height), Image.Resampling.LANCZOS)
                    )
                display.delete("all")
                display.create_image(0, 0, image=display.preview, anchor="nw")
            if not doing:
                status.set("Xem trước khung đầu của cảnh " + str(current + 1))
        except Exception as e:
            display.delete("all")
            status.set(str(e)[:104])

    def poll():
        nonlocal doing
        while not q.empty():
            op, s = q.get()
            if op == "progress":
                status.set(s)
                continue
            doing = False
            export_button["state"] = "normal"
            if op == "err":
                status.set("Chưa thể xuất video")
                fault(s)
            elif messagebox.askyesno("Xuất thành công", f"Đã lưu tại\n{s}\n\nMở video ngay?"):
                os.startfile(s)
            return
        root.after(120, poll)

    def export():
        nonlocal doing
        try:
            commit()
        except Exception as e:
            fault(e)
            return
        f = fd.asksaveasfilename(
            defaultextension=".mp4", initialfile="phoi-do.mp4", filetypes=[("Video", "*.mp4")]
        )
        if not f:
            return
        if Path(f).exists():
            fault("Hãy chọn tên mới để giữ video cũ.")
            return
        snapshot = json.loads(json.dumps(data))
        doing = True
        export_button["state"] = "disabled"

        def target():
            try:
                render(snapshot, f, lambda s: q.put(("progress", s)))
                q.put(("ok", f))
            except Exception as e:
                q.put(("err", str(e)))

        threading.Thread(target=target, daemon=True).start()
        poll()

    button(bar, "Lưu bản mới", save, side="right")
    button(bar, "Mở dự án", lambda: load("file"), side="right")
    button(bar, "Tạo mới", lambda: load("new"), side="right")
    if demo.is_file():
        button(bar, "Bản mẫu", lambda: load("demo"), side="right")
    display = tk.Canvas(sidebar, bg="#201f1d", height=height, width=width, highlightthickness=0)
    display.pack()
    footer = row(sidebar, 6)
    button(footer, "Xem khung", preview)
    timing = lab(footer, "", True)
    f = row()
    lab(f, "Cảnh  ", True)
    picker = ttk.Combobox(f, width=29, state="readonly", font=("Segoe UI", 10))
    picker.pack(side="left", fill="x", expand=True, padx=5)
    picker.bind("<<ComboboxSelected>>", lambda e: change(picker.current()))
    duration = tk.StringVar()
    dur = ttk.Entry(f, width=6, textvariable=duration)
    dur.pack(side="left", padx=5)
    dur.bind("<KeyRelease>", watch)
    lab(f, "giây")
    f = row()
    for l, fn in [
        ("+ Thêm", add),
        ("Nhân đôi", lambda: add(True)),
        ("Lên", lambda: move(-1)),
        ("Xuống", lambda: move(1)),
        ("Xóa", remove),
    ]:
        button(f, l, fn)

    def pathrow(title, k, clear):
        f = row()
        button(f, title, lambda: choose(k)).config(width=16)
        controls[k] = lab(f, "")
        if clear:
            button(f, "Bỏ", lambda: choose(k, True), side="right")

    pathrow("Ảnh trái / clip", "left", False)
    pathrow("Ảnh phải / clip", "right", True)
    fit = tk.BooleanVar()
    motion = tk.BooleanVar()
    full = tk.BooleanVar()

    def clicked():
        if fit.get():
            motion.set(False)
        watch()
        preview()

    def zoom_clicked():
        if motion.get():
            fit.set(False)
        watch()
        preview()

    f = row()
    for label, flag in [("Giữ trọn ảnh", fit), ("Zoom nhẹ", motion), ("Ẩn dải chữ", full)]:
        ttk.Checkbutton(
            f, text=label, variable=flag, command=zoom_clicked if flag is motion else clicked
        ).pack(side="left", padx=(0, 12))
    lab(row(), "Lời trên màn hình", True)
    txt = tk.Text(
        panel,
        height=3,
        width=40,
        font=("Segoe UI", 11),
        wrap="word",
        relief="flat",
        padx=9,
        pady=6,
        undo=True,
    )
    txt.pack(fill="x")
    txt.bind("<KeyRelease>", watch)
    lab(row(pad=6), "Âm thanh cho cả video", True)
    pathrow("Giọng đọc", "voice", True)
    pathrow("Nhạc nền", "music", True)
    f = row()
    lab(f, "Mức nhạc   ")
    vol = tk.IntVar()
    v = tk.Scale(
        f,
        from_=0,
        to=100,
        orient="horizontal",
        variable=vol,
        bg=PAPER,
        highlightthickness=0,
        relief="flat",
        activebackground=WINE,
        troughcolor="#e4d9cf",
    )
    v.pack(side="left", fill="x", expand=True)
    v.bind("<ButtonRelease-1>", watch)
    export_button = button(f, "Xuất MP4", export, True, side="right")
    root.protocol("WM_DELETE_WINDOW", lambda: root.destroy() if safe_leave() else None)
    root.bind("<Control-s>", lambda e: save())
    if smoke:
        root.withdraw()
    show(0)
    root.update_idletasks()
    want = max(bar.winfo_reqwidth(), box.winfo_reqwidth() + 25)
    root.geometry(
        f"{min(root.winfo_screenwidth() - 40, want + 60)}x{min(root.winfo_screenheight() - 106, box.winfo_reqheight() + bar.winfo_reqheight() + 65)}"
    )
    root.minsize(min(want, root.winfo_screenwidth() - 50), 450)
    if smoke:
        if seed:
            assert hasattr(display, "preview"), status.get()
        count = len(data["scenes"])
        add(True)
        assert len(data["scenes"]) == count + 1
        move(-1)
        assert current == 0
        if seed:
            assert hasattr(display, "preview"), status.get()
        root.destroy()
    else:
        root.mainloop()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("project", nargs="?")
    cli.add_argument("-o", "--output")
    cli.add_argument("--smoke", action="store_true")
    cli.add_argument("--preview", type=int)
    a = cli.parse_args()
    if a.preview is not None:
        if (
            not a.project
            or not a.output
            or a.preview < 1
            or Path(a.output).suffix.lower() != ".png"
        ):
            cli.error("Cần dự án, --preview từ 1 và -o khung.png")
        if Path(a.output).exists():
            cli.error("Hãy chọn tên PNG mới để giữ bản cũ.")
        with tempfile.TemporaryDirectory() as tmp:
            shot(project(a.project)["scenes"][a.preview - 1], a.output, Path(tmp), True)
    elif a.output:
        if not a.project:
            cli.error("Cần đường dẫn dự án JSON để xuất MP4.")
        render(project(a.project), a.output, lambda t: print(t) if sys.stdout else None)
    else:
        gui(a.project, a.smoke)


if __name__ == "__main__":
    main()
