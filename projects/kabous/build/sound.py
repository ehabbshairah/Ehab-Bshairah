"""Horror score + sound effects synced to timeline.json, mixed with the narration -> mix.wav
Everything is synthesized with numpy (no samples)."""
import json, subprocess, numpy as np

SR = 48000
D = json.load(open('timeline.json'))
TOTAL = D['total']
N = int(TOTAL * SR) + SR
SC = {s['id']: s for s in D['scenes']}
rng = np.random.default_rng(7)


def wt(scene, sub, nth=0):
    s = SC[scene]
    for l in D['lines']:
        if l['t'] < s['t'] or l['t'] > s['e']:
            continue
        for w in l['words']:
            if sub in w['w']:
                if nth == 0:
                    return w['t']
                nth -= 1
    raise SystemExit(f'word not found {scene} {sub}')


def st(scene, u=0.0):
    return SC[scene]['t'] + u


fx = np.zeros(N)        # effects bus
mus = np.zeros(N)       # score bus


def put(bus, at, sig, gain=1.0):
    i = int(at * SR)
    if i < 0:
        sig = sig[-i:]; i = 0
    j = min(N, i + len(sig))
    bus[i:j] += sig[:j - i] * gain


def env(n, a=0.005, r=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if r:
        e *= np.exp(-t / r)
    return e


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x); acc = 0.0
    # vectorised one-pole via lfilter-like recurrence (scipy-free)
    from itertools import accumulate
    y = np.fromiter(accumulate(x, lambda p, v: a * p + (1 - a) * v), float, len(x))
    return y


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def sine(f, sec, ph=0):
    t = np.arange(int(sec * SR)) / SR
    return np.sin(2 * np.pi * f * t + ph) if np.isscalar(f) else np.sin(2 * np.pi * np.cumsum(f) / SR)


# ---------- effect generators ----------
def thud(f=60, sec=0.5, dec=0.12):
    t = np.arange(int(sec * SR)) / SR
    return np.sin(2 * np.pi * f * t * (1 + 1.5 * np.exp(-t * 25))) * np.exp(-t / dec) + lowpass(noise(sec), 400) * np.exp(-t / 0.03) * 0.6


def heartbeat():
    return np.concatenate([thud(48, 0.25, 0.07), np.zeros(int(0.12 * SR)), thud(42, 0.5, 0.09) * 0.7])


def whoosh(sec=0.8, up=True):
    n = noise(sec); t = np.arange(len(n)) / SR
    e = np.sin(np.pi * t / sec) ** 2
    lp = lowpass(n, 900 if up else 500)
    return (n - lp) * 0.3 * e + lp * e


def splat():
    n = noise(0.35); t = np.arange(len(n)) / SR
    return lowpass(n, 1800) * np.exp(-t / 0.06) * 1.4 + thud(90, 0.3, 0.05) * 0.6


def pop():                     # rubber gun shot, muffled
    n = noise(0.25); t = np.arange(len(n)) / SR
    return lowpass(n, 2500) * np.exp(-t / 0.025) + thud(120, 0.25, 0.04) * 0.5


def gunshot():
    n = noise(1.6); t = np.arange(len(n)) / SR
    crack = n * np.exp(-t / 0.012) * 1.2
    boom = lowpass(n, 300) * np.exp(-t / 0.35) * 3
    return crack + boom + thud(55, 1.6, 0.4) * 0.8


def ring(sec=3.5):
    t = np.arange(int(sec * SR)) / SR
    return np.sin(2 * np.pi * 3900 * t) * np.exp(-t / 1.4) * 0.05


def creak(sec=1.2, f0=180):
    t = np.arange(int(sec * SR)) / SR
    f = f0 + 60 * np.sin(2 * np.pi * 1.3 * t) + 40 * t
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4
    s *= (np.sin(2 * np.pi * 23 * t) > 0.2)
    return lowpass(s, 1600) * np.sin(np.pi * t / sec)


