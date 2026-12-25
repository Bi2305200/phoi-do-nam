import os, sys, threading, queue, webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox as mb, filedialog as fd, simpledialog
import cut, cloud, lookbook, paired
from PIL import Image, ImageTk
from cut import APP, CLIPS, EXPORT

import shutil

for d in [CLIPS, EXPORT]:
    d.mkdir(parents=True, exist_ok=True)
if not all(shutil.which(tool) for tool in ("ffmpeg", "ffprobe")):
    if "--test" not in sys.argv:
        mb.showerror(
            "Thiếu FFmpeg",
            "Cần FFmpeg và FFprobe trong PATH. Cài bằng PowerShell rồi mở lại ứng dụng.\n\nwinget install --id Gyan.FFmpeg -e",
        )
    raise SystemExit(2)
if not (APP / "Anh" / "00-DoiChieu.png").is_file():
    if "--test" not in sys.argv:
        mb.showerror(
            "Thiếu bộ ảnh mẫu",
            "Hãy giải nén gói PhoiDo-Windows.zip trong Releases hoặc mở PhoiDoNam.exe.",
        )
    raise SystemExit(3)
root = tk.Tk()
root.title("Phối đồ nam    /    Xưởng video")
root.geometry("930x685")
root.minsize(874, 650)
bg = "#f7f4ee"
ink = "#1b2029"
dark = "#1a2230"
wine = "#78192d"
gray = "#596272"
root.configure(bg=bg)
root.option_add("*Font", "{Segoe UI} 10")
s = ttk.Style(root)
s.theme_use("clam")
s.configure(".", font=("Segoe UI", 10), background=bg, foreground=ink)
s.configure("TNotebook", borderwidth=0)
s.configure("TNotebook.Tab", padding=(19, 10), font=("Segoe UI Semibold", 11), background="#e7e3db")
s.map("TNotebook.Tab", foreground=[("selected", "white")], background=[("selected", wine)])
s.configure(
    "TButton", padding=(10, 7), borderwidth=0, background="#e8e4dc", font=("Segoe UI Semibold", 10)
)
s.map("TButton", background=[("active", "#ddd4c7")])
s.configure("Go.TButton", foreground="white", background=wine, padding=(17, 9))
s.map("Go.TButton", background=[("active", "#561328"), ("disabled", "#b699a0")])
s.configure("TCombobox", padding=(6, 4), arrowsize=15)


def row(area, pady=5):
    f = ttk.Frame(area)
    f.pack(fill="x", pady=pady)
    return f


def label(area, txt, size=10, bold=False, color=ink, **kw):
    w = ttk.Label(
        area, text=txt, font=("Segoe UI Semibold" if bold else "Segoe UI", size), foreground=color, **kw
    )
    w.pack(anchor="w", pady=2)
    return w


def btn(area, txt, fn, primary=False, side="left"):
    b = ttk.Button(area, text=txt, command=fn, style="Go.TButton" if primary else "TButton")
    b.pack(side=side, padx=(0, 6))
    return b


def change(w, text):
    w.configure(text=text)


def show(path):
    os.startfile(str(path))


def pick(title, patterns, folder=CLIPS):
    return fd.askopenfilename(title=title, initialdir=folder, filetypes=[("Tư liệu", patterns)])


def short(p, n=38):
    t = Path(p).name
    return t if len(t) <= n else t[: n - 6] + "…" + t[-5:]


vid = "*.mp4 *.mov *.mkv *.avi *.m4v *.webm"
pic = "*.png *.jpg *.jpeg *.webp"
heads = ["Áo trên móc", "Khoác ngoài", "Cận tay áo", "Sơ vin"]
hero = tk.Frame(root, bg=dark)
hero.pack(fill="x")
tk.Label(hero, text="PHỐI ĐỒ NAM", font=("Georgia", 20), fg="white", bg=dark).pack(
    side="left", padx=22, pady=16
)
tk.Label(
    hero,
    text="VIDEO DỌC      /      1080 × 1920      /      30 FPS",
    font=("Segoe UI Semibold", 10),
    fg="#ecd2b8",
    bg=dark,
).pack(side="right", padx=22)
base = ttk.Frame(root)
base.pack(fill="both", expand=True, padx=20, pady=(14, 0))
left = ttk.Frame(base, width=208)
left.pack(side="left", fill="y", padx=(0, 19))
left.pack_propagate(False)
preview = ttk.Label(left)
preview.pack(anchor="w")


def preview_photo(fn):
    with Image.open(fn) as m:
        m.thumbnail((206, 365))
        preview.image = ImageTk.PhotoImage(m)
        preview.configure(image=preview.image)


