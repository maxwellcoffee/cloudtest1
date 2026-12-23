"""Sculpt the head and neck as a signed-distance field and write it as OBJ for Sculta.

Local units are centimetres: +x = figure's left, +y = forward, +z = up, origin at
eye level. The surface is star-shaped about C, so it is sampled by casting one ray per grid
vertex; the grid is denser over the eyes, nose and mouth. bake_skin.py uses the same field and
the same (u, v) mapping, so texture and mesh line up.
"""
import sys
import numpy as np

C = np.array([0.0, 1.0, 0.0])     # ray origin
NU, NV = 320, 256                 # columns, rows
EYE = np.array([3.15, 6.75, 0.0]) # eyeball centre (mirrored in x)
EYE_R = 1.22


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def ell(p, c, r):
    q = p - np.array(c)
    r = np.array(r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def cap(p, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def bump(p, c, s):
    q = (p - np.array(c)) / np.array(s)
    return np.exp(-np.sum(q * q, axis=-1))


def lids(x):
    """Upper and lower lid heights for |x|, and the width mask of the almond opening."""
    t = np.clip((x - EYE[0]) / 1.52, -1, 1)       # -1 inner canthus .. +1 outer canthus
    a = np.clip(1 - np.abs(t) ** 2.2, 0, 1)
    tilt = 0.10 * t
    up = 0.43 * a * (1 + 0.10 * (1 - t)) + tilt
    lo = -0.40 * a * (1 + 0.12 * t) + tilt
    return up, lo


def field(p):
    q = p.copy()
    q[..., 0] = np.sqrt(q[..., 0] ** 2 + 0.01)     # mirror, rounded at the midline
    x, y, z = q[..., 0], q[..., 1], q[..., 2]

    # cranium and face mass
    d = ell(q, (0, -0.9, 3.9), (7.35, 9.3, 7.6))
    d = smin(d, ell(q, (0, 3.6, 3.4), (6.2, 5.75, 5.2)), 2.4)       # forehead
    d = smin(d, ell(q, (0, 2.6, -3.6), (5.6, 6.0, 6.2)), 2.2)       # mid face
    d = smin(d, cap(q, (4.45, 0.3, -6.7), (1.4, 7.1, -9.6), 1.0, 1.4), 2.6)  # jaw line
    d = smin(d, cap(q, (5.45, -0.6, -1.6), (4.5, 0.2, -6.6), 1.1, 1.0), 2.6)  # ramus
    d = smin(d, ell(q, (0, 7.9, -9.9), (1.8, 1.6, 1.5)), 2.0)    # chin
    d = smin(d, ell(q, (3.4, 3.75, -5.0), (2.75, 4.2, 4.0)), 2.6)     # cheek volume
    d = smin(d, ell(q, (4.15, 5.0, -2.5), (1.9, 1.9, 1.5)), 2.8)   # cheekbone
    d = smin(d, cap(q, (5.0, 4.4, -2.2), (6.15, 0.2, -1.2), 0.85, 0.75), 2.4)   # zygomatic arch
    d = smin(d, ell(q, (0, 6.6, -6.7), (3.3, 2.75, 2.8)), 2.2)      # muzzle

    # brow ridge, sockets
    d = smin(d, cap(q, (1.1, 8.35, 1.75), (3.6, 7.45, 2.1), 0.62, 0.62), 0.9)
    d = smin(d, cap(q, (3.6, 7.45, 2.1), (5.5, 5.35, 1.25), 0.62, 0.5), 0.9)
    d = smax(d, -ell(q, (2.75, 9.0, -0.15), (1.95, 1.6, 1.15)), 1.0)
    d = smax(d, -ell(q, (8.3, 5.4, 3.0), (1.9, 3.6, 3.4)), 2.4)     # temple hollow
    d = smax(d, -ell(q, (6.6, 7.6, -5.8), (1.5, 2.4, 2.4)), 2.4)    # under the cheekbone

    # eyelids: a shell over the eyeball, then the opening
    e = q - EYE
    d = smin(d, np.linalg.norm(e, axis=-1) - 1.40, 0.55)
    up, lo = lids(x)
    crease = np.exp(-((z - (up + 0.30)) / 0.10) ** 2) * np.exp(-((x - EYE[0]) / 1.3) ** 4) * (y > 6)
    d = d + 0.10 * crease
    bag = np.exp(-((z - (lo - 0.55)) / 0.16) ** 2) * np.exp(-((x - EYE[0] + .2) / 1.2) ** 4) * (y > 6)
    d = d + 0.02 * bag
    slot = np.maximum(np.maximum(z - up, lo - z), np.abs(x - EYE[0]) - 1.52)
    pocket = np.maximum(slot, 6.2 - y)
    d = smax(d, -pocket, 0.10)

    # nose
    n = cap(q, (0, 8.55, 0.7), (0, 10.3, -3.3), 0.62, 0.78)
    n = smin(n, cap(q, (0.35, 7.7, 0.2), (0.75, 8.6, -3.4), 0.7, 0.95), 0.9)
    n = smin(n, ell(q, (0, 10.75, -3.95), (0.98, 0.95, 0.82)), 0.7)
    n = smin(n, ell(q, (0.42, 10.7, -3.98), (0.62, 0.78, 0.66)), 0.4)
    n = smin(n, ell(q, (1.32, 9.35, -4.2), (0.68, 1.05, 0.72)), 0.55)   # ala
    n = smin(n, cap(q, (0, 10.6, -4.45), (0, 9.2, -4.95), 0.36, 0.42), 0.35)  # columella
    d = smin(d, n, 0.75)
    d = smax(d, -ell(q, (0.70, 9.95, -4.98), (0.36, 0.66, 0.55)), 0.22)    # nostril
    d = d + 0.10 * bump(q, (1.95, 9.0, -4.35), (0.22, 1.2, 0.75))      # alar groove

    # mouth
    d = d + 0.13 * np.exp(-(x / 0.33) ** 2) * bump(q, (0, 9.6, -5.85), (9, 2, 0.55))  # philtrum
    d = d - 0.07 * np.exp(-((x - 0.55) / 0.24) ** 2) * bump(q, (0, 9.6, -5.85), (9, 2, 0.6))
    w = np.clip(1 - (x / 2.75) ** 2, 0, 1)
    ym = 9.42 - 0.115 * x * x
    seam = -7.02 + 0.10 * np.exp(-(x / 0.5) ** 2) * -1 + 0.09 * np.exp(-((x - 1.0) / 0.6) ** 2) + 0.028 * x * x
    ul = np.sqrt((y - ym) ** 2 + ((z - (seam + 0.36 * w ** 0.5)) / 0.9) ** 2) - 0.44 * w ** 0.55
    ll = np.sqrt((y - ym + 0.05) ** 2 + ((z - (seam - 0.46 * w ** 0.5)) / 1.0) ** 2) - 0.52 * w ** 0.6
    d = smin(d, np.where(w > 0, ul, 9), 0.34)
    d = smin(d, np.where(w > 0, ll, 9), 0.36)
    d = d + 0.26 * np.exp(-((z - seam) / 0.085) ** 2) * np.clip(w * 3, 0, 1) * (y > 6)
    d = d + 0.12 * bump(q, (2.8, 8.5, -7.05), (0.42, 1.5, 0.42))     # mouth corner
    d = d + 0.20 * bump(q, (0, 9.2, -8.55), (1.5, 2, 0.5))          # mentolabial fold
    nl = np.exp(-((x - (1.95 + 0.33 * np.clip(-4.2 - z, 0, 3))) / 0.30) ** 2)
    d = d + 0.07 * nl * bump(q, (0, 9, -5.5), (9, 4, 1.25))          # nasolabial fold

    # neck
    nk = cap(q, (0, -1.9, -5), (0, -3.0, -17), 5.4, 5.6)
    nk = smin(nk, cap(q, (5.6, -2.0, -4.6), (1.3, 1.4, -17), 1.05, 0.9), 1.8)  # sternomastoid
    nk = smin(nk, ell(q, (0, 2.55, -12.6), (0.8, 0.8, 1.3)), 1.6)           # larynx
    nk = smin(nk, cap(q, (2.2, -6.2, -8), (3.2, -5.6, -17.5), 2.0, 2.4), 2.5)     # trapezius
    d = smin(d, nk, 1.5)
    return smax(d, -16.4 - z, 0.4)


def warp(n, centres, base=1.0):
    """Monotone 0..1 samples concentrated around (centre, width, weight)."""
    s = np.linspace(0, 1, 4001)
    dens = np.full_like(s, base)
    for c, w, g in centres:
        dens += g * np.exp(-((s - c) / w) ** 2)
    cdf = np.concatenate([[0], np.cumsum((dens[1:] + dens[:-1]) / 2)])
    return np.interp(np.linspace(0, 1, n), cdf / cdf[-1], s)


def direction(u, v):
    """u: 0..1 around (0.5 = face forward, seam at the back); v: 0 = down, 1 = up."""
    th, ph = (u - 0.5) * 2 * np.pi, (v - 0.5) * np.pi
    return np.stack([np.sin(th) * np.cos(ph), np.cos(th) * np.cos(ph), np.sin(ph)], -1)


def cast(u, v):
    """Distance along the ray to the outermost surface, marching inwards."""
    dirs = direction(u, v)
    t = np.full(u.shape, 24.0)
    for _ in range(150):
        t = np.clip(t - 0.55 * field(C + dirs * t[..., None]), 0.5, 40) if _ == 0 else \
            np.clip(t - 0.45 * np.maximum(field(C + dirs * t[..., None]), -0.3), 0.5, 40)
    return C + dirs * t[..., None]


def grid():
    u = warp(NU + 1, [(0.5, 0.10, 3.2), (0.5 - 0.079, 0.028, 2.2), (0.5 + 0.079, 0.028, 2.2)])[:-1]
    v = warp(NV + 2, [(0.5, 0.055, 4.0), (0.355, 0.10, 2.6)])[1:-1]
    return u, v


if __name__ == "__main__":
    u, v = grid()
    U, V = np.meshgrid(u, v)
    P = cast(U, V)
    P[:, 0, 0] = 0
    pts = P.reshape(-1, 3)
    south, north = cast(np.array([.5]), np.array([0.])), cast(np.array([.5]), np.array([1.]))
    pts = np.concatenate([pts, south, north])
    # model space: metres, figure faces -Y
    m = np.stack([-pts[:, 0], -pts[:, 1], pts[:, 2]], -1) / 100
    with open(sys.argv[1], "w") as f:
        f.write("# up: Z\no head\n")
        f.writelines("v %.5f %.5f %.5f\n" % tuple(r) for r in m)
        i = lambda r, c: r * NU + c % NU + 1
        for r in range(NV - 1):
            for c in range(NU):
                f.write(f"f {i(r,c)} {i(r,c+1)} {i(r+1,c+1)} {i(r+1,c)}\n")
        s, n = NU * NV + 1, NU * NV + 2
        for c in range(NU):
            f.write(f"f {s} {i(0,c+1)} {i(0,c)}\n")
            f.write(f"f {n} {i(NV-1,c)} {i(NV-1,c+1)}\n")
