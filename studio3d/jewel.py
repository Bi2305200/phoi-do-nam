import numpy as np, moderngl as gl, subprocess as sp, math, sys, os
from pathlib import Path
from PIL import Image
from math import pi, cos, sin, sqrt
from numpy import sin as sn, cos as cs

base = Path(__file__).resolve().parent
os.chdir(base)
vec = lambda *v: np.array(v, dtype="f")


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 0.00000001)


def rx(a):
    return vec([1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)])


def ry(a):
    return vec([cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)])


def rz(a):
    return vec([cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1])


def grid(m, n):
    return np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n), indexing="ij")


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), -1)


def draw_geo(P, mat, uv=None, ao=1, N=None):
    m, n = P.shape[:2]
    if N is None:
        N = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
    if uv is None:
        uv = np.zeros((m, n, 2))
    a = np.arange(m * n, dtype="i").reshape(m, n)[:-1, :-1]
    faces = np.stack([a, a + n, a + 1, a + 1, a + n, a + n + 1], -1).ravel().astype("u4")
    vertex = np.concatenate(
        [P, N, uv, np.broadcast_to(mat, (m, n))[..., None], np.broadcast_to(ao, (m, n))[..., None]],
        axis=-1,
    ).astype("f")
    geo.append((vertex.reshape(-1, 10), faces))


def tube(C, r, mat, ao=1, steps=10):
    t = unit(np.gradient(C, axis=0))
    k = unit(np.cross(t, vec(0, 1, 0) if abs(t[0, 1]) < 0.95 else vec(1, 0, 0)))
    j = np.cross(k, t)
    theta = np.linspace(0, 2 * pi, steps)[None, :, None]
    N = cs(theta) * j[:, None, :] + sn(theta) * k[:, None, :]
    draw_geo(C[:, None, :] + np.broadcast_to(r, len(C))[:, None, None] * N, mat, ao=ao, N=N)


def sphere(o, r, mat, ao=1, L=22):
    u, v = grid(L, L * 2)
    u = u * pi
    v = v * 2 * pi
    N = xyz(sn(u) * cs(v), sn(u) * sn(v), cs(u))
    draw_geo(o + N * r, mat, ao=ao, N=N)


def jewelry():
    A = np.linspace(0.294, 2 * pi - 0.162, 680)
    C = xyz(32 * sn(A), 0, 24.8 * cs(A))
    tube(C, 1.18 + 0.15 * cs(A) ** 16, 0, steps=48)
    at = vec(-5.35, 0, 25.17)
    R = ry(-0.134) @ rz(0.085)

    def form(p):
        return at + p @ R.T

    sphere(at, [2.7, 2.7, 1.06], 0, 0.6)
    for k in range(5):
        theta = pi / 2 + 2 * pi * k / 5
        u, v = grid(97, 109)

        def shape(x, y):
            # radial flutes and an upturned polished rim on each petal
            z = y * 2 - 1
            lens = (8.92 + 0.14 * sin(k * 3)) * x + 0.42
            width = (3.32 + 0.1 * cos(k)) * sn(pi * x) ** 0.67 * (0.65 + 0.74 * x)
            ridge = (
                0.052 * sn(z * 14 + 0.5) + 0.029 * sn(z * 28 + 0.55 * x) + 0.009 * sn(z * 67 + x)
            ) * (sn(pi * x) ** 0.5)
            h = (
                0.18
                + 1.57 * x * x
                + 0.85 * z * z * sn(pi * x) ** 0.63
                + ridge
                + 0.21 * x * sn(z * 2.1 + k)
                + 0.15 * sn(pi * x) * sn(z * 2.8)
            )
            p = xyz(lens, width * z, h)
            return form(p @ rz(theta).T)

        P = shape(u, v)
        # perpendicular radial normals
        draw_geo(P, 1, np.stack([u, v], -1), 0.43 + 0.57 * np.minimum(1, u * 2))
        back = P - vec(0, 0, 0.31)
        draw_geo(back, 0, ao=0.64)
        for side in [0, -1]:
            tube((P[:, side] + back[:, side]) * 0.5, 0.19, 0, 0.93, steps=10)
        for stripe in []:
            pts = shape(np.linspace(0.19, 0.94, 60), stripe) + vec(0, 0, 0.021)
            tube(pts, 0.032, 0, 0.81, steps=6)
    sphere(form(vec(0, 0, 0.94)), [1.67, 1.67, 0.77], 2, 0.87)
    for i in range(12):
        a = i * 2 * pi / 12
        d = 1.87 + 0.23 * (i % 2)
        h = 2.24 + 0.29 * sin(i * 2)
        C = xyz(
            np.linspace(0.5, d, 8) * cos(a), np.linspace(0.5, d, 8) * sin(a), np.linspace(1, h, 8)
        )
        tube(form(C), 0.125, 2, 0.9, steps=9)
        sphere(form(C[-1]), 0.27, 2, 1, 11)
    for i in range(7):
        a = 2 * pi * i / 7
        sphere(form(vec(0.82 * cos(a), 0.82 * sin(a), 2.18)), 0.45, 2, 0.96, 13)
    sphere(form(vec(0, 0, 2.6)), 0.97, 2, 1, 16)
    # tapered flower bud across the opening
    u, v = grid(79, 110)
    p = 2 * pi * v + 0.34 * u
    radius = 2.37 * sn(pi * (u**1.26)) ** 0.72
    x = 3.62 + 7.22 * u
    shape = radius * (1 + 0.048 * cs(p * 6) - 0.062 * ((1 - cs(6 * p)) * 0.5) ** 15)
    P = xyz(x, shape * sn(p), 24.48 - 1.08 * (u - 0.58) + shape * cs(p))
    draw_geo(P, 0, ao=0.82 + 0.18 * (1 + cs(p * 6)) * 0.5)