preview_photo(cloud.still(0))
label(left, "Bộ mẫu  /  Sơ mi sọc", 11, True)
sample = APP / "SoMi.mp4"
if sample.exists():
    btn(row(left, 2), "Xem phim mẫu  ↗", lambda: show(sample))
btn(row(left, 2), "Mở thư mục thành phẩm", lambda: show(EXPORT))
book = ttk.Notebook(base)
book.pack(side="left", fill="both", expand=True)
one, two, three = [ttk.Frame(book, padding=(16, 10)) for i in range(3)]
for frame, txt in zip(
    (one, two, three), ("01   Dựng theo mẫu", "02   Tự cắt clip", "03   Tạo với Kling")
):
    book.add(frame, text=txt)
status = tk.StringVar(value="Sẵn sàng. Dựng và cắt trên máy không cần tài khoản.")
bottom = ttk.Frame(root)
bottom.pack(fill="x", padx=20, pady=(6, 12))
ttk.Separator(bottom).pack(fill="x", pady=(0, 8))
msg = ttk.Label(
    bottom, textvariable=status, foreground=wine, font=("Segoe UI Semibold", 10), wraplength=850
)
msg.pack(anchor="w")
audio = APP / "app/nen.m4a"
song = audio


def pickmusic():
    path = pick("Chọn âm thanh của bạn", "*.mp3 *.m4a *.wav *.aac *.flac", APP)
    if path:
        setmusic(Path(path))


def setmusic(v):
    global song
    song = v
    change(songname, "Nhạc mẫu" if v == audio else (short(v, 21) if v else "Tắt tiếng"))


tune = row(bottom, 3)
ttk.Label(tune, text="Âm thanh xuất phim     ", foreground=gray).pack(side="left")
btn(tune, "Nhạc mẫu", lambda: setmusic(audio))
btn(tune, "Chọn tệp…", pickmusic)
btn(tune, "Tắt tiếng", lambda: setmusic(None))
songname = ttk.Label(tune, text="Nhạc mẫu", foreground=gray)
songname.pack(side="left", padx=8)
btn(tune, "Hướng dẫn", lambda: show(APP / "HuongDan.txt"), side="right")
events = queue.Queue()
running = False
actions = []


def work(fn, cloud_slot=None):
    global running
    if running:
        return
    running = True
    for b in actions:
        b.state(["disabled"])
    status.set("Đang chuẩn bị…")

    def runjob():
        try:
            result = fn(lambda t: events.put(("status", str(t))))
            events.put(("ok", (result, cloud_slot)))
        except Exception as e:
            if cloud_slot:
                code = getattr(getattr(e, "response", None), "status_code", "")
                err = (
                    str(e)
                    if type(e) in [ValueError, RuntimeError]
                    else f"Dịch vụ fal chưa trả kết quả ({code or type(e).__name__}). Kiểm tra kết nối, khóa và số dư. Nếu Clip đã có JSON, chọn Tải lại để tránh tính phí lần nữa."
                )
            else:
                err = str(e)
            events.put(("error", err))

    threading.Thread(target=runjob, daemon=True).start()


def poll():
    global running
    while not events.empty():
        what, val = events.get()
        if what == "status":
            status.set(val)
            continue
        running = False
        for b in actions:
            b.state(["!disabled"])
        if what == "error":
            status.set("Chưa xuất được.")
            mb.showerror("Kiểm tra tư liệu", val[:780])
            continue
        dest, k = val
        if k:
            assign(k, dest)
            book.select(one)
        status.set("Đã gắn clip vào mẫu." if k else "Đã lưu tại ThanhPham / " + Path(dest).name)
        if mb.askyesno("Hoàn tất", "Đã lưu " + Path(dest).name + ". Xem ngay?"):
            show(dest)
    root.after(160, poll)


def quitapp():
    if not running or mb.askyesno(
        "Dừng chờ?",
        "Đóng khi đang xử lý có thể làm dở tệp xuất. Lệnh đã gửi fal vẫn có thể bị tính phí. Đóng?",
    ):
        root.destroy()


root.protocol("WM_DELETE_WINDOW", quitapp)

choose = row(one, 3)
ttk.Label(choose, text="Kiểu dựng     ", font=("Segoe UI Semibold", 11)).pack(side="left")
formatbox = ttk.Combobox(
    choose,
    state="readonly",
    width=43,
    values=["15 giây   /   Một áo, hai cách mặc", "17 giây   /   Hai cột và lời giới thiệu"],
)
formatbox.current(0)
formatbox.pack(side="left")
label(
    one,
    "Thay từng ảnh bằng ảnh dọc hoặc clip dọc 4–6 giây. Cảnh chưa thay sẽ dùng ảnh mẫu.",
    color=gray,
    wraplength=580,
)
replacements = {}
names = {}
custom = {}


