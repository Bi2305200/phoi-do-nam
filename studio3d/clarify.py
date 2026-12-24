# Edit the pitch contour on the selected Sound take without adding material.
import parselmouth as pm, numpy as np, os, subprocess
from parselmouth.praat import call
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
s = pm.Sound("voice.wav").convert_to_mono()
p = s.to_pitch(0.005, 70, 365)
obj = call(s, "To Manipulation", 0.005, 70, 365)
pitch = call(obj, "Extract pitch tier")
call(pitch, "Remove points between", 0, s.duration)
zones = [
    ((0.43, 0.49, 0.55, 0.62, 0.66), (168, 174, 176, 170, 165)),
    ((0.835, 0.90, 0.99, 1.09, 1.16), (144, 149, 160, 180, 189)),
    ((1.354, 1.435, 1.525, 1.615, 1.70), (154, 179, 188, 186, 174)),
    ((2.34, 2.39, 2.44, 2.47, 2.52, 2.57, 2.62), (158, 155, 127, 110, 174, 195, 197)),
    ((4.235, 4.28, 4.34, 4.39, 4.43, 4.48, 4.55), (143, 136, 124, 114, 106, 101, 97)),
    ((5.23, 5.275, 5.36, 5.45, 5.54), (135, 153, 159, 155, 147)),
    ((9.34, 9.41, 9.47, 9.57, 9.63, 9.725), (144, 140, 150, 185, 193, 176)),
    ((10.585, 10.645, 10.71, 10.81, 10.9), (170, 174, 182, 186, 175)),
]
for t, f in zip(p.xs(), p.selected_array["frequency"]):
    if f <= 0:
        continue
    for times, fs in zones:
        if times[0] <= t <= times[-1]:
            f = np.interp(t, times, fs)
    call(pitch, "Add point", t, f * 0.91)
call([pitch, obj], "Replace pitch tier")
s = call(obj, "Get resynthesis (overlap-add)")
t = s.xs()
s.values[0, :] *= (
    1 - 0.78 * np.exp(-(((t - 2.471) / 0.021) ** 2)) - 0.65 * np.exp(-(((t - 4.47) / 0.046) ** 2))
)
s.save("treated.wav", "WAV")
subprocess.run(
    [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        "music.wav",
        "-i",
        "treated.wav",
        "-filter_complex",
        "[1:a]pan=stereo|c0=c0|c1=c0,volume=1.07[voice];[0:a][voice]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14.1:LRA=8:TP=-1.55,aresample=48000,apad,atrim=duration=13.133333[a]",
        "-map",
        "[a]",
        "-ar",
        "48000",
        "treated_mix.wav",
    ],
    check=True,
)
