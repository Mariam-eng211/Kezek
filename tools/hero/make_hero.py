"""Build the Overview hero: an evening field with mountains and the Kezek drone hovering in front.

The background is painted with numpy (sky, Tian Shan-like ridges, a patchwork of plots in
perspective), blurred like a shallow-focus photo, then the drone layer from render.js is
composited on top and the whole frame is graded. Nothing here comes from a photo or a dataset.

Looping video, 8 s at 24 fps (H.264 MP4, or VP9 if the name ends in .webm). The hover and the
blades repeat exactly, so the loop has no seam. Its first frame is the poster shown while it loads:
    node tools/hero/render.js frames "w=2400&h=1350&ss=1.6&dist=13.6&tx=-1.0&ty=0.2&env=0.4&exp=0.82" --frames 192
    python tools/hero/make_hero.py --video frames app/static/hero.mp4
    python tools/hero/make_hero.py frames/f0000.png app/static/hero.jpg

A single still: render.js without --frames writes one PNG; pass it to make_hero.py the same way.

Needs numpy, scipy and Pillow, and ffmpeg for the video (dev only: the app only reads the files).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d

W, H = 2400, 1350
RNG = np.random.default_rng(11)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = X / W, Y / H                       # 0..1


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.float32) / 255


def noise2(shape, cells, seed):
    r = np.random.default_rng(seed).random((max(2, cells[0]), max(2, cells[1]))).astype(np.float32)
    return np.asarray(Image.fromarray(r, "F").resize((shape[1], shape[0]), Image.BICUBIC), np.float32)


def fbm2(shape, base, octaves, seed, aspect=1.0):
    out, amp, tot = np.zeros(shape, np.float32), 1.0, 0.0
    for o in range(octaves):
        cy, cx = max(2, int(base * 2 ** o)), max(2, int(base * 2 ** o / aspect))
        out += amp * noise2(shape, (cy, cx), seed + o)
        tot += amp
        amp *= 0.5
    return out / tot


def fbm1(n, base, octaves, seed):
    out, amp, tot = np.zeros(n, np.float32), 1.0, 0.0
    rng = np.random.default_rng(seed)
    for o in range(octaves):
        k = int(base * 2 ** o) + 2
        pts = rng.random(k).astype(np.float32)
        out += amp * np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
        tot += amp
        amp *= 0.52
    return out / tot


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim == 2:
        t = t[..., None]
    return a * (1 - t) + b * t


# ---------------------------------------------------------------- sky
SUN = (0.34, 0.50)
img = np.zeros((H, W, 3), np.float32)
top, mid, hor = hexc("#7E8796"), hexc("#CFA88D"), hexc("#F1C79E")
t = np.clip(V / 0.55, 0, 1)
img[:] = mix(mix(top, mid, np.clip(t * 1.6, 0, 1)), hor, np.clip((t - 0.55) / 0.45, 0, 1) ** 1.4)
d_sun = np.sqrt(((U - SUN[0]) * 1.6) ** 2 + (V - SUN[1]) ** 2)
img = mix(img, hexc("#FFE6C4"), np.exp(-d_sun * 5.0) * 0.85)
img += hexc("#FFF4E2") * (np.exp(-d_sun * 28) * 0.6)[..., None]
clouds = fbm2((H, W), 4, 7, 5, aspect=3.0)
cmask = np.clip((clouds - 0.52) * 3.2, 0, 1) * np.clip(1 - V / 0.5, 0, 1) ** 0.8
img = mix(img, hexc("#E9C4A8"), cmask * 0.55)
img = mix(img, hexc("#8C8A92"), np.clip((clouds - 0.62) * 4, 0, 1) * np.clip(1 - V / 0.35, 0, 1) * 0.35)

# ---------------------------------------------------------------- ridges (far to near)
haze = hexc("#E5BC98")
ridges = [  # base y, amplitude, colour, haze, seed, roughness base
    (0.505, 0.16, "#9E8484", 0.52, 21, 3),
    (0.565, 0.085, "#8E6E62", 0.42, 22, 5),
    (0.605, 0.045, "#6A5246", 0.25, 23, 9),
]
shade = fbm2((H, W), 10, 6, 31, aspect=1.4)
for base, amp, col, hz, seed, rb in ridges:
    prof = fbm1(W, rb, 6, seed)
    prof = (prof - prof.min()) / (prof.max() - prof.min())
    ridge = (base - amp * prof) * H
    below = Y >= ridge[None, :]
    soft = np.clip((Y - ridge[None, :]) / 2.0, 0, 1)
    c = hexc(col)
    layer = np.broadcast_to(c, img.shape).copy()
    slope = gaussian_filter1d(np.gradient(gaussian_filter1d(prof, 18)), 6)[None, :] * W / 22
    rim = np.clip(1 - (Y - ridge[None, :]) / (amp * H * 0.5 + 8), 0, 1)
    layer *= (1 + np.clip(slope, -0.2, 0.2)[..., None] * 0.5 + (shade[..., None] - 0.5) * 0.35
              + rim[..., None] * 0.08)
    if amp > 0.12:   # snow catching the evening light on the high peaks
        snow = np.clip(((ridge[None, :] + amp * H * 0.35) - Y) / (amp * H * 0.35), 0, 1) * (prof[None, :] > 0.55)
        layer = mix(layer, hexc("#F6DCCB"), snow * 0.8 * np.clip((shade - 0.4) * 6, 0, 1))
    layer = mix(layer, haze, hz)
    img = np.where(below[..., None], mix(img, layer, soft), img)

# tree line on the horizon
HZ = 0.622
bumps = HZ * H - (fbm1(W, 140, 3, 41) * 0.018 + fbm1(W, 12, 3, 42) * 0.01) * H
img = np.where((Y >= bumps[None, :])[..., None], mix(hexc("#3F3A2E"), haze, 0.22), img)

# ---------------------------------------------------------------- ground: plots in perspective
gy = Y - HZ * H
gnd = gy > 0
depth = 300.0 / np.maximum(gy, 0.6)                    # world distance
wx = (X - W * 0.55) * depth / 300.0 * 0.9 + 0.63      # world x
cell = 1.7
ix, iz = np.floor(wx / cell + 0.3 * np.sin(depth / 7)), np.floor(depth / (cell * 0.8))
h = (ix * 73856093 + iz * 19349663) % 997 / 997.0
palette = np.array([hexc(c) for c in ("#6B7238", "#7E8340", "#5A6232", "#A88C4C", "#B89A5C",
                                      "#715841", "#8A7A48", "#646A3A", "#9C8250")])
pc = palette[(h * len(palette)).astype(int) % len(palette)]
rowdir = (h * 7 % 1) > 0.5
coord = np.where(rowdir, wx, depth)
fade = np.clip(1 - depth / 25, 0, 1)
rows = 1 + 0.18 * np.sin(coord * 2 * np.pi / 0.14)[..., None] * fade[..., None]
fx, fz = (wx / cell + 0.3 * np.sin(depth / 7)) % 1, (depth / (cell * 0.8)) % 1
edge = np.minimum(np.minimum(fx, 1 - fx) * cell, np.minimum(fz, 1 - fz) * cell * 0.8)
paths = np.clip(edge / 0.06, 0, 1)[..., None] * 0.35 + 0.65
ground = pc * rows * (0.6 + 0.4 * paths)
ground *= (0.92 + 0.16 * fbm2((H, W), 30, 3, 51))[..., None]
light = np.clip(1 - gy / (H * (1 - HZ)), 0, 1)        # backlit: brighter near the horizon
ground *= (0.42 + 0.58 * light ** 1.6)[..., None]
glare = np.exp(-(((U - SUN[0]) * 2.2) ** 2)) * np.exp(-gy / 45)
ground = mix(ground, hexc("#F3C89B"), glare * 0.55)
ground = mix(ground, haze, np.clip(1 - np.exp(-depth / 45), 0, 1) * 0.85)
img = np.where(gnd[..., None], ground, img)

# ---------------------------------------------------------------- depth of field
levels = [4, 7, 11, 18, 28]
blurred = [np.stack([gaussian_filter(img[..., k], s) for k in range(3)], -1) for s in levels]
want = np.where(V < HZ, 4.2, 4.2 + (np.clip((V - HZ) / (1 - HZ), 0, 1) ** 1.3) * 26)
out = np.zeros_like(img)
for i in range(len(levels) - 1):
    lo, hi = levels[i], levels[i + 1]
    w = np.clip((want - lo) / (hi - lo), 0, 1)
    seg = (want >= lo) & ((want < hi) | (i == len(levels) - 2))
    out = np.where(seg[..., None], mix(blurred[i], blurred[i + 1], w), out)
out = np.where((want < levels[0])[..., None], blurred[0], out)

# ---------------------------------------------------------------- drone and grade
BG = out
LUM = BG.mean(-1)
BLOOM = np.stack([gaussian_filter(BG[..., k] * np.clip((LUM - 0.72) * 3, 0, 1), 40) for k in range(3)], -1)
VIG = 1 - 0.45 * np.clip(np.sqrt(((U - 0.5) * 1.2) ** 2 + ((V - 0.42) * 1.1) ** 2) - 0.22, 0, 1) ** 1.4
GRAIN = RNG.normal(0, 0.012, BG.shape).astype(np.float32)   # the same grain in every frame


def frame(layer_path: str | Path | None) -> Image.Image:
    """Background + one drone layer (RGBA from render.js), graded like one photo."""
    img = BG
    if layer_path:
        layer = Image.open(layer_path).convert("RGBA").resize((W, H), Image.LANCZOS)
        dl = np.asarray(layer, np.float32) / 255
        a = dl[..., 3:4]
        # light wrap: a little of the bright sky bleeds over the drone's edges
        wrap = gaussian_filter(a[..., 0], 6)[..., None]
        rgb = dl[..., :3] + (1 - wrap) * a * BG * 0.18
        img = BG * (1 - a) + rgb * a
    img = (img + BLOOM * 0.35) * VIG[..., None]     # bloom comes from the bright sky behind
    img = mix(img, img * hexc("#FFE9D2") * 1.04, 0.5)          # warm evening tone
    img = img + GRAIN
    return Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.02) * 255).astype(np.uint8))


def video(frames_dir: str, dest: str, fps: int = 24, size=(1920, 1080)):
    files = sorted(Path(frames_dir).glob("f*.png"))
    codec = (["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "36", "-row-mt", "1", "-deadline", "good"]
             if dest.endswith(".webm") else
             ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-movflags", "+faststart"])
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", *codec,
                           "-pix_fmt", "yuv420p", "-an", dest], stdin=subprocess.PIPE)
    for k, f in enumerate(files):
        ff.stdin.write(frame(f).resize(size, Image.LANCZOS).tobytes())
        if k % 24 == 0:
            print("frame", k, "of", len(files))
    ff.stdin.close()
    ff.wait()
    print("wrote", dest, f"{Path(dest).stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--video":
        video(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "hero.mp4")
    else:
        dest = sys.argv[2] if len(sys.argv) > 2 else "hero.jpg"
        final = frame(sys.argv[1] if len(sys.argv) > 1 else None)
        final.save(dest, quality=84, optimize=True, progressive=True)
        print("wrote", dest, final.size)