def assign(k, path):
    if path:
        replacements[k] = Path(path)
    else:
        replacements.pop(k, None)
    change(names[k], short(path, 25) if path else "Ảnh mẫu")


def replace(k):
    path = pick("Chọn ảnh hoặc clip", pic + " " + vid, APP)
    if path:
        assign(k, path)


for k, name in enumerate(heads, 1):
    f = row(one, 6)
    ttk.Label(f, text=f"0{k}   " + name, width=17, font=("Segoe UI Semibold", 10)).pack(side="left")
    btn(f, "Thay…", lambda i=k: replace(i))
    names[k] = ttk.Label(f, text="Ảnh mẫu", foreground=gray)
    names[k].pack(side="left")
    btn(f, "Đặt lại", lambda i=k: assign(i, None), side="right")


def textedit():
    win = tk.Toplevel(root)
    win.title("Chữ trên phim  /  Giữ câu ngắn để vừa khung")
    win.transient(root)
    win.grab_set()
    fields = {}
    texts = (
        paired.CAPTIONS
        if formatbox.current() == 1
        else [
            x
            for x in (APP / "app/chu.ass").read_text(encoding="utf-8-sig").splitlines()
            if x.startswith("Dialogue: 1,")
        ]
    )
    for i, l in enumerate(texts):
        key = l.split("}")[-1]
        ttk.Label(win, text=key, wraplength=290).grid(row=i, column=0, padx=12, pady=2, sticky="w")
        box = ttk.Entry(win, width=44)
        box.insert(0, custom.get(key, key))
        box.grid(row=i, column=1, padx=12, pady=2)
        fields[key] = box

    def save():
        custom.update({k: b.get() for k, b in fields.items()})
        win.destroy()

    ttk.Button(win, text="Áp dụng", command=save).grid(row=len(fields), column=1, pady=8)


f = row(one, 12)
btn(f, "Sửa chữ trên phim", textedit)
actions.append(
    btn(
        f,
        "Xuất video",
        lambda: work(
            lambda cb, a=replacements.copy(), m=song, c=custom.copy(), fn=(paired if formatbox.current() == 1 else lookbook).make: (
                fn(a, m, cb, copy=c)
            )
        ),
        True,
        side="right",
    )
)
label(
    one,
    "Mẫu 15 giây phát chuyển động ở cảnh toàn màn hình. Mẫu 17 giây giữ hai cột và 5 đoạn chữ. Nhạc mẫu dài 15 giây.",
    color=gray,
    wraplength=565,
)

label(two, "Chọn đoạn và nối cảnh", 16, True)
label(
    two,
    "Chọn clip theo thứ tự dựng. Bộ cắt lược đoạn đen, ít chuyển động, trùng hình và bỏ tiếng gốc. Mỗi cảnh giữ tối đa 3,2 giây.",
    color=gray,
    wraplength=567,
)
files = []
lst = tk.Listbox(
    two,
    height=7,
    selectmode="extended",
    bg="#fffefb",
    fg=ink,
    relief="flat",
    highlightthickness=1,
    highlightbackground="#ddd4c7",
    selectbackground=wine,
)
lst.pack(fill="x", pady=8)


def addfiles():
    paths = fd.askopenfilenames(
        title="Chọn một hoặc nhiều clip", initialdir=CLIPS, filetypes=[("Video", vid)]
    )
    for p in paths:
        if p not in files:
            files.append(p)
            lst.insert("end", short(p, 65))


def drop():
    for i in reversed(lst.curselection()):
        files.pop(i)
        lst.delete(i)


def shift(step):
    ids = lst.curselection()
    if len(ids) != 1:
        return
    i = ids[0]
    j = i + step
    if 0 <= j < len(files):
        files[i], files[j] = files[j], files[i]
        lst.delete(0, "end")
        for p in files:
            lst.insert("end", short(p, 65))
        lst.selection_set(j)


f = row(two, 3)
btn(f, "Thêm clip", addfiles)
btn(f, "Lên", lambda: shift(-1))
btn(f, "Xuống", lambda: shift(1))
btn(f, "Bỏ khỏi danh sách", drop)
limits = row(two, 9)
ttk.Label(limits, text="Tối đa   ").pack(side="left")
duration = ttk.Combobox(limits, state="readonly", values=["10", "15", "17", "20", "30"], width=4)
duration.current(1)
duration.pack(side="left")
ttk.Label(limits, text="  giây").pack(side="left")


def startcut():
    if not files:
        return mb.showinfo("Thiếu tư liệu", "Hãy thêm ít nhất một clip.")
    work(lambda cb, a=files.copy(), n=int(duration.get()), m=song: cut.edit(a, n, m, cb))