def step(soft=False):
    n = noise(0.12); t = np.arange(len(n)) / SR
    return lowpass(n, 700 if soft else 1200) * np.exp(-t / 0.025) * (0.5 if soft else 0.8) + thud(70, 0.12, 0.03) * 0.4


def clop():
    t = np.arange(int(0.1 * SR)) / SR
    return np.sin(2 * np.pi * 700 * t) * np.exp(-t / 0.012) * 0.6 + thud(110, 0.1, 0.02) * 0.6


def click():
    t = np.arange(int(0.08 * SR)) / SR
    return (np.sin(2 * np.pi * 2400 * t) + 0.5 * np.sin(2 * np.pi * 3600 * t)) * np.exp(-t / 0.008)


def bell(f, sec=2.5):
    t = np.arange(int(sec * SR)) / SR
    return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (sec / (1 + m))) for m, a in [(1, 1), (2.76, .4), (5.4, .2)])


def stinger(sec=3.0, base=110):
    t = np.arange(int(sec * SR)) / SR
    s = sum(np.sin(2 * np.pi * base * r * t * (1 + 0.004 * np.sin(2 * np.pi * 5 * t))) for r in [1, 1.06, 1.414, 1.5, 2.12])
    hit = thud(40, sec, 0.6)
    return (s * 0.15 * np.minimum(1, t / 0.02) * np.exp(-t / 1.2) + hit * 0.9)


def growl(sec):
    n = lowpass(noise(sec), 220); t = np.arange(len(n)) / SR
    return n * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t)) * 3


# ---------- score: drone with per-scene intensity ----------
INT = dict(title=0.6, sleep=0.5, animals=0.9, donkey=1.0, chase=1.0, stairs=0.55, snow=0.7, shop=0.85, attack=1.0,
           backdoor=0.9, friends=0.85, shooter=1.0, ambush=0.8, burnt=0.7, twin=0.8, girl=0.75, home=0.5, end=0.6)
t = np.arange(N) / SR
inten = np.zeros(N)
for s in D['scenes']:
    i, j = int(s['t'] * SR), int(s['e'] * SR); inten[i:j] = INT[s['id']]
k = int(1.5 * SR); inten = np.convolve(inten, np.ones(k) / k, 'same')
drone = sum(a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * lf * t)) for f, a, lf in [(55, 1, .05), (55.6, .8, .07), (82.4, .45, .03), (116.5, .25, .11), (164.8, .12, .09)])
wind = lowpass(rng.standard_normal(N), 350); wind = wind / np.abs(wind).max()
wsw = 0.5 + 0.5 * np.sin(2 * np.pi * 0.08 * t) * np.sin(2 * np.pi * 0.033 * t)
mus += drone * 0.11 * inten + wind * 0.25 * wsw * inten
# high eerie tone in the tense scenes
eer = np.sin(2 * np.pi * (1244 + 6 * np.sin(2 * np.pi * 0.4 * t)) * t) * 0.012
mus += eer * np.clip(inten - 0.75, 0, 1) * 4
# extra snow wind
for sc in ('snow', 'shop'):
    a, b = SC[sc]['t'], SC[sc]['e']
    w = lowpass(noise(b - a), 900) * np.sin(np.pi * np.arange(int((b - a) * SR)) / SR / (b - a)) * 1.2
    put(fx, a, w, 0.5)
# music box for the girl scene (minor, slow)
gm = st('girl', 1.0); notes = [76, 74, 72, 71, 72, 69, 71, 68, 69, 72, 71, 69, 68, 64]
for i, n_ in enumerate(notes * 2):
    put(mus, gm + i * 0.8, bell(440 * 2 ** ((n_ - 69) / 12), 2.2), 0.07)