def arm_geo():
    u, v = grid(578, 173)
    u = u * 1.40 - 0.125
    # Wrist, back of hand and shirt cuff cross sections in millimeters.
    y = (0.56 - u) * 192
    a = (v - 0.5) * 2 * pi
    line = [
        (0, 48, 874),
        (0.031, 50, 875),
        (0.066, 61, 870),
        (0.11, 86, 843),
        (0.162, 117, 813),
        (0.206, 142, 787),
        (0.247, 177, 753),
        (0.265, 186, 744),
        (0.289, 192, 736),
        (0.32, 192, 730),
        (0.355, 195, 731),
        (0.42, 199, 737),
        (0.48, 196, 744),
        (0.56, 189, 753),
        (0.63, 180, 760),
        (0.72, 173, 767),
        (0.78, 167, 773),
        (0.792, 166, 774),
        (0.80, 142, 795),
        (0.92, 124, 812),
        (1, 117, 820),
    ]
    vals = np.array(line).T
    l = np.interp(u, vals[0], vals[1])
    r = np.interp(u, vals[0], vals[2])
    radius = (r - l) * 0.0546 + 5 * np.maximum(0, u - 1)
    X = sn(a) * radius
    Z = cs(a) * radius * 0.759 - 0.25
    # Tapered forearm and slightly convex hand plane
    P = xyz(X, y, Z)
    uv = np.stack(
        [(0.5 * (r + l) + sn(a) * (r - l - 13) * 0.5) / 941, np.clip(u, 0.002, 0.998)], -1
    )
    draw_geo(P, 3, uv, 1, unit(xyz(sn(a) * 0.759, 0, cs(a))))


def mesh():
    vertex = []
    index = []
    offset = 0
    for V, I in geo:
        vertex.append(V)
        index.append(I + offset)
        offset += len(V)
    geo.clear()
    return glc.vertex_array(
        prog,
        [
            (
                glc.buffer(np.vstack(vertex).astype("f").tobytes()),
                "3f 3f 2f 1f 1f",
                "pos",
                "normal",
                "uv",
                "material",
                "ao",
            )
        ],
        glc.buffer(np.concatenate(index).astype("u4").tobytes()),
    )


def shaders():
    global prog, bg, quad
    prog = glc.program(
        vertex_shader=(base / "mesh.vert").read_text(),
        fragment_shader=(base / "metal.frag").read_text(),
    )
    bg = glc.program(
        vertex_shader="""#version 330
    out vec2 coord;
    void main(){vec2 v=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);coord=v;gl_Position=vec4(v,.99,1.);}
    """,
        fragment_shader=(base / "room.frag").read_text(),
    )
    quad = glc.vertex_array(bg, [])


def init(w, samples):
    global W, H, glc, geo, band, hand, target, output, atlas
    W = w
    H = round(w * 16 / 9)
    glc = gl.create_standalone_context(require=330)
    shaders()
    geo = []
    jewelry()
    band = mesh()
    arm_geo()
    hand = mesh()
    if Path("arm.png").is_file():
        with Image.open("arm.png") as src:
            img = src.convert("RGB")
            atlas = glc.texture(img.size, 3, img.tobytes())
    else:
        # Neutral mannequin surface when no personal wrist texture is present.
        atlas = glc.texture((1, 1), 3, bytes((166, 160, 155)))
    atlas.build_mipmaps()
    atlas.use(0)
    atlas.repeat_x = False
    atlas.repeat_y = False
    output = glc.simple_framebuffer((W, H), components=4)
    target = glc.simple_framebuffer((W, H), components=4, samples=samples)
    glc.enable(gl.DEPTH_TEST)


def d2r(d):
    return d * pi / 180


def ease(t):
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def stage(t):
    if os.environ.get("ANGLE") == "left":
        if t < 3.74:
            j = t / 3.74
            return False, 26 + 8 * j, -25 + 49 * j, 66 + 29 * j, 66, vec(0, 0, 1), vec(0, 0.014)
        if t < 5.61:
            return stage_main(t)
        if t < 9.34:
            j = (t - 5.61) / 3.73
            return False, -29 + 8 * j, 15 - 52 * j, -78 - 18 * j, 62, vec(0, 0, 0), vec(0, 0)
        j = (t - 9.34) / 3.8
        return (
            False,
            -41 + 44 * j,
            -31 + 45 * j,
            26 - 42 * j,
            35 + 11 * j,
            vec(0, 0, 24),
            vec(0.005, 0.044),
        )
    if os.environ.get("ANGLE") == "right":
        j = t / 13.13
        y = 17 * sin(t * 1.41 - 0.8)
        z = -18 + 8 * cos(t * 1.13)
        return True, 5 * cos(t * 1.5), y, z, 98 + 9 * cos(t * 1.38), vec(0, -4, 19), vec(0, 0.055)
    return stage_main(t)


