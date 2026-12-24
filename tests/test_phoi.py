"""Kiểm tra vòng đời của dự án và đầu ra của FFmpeg trên Windows."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import phoi
from demo import prepare


class ProjectTests(unittest.TestCase):
    def test_timing(self):
        self.assertEqual(phoi.frames({"seconds": "3,5"}), 105)
        for seconds in [0, 0.2, 301]:
            with self.assertRaises(ValueError):
                phoi.frames({"seconds": seconds})

    def test_round_trip(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            file = folder / "dự án.json"
            image = str(folder / "ảnh.png")
            data = dict(scenes=[dict(left=image, seconds=1, text="Cổ tay")])
            phoi.save_project(data, file)
            raw = json.loads(file.read_text(encoding="utf-8"))
            self.assertEqual(raw["scenes"][0]["left"], "ảnh.png")
            self.assertEqual(phoi.project(file)["scenes"][0]["left"], image)
            self.assertEqual(data["scenes"][0]["left"], image)

    def test_invalid_input(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "empty.json"
            file.write_text('{"scenes":[]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                phoi.project(file)

    def test_offline_export(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            data = phoi.project(prepare(folder))
            self.assertEqual(sum(map(phoi.frames, data["scenes"])), 510)
            data["scenes"] = [data["scenes"][0], data["scenes"][2]]
            for scene in data["scenes"]:
                scene["seconds"] = 0.4
            out = folder / "thử.mp4"
            phoi.render(data, out, report=lambda _: None)
            info = json.loads(
                subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)]
                )
            )
            self.assertEqual(len(info["streams"]), 1)
            video = info["streams"][0]
            self.assertEqual(
                [video[k] for k in ["codec_name", "width", "height", "nb_frames"]],
                ["h264", 1080, 1920, "24"],
            )
            with self.assertRaises(FileExistsError):
                phoi.render(data, out)
