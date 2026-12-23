"""Bake a tiling stockinette knit (16 wales x 22 courses) as colour, normal and ARM maps."""
import pathlib
import numpy as np
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "web" / "assets"
S, W, C = 1024, 16, 22
y, x = np.mgrid[0:S, 0:S] / S
u, v = x * W, y * C
h, strand = np.zeros((S, S)), np.zeros((S, S))
for wale in (-1, 0, 1):
    for course in range(-2, 3):
        for side in (-1, 1):                     # each stitch is a V of two slanted, bowed yarns
            fu, fv = u - np.floor(u) - wale, v - np.floor(v) - course
            t = np.clip((fv + 0.35) / 1.7, 0, 1)
            cx = 0.5 + side * (0.05 + 0.33 * t)
            d = np.hypot((fu - cx) / 0.165, np.clip(np.abs(fv - 0.5) - 0.85, 0, None) / 0.25)
            body = np.sqrt(np.clip(1 - d * d, 0, 1)) * (1 - 0.45 * t) + 0.12 * (1 - t)
            body = np.where(d < 1, body, 0)
            twist = 0.5 + 0.5 * np.sin(2 * np.pi * (fv * 3.2 + side * (fu - cx) * 3.4))
            m = body > h
            h, strand = np.where(m, body, h), np.where(m, twist, strand)
rng = np.random.default_rng(2)
f = np.fft.fftfreq(S) * S
k = np.hypot(*np.meshgrid(f, f))
fuzz = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(S, S))) * np.exp(-((k - 150) / 90) ** 2)))
fuzz /= fuzz.std()
heather = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(S, S))) * np.exp(-(k / 14) ** 2)))
heather /= heather.std()
z = h + 0.10 * strand * (h > 0) + 0.025 * fuzz
gx, gy = np.roll(z, -1, 1) - np.roll(z, 1, 1), np.roll(z, -1, 0) - np.roll(z, 1, 0)
n = np.stack([-gx * 7, gy * 7, np.ones_like(z)], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
save = lambda a, name, q: Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8)).save(OUT / name, quality=q, method=6)
ao = np.clip(0.25 + 0.85 * h, 0, 1)
col = (0.12 + 0.42 * h ** 0.7) * (1 + 0.05 * heather + 0.05 * fuzz + 0.10 * (strand - .5))
save(n * .5 + .5, "knit_nrm.webp", 90)
save(np.repeat(col[..., None], 3, -1), "knit_col.webp", 84)
save(np.stack([ao, np.clip(0.92 - 0.12 * h + 0.03 * fuzz, 0, 1), ao * 0], -1), "knit_arm.webp", 84)
lin = np.where(col <= .04045, col / 12.92, ((col + .055) / 1.055) ** 2.4)
print("mean linear luminance", lin.mean())