def stage_main(t):
    # angle x y z, framing width, aim in bracelet space, screen offset
    if t < 1.37:
        a = t / 1.37
        j = 0.65 * (1 - (1 - a) ** 3) + 0.35 * a
        return (
            False,
            mix(-22, -14, j),
            mix(-27, 9, j),
            mix(-34, -9, j),
            mix(21.8, 39, j),
            vec(mix(-6, 0, j), 0, 25),
            vec(-0.015, 0.048),
        )
    if t < 3.74:
        a = (t - 1.37) / 2.37
        j = 0.26 * a + 0.74 * ease(a)
        return (
            True,
            -6 + 10 * j,
            mix(-24, 15, j),
            mix(-22, -9, j),
            mix(84, 94, j),
            vec(0, -2, 18),
            vec(0, 0.054),
        )
    if t < 4.67:
        j = (t - 3.74) / 0.93
        return (
            False,
            21 + 12 * j,
            19 - 16 * j,
            -14 + 12 * j,
            mix(20.2, 15, j),
            vec(7 - 0.72 * j, 0, 25),
            vec(0, 0.03),
        )
    if t < 5.61:
        j = (t - 4.67) / 0.94
        return (
            False,
            -33 + 18 * j,
            -13 + 20 * j,
            30 - 38 * j,
            mix(20.4, 24.6, j),
            vec(-5.35, 0, 25.7),
            vec(0, 0.055),
        )
    if t < 7.49:
        j = (t - 5.61) / 1.88
        return (
            False,
            52 - 24 * j,
            -41 + 63 * j,
            -34 + 72 * j,
            81 - 13 * j,
            vec(-2, 0, 3),
            vec(-0.007, 0.04),
        )
    if t < 9.34:
        j = (t - 7.49) / 1.85
        return (
            True,
            6 - 8 * j,
            -13 + 10 * j,
            24 - 13 * j,
            97 - 19 * j,
            vec(0, -9 + j * 9, 18),
            vec(0, 0.083),
        )
    if t < 11.21:
        j = (t - 9.34) / 1.87
        return (
            True,
            -6 + 7 * j,
            15 - 24 * j,
            -24 + 6 * j,
            60 + 37 * j,
            vec(0, 1, 23),
            vec(-0.008, 0.032),
        )
    j = min(1, (t - 11.21) / 3.79)
    return False, 36 + 16 * j, 10 - 50 * j, 39 + 65 * j, 79 - 6 * j, vec(0, 0, 2), vec(0, 0.01)


def frame(t):
    arm, x, y, z, width, aim, uv = stage(t)
    R = rz(d2r(z)) @ rx(d2r(x)) @ ry(d2r(y))
    target.use()
    target.clear(0.016, 0.02, 0.026, 1, depth=1)
    bg["time"].value = t
    bg["arm"].value = float(arm)
    quad.render(gl.TRIANGLES, vertices=3)
    prog["R"].write(np.ascontiguousarray(R.T).astype("f").tobytes())
    prog["width"].value = width
    prog["aim"].value = tuple(aim)
    prog["offset"].value = tuple(uv)
    prog["time"].value = t
    prog["isArm"].value = float(arm)
    if arm:
        hand.render()
    band.render()
    glc.copy_framebuffer(output, target)
    return output.read(components=3, alignment=1)


if __name__ == "__main__":
    mode = sys.argv[1]
    w = int(sys.argv[2])
    init(w, 4)
    if mode == "test":
        for i, t in enumerate(map(float, sys.argv[3:])):
            im = frame(t)
            sp.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "rawvideo",
                    "-s",
                    f"{W}x{H}",
                    "-pix_fmt",
                    "rgb24",
                    "-i",
                    "-",
                    "-vf",
                    "vflip",
                    "-frames:v",
                    "1",
                    f"test{i}.png",
                ],
                input=im,
                check=True,
            )
    else:
        fps = int(sys.argv[3])
        duration = float(sys.argv[4])
        pipe = sp.Popen(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-s",
                f"{W}x{H}",
                "-r",
                str(fps),
                "-pix_fmt",
                "rgb24",
                "-i",
                "-",
                "-vf",
                "vflip,scale=out_color_matrix=bt709,format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "15",
                "-threads",
                "6",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-movflags",
                "+faststart",
                mode,
            ],
            stdin=sp.PIPE,
        )
        for i in range(round(fps * duration)):
            pipe.stdin.write(frame(i / fps))
            if i % fps == 0:
                print(i // fps, flush=True)
        pipe.stdin.close()
        sys.exit(pipe.wait())
