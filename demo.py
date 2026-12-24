"""Tạo dữ liệu kiểm thử ngoại tuyến từ bảng màu có sẵn của FFmpeg."""

from pathlib import Path
import shutil
from phoi import ff


def prepare(dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for file, generator in [
        ("vong-tay.png", "testsrc2=s=1146x1374"),
        ("can-canh.png", "smptebars=s=942x1672"),
        ("co-tay.png", "testsrc=s=942x1672"),
    ]:
        if not (dest / file).exists():
            ff(["-f", "lavfi", "-i", generator, "-frames:v", "1", "-update", "1", dest / file])
    for name in ["mau.json", "bon-kieu.json"]:
        if not (dest / name).exists():
            shutil.copyfile(Path(__file__).resolve().parent / "examples" / name, dest / name)
    return dest / "mau.json"


if __name__ == "__main__":
    print(prepare(Path(__file__).resolve().parent / "Mau"))
