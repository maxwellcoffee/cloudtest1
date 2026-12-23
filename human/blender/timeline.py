"""Timing and geometry shared by the 3D scene and the image pipeline."""
import math

FPS, SECS = 24, 12
FRAMES = FPS * SECS
MIRROR = .50           # metres from the eyes to the glass
SUN = (-1, -.28, -.52)
WIN = dict(x=1.55, y0=-.42, y1=.78, z0=1.05, z1=2.45, bars_y=2, bars_z=3, bar=.028)

ss = lambda t, a, b: (lambda u: u * u * (3 - 2 * u))(min(max((t - a) / (b - a), 0), 1))
lerp = lambda a, b, k: a + (b - a) * k


def keys(t, *kv):
    """Smooth interpolation through (time, value) pairs."""
    if t <= kv[0][0]: return kv[0][1]
    for (a, x), (b, y) in zip(kv, kv[1:]):
        if t <= b: return lerp(x, y, ss(t, a, b))
    return kv[-1][1]


def wob(t, seed, f=1.):
    return sum(math.sin(t * f * w + seed * p) * a for w, p, a in ((1.1, 3.1, .5), (2.3, 1.7, .3), (4.1, 5.3, .2)))


# ---------------------------------------------------------------- the act of seeing

def lid(t):
    """How open the eyes are, 0-1. Waking is a struggle, later blinks are quick."""
    o = keys(t, (.35, 0), (.75, .30), (1.0, .10), (1.45, .62), (1.75, .45), (2.2, 1))
    for b in (4.35, 8.05, 9.95):
        o *= 1 - (ss(t, b - .09, b) - ss(t, b + .03, b + .20))
    return o * (1 - ss(t, 11.35, 11.75))


def gaze(t):
    """(pitch down in radians, focus distance in metres, focal length in mm)."""
    pitch = keys(t, (1.2, .10), (2.3, .34), (7.3, .32), (8.4, 0.02))
    focus = keys(t, (1.2, 1.4), (2.6, .36), (7.5, .36), (8.75, 2 * MIRROR))
    lens = keys(t, (7.6, 23), (10.8, 44))
    sacc = [(0, 0), (.02, .01), (-.025, .0), (.03, -.015), (-.01, .012), (.012, -.004), (-.008, .003), (0, 0)]
    k = int(t / 1.35) % 8; u = ss(t % 1.35, 0, .06); a, b = sacc[k - 1], sacc[k]
    s = .6 if t < 8 else .25
    return pitch, focus, lens, lerp(a[0], b[0], u) * s, lerp(a[1], b[1], u) * s