# ---------- events ----------
for i in range(5): put(fx, 0.3 + i * 0.95, heartbeat(), 0.9)
put(fx, 1.0, stinger(4, 98), 0.8)
put(fx, wt('sleep', 'صحوت'), stinger(3, 110), 0.9); put(fx, wt('sleep', 'صحوت'), thud(50, .6, .2), 1.0)
put(fx, wt('sleep', 'أهل') - 0.6, creak(1.4), 0.35)
put(fx, wt('sleep', 'آه'), stinger(5, 73), 0.9)
a0 = st('animals'); tb = wt('animals', 'رجعت')
put(fx, a0, growl(tb - a0 - 0.4), 0.35)
for i in range(int((tb - a0) * 6)): put(fx, a0 + i / 6 + rng.random() * 0.05, step(), 0.25)
put(fx, tb - 0.4 + 3.4, thud(70, 0.6, 0.12), 1.2)
put(fx, wt('donkey', 'كان') - 1.0, stinger(4, 92), 1.0)
for i in range(int(SC['donkey']['e'] - SC['donkey']['t'] - 4) * 2): put(fx, st('donkey', i * 0.5), step(True), 0.25)
c0 = st('chase'); tp = wt('chase', 'ركض'); tl = wt('chase', 'وبعد')
for x in np.arange(c0, tl + 0.8, 0.23): put(fx, x, step(), 0.4)
for x in np.arange(tp, tl + 1.6, 0.11): put(fx, x, clop(), 0.35)
put(fx, tl + 1.1, whoosh(1.0), 0.8)
s0 = st('stairs'); tm = wt('stairs', 'فقابلت')
for x in np.arange(s0 + 0.2, tm, 0.43): put(fx, x, step(True), 0.4)
for x in np.arange(tm, tm + 5, 0.7): put(fx, x, lowpass(noise(0.35), 1500) * np.sin(np.pi * np.arange(int(.35 * SR)) / SR / .35), 0.06)
put(fx, wt('stairs', 'وأعطتني'), whoosh(0.6), 0.3)
put(fx, wt('stairs', 'وذهبت') + 2.6, stinger(6, 65), 0.5)
put(fx, st('snow'), whoosh(1.4), 1.0); put(fx, st('snow'), stinger(4, 82), 0.8)
sh0 = st('shop'); tj = wt('shop', 'ينقض')
put(fx, sh0 + 0.8, bell(1320, 1.5) + bell(1760, 1.5), 0.08)
put(fx, wt('shop', 'خرج') - 0.4, creak(0.8, 220), 0.25)
put(fx, tj, stinger(3, 104), 1.0); put(fx, tj + 0.45, thud(60, .6, .15), 1.0); put(fx, tj + 0.6, splat(), 0.5)
ts = wt('shop', 'انذهلت')
for i in range(6): put(fx, ts - 0.3 + 2 + i * 0.6, thud(45, .5, .15), 0.5)
at0 = st('attack')
for x in at0 + np.cumsum(rng.uniform(0.12, 0.45, 60)):
    if x < SC['attack']['e'] - 1: put(fx, x, thud(rng.uniform(70, 120), 0.3, 0.06), 0.7)
put(fx, at0 + 4, lowpass(noise(0.4), 6000) * np.exp(-np.arange(int(.4 * SR)) / SR / .05), 0.6)
put(fx, wt('attack', 'أغلقت') + 0.75, click(), 0.8)
tr = wt('attack', 'وذهبت')
for x in np.arange(tr, tr + 2.2, 0.22): put(fx, x, step(), 0.5)


def shot_fall(t0, hit=0.9, seed=0):
    put(fx, t0 + hit * 0.6, pop(), 0.5); put(fx, t0 + hit, splat(), 0.9); put(fx, t0 + hit + 0.6, thud(65, .5, .1), 0.9)
    for x in np.arange(t0, t0 + hit, 0.18): put(fx, x, step(), 0.35)


