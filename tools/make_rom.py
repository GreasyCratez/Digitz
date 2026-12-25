"""Prints Digitz's sample ROM: Content/digitz.rom (and Content/CREDITS.txt).

    python tools/make_rom.py             everything (renders are kept in build/romsrc and reused)
    python tools/make_rom.py --report    ... and a line per note: pitch found, level, loop
    python tools/make_rom.py --fresh     render everything again

What a sample is: 32 kHz, 16 bit, mono. A tone is its attack and then a loop: the note is resampled a hair so that a
period is a whole number of samples, the fading inside the loop is taken out, and the loop's end is cross-faded into
what comes before its start. So the sample holds for ever and the synth's envelope does the fading, as in the digital
synths of the late 1980s. All sources are renders of our own instruments (tools/rom_list.py) or made from numbers here.

File (little endian): "DGR1", u32 sounds, u32 zones, u32 samples; a sound = u32 first zone, u32 zones, u32 flags (1: one
drum a key); a zone = f32 root (MIDI), f32 top key, u32 start, u32 length, u32 loop start (0 = plays once), u32 half
(start of a half-rate copy for notes far above the root, 0 = none); then the samples (i16). Every sample is followed by GUARD more, read past the loop's end.
"""
import json
import math
import os
import struct
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rom_list import SOUNDS  # noqa: E402

ROOT = HERE.parent
SDK = ROOT.parents[1]
WORK = ROOT / "build/romsrc"
EXE = ".exe" if os.name == "nt" else ""
FRESH, REPORT = "--fresh" in sys.argv, "--report" in sys.argv
SR, RATE, GUARD = 44100, 32000, 16
DRY = ["Room", "Echo", "Reverb", "Hall", "Chorus", "Phaser", "Tremolo", "Rotary Mix", "Delay", "Delay Mix", "Dly Mix", "Rev Mix", "Rev Return",
       "Vibrato", "Room Mics", "Tape Hiss", "Old Tape", "Solo Vibrato", "LFO > Pitch"]
rng = np.random.default_rng(1988)


def params(plugin):
    return json.loads((ROOT.parent / plugin / "build/params.json").read_text(encoding="utf-8"))


def lib(plugin):
    return next(q for q in (ROOT.parent / plugin / "build/native").iterdir() if q.suffix in (".dll", ".so", ".dylib"))


INFO = {}


def info(plugin):
    if plugin not in INFO:
        INFO[plugin] = params(plugin)
    return INFO[plugin]


def render(job):
    """(plugin, program, note, velocity, hold, seconds, only notes?) -> a mono 44.1 kHz array."""
    plugin, program, note, vel, hold, secs, plain = job
    p = WORK / ("%s_%s_%d_%d_%g%s.wav" % (plugin, program.replace(" ", "").replace("'", ""), note, vel, hold, "n" if plain else ""))
    if FRESH or not p.exists():
        d = info(plugin)
        have = {q["name"]: q for q in d["params"]}
        args = [str(SDK / ".sdk-tools" / ("host_sim" + EXE)), str(lib(plugin)), "render", "--out", str(p), "--program", str(d["programs"].index(program)),
                "--notes", "0.05:%d:%d:%g" % (note, vel, hold), "--seconds", "%g" % secs, "--24bit", "--stopped"]
        for n in DRY:
            if n in have and not have[n].get("choices"):
                args += ["--set", n + "=0"]
        if plain:
            args += ["--set", "Play=Notes"]
            if "Song" in have:
                args += ["--set", "Song=Off"]
        if plugin == "GreasyDrumz" and "Run" in have:
            args += ["--set", "Run=Off"]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode or not p.exists():
            raise SystemExit("%s: %s %s" % (job, r.stdout[-600:], r.stderr[-600:]))
    with wave.open(str(p)) as w:
        n, ch, sw = w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = np.frombuffer(w.readframes(n), np.uint8).reshape(-1, sw)
    a = np.zeros((len(raw), 4), np.uint8)
    a[:, 4 - sw:] = raw
    x = a.view("<i4").reshape(-1, ch).astype(np.float64) / 2 ** 31
    return x.mean(axis=1)


