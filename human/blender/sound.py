"""Every sound is computed: no samples. python sound.py out.wav"""
import sys
import wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR, T = 48000, 12.
n = int(SR * T); t = np.arange(n) / SR
rng = np.random.default_rng(3)


def band(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def low(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def bump(c, w): return np.exp(-((t - c) / w) ** 2)
def smooth(a, b): u = np.clip((t - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def noise(): return rng.standard_normal(n)
def pan(x, p): return np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)])


def place(buf, x, at, g=1.):
    i = int(at * SR); m = min(len(x), n - i)
    if m > 0 and i >= 0: buf[i:i + m] += g * x[:m]


# heart: two valve closures ringing in the chest, slowing as he calms
heart = np.zeros(n); at, rr = .25, .78
def thud(f, d, amp):
    k = np.arange(int(.22 * SR)) / SR
    return amp * np.sin(2 * np.pi * (f * k + 14 * (1 - np.exp(-k * 28)) / 28)) * np.exp(-k / d) * np.clip(k / .006, 0, 1)
while at < T:
    place(heart, thud(44, .050, 1.), at); place(heart, thud(56, .034, .62), at + .30 * rr ** .5)
    rr = .78 + .012 * at + rng.normal(0, .012); at += rr
heart *= .20 + .55 * (1 - smooth(1.2, 3.)) + .22 * smooth(8.2, 9.5)

# breath: turbulent noise through the throat and mouth resonances, on the chest's own cycle
ph = 2 * np.pi * t / 4 - 1.2; flow = np.cos(ph)              # derivative of the chest position in scene.py
inh, exh = np.clip(flow, 0, 1) ** 1.3, np.clip(-flow, 0, 1) ** 1.6
w = noise(); breath = inh * (band(w, 900, 2600) * .9 + band(w, 3000, 6500) * .5) + exh * (band(w, 350, 1100) * 1.2 + band(w, 1400, 2400) * .4)
breath *= 1 + .25 * low(noise(), 9) * 30

# cotton: thousands of tiny fibre slips, their rate set by how fast the arms move
def cloth(speed, lo, hi):
    rate = speed / SR
    ev = (rng.random(n) < rate * 1500) * rng.exponential(1, n)
    k = np.arange(int(.006 * SR)) / SR
    return band(fftconvolve(ev, rng.standard_normal(len(k)) * np.exp(-k / .0013))[:n], lo, hi) * (.4 + speed)
mv = lambda a, b: np.where((t > a) & (t < b), np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) ** 1.4, 0)
up, dn, tl = mv(1.5, 3.0), mv(7.3, 8.9), mv(5.15, 6.25)
rust = sum((pan(cloth(np.roll(up + dn + .45 * tl, int(d * SR)) , 500, 6500), p) for d, p in ((0, -.6), (.12, .6))))
# skin on skin as fingers curl
skin_ = pan(cloth(.5 * (mv(3.45, 4.1) + mv(4.2, 4.95) + mv(6.35, 6.85) + mv(6.95, 7.45)), 2500, 9000), 0) * .6

# floorboard under a shift of weight: stick-slip through wooden modes
creak = np.zeros(n)
k = np.arange(int(.05 * SR)) / SR
modes = sum(a * np.sin(2 * np.pi * f * k) * np.exp(-k / d) for f, a, d in ((310, 1, .010), (545, .7, .007), (980, .45, .004), (1730, .2, .002)))
at = 8.25
while at < 8.75:
    place(creak, modes, at, rng.uniform(.4, 1) * np.sin(np.pi * (at - 8.25) / .5)); at += rng.uniform(.010, .017) + .02 * (at - 8.25)

# the room, and a bird somewhere beyond the glass
room = low(np.cumsum(noise()) * .002 - 0, 5000); room = band(room, 45, 900) * .5 + low(noise(), 180) * .10
bird = np.zeros(n)
for s0 in (3.9, 4.25, 9.35, 9.62, 9.95):
    d = rng.uniform(.10, .19); q = np.arange(int(d * SR)) / SR
    f = 3300 + 900 * np.sin(2 * np.pi * q * rng.uniform(9, 17)) + rng.uniform(-300, 700) * q / d
    place(bird, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * q / d) ** 2, s0)

# small warm room: exponentially decaying diffuse impulse response, one per ear
def verb(x, sec=.38):
    k = np.arange(int(sec * SR)) / SR
    return np.stack([fftconvolve(c, low(rng.standard_normal(len(k)), 5200) * np.exp(-k * 6.9 / sec))[:n] for c in x]) * .035
N = lambda x, g: g * x / np.abs(x).max()
dry = N(pan(breath, 0), .17) + N(rust, .20) + N(skin_, .045) + N(pan(creak, .1), .09)
far = N(pan(low(bird, 5200), .5), .05)
mix = dry + verb(dry) * 1.4 + N(verb(far), .035) + N(pan(heart, 0), .55) * (np.abs(pan(np.ones(n), 0)).max()) + pan(N(room, .022), 0)
# waking up: hearing opens with the eyes
muf = np.stack([low(c, 480) for c in mix]); o = smooth(.5, 2.4) * (1 - smooth(11.35, 11.9)); mix = muf * (1 - o) * 1.2 + mix * o
mix = np.tanh(mix * 1.5) * .8 * np.clip(t / .3, 0, 1) * np.clip((T - t) / .45, 0, 1)
with wave.open(sys.argv[1], 'wb') as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((mix.T * 32767).clip(-32767, 32767).astype('<i2').tobytes())
print('peak', np.abs(mix).max(), 'rms by second', np.sqrt((mix[0].reshape(12, -1) ** 2).mean(1)).round(4))