b0 = st('backdoor'); tpb = wt('backdoor', 'فدفعني'); th = wt('backdoor', 'يصاب')
put(fx, b0 + 0.5, creak(1.0, 160), 0.35); put(fx, tpb, thud(90, .3, .05), 0.8)
shot_fall(tpb, th - tpb + 0.25); put(fx, th + 0.25, stinger(3, 98), 0.6)
put(fx, wt('backdoor', 'فكيف'), stinger(5, 69), 0.4)
f0 = st('friends')
for t0_, h in [(0.3, .9), (1.8, .7), (3.4, 1.1)]: shot_fall(f0 + t0_, h)
for t1 in [wt('friends', 'الأول') - 0.5, wt('friends', 'الثاني') - 0.3]:
    for x in np.arange(t1, t1 + 2.6, 0.17): put(fx, x, step(), 0.35)
    for b in range(2): put(fx, t1 + 0.4 + b * 0.7, pop(), 0.45); put(fx, t1 + 0.8 + b * 0.7, splat(), 0.5)
put(fx, wt('friends', 'أما'), stinger(4, 87), 0.6)
th = wt('shooter', 'أصابني'); ta = wt('shooter', 'حاول'); td = wt('shooter', 'تفاديتها')
for x in np.arange(st('shooter'), th, 0.2): put(fx, x, step(), 0.4)
put(fx, th - 0.5, pop(), 0.7); put(fx, th, splat(), 1.0); put(fx, th, stinger(3, 117), 0.7)
put(fx, wt('shooter', 'نظرت') + 0.3, stinger(5, 62), 0.8)
put(fx, ta + 0.4, pop(), 0.7); put(fx, (ta + 0.4 + td + 0.9) / 2 - 0.5, whoosh(1.2), 0.8); put(fx, td + 0.9, splat(), 0.7)
tn = wt('ambush', 'سمعت'); te = wt('ambush', 'وعندما'); tf = wt('ambush', 'وأطلقت')
for i in range(int((te - tn) / 0.55)): put(fx, tn + i * 0.55, step(True), 0.9)
put(fx, te - 0.3, creak(0.9, 200), 0.4); put(fx, wt('ambush', 'أخذت'), whoosh(0.4), 0.6)
put(fx, tf, gunshot(), 1.0); put(fx, tf + 0.1, ring(), 1.0); put(fx, tf + 0.9, thud(60, .6, .12), 0.9)
b0 = st('burnt')
for i in range(int((SC['burnt']['e'] - b0) / 1.05)): put(fx, b0 + 0.4 + i * 1.05, heartbeat(), 0.55)
for w in ['كيف', 'ومن', 'ولماذا', 'ليقتلنا']: put(fx, wt('burnt', w), thud(48, .7, .2), 0.6)
put(fx, wt('twin', 'بنفس') - 0.1, stinger(4, 92), 0.9)
put(fx, wt('twin', 'رفعت'), click(), 0.6)
put(fx, wt('twin', 'اهدأ'), whoosh(0.5), 0.2)
put(fx, st('end', 0.3), stinger(5, 55), 1.0)

# ---------- voices ----------
voice = np.zeros(N)
for l in D['lines']:
    a = subprocess.run(['ffmpeg', '-v', 'error', '-i', l['mp3'], '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    v = np.frombuffer(a, np.int16).astype(float) / 32768
    if 'اللهم' in l['text']:      # ghostly prayer: echoes
        e = v.copy()
        for d, g in [(0.23, .45), (0.47, .3), (0.71, .18)]:
            k = int(d * SR); e[k:] += v[:-k] * g
        v = e * 0.8
    put(voice, l['t'], v, 1.0)

# duck score/effects under the voice
venv = np.abs(voice); k = int(0.25 * SR); venv = np.convolve(venv, np.ones(k) / k, 'same')
duck = 1 - 0.55 * np.clip(venv / 0.05, 0, 1)
bed = (mus * 0.7 + fx * 0.55) * duck
out = voice * 1.0 + bed
# fade tail
fade = int(2.5 * SR); end = int(TOTAL * SR); out[end - fade:end] *= np.linspace(1, 0, fade); out[end:] = 0
out = out[:end]
out = out / max(1e-6, np.abs(out).max()) * 0.9
st2 = np.stack([out, out], 1)
pcm = (st2 * 32767).astype(np.int16).tobytes()
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-',
                '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', '48000', 'mix.wav'], input=pcm, check=True)
print('mix.wav', TOTAL)