def resample(x, ratio):
    """x read `ratio` samples at a time, band-limited (windowed sinc, 48 points)."""
    n = int(len(x) / ratio) - 2
    pos = np.arange(n) * ratio
    i = pos.astype(int)
    f = pos - i
    cut = min(1.0, 1.0 / ratio) * 0.97
    pad = np.concatenate([np.zeros(24), x, np.zeros(26)])
    out = np.zeros(n)
    for k in range(-23, 25):
        t = k - f
        w = np.cos(np.pi * t / 49.0) ** 2
        out += pad[i + 24 + k] * np.sinc(cut * t) * cut * w
    return out


def smooth_level(x, rate, ms=8):
    n = max(1, int(rate * ms / 1000))
    return np.sqrt(np.convolve(x * x, np.ones(n) / n, "same") + 1e-20)


def highpass(x, hz, rate):
    X = np.fft.rfft(x, 2 * len(x))
    f = np.fft.rfftfreq(2 * len(x), 1.0 / rate)
    return np.fft.irfft(X * (1 - 1 / (1 + (f / hz) ** 4)))[: len(x)]


def find_hz(x, rate, guess):
    """The pitch near `guess` (within 70 cents), returns (Hz, how sure 0..1)."""
    n = min(len(x), 1 << 15)
    seg = x[:n] - x[:n].mean()
    N = 2 * n
    ac = np.fft.irfft(np.abs(np.fft.rfft(seg * np.hanning(n), N)) ** 2)[:n]
    w = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(n), N)) ** 2)[:n]
    ac = ac / np.maximum(w, 1e-9 * w[0])
    ac /= ac[0] + 1e-20
    best = (0, guess)
    for octv in (0,):
        per = rate / (guess * 2.0 ** octv)
        m = max(1, min(8, int(0.3 * n / per)))           # look several periods away: finer
        lo, hi = int(m * per * 2 ** (-0.7 / 12)), int(m * per * 2 ** (0.7 / 12)) + 2
        if m > 1:                                        # first the single period, then close in
            l1, h1 = max(2, int(per * 2 ** (-0.7 / 12)) - 1), int(per * 2 ** (0.7 / 12)) + 2
            k1 = l1 + int(np.argmax(ac[l1:h1]))
            lo, hi = int(m * (k1 - 1)), int(m * (k1 + 1)) + 2
        if hi >= n - 2:
            continue
        k = lo + int(np.argmax(ac[lo:hi]))
        a, b, c = ac[k - 1], ac[k], ac[k + 1]
        d = 0.5 * (a - c) / (a - 2 * b + c) if abs(a - 2 * b + c) > 1e-12 else 0
        score = b - 0.15 * abs(octv)
        if score > best[0]:
            best = (score, rate * m / (k + d))
    return best[1], best[0]


def onset(x, rate, skip=0.0):
    lv = smooth_level(x, rate, 1.5)
    at = int(np.argmax(lv > 0.02 * lv.max()))
    return max(0, at - int(0.0015 * rate)) + int(skip * rate)


