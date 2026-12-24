"""Thử giọng VieNeu-TTS với các câu mở đầu của dự án."""

import argparse
from pathlib import Path

base = Path(__file__).resolve().parent
voices = [
    "Hải Đăng",
    "Phạm Tuyên",
    "Quốc Tuấn",
    "Xuân Vĩnh",
    "Adam",
    "Thái Sơn",
    "Thiện Minh",
    "Adam bựa",
]
lines = [
    "Anh em cổ tay nhỏ ấy, thử cái vòng này xem. Bình thường mình cứ nghĩ là đeo vòng hoa thì hơi điệu, thế mà lên tay lại đẹp phết anh em ạ.",
    "Anh em nào cổ tay nhỏ mà đeo mấy cái vòng bản to cứ thấy nó thô thô ấy, thì thử sang cái mẫu này xem. Cái mặt hoa nó bé xíu thôi, mà phối với sơ mi trắng lại hợp phết.",
    "Có anh em nào giống mình không? Đeo đồng hồ thì vướng, mà bỏ ra thì cứ thấy tay nó trống trống. Thử cái vòng này với sơ mi trắng đi, nhìn đơn giản mà hợp phết anh em ạ.",
]
lines.extend(
    [
        "Thề, lúc đầu nhìn cái vòng này mình cũng chê. Xong đeo thử với cái áo sơ mi trắng thì lại thấy hợp phết. Anh em nhìn này, cái bông hoa nó bé tí thôi, lên tay nhìn vừa xinh.",
        "Nhìn mỗi cái vòng thì mình cũng tưởng là hơi điệu đấy. Nhưng mà anh em nhìn lúc đeo lên tay này, phối với cái áo sơ mi trắng thôi mà hợp phết nhờ.",
        "Tay bé mà đeo mấy cái vòng xích to ấy, nhìn nó cứ sai sai. Anh em thử cái này xem. Cái bông hoa nó bé tí thôi, đeo với sơ mi trắng nhìn hợp phết.",
        "Cái vòng này mà chỉ nhìn mỗi ảnh sản phẩm thì chắc mình lướt qua luôn đấy. Nhưng mà anh em nhìn lúc đeo lên tay này. Đi với cái áo sơ mi trắng, nhìn hợp phết nhờ.",
    ]
)
lines.extend(
    [
        "Mới nhìn, mình cũng tưởng cái vòng này hơi điệu. Nhưng mà anh em nhìn lúc đeo lên tay này. Có mỗi cái áo sơ mi trắng thôi mà nhìn hợp phết nhờ.",
        "Cổ tay nhỏ mà đeo mấy cái vòng xích to ấy, trông nó cứ nặng nặng. Anh em thử cái vòng này xem. Đeo với sơ mi trắng, xắn tay áo lên một tí là đẹp rồi.",
        "Không biết anh em thế nào, chứ nhìn ảnh thì mình chê cái vòng này điệu. Mà lúc đeo lên tay, phối với cái sơ mi trắng thế này lại thấy đẹp phết.",
    ]
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "takes", nargs="*", help="Ba chữ số lần lượt chỉ giọng, câu và lần thử. Ví dụ 370."
    )
    args = parser.parse_args()
    if not args.takes:
        for index, item in enumerate(voices):
            print(index, item)
        for index, item in enumerate(lines):
            print(index, item)
        return
    for name in args.takes:
        if (
            len(name) != 3
            or not name.isascii()
            or not name.isdecimal()
            or int(name[0]) >= len(voices)
        ):
            parser.error("Mã gồm 3 chữ số, chữ số đầu từ 0 đến 7.")
    import numpy as np
    import soundfile as sf
    from vieneu import Vieneu

    v = Vieneu(backend="onnx", precision="int8")
    for name in args.takes:
        i, j, _ = map(int, name)
        dst = base / (name + ".wav")
        if dst.exists():
            continue
        x = np.asarray(v.infer(lines[j], voice=voices[i]), dtype=np.float32).ravel()
        active = np.flatnonzero(np.abs(x) > 0.011 * np.max(abs(x), initial=0))
        if not len(active):
            raise ValueError("Không có tiếng trong mẫu " + name)
        x = x[max(0, active[0] - 2400) : active[-1] + 4600].copy()
        x *= min(0.94 / max(abs(x)), 0.137 / np.mean(x * x) ** 0.5)
        print(name, voices[i], round(len(x) / 48000, 3), flush=True)
        sf.write(dst, x, 48000)


if __name__ == "__main__":
    main()