actions.append(btn(limits, "Tự cắt và xuất", startcut, True, "right"))
label(
    two,
    "Có thể ngắn hơn nếu thiếu cảnh. Tệp CSV đi kèm ghi mốc cắt của từng clip.",
    color=gray,
    wraplength=570,
)

label(three, "Kling 3.0 Pro qua fal", 16, True)
label(
    three,
    "Tác vụ trả phí riêng. Chỉ gửi ảnh và 4 giây đầu của clip mẫu chuyển động nếu có. Khóa API dùng trong bộ nhớ cho lần chạy này.",
    color=gray,
    wraplength=575,
)
g = row(three, 3)
slot = ttk.Combobox(g, values=heads, state="readonly", width=17)
slot.current(1)
slot.pack(side="left", padx=(0, 8))
photo = None
ref = None


def pickphoto():
    global photo
    p = pick("Ảnh 9:16 để tạo chuyển động", pic, APP / "Anh")
    if p:
        photo = Path(p)
        change(pname, short(p, 19))
        preview_photo(p)


def resetref(p=None):
    global ref
    ref = Path(p) if p else None
    change(cost, "Ước tính 0,672 USD" if p else "Ước tính 0,448 USD")
    change(refname, short(p, 24) if p else "Chỉ dùng ảnh")


btn(g, "Đổi ảnh…", pickphoto)
pname = ttk.Label(g)
pname.pack(side="left")
g = row(three, 4)
btn(g, "Thêm động tác…", lambda: resetref(pick("Video do bạn quay, tối thiểu 4 giây", vid)))
btn(g, "Bỏ clip", resetref)
refname = ttk.Label(g, text="Chỉ dùng ảnh", foreground=gray)
refname.pack(side="left")
txt = tk.Text(three, height=5, wrap="word", font=("Segoe UI", 10), padx=8, pady=5, relief="flat")
txt.pack(fill="x", pady=5)


def resetpic(*_):
    global photo
    i = slot.current()
    photo = cloud.still(i + 1)
    change(pname, photo.name)
    txt.delete("1.0", "end")
    txt.insert("1.0", cloud.SHOTS[i] + cloud.SUFFIX)
    if book.index("current") == 2:
        preview_photo(photo)


slot.bind("<<ComboboxSelected>>", resetpic)
resetpic()


def onTab(e):
    preview_photo(photo if book.index("current") == 2 else cloud.still(0))


book.bind("<<NotebookTabChanged>>", onTab)
g = row(three, 3)
btn(g, "Tài khoản và khóa fal ↗", lambda: webbrowser.open("https://fal.ai/dashboard/keys"))
cost = ttk.Label(g, text="Ước tính 0,448 USD", foreground=wine, font=("Segoe UI Semibold", 11))
cost.pack(side="right")


def getkey():
    return os.getenv("FAL_KEY") or simpledialog.askstring(
        "Khóa fal", "Dán khóa API fal tại đây. Không lưu khóa vào tệp.", show="•", parent=root
    )


def send():
    k = slot.current() + 1
    prompt = txt.get("1.0", "end").strip()
    if not prompt:
        return mb.showinfo("Thiếu mô tả", "Nhập chuyển động cho cảnh.")
    notice = (
        f"Gửi ảnh {photo.name}"
        + (f" và 4 giây đầu (bỏ tiếng) của {ref.name}" if ref else "")
        + f" cùng mô tả lên fal. Tạo một clip 4 giây. Phí ước tính {cloud.cost(ref):.3f} USD từ số dư. Giá thực tế do fal quyết định. Tiếp tục?"
    )
    if not mb.askyesno("Xác nhận gửi và tính phí", notice, default="no"):
        return
    key = getkey()
    if key:
        work(lambda cb, p=photo, r=ref: cloud.submit(key, p, prompt, k, r, cb), k)


def resume():
    path = pick("Chọn tác vụ cũ để tải kết quả", "*.json")
    if not path:
        return
    key = getkey()
    if key:
        k = next(
            (i for i in range(1, 5) if Path(path).name.startswith(f"{i:02d}_")), slot.current() + 1
        )
        work(lambda cb: cloud.receive(key, path, cb), k)


g = row(three, 3)
actions.append(btn(g, "Tải lại từ JSON", resume))
actions.append(btn(g, "Tạo một cảnh 4 giây", send, True, "right"))
label(
    three,
    "Kiểm tra giá trước khi gửi. Kết nối fal trong chat và khóa API của ứng dụng là hai cách dùng riêng.",
    color=gray,
    wraplength=570,
)
if __name__ == "__main__":
    if "--test" in sys.argv:
        root.withdraw()
        for frame in [one, two, three]:
            book.select(frame)
            root.update_idletasks()
            print(frame.winfo_reqwidth(), frame.winfo_reqheight())
        root.destroy()
    else:
        poll()
        root.mainloop()