def fade_in(x, n=24):
    x = x.copy()
    x[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    return x


def tone(x, note, length, bed=False):
    """attack + loop at 32 kHz. Returns (samples, loop start, root as MIDI, report)."""
    guess = 440 * 2 ** ((note - 69) / 12)
    look = x[int(min(0.25, 0.4 * length) * SR):]
    hz, sure = find_hz(look, SR, guess)
    if sure < 0.80:                                           # an octave mixture, a bar: believe the key
        hz = guess
    per = max(8, int(round(RATE / hz)))                       # whole samples a period
    if per < 40:                                              # high notes: several periods in a whole number of samples
        q = max(range(1, 25), key=lambda q: -abs(q * RATE / hz - round(q * RATE / hz)) - 0.001 * q)
        per_block = int(round(q * RATE / hz))
        exact = per_block / q
    else:
        per_block, exact = per, float(per)
    y = resample(x, (SR / hz) / exact)
    root = 69 + 12 * math.log2(RATE / exact / 440.0)
    want = 1.15 if bed else (0.30 if length > 0.75 else 0.20)
    blocks = max(1, int(round(want * RATE / per_block)))
    if blocks * per_block & 1:                                # an even loop, so a half-rate copy has a whole one
        blocks += 1
    L = blocks * per_block
    ls = int((0.70 if bed else length) * RATE) & ~1
    need = ls + L + GUARD
    if len(y) < need:
        y = np.concatenate([y, np.zeros(need - len(y))])
    # the fading inside the loop, taken out
    X = min(L, ls - 8) if not bed else int(0.62 * L)
    X = min(X, ls - 8)
    a1 = np.sqrt(np.mean(y[ls:ls + L // 2] ** 2) + 1e-14)
    a2 = np.sqrt(np.mean(y[ls + L // 2:ls + L] ** 2) + 1e-14)
    rate = max(-14.0 / L, min(14.0 / L, math.log(a1 / a2) / (L / 2)))
    n = np.arange(ls - X, ls + L)
    flat = y[ls - X: ls + L] * np.exp(rate * (n - ls))
    body, before = flat[X:].copy(), flat[:X]
    t = (np.arange(X) + 0.5) / X
    if bed:                                                   # sections: unrelated phases, equal power by what they really share
        a, b = body[L - X:], before
        r = float(np.dot(a, b) / (np.sqrt(np.dot(a, a) * np.dot(b, b)) + 1e-12))
        g = 1 / np.sqrt(np.maximum((1 - t) ** 2 + t ** 2 + 2 * max(-0.2, r) * t * (1 - t), 0.2))
    else:
        g = 1.0
    body[L - X:] = (body[L - X:] * (1 - t) + before * t) * g
    out = np.concatenate([y[:ls], body])
    return fade_in(out), ls, root, "%3d heard %6.2f (%.2f) root %6.2f loop %5.0f ms fade %5.1f dB/s" % (
        note, 69 + 12 * math.log2(hz / 440), sure, root, 1000 * L / RATE, 8.686 * rate * RATE)


def shot(x, note, secs):
    y = resample(x, SR / RATE)[: int(secs * RATE)]
    lv = smooth_level(y, RATE, 10)
    alive = np.nonzero(lv > 0.0015 * lv.max())[0]
    y = y[: alive[-1] + 200] if len(alive) else y
    f = min(len(y) // 3, int(0.03 * RATE))
    y = y.copy()
    y[-f:] *= np.linspace(1, 0, f) ** 2
    return fade_in(y, 8)


def even(x, ls):
    """All zones at one loudness: the first 0.4 s at -19 dB, peaks under 0.89."""
    m = min(len(x), int(0.4 * RATE))
    e = np.sort(smooth_level(x[:m], RATE, 20))[int(0.4 * m):]
    g = 0.112 / (np.sqrt(np.mean(e ** 2)) + 1e-9)
    return x * min(g, 0.89 / (np.abs(x).max() + 1e-9))


# ---- sounds made from numbers -------------------------------------------------------------------------------------------
def ring(hz, secs, partials, seed=0):
    t = np.arange(int(secs * RATE)) / RATE
    r = np.random.default_rng(seed)
    return sum(a * np.sin(2 * np.pi * hz * f * t + r.random() * 6.28) * np.exp(-t / d) for f, a, d in partials)


def noise(n, lo, hi, seed):
    X = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, 1.0 / RATE)
    y = np.fft.irfft(X / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4) / np.sqrt(1 + (f / hi) ** 6), n)
    return y / np.abs(y).max()


def made(name, bank):
    """-> [(samples, loop start or 0, root)]"""
    if name == "Tick":
        x = noise(int(0.03 * RATE), 3000, 12000, 5) * np.exp(-np.arange(int(0.03 * RATE)) / RATE / 0.003)
        return [(even(x + 0.6 * ring(3150, 0.03, [(1, 1, .004), (1.63, .6, .003)])[: len(x)], 0), 0, 60.0)]
    if name == "Clank":
        x = ring(262, 0.9, [(1, .5, .25), (2.76, 1, .20), (4.07, .8, .16), (5.4, .9, .12), (8.93, .7, .07), (11.3, .5, .05), (14.6, .4, .03)], 3)
        n = noise(900, 1500, 14000, 7) * np.exp(-np.arange(900) / 130.0)
        x[:900] += 1.4 * n
        return [(even(x, 0), 0, 60.0)]
    if name == "Grand Hit":                                  # brass, strings, a grand and a drum on one beat, three octaves deep
        out = np.zeros(int(1.15 * RATE))
        for sound, st, g in (("Brass Row", 0, 1.0), ("Brass Row", 12, .7), ("Stab Brass", -12, .8), ("Strings", 12, .9), ("Violins", 24, .5), ("House Grand", -24, .9), ("Tubes", 12, .25)):
            v = play(bank, sound, 60 + st, len(out))
            out += g * v
        k = np.arange(len(out)) / RATE
        out += 1.1 * np.sin(2 * np.pi * (52 * k + 9 * (1 - np.exp(-k * 22)))) * np.exp(-k / 0.16) * 0.35
        out += 0.10 * noise(len(out), 400, 7000, 11) * np.exp(-k / 0.07) * 2
        out *= np.exp(-np.maximum(0, k - 0.25) / 0.20)
        return [(even(out, 0), 0, 60.0)]
    if name in ("Breath", "White Noise"):
        n = int(1.4 * RATE)
        x = noise(n, 700, 4200, 21) if name == "Breath" else noise(n, 30, 15000, 22)       # the FFT makes it wrap by itself
        return [(even(np.concatenate([x, x[:2]]), 0), 2, 60.0)]
    if name == "Steam":                                      # a burst of air whose top falls away
        n = int(0.55 * RATE)
        k = np.arange(n) / RATE
        x = noise(n, 3500, 13000, 31) * np.exp(-k / 0.05) + 0.7 * noise(n, 1200, 5000, 32) * np.exp(-k / 0.12) + 0.3 * noise(n, 500, 1800, 33) * np.exp(-k / 0.16)
        return [(fade_in(even(x * np.minimum(1, k / 0.004), 0)), 0, 60.0)]
    if name == "Scrape":                                     # a file drawn over an edge: a quickening row of small bright ticks
        n = int(0.42 * RATE)
        x, at, gap = np.zeros(n + 400), 0.0, 0.0185
        body = noise(n + 400, 1800, 9000, 41)
        while at < 0.36:
            i = int(at * RATE)
            x[i:i + 360] += body[i:i + 360] * np.exp(-np.arange(360) / 70.0) * (0.4 + 0.6 * math.sin(math.pi * at / 0.36))
            at += gap
            gap *= 0.955
        return [(even(x[:n], 0), 0, 60.0)]
    if name in ("Shimmer", "Spectrum"):                      # two seconds that repeat by themselves: every partial and every swell fits a whole number of times
        n, r = 2 * RATE, np.random.default_rng(51 if name == "Shimmer" else 52)
        t, x = np.arange(n) / n, np.zeros(n)
        for k in range(26 if name == "Shimmer" else 30):
            if name == "Shimmer":                            # high, not in tune with each other
                f, a = 2 * (262 * 2 ** r.uniform(1.0, 4.4)), 1.0
                f = round(f)
            else:                                            # one tall harmonic row, each step with its own slow swell
                f, a = 2 * 262 * (k + 1), (k + 1) ** -0.55
            m = int(r.integers(1, 6))
            swell = (0.5 + 0.5 * np.sin(2 * np.pi * (m * t + r.random()))) ** 2
            x += a * swell * np.sin(2 * np.pi * (f * t + r.random()))
        root = 69 + 12 * math.log2(262 / 440.0)
        return [(even(np.concatenate([x, x[:2]]), 0), 2, root)]
    raise SystemExit(name)


def play(bank, sound, note, n, start=0.0, loop=True):
    """A note of a printed sound, for the hits and the loops."""
    zones = bank[sound]
    x, ls, root, top = next((z for z in zones if note <= z[3]), zones[-1])
    ratio = 2 ** ((note - root) / 12)
    pos = start * RATE + np.arange(n) * ratio
    if ls and loop:
        L = len(x) - ls
        pos = np.where(pos >= len(x), ls + (pos - ls) % L, pos)
    ok = pos < len(x) - 1
    i = np.minimum(pos.astype(int), len(x) - 2)
    f = pos - i
    return np.where(ok, x[i] * (1 - f) + x[i + 1] * f, 0)


def loops(name, bank):
    """One bar of 16 steps at 120 BPM (2 s at middle C), wrapped round so it repeats without a seam."""
    n = 2 * RATE
    step = n // 16
    out = np.zeros(3 * n)

    def put(sound, note, at, secs, g=1.0, fade=0.25, start=0.0):
        m = int(secs * RATE)
        v = play(bank, sound, note, m, start) * np.exp(-np.arange(m) / RATE / fade) * g
        v[-200:] *= np.linspace(1, 0, 200)
        s = int(at * step)
        out[s:s + m] += v
    if name == "Loop Lantern":                               # tuned metal and wood in an odd dance: seven against sixteen
        for k, nt in enumerate((72, 79, 74, 84, 77, 81, 86)):
            put("Bronze", nt, k * 16 / 7, 1.1, .7, .22)
        for a, nt in ((0, 60), (3, 67), (6, 62), (10, 67), (13, 58)):
            put("Kalimba", nt, a, .8, .9, .20)
        for a in (2, 5, 8, 9, 14):
            put("Clank", 79 + (a * 5) % 7, a, .3, .28, .05)
        put("Whispers", 72, 0, 1.6, .35, .7); put("Glass Bell", 91, 11, 1.4, .35, .4)
    elif name == "Loop Rattle":
        for a in range(16):
            put("Tick", 60 + (a * 7) % 5, a + (0.18 if a & 1 else 0), .06, .9 if a % 4 == 0 else .45, .02)
        for a, nt in ((0, 48), (3, 55), (6, 48), (7, 60), (10, 50), (12, 55), (15, 62)):
            put("Log Drum", nt, a, .5, .9, .12)
        for a in (4, 12):
            put("Clank", 66, a, .5, .5, .10)
        for a in (2, 9, 11):
            put("Mallet", 74, a, .12, .7, .05)
    elif name == "Loop Voices":
        for a, nt, s in ((0, 60, "Doo"), (3, 67, "Doo"), (6, 70, "Doo"), (8, 65, "Doo"), (11, 72, "Doo"), (14, 63, "Doo")):
            put(s, nt, a, .7, .9, .20)
        for a in (2, 5, 10, 13):
            put("Whispers", 79, a, .16, .7, .06)
        put("Women", 79, 4, 1.4, .30, .6); put("Men", 48, 0, 1.8, .4, .8)
    elif name == "Loop Chatter":                             # the first moments of many sounds, cut together like syllables
        said = ("Doo", "Chiff", "Reed Bite", "Glass Tap", "Lip", "Pipe Spit", "Log Tap", "Doo", "Thumb", "Steam", "Vibe Tap", "Horn Bite", "Doo", "Scrape", "Tine Tap", "Quill")
        note = (55, 67, 58, 79, 62, 70, 50, 65, 48, 60, 74, 55, 60, 64, 79, 67)
        for k, (snd, nt) in enumerate(zip(said, note)):
            put(snd, nt, k + (0.12 if k & 1 else 0), .20, (1.0, .6, .8, .55)[k % 4], .09)
        for a, nt in ((0, 36), (6, 36), (11, 39)):
            put("Log Tap", nt, a, .3, .9, .12)
    elif name == "Loop Carousel":                            # glass and wood in threes over sixteen
        for k, nt in enumerate((84, 79, 88, 76, 84, 91, 79, 86, 74, 83, 88)):
            put("Glass Tap", nt, k * 16 / 11, .5, .6 if k % 3 else .95, .16)
        for a, nt in ((0, 60), (4, 64), (6, 67), (10, 60), (12, 69)):
            put("Music Box", nt, a, .9, .6, .25)
        for a in (3, 7, 11, 15):
            put("Tine Tap", 72 + a % 5, a, .2, .5, .06)
        put("Shimmer", 60, 0, 1.9, .16, 1.2)
    elif name == "Loop Piston":                              # air, metal and a low knock
        for a in (0, 8):
            put("Log Tap", 34, a, .3, 1.2, .12)
        for a in (4, 12):
            put("Steam", 60, a, .5, .8, .16)
        for a, nt in ((2, 62), (5, 55), (7, 67), (10, 62), (13, 50), (14, 74)):
            put("Clank", nt, a, .3, .45, .06)
        for a in range(0, 16, 2):
            put("Scrape", 72, a + 1, .10, .35, .04)
    else:                                                    # Loop Works: machines
        for a in (0, 4, 8, 12):
            put("Hammer", 36, a, .3, 1.2, .10)
        for a, nt in ((2, 55), (6, 58), (7, 70), (10, 55), (14, 61), (15, 74)):
            put("Clank", nt, a, .5, .55, .09)
        for a in range(16):
            put("White Noise", 84, a, .05, .20 if a % 2 else .34, .012)
        for a, nt in ((0, 36), (3, 36), (8, 39), (11, 34)):
            put("Rubber Bass", nt, a, .35, .8, .12)
    y = out[:n] + out[n:2 * n] + out[2 * n:]
    y = y * (0.80 / np.abs(y).max())
    return [(np.concatenate([y, y[:2]]), 2, 60.0)]


# keys of a kit, from middle C's octave down: (key, plugin, program, the note there, seconds)
def kit(name, plugin, program):
    if plugin == "GreasyDrumz":
        k0 = 36
        rows = [(k0 + i, plugin, program, k0 + i, 1.2) for i in range(12)]
        other = "Peak Time" if name == "Kit Club" else "Boom Bap"
        rows += [(k0 + 12 + i, plugin, other, k0 + i, 1.2) for i in range(12)]
        return rows
    progs = ["Three Congas Low", "Metal Drawer", "Wood Drawer"]       # open and slap of each program's four seats
    return [(36 + 8 * p + s, "Handz", progs[p], 40 + s, 1.0) for p in range(3) for s in range(8)]


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for name, kind, plugin, program, lo, hi, step, o in SOUNDS:
        if kind in ("tone", "bed"):
            for note in range(lo, hi + 1, step):
                hold = 3.6 if kind == "bed" else 2.6
                key = note + (12 if note >= o.get("fold", 999) else 0) + o.get("shift", 0)
                jobs[(name, note)] = (plugin, program, key, o.get("vel", 104), hold, hold + 0.1, bool(o.get("notes")))
        if kind == "kit":
            for key, pl, pr, nt, secs in kit(name, plugin, program):
                jobs[(name, key)] = (pl, pr, nt, 110, 0.2, secs, False)
    with ThreadPoolExecutor(12) as ex:
        got = dict(zip(jobs, ex.map(render, jobs.values())))
    bank, flags = {}, {}
    order = sorted(SOUNDS, key=lambda s: {"tone": 0, "bed": 0, "kit": 0, "piece": 1, "back": 1}.get(s[1], 2 if s[1] == "made" and s[0] != "Grand Hit" else 3))
    for name, kind, plugin, program, lo, hi, step, o in order:
        zones = []
        flags[name] = 1 if kind == "kit" else 0
        if kind in ("tone", "bed"):
            roots = list(range(lo, hi + 1, step))
            for k, note in enumerate(roots):
                x = highpass(got[(name, note)], 18, SR)
                if np.abs(x).max() < 1e-4:
                    print("SILENT", name, note)
                    continue
                x = x[onset(x, SR, o.get("skip", 0)):]
                y, ls, root, said = tone(x, note, o.get("len", 0.8), kind == "bed")
                y = even(y, ls)
                top = 127.0 if note == roots[-1] else note + step / 2.0
                zones.append((y, ls, root, top))
                if REPORT:
                    off = abs(root - note)
                    print("%-13s %s%s" % (name, said, "   <-- PITCH" if off > 0.3 else ""))
        elif kind == "piece":
            for x, ls, root, top in bank[o["of"]][::2]:
                n = int(o["len"] * RATE)
                y = x[:n] * np.cos(np.linspace(0, np.pi / 2, n)) ** 1.5
                zones.append((even(y, 0), 0, root, top))
            zones = [(z[0], 0, z[2], (127.0 if k == len(zones) - 1 else (z[2] + zones[k + 1][2]) / 2)) for k, z in enumerate(zones)]
        elif kind == "back":
            for x, ls, root, top in bank[o["of"]][1::2]:
                n = min(len(x), int(1.15 * RATE))
                y = x[:n][::-1] * np.linspace(0.02, 1, n) ** 1.6
                y[-60:] *= np.linspace(1, 0, 60)
                zones.append((even(y[::-1], 0)[::-1], 0, root, top))
            zones = [(z[0], 0, z[2], (127.0 if k == len(zones) - 1 else (z[2] + zones[k + 1][2]) / 2)) for k, z in enumerate(zones)]
        elif kind == "kit":
            keys = [q[0] for q in kit(name, plugin, program)]
            for key in keys:
                x = got[(name, key)]
                if np.abs(x).max() < 1e-4:
                    print("SILENT", name, key)
                    continue
                y = shot(x[onset(x, SR):], key, 1.0)
                zones.append((y * (0.85 / np.abs(y).max()), 0, float(key), float(key)))
        elif kind == "made":
            zones = [(x, ls, root, 127.0) for x, ls, root in made(name, bank)]
        else:
            zones = [(x, ls, root, 127.0) for x, ls, root in loops(name, bank)]
        bank[name] = zones
    # ---- the file
    data, zrows, srows = [np.zeros(1, np.int16)], [], []
    total = 1

    def store(y, ls):
        nonlocal total
        tail = y[ls:ls + GUARD] if ls else np.zeros(GUARD)
        q = np.round(np.clip(np.concatenate([y, tail]), -1, 1) * 32767).astype(np.int16)
        at = total
        data.append(q)
        total += len(q)
        return at
    print("%-13s %s" % ("", "zones, seconds, KB"))
    for name, kind, *_ in SOUNDS:
        first, was = len(zrows), total
        for y, ls, root, top in bank[name]:
            assert not ls or (ls & 1 == 0 and (len(y) - ls) & 1 == 0), name
            at, half = store(y, ls), 0
            if top - root > 7:                                # notes far above the root read a half-rate copy
                L = len(y) - ls
                long = np.concatenate([np.zeros(64), y, np.tile(y[ls:], 1 + 200 // max(1, L))[:200] if ls else np.zeros(200)])
                h = np.sinc((np.arange(-40, 41)) / 2.15) / 2.15 * np.cos(np.pi * np.arange(-40, 41) / 82) ** 2
                low = np.convolve(long, h / h.sum(), "same")[64::2]
                q = np.round(np.clip(low[: len(y) // 2 + GUARD], -1, 1) * 32767).astype(np.int16)
                half = total
                data.append(q)
                total += len(q)
            zrows.append((root, top, at, len(y), ls, half))
        srows.append((first, len(zrows) - first, flags[name]))
        print("%-13s %d, %.1f, %d" % (name, len(zrows) - first, (total - was) / RATE, (total - was) // 512))
    out = ROOT / "Content/digitz.rom"
    with open(out, "wb") as f:
        f.write(b"DGR1" + struct.pack("<III", len(srows), len(zrows), total))
        for r in srows:
            f.write(struct.pack("<III", *r))
        for r in zrows:
            f.write(struct.pack("<ffIIII", *r))
        f.write(np.concatenate(data).tobytes())
    lines = ["Digitz sample ROM (c) 2026 GreasyCratez, MIT licence like the rest of the plugin.",
             "Every sample is a render of one of our own instruments or is made from numbers in tools/make_rom.py.",
             "There are no recordings or samples by anyone else in it, and nothing from any other maker's instrument.", ""]
    lines += ["%-13s %s" % (s[0], '%s "%s"' % (s[2], s[3]) if s[2] else "from %s" % s[7]["of"] if "of" in s[7] else "made in tools/make_rom.py") for s in SOUNDS]
    (ROOT / "Content/CREDITS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("rom: %d sounds, %d zones, %.1f MB" % (len(srows), len(zrows), out.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
