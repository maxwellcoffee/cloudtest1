"""The printed grain of the plank floor: play/house/planks.webp, read by play/house/light.js (PLANKS).

    v/bin/python REPO/house/planks.py [preview.png]

Six boards side by side, each .15 m wide and 2.4 m long (it runs on without a seam), .6 mm a pixel across the grain, 2.3 mm along it. No joints and no tone of their own: the shader gives every
real board its own picture, place, direction and tone, and draws the joints, so nothing repeats and a joint stays thin and soft at any distance.
red: brightness of the grain (.5 = the plain colour of the board, 1 = twice that), green: gloss (dull pores), blue: a trace of warmth."""
import pathlib, sys
import numpy as np
from PIL import Image
N, W, H, BW, BL = 6, 256, 1024, .15, 2.4
r = np.random.default_rng(17); S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def field(lx, ly, n=1):
    """noise with waves of about lx metres across and ly metres along; runs on at the ends of the board"""
    w, h = W * 2, H; f = np.fft.fft2(r.normal(size=(h, w))); kx = np.fft.fftfreq(w, BW / W)[None]; ky = np.fft.fftfreq(h, BL / H)[:, None]; f *= np.exp(-((kx * lx) ** 2 + (ky * ly) ** 2) * 2.2); f[0, 0] = 0; a = np.fft.ifft2(f).real[:, :W]; return (a - a.mean()) / a.std()
def lines(l, n=4096):
    """a row of lines about l metres wide, as a function of the place across the board (-.1 .. .25 m)"""
    f = np.fft.rfft(r.normal(size=n)); k = np.fft.rfftfreq(n, .35 / n); a = np.fft.irfft(f * np.exp(-(k * l) ** 2 * 1.6), n); a = (a - a.mean()) / a.std(); return lambda x: np.interp(x, np.linspace(-.1, .25, n), a)
tone, gloss, warm = [], [], []; KNOTS = {1: (.052, .62, .0085), 4: (.103, 1.75, .0065)}      # board -> across, along, size: two in six boards of 2.4 m
for b in range(N):
    x = np.broadcast_to((np.arange(W) + .5) / W * BW, (H, W)).copy(); y = np.broadcast_to(((np.arange(H) + .5) / H * BL)[:, None], (H, W))
    u = x + .0035 * field(9, .75) + .0022 * field(.05, .45) + .0007 * field(.012, .14); core = 0
    if b in KNOTS:   # the grain flows round a knot
        kx, ky, s = KNOTS[b]; dy = (y - ky + BL / 2) % BL - BL / 2; dx = x - kx; d = np.hypot(dx / s, dy / (s * 2.1)); push = s * 1.5 * np.exp(-(dy / (s * 4.5)) ** 2); u = u - np.tanh(dx / s) * push * np.exp(-abs(dx) / (s * 4)); core = np.exp(-d ** 2 * 1.1); ringk = np.cos(d * 9) * np.exp(-d ** 2 * .7)
    fade = lambda lx, ly: S(-1.3, 1.2, field(lx, ly))                       # lines come and go along the board, but slowly
    fine, thin, mid, wide = lines(.0011)(u), lines(.0024)(u), lines(.0062)(u), lines(.022)(u); pore = np.clip(field(.0010, .030) - 1.35, 0, 1.6)
    dark = np.clip(lines(.0019)(u) - .85, 0, 1.6) * fade(.006, .35)          # single dark lines, 1 to 3 mm, a hand to an arm long
    t = 1 + .042 * fine * fade(.02, .30) + .050 * thin * (.5 + fade(.02, .5)) + .055 * mid * (.45 + .9 * fade(.03, .45)) + .024 * wide * (.4 + .8 * fade(.05, .8)) - .105 * dark - .05 * pore
    if b in KNOTS: t = t * (1 - .38 * core) * (1 + .07 * ringk)
    t = t / t.mean(0).mean(); tone.append(t); gloss.append(np.clip(.62 + .10 * mid + .10 * thin - .28 * dark - .30 * pore - .3 * core, 0, 1)); warm.append(np.clip(.5 - .10 * mid + .12 * np.clip(1 - t, 0, 1) * 3 + .06 * wide, 0, 1))
a = np.stack([np.concatenate(q, 1) for q in (np.array(tone) * .5, gloss, warm)], -1); im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
out = pathlib.Path(__file__).resolve().parent.parent / "play" / "house" / "planks.webp"; im.save(out, quality=84, method=6); print(out.name, im.size, out.stat().st_size, "bytes; contrast", [round(float(t.std()), 3) for t in tone])
if len(sys.argv) > 1: g = np.clip(a[..., :1] * 2 * np.array([[[104, 94, 87]]]), 0, 255).astype(np.uint8); Image.fromarray(g).resize((W * N // 2, H * 2), Image.BOX).crop((0, 0, 768, 900)).save(sys.argv[1])
