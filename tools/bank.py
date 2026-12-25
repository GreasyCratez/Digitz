"""Factory programs of GreasyCratez Digitz -> src/dg_bank.h.

    python tools/bank.py              writes the bank with the level trims of tools/bank_levels.json (if there is one)
    python tools/bank.py --no-level   writes it without trims (what tests/probe --level measures)

A program is the panel's defaults plus changes. Every setting is our own, made for this engine; no factory data of any
instrument is used. Short forms: s(n, wave, level, ...) sets one source, fx(n, type, mix, time, color, depth) one effect.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import panel  # noqa: E402

P = {p[0]: p for p in panel.params}
W = {n: i for i, n in enumerate(panel.WAVES)}
X = {n: i for i, n in enumerate(panel.FXTYPES)}
EIGHT, HYBRID, SIXTEEN, STATION, PARTIALS, RAW = range(6)
SAME, ANSWER, FOLLOW = 1, 2, 3
C2, C4D, C4, C8D, C4T, C8, C16D, C8T, C16 = range(9)
LINEAR, SOFT, HARD, FLAT, LOUD, QUIET, FADEIN, FADEOUT = range(8)
ALL, BELOW, ABOVE, FLOW, FHIGH, ONE = range(6)
PAIRS, SERIES, F1 = range(3)
MONO, LEGATO, V4, V6, V8, V12, V16 = range(7)
FREE, B4, B2, B1, H2, Q4, E8D, E8, E8T, S16 = range(10)
TRI, SAW, SQR, RND = range(4)


def s(n, wave, level=80, env=None, **kw):
    """One source. env: (attack, decay, break, slope, sustain, release)."""
    d = {"wave": W[wave], "level": level}
    if env:
        d.update(zip(("atk", "dec", "brk", "slp", "sus", "rel"), env))
    d.update(kw)
    return {"s%d%s" % (n, k): v for k, v in d.items()}


def fil(n, cut=9000, env=0, e=None, **kw):
    d = {"cut": cut, "env": env}
    if e:
        d.update(zip(("atk", "dec", "brk", "slp", "sus", "rel"), e))
    d.update(kw)
    return {"f%d%s" % (n, k): v for k, v in d.items()}


def fx(n, kind, mix=30, time=50, color=50, depth=50):
    return {"x%dtype" % n: X[kind], "x%dmix" % n: mix, "x%dtime" % n: time, "x%dtone" % n: color, "x%ddepth" % n: depth}


def pr(name, *parts, **kw):
    d = {}
    for q in parts:
        d.update(q)
    d.update(kw)
    return name, d


# envelopes: (attack, decay, break, slope, sustain, release)
KEY = (1, 1100, 62, 4500, 0, 180)          # a struck string: falls quickly, then slowly
STAB = (1, 420, 70, 1600, 0, 120)
BELL = (1, 900, 60, 6000, 0, 1400)
HOLD = (1, 300, 95, 1000, 90, 120)          # organs, basses that stay
PAD = (420, 800, 95, 2000, 88, 1100)
SWELL = (900, 900, 95, 2000, 90, 1800)
BOW = (70, 500, 94, 1200, 88, 320)
BRASS = (22, 260, 88, 900, 82, 160)
BASS = (1, 700, 76, 2600, 40, 90)
HIT = (1, 90, 40, 200, 0, 90)
FULL = (1, 2000, 100, 2000, 100, 60)        # the sample brings its own shape
DRUM = (1, 2000, 100, 2000, 100, 2500)
FENV = (1, 520, 45, 2400, 12, 260)
FSLOW = (700, 1400, 85, 3000, 60, 1400)
FPLUCK = (1, 180, 25, 700, 0, 160)
HALL = fx(2, "Hall", 24, 50, 55, 60)
ROOM = fx(2, "Room", 20, 45, 60, 50)
PLATE = fx(2, "Plate", 22, 45, 60, 50)
NONE1 = fx(1, "Off", 0)
CHO = fx(1, "Chorus", 40, 35, 40, 45)
WIDE = fx(1, "Chorus", 60, 28, 55, 60)
ENS = fx(1, "Ensemble", 70, 45, 50, 55)
OPEN = dict(fil(1, 18000, 0, key=0), **fil(2, 18000, 0, key=0))

PROGRAMS = [
    # ----- pianos and keys
    pr("House Keys", s(1, "House Grand", 86, KEY), s(2, "Hammer", 40, FULL, curve=HARD), fil(1, 7200, 26, FENV, key=30, vel=60), fx(1, "Exciter", 34, 45, 40, 45), ROOM, voices=V8, high=2.0),
    pr("Late Grand", s(1, "Soft Grand", 84, (1, 1800, 66, 7000, 0, 260)), fil(1, 5200, 30, FENV, key=30, vel=60), fx(1, "Chorus", 14, 30, 50, 30), HALL, voices=V12),
    pr("Stacked Piano", s(1, "House Grand", 84, KEY), s(2, "House Grand", 54, KEY, semi=12, pan=20), s(3, "Tack Grand", 50, KEY, pan=-20), fil(1, 9000, 20, FENV), fil(2, 8000, 20, FENV), CHO, ROOM, detune=16),
    pr("Tack in the Attic", s(1, "Tack Grand", 84, KEY), s(2, "Quill", 40, FULL), fil(1, 8200, 10, FENV), fx(1, "Tremolo", 24, 48, 100, 40), ROOM, drift=24, grain=6),
    pr("Tines and Glass", s(1, "Tine Piano", 84, KEY), s(2, "Glass", 34, BELL, semi=12, curve=HARD), s(3, "Tine Cycle", 46, KEY, fine=4), fil(1, 9000, 20, FENV, vel=60), fil(2, 5000, 30, FENV), WIDE, HALL, detune=20),
    pr("Bark on Four", s(1, "Reed Piano", 88, KEY), s(2, "Reed Cycle", 40, KEY), fil(1, 5200, 36, FENV, vel=70), fil(2, 5000), fx(1, "Tremolo", 60, 42, 100, 50), ROOM, fdrive=22),
    pr("Digital Tines", s(1, "Bent 5", 26, (1, 260, 34, 1400, 0, 300), semi=12, curve=HARD), s(2, "Bent 1", 76, KEY), s(3, "Tine Cycle", 60, KEY, fine=6), s(4, "Tick", 30, FULL), fil(1, 9000, 10, FENV), fil(2, 7000, 20, FENV), WIDE, HALL, detune=26),
    pr("Clav Handshake", s(1, "Funk Clav", 86, STAB), s(2, "Clav Cycle", 36, STAB), fil(1, 2600, 52, FPLUCK, res=36, vel=80), fx(1, "Phaser", 46, 34, 40, 55), ROOM, machine=SIXTEEN),
    pr("Quill and Velvet", s(1, "Quill Keys", 84, KEY), s(2, "Quill Cycle", 44, KEY, semi=12), s(3, "Strings", 36, SWELL), fil(1, 9500), fil(2, 3200, 20, FSLOW), CHO, HALL),
    pr("Piano and Strings", s(1, "House Grand", 84, KEY), s(2, "Soft Grand", 30, KEY), s(3, "Strings", 56, SWELL), s(4, "Violins", 30, SWELL, semi=12), fil(1, 7600, 24, FENV), fil(2, 5200, 12, FSLOW), fx(1, "Chorus", 24, 30, 50, 40), HALL, voices=V8),
    pr("Piano and Choir", s(1, "Soft Grand", 86, KEY), s(3, "Choir", 56, PAD), s(4, "Oohs", 40, SWELL), fil(1, 7000, 24, FENV), fil(2, 5000), fx(1, "Chorus", 30, 30, 50, 40), HALL),
    # ----- organs
    pr("Basement Organ", s(1, "Ping Organ", 86, (1, 260, 84, 900, 76, 70)), s(2, "Drawbar 5", 50, (1, 200, 70, 700, 60, 60)), s(3, "Blip", 60, FULL), fil(1, 7500), fil(2, 9000), fx(1, "Chorus", 22, 40, 40, 40), ROOM, detune=6, vel=30),
    pr("Club Organ Two", s(1, "Bop Organ", 84, HOLD), s(2, "Third Bar", 52, (1, 240, 60, 600, 40, 60)), s(3, "Sine", 60, HOLD, semi=-12), fil(1, 5600, 24, FPLUCK), fil(2, 3000), fx(1, "Overdrive", 24, 30, 60, 26), ROOM, vel=25),
    pr("Hollow Organ Bass", s(1, "Stopped Pipe", 84, BASS), s(2, "Drawbar 1", 62, BASS, semi=12), s(3, "Blip", 56, FULL), s(4, "Sine", 60, BASS, semi=-12), fil(1, 3400, 30, FPLUCK), fil(2, 6000), NONE1, fx(2, "Room", 12), octave=-1, voices=V4),
    pr("Full Drawbars", s(1, "Full Organ", 84, HOLD), s(2, "Drawbar 4", 44, HOLD), fil(1, 9000), fx(1, "Rotary", 80, 85, 50, 60), ROOM, vel=0),
    pr("Slow Rotor", s(1, "Drawbar 3", 80, HOLD), s(2, "Drawbar 2", 60, HOLD), s(3, "Blip", 30, FULL), fil(1, 6500), fil(2, 9000), fx(1, "Rotary", 90, 8, 50, 70), HALL, vel=0),
    pr("Chapel Pipes", s(1, "Mixture", 66, (30, 300, 100, 1000, 100, 260)), s(2, "Open Pipe", 74, (45, 300, 100, 1000, 100, 260), semi=-12), s(3, "Stopped Pipe", 60, (60, 300, 100, 1000, 100, 300)), s(4, "Chiff", 34, FULL, semi=12), OPEN, NONE1, fx(2, "Hall", 40, 80, 50, 80), vel=0, detune=18),
    pr("Seaside Theatre", s(1, "Theatre", 80, HOLD), s(2, "Reed Pipe", 44, HOLD, semi=12), s(3, "Hush Organ", 40, PAD), fil(1, 7000), fx(1, "Tremolo", 70, 58, 30, 50), HALL, vel=0, vdepth=24, vdelay=1),
    pr("Combo Party", s(1, "Combo", 84, HOLD), s(2, "Pulse 25", 34, HOLD, semi=12), fil(1, 9500), fx(1, "Tremolo", 50, 60, 0, 40), ROOM, vel=0, vdepth=20, vdelay=1),
    pr("Squeeze and Saw", s(1, "Squeeze Box", 86, HOLD), s(2, "Oboe Cycle", 34, HOLD, semi=12), fil(1, 8000), CHO, ROOM, detune=24),
    # ----- basses
    pr("Slap Room", s(1, "Slap Bass", 88, BASS), s(2, "Thumb", 40, FULL, curve=HARD, semi=12), fil(1, 6500, 40, FPLUCK, vel=80), fx(1, "Exciter", 30, 30, 40, 40), fx(2, "Room", 10), octave=-1, voices=V4),
    pr("Solid Pick", s(1, "Pick Bass", 88, BASS), s(2, "Bass Cycle", 40, BASS), fil(1, 3600, 40, FPLUCK), NONE1, fx(2, "Room", 8), octave=-1, voices=MONO, fdrive=22),
    pr("Fretless Friend", s(1, "Fretless", 88, (1, 900, 84, 3000, 60, 120)), s(2, "Sine", 40, BASS), fil(1, 3000, 30, FENV), fx(1, "Chorus", 36, 26, 40, 40), fx(2, "Room", 14), octave=-1, voices=LEGATO, glide=60, vdepth=16, vdelay=500),
    pr("Upright Smoke", s(1, "Upright", 88, BASS), s(2, "Tick", 20, FULL), fil(1, 5000, 20, FENV), NONE1, fx(2, "Room", 16), octave=-1, voices=V4),
    pr("Slap on Demand", s(1, "Finger Bass", 88, BASS, curve=QUIET), s(2, "Slap Bass", 88, BASS, curve=LOUD), fil(1, 5200, 34, FPLUCK), NONE1, fx(2, "Room", 10), octave=-1, voices=V4, switch=100, spread=0, detune=0),
    pr("Rubber Boots", s(1, "Rubber Bass", 86, BASS), s(2, "Square", 40, BASS, semi=-12), fil(1, 700, 52, FPLUCK, res=40, vel=60), NONE1, fx(2, "Off", 0), machine=HYBRID, octave=-1, voices=MONO, fdrive=26),
    pr("Neon Low End", s(1, "Neon Bass", 82, BASS), s(2, "Saw", 58, BASS, fine=6), s(3, "Pulse 25", 50, BASS, semi=-12), fil(1, 900, 58, FPLUCK, res=30), fil(2, 700, 30, FPLUCK), CHO, fx(2, "Off", 0), machine=HYBRID, octave=-1, voices=MONO),
    pr("Eight Bit Bass", s(1, "Pulse 25", 84, BASS), s(2, "Two Bits", 60, BASS, semi=-12), s(3, "Tick", 30, FULL), NONE1, fx(2, "Off", 0), machine=EIGHT, octave=-1, voices=MONO, grain=16),
    pr("Bent Metal Bass", s(1, "Slap Cycle", 80, BASS), s(2, "Bent 3", 66, BASS), s(3, "Clank", 26, FULL), fil(1, 2400, 44, FPLUCK), fil(2, 9000), fx(1, "Overdrive", 30, 20, 50, 34), fx(2, "Room", 8), am12=24, octave=-1, voices=MONO),
    pr("Pedal Below", s(1, "Boom Bass", 86, HOLD), s(2, "Sine", 60, HOLD, semi=-12), fil(1, 1600, 20, FENV), NONE1, fx(2, "Off", 0), octave=-1, voices=LEGATO, glide=40, spread=0),
    # ----- plucked strings
    pr("Nylon Porch", s(1, "Nylon", 88, KEY), s(2, "Gut Cycle", 24, KEY), fil(1, 7000, 20, FENV), NONE1, ROOM, voices=V8),
    pr("Twelve Wires", s(1, "Steel String", 84, KEY), s(2, "Steel String", 56, KEY, semi=12, pan=24), s(3, "Pluck", 30, FULL, semi=12), fil(1, 12000), fil(2, 12000), WIDE, HALL, detune=30),
    pr("Clean and Wide", s(1, "Clean Guitar", 88, KEY), s(2, "Wire Cycle", 20, KEY), fil(1, 8000, 14, FENV), fx(1, "Chorus", 70, 32, 45, 60), fx(2, "Cross Echo", 24, 70, 50, 34)),
    pr("Lead Through Fog", s(1, "Lead Guitar", 86, HOLD), s(2, "Saw", 26, HOLD, semi=12), fil(1, 6500), fx(1, "Overdrive", 60, 30, 55, 50), fx(2, "Cross Echo", 28, 70, 40, 44), voices=LEGATO, glide=50, vdepth=24, vdelay=500),
    pr("Muted Row", s(1, "Mute Guitar", 88, STAB), s(2, "Pluck", 30, FULL), fil(1, 6000, 20, FPLUCK), fx(1, "Echo", 26, 70, 40, 34), ROOM),
    pr("Paper Koto", s(1, "Koto", 86, KEY), s(2, "Quill", 34, FULL, semi=12), fil(1, 10000), NONE1, HALL, bstart=-0.4, btime=60),
    pr("Sitar Machine", s(1, "Sitar", 86, KEY), s(2, "Comb of 4", 30, KEY), fil(1, 6500, 26, FENV, res=40), fx(1, "Flanger", 34, 20, 70, 40), HALL, machine=SIXTEEN),
    pr("Harp from Air", s(1, "Harp", 86, BELL), s(2, "Flute Cycle", 24, PAD, semi=12), fil(1, 9000), CHO, fx(2, "Hall", 36, 65, 50, 70), voices=V12),
    pr("Pizzicato Rain", s(1, "Pizzicato", 86, STAB), s(2, "Marimba", 34, STAB, semi=12), fil(1, 9000), fx(1, "Cross Echo", 34, 70, 50, 46), HALL),
    # ----- strings and brass
    pr("Section Strings", s(1, "Strings", 80, BOW), s(2, "Violins", 56, BOW, semi=12), s(3, "Quartet", 36, BOW), fil(1, 7500), fil(2, 6500), fx(1, "Ensemble", 40, 40, 50, 40), HALL, detune=30, spread=60),
    pr("Slow Velvet", s(1, "Strings", 76, SWELL), s(2, "Bow Cycle", 60, SWELL, fine=7), s(3, "Warm Saw", 44, SWELL, fine=-7), fil(1, 3000, 16, FSLOW), fil(2, 1800, 24, FSLOW), ENS, fx(2, "Hall", 32, 60, 45, 70), detune=30, spread=70),
    pr("Bow and Rosin", s(1, "Cello", 86, BOW), s(2, "Bow Bright", 26, BOW), fil(1, 6000), NONE1, HALL, voices=LEGATO, glide=40, vdepth=26, vdelay=500, drift=20),
    pr("Marcato Machine", s(1, "Quartet", 80, (12, 240, 74, 900, 60, 200)), s(2, "Strings", 60, (12, 240, 74, 900, 60, 200), semi=-12), s(3, "Bow Bright", 34, STAB), fil(1, 6500, 26, FENV), fil(2, 6000), CHO, PLATE, detune=28),
    pr("Brass Row", s(1, "Brass Row", 84, BRASS), s(2, "Brass Cycle", 40, BRASS), s(3, "Lip", 34, FULL), fil(1, 5200, 34, FENV, vel=60), fil(2, 9000), CHO, PLATE, detune=22),
    pr("Eighty Six Brass", s(1, "Stab Brass", 80, BRASS), s(2, "Saw", 60, BRASS), s(3, "Saw", 58, BRASS, semi=-12), fil(1, 1500, 48, (26, 420, 60, 1800, 45, 300)), fil(2, 1200, 44, (26, 420, 60, 1800, 45, 300)), CHO, PLATE, machine=HYBRID, detune=40, spread=60),
    pr("Muted Quarter", s(1, "Mute Brass", 86, BRASS), s(2, "Oboe Cycle", 16, BRASS), fil(1, 7000), NONE1, HALL, voices=LEGATO, glide=40, vdepth=22, vdelay=500, bstart=-0.7, btime=50),
    pr("Far Horns", s(1, "Soft Horn", 84, (50, 400, 94, 1200, 90, 380)), s(2, "Horn Cycle", 48, (70, 400, 94, 1200, 90, 380)), fil(1, 3600, 20, FENV), CHO, fx(2, "Hall", 38, 65, 40, 80), detune=16),
    pr("Sax on the Corner", s(1, "Tenor Sax", 86, HOLD), s(2, "Breath", 20, FULL), fil(1, 7000), fx(1, "Echo", 16, 70, 40, 30), ROOM, voices=LEGATO, glide=35, vdepth=22, vdelay=450, bstart=-0.5, btime=45),
    pr("Two Reeds", s(1, "Alto Sax", 78, HOLD), s(2, "Clarinet", 62, HOLD, semi=-12), fil(1, 7500), CHO, ROOM, detune=16, vdepth=16),
    pr("Oboe Morning", s(1, "Oboe", 86, (30, 400, 94, 1200, 90, 180)), fil(1, 9000), NONE1, HALL, voices=LEGATO, glide=30, vdepth=22, vdelay=400),
    # ----- pipes and voices
    pr("Pan Pipe Lagoon", s(1, "Pan Pipe", 86, (6, 500, 90, 1400, 82, 260)), s(2, "Chiff", 46, FULL), s(3, "Flute Cycle", 30, PAD), fil(1, 9000), fil(2, 4000), fx(1, "Cross Echo", 26, 70, 45, 40), HALL, vdepth=14, vdelay=600),
    pr("Bottle Lake", s(1, "Bottle", 86, (20, 500, 90, 1400, 84, 400)), s(2, "Breath", 22, FULL), s(3, "Sine", 36, PAD), fil(1, 6500), CHO, fx(2, "Hall", 36, 62, 50, 70)),
    pr("Bamboo Temple", s(1, "Bamboo", 86, (8, 600, 90, 1600, 82, 300)), fil(1, 9000), NONE1, fx(2, "Hall", 40, 75, 45, 80), voices=LEGATO, glide=50, vdepth=28, vdelay=700, bstart=-0.8, btime=70),
    pr("Concert Flute", s(1, "Flute", 86, (12, 500, 94, 1400, 90, 200)), s(2, "Breath", 12, FULL), fil(1, 9000), NONE1, HALL, voices=LEGATO, glide=30, vdepth=20, vdelay=450),
    pr("Station Choir", s(1, "Choir", 80, PAD), s(2, "Oohs", 54, PAD), s(3, "Aah", 34, SWELL, fine=6), fil(1, 7000), fil(2, 3600), WIDE, HALL, detune=30, spread=60),
    pr("Men Below", s(1, "Men", 86, PAD), s(2, "Ooh", 40, PAD), fil(1, 5000), CHO, fx(2, "Hall", 38, 70, 40, 80), detune=20),
    pr("Women Above", s(1, "Women", 84, PAD), s(2, "Aah", 34, SWELL), fil(1, 8000), CHO, fx(2, "Hall", 36, 65, 55, 70), detune=20),
    pr("Doo Doo", s(1, "Doo", 86, STAB), s(2, "Oh", 34, STAB), fil(1, 8000), CHO, fx(2, "Plate", 26), detune=18),
    pr("Whisper Ladder", s(1, "Whispers", 80, SWELL), s(2, "Air", 26, SWELL), s(3, "Glass", 30, BELL, semi=12), fil(1, 4200, 20, FSLOW, res=40), fil(2, 9000), fx(1, "Phaser", 50, 14, 50, 70), fx(2, "Hall", 44, 75, 60, 80), machine=SIXTEEN),
    # ----- bells and bars
    pr("Marimba Shade", s(1, "Marimba", 88, STAB), s(2, "Mallet", 40, FULL), OPEN, NONE1, ROOM, voices=V12),
    pr("Vibes at Two", s(1, "Vibes", 86, BELL), s(2, "Bar", 30, BELL), fil(1, 9000), fx(1, "Tremolo", 80, 58, 60, 50), HALL, voices=V12),
    pr("Kalimba Porch", s(1, "Kalimba", 88, STAB), s(2, "Tick", 26, FULL), fil(1, 9000), fx(1, "Cross Echo", 28, 70, 45, 40), ROOM, voices=V12),
    pr("Tower and Frost", s(1, "Tubes", 80, BELL), s(2, "Crystal", 34, BELL, semi=12), s(3, "Ice", 24, BELL), OPEN, CHO, fx(2, "Hall", 40, 72, 60, 80), voices=V12, detune=20),
    pr("Celeste Snow", s(1, "Celeste", 84, BELL), s(2, "Music Box", 50, BELL, semi=12), OPEN, CHO, HALL, voices=V12),
    pr("Oil Drum Noon", s(1, "Oil Drum", 86, STAB), s(2, "Steel Pan", 34, STAB), fil(1, 9000), fx(1, "Chorus", 40, 50, 40, 40), ROOM, voices=V12, drift=16),
    pr("Bronze Court", s(1, "Bronze", 82, BELL), s(2, "Gong Row", 32, BELL), s(3, "Chime", 26, BELL, semi=12), OPEN, NONE1, fx(2, "Hall", 40, 70, 50, 80), voices=V12),
    pr("Ringing Pairs", s(1, "Sine", 60, BELL, semi=17), s(2, "Bell 2", 76, BELL), s(3, "Fork", 50, BELL, semi=7, fine=9), s(4, "Glass Bell", 50, BELL), OPEN, CHO, HALL, am12=70, am34=50, voices=V12),
    pr("Eight Bit Bells", s(1, "Bell 1", 78, BELL), s(2, "Chime", 54, BELL, semi=12), s(3, "Spiral", 24, BELL), fx(1, "Cross Echo", 30, 70, 60, 46), HALL, machine=EIGHT, am12=36),
    pr("Wine Glass Row", s(1, "Wine Glass", 86, (60, 900, 80, 5000, 50, 1400)), s(2, "Glass", 24, PAD), OPEN, CHO, fx(2, "Hall", 40, 70, 60, 80), voices=V12),
    # ----- pads and motion
    pr("Universe of Two", s(1, "Choir", 66, PAD), s(2, "Glass", 34, BELL, semi=12), s(3, "Strings", 50, SWELL, fine=8), s(4, "Music Box", 26, BELL, semi=12, delay=180), fil(1, 7500), fil(2, 5000), WIDE, fx(2, "Hall", 42, 70, 55, 80), detune=30, spread=70),
    pr("Pewter Dawn", s(1, "Soft Saw", 70, SWELL), s(2, "Soft Saw", 66, SWELL, semi=12), s(3, "Horn Cycle", 60, SWELL, semi=-12), s(4, "Air", 16, SWELL), fil(1, 900, 34, FSLOW, res=24), fil(2, 1200, 28, FSLOW, res=20), ENS, fx(2, "Hall", 38, 68, 50, 80), machine=SIXTEEN, detune=44, spread=80),
    pr("Hybrid Horizon", s(1, "Saw", 72, PAD), s(2, "Synced 2", 44, PAD), s(3, "Bow Cycle", 66, SWELL, fine=8), s(4, "Eeh", 36, SWELL), fil(1, 700, 40, FSLOW, res=34), fil(2, 900, 34, FSLOW, res=20), WIDE, HALL, machine=HYBRID, detune=40, spread=80),
    pr("Eight Bit Fog", s(1, "Aah", 72, SWELL), s(2, "Choir", 50, SWELL), s(3, "Ih", 44, SWELL, semi=12, fine=6), s(4, "Band High", 20, SWELL), ENS, fx(2, "Hall", 44, 70, 40, 80), machine=EIGHT, am34=30, detune=40, spread=80),
    pr("Breathing Glass", s(1, "Crystal", 60, PAD), s(2, "Pan Pipe", 60, PAD), s(3, "Fifths", 40, SWELL), fil(1, 3000), fil(2, 1600), WIDE, fx(2, "Hall", 42, 70, 60, 80), machine=SIXTEEN, lf1=40, lf2=-40, lrate=0.18, spread=80, detune=34),
    pr("Square Tide", s(1, "Hollow", 74, PAD), s(2, "Square", 60, PAD, fine=8), s(3, "Pulse 12", 44, PAD, semi=12), fil(1, 1400, res=30), fil(2, 2000, res=30), fx(1, "Phaser", 60, 12, 50, 60), HALL, machine=SIXTEEN, lf1=36, lf2=36, lsync=B2, detune=40, spread=70),
    pr("Four Doors", s(1, "Choir", 72, PAD), s(2, "Brass Cycle", 56, PAD, delay=500), s(3, "Bell 3", 44, BELL, semi=12, delay=1000), s(4, "Strings", 60, PAD, delay=1500), fil(1, 5000), fil(2, 7000), CHO, fx(2, "Hall", 38, 65, 50, 80), spread=90, detune=24),
    pr("Back to the Start", s(1, "Back Grand", 80, FULL), s(2, "Back Bell", 50, FULL), s(3, "Soft Grand", 60, KEY, delay=1100), fil(1, 9000), fil(2, 6000), CHO, fx(2, "Hall", 40, 65, 50, 80), voices=V8),
    pr("Backward Choir", s(1, "Back Choir", 84, FULL), s(2, "Oohs", 40, SWELL), fil(1, 7000), WIDE, fx(2, "Hall", 44, 72, 50, 80), detune=24),
    pr("Random Window", s(1, "Saw", 70, PAD), s(2, "Comb of 3", 40, PAD), s(3, "Strings", 44, SWELL), fil(1, 700, res=64), fil(2, 3000), fx(1, "Cross Echo", 40, 70, 60, 56), HALL, machine=SIXTEEN, lf1=70, lshape=RND, lsync=S16, detune=30),
    pr("Drawn by Hand", s(1, "Drawn", 80, PAD), s(2, "Drawn", 60, PAD, semi=12, fine=6), s(3, "Drawn", 50, SWELL, semi=-12), fil(1, 6000), fil(2, 3000), ENS, HALL, detune=36, spread=70, h1=80, h2=20, h3=70, h4=10, h5=50, h6=44, h7=6, h8=40, h9=30, h10=4, h12=26, h16=18),
    # ----- leads
    pr("Saw with a Tie", s(1, "Saw", 80, HOLD), s(2, "Saw", 74, HOLD, fine=9), s(3, "Square", 50, HOLD, semi=-12), fil(1, 3800, 30, FENV, res=20), fil(2, 2600, 26, FENV), fx(1, "Chorus", 34), fx(2, "Cross Echo", 28, 70, 50, 42), machine=HYBRID, voices=LEGATO, glide=70, vdepth=26, vdelay=400),
    pr("Sync Merchant", s(1, "Synced 3", 80, HOLD), s(2, "Synced 5", 46, HOLD), s(3, "Saw", 40, HOLD, semi=-12), fil(1, 5000, 34, FENV, res=24), fil(2, 3000), fx(1, "Flanger", 40, 18, 60, 50), fx(2, "Echo", 26, 70, 50, 42), machine=HYBRID, voices=LEGATO, glide=60, vdepth=24),
    pr("Two Bit Hero", s(1, "Pulse 12", 80, HOLD), s(2, "Stairs", 54, HOLD, semi=12), fx(1, "Cross Echo", 34, 70, 60, 46), ROOM, machine=EIGHT, voices=LEGATO, glide=40, vdepth=30, vdelay=250, vrate=6.5),
    pr("Glass Whistle", s(1, "Sine", 84, HOLD), s(2, "Fork", 34, HOLD, semi=12), s(3, "Breath", 20, FULL), OPEN, NONE1, fx(2, "Cross Echo", 30, 70, 50, 44), voices=LEGATO, glide=110, vdepth=28, vdelay=350),
    pr("Bent Alarm", s(1, "Bent 4", 78, HOLD), s(2, "Bent 2", 60, HOLD, semi=7), fil(1, 7000), fx(1, "Ring", 26, 50, 60, 40), fx(2, "Plate", 24), am12=40, voices=LEGATO, glide=50, bstart=12, btime=90, vdepth=20),
    # ----- synth chords, plucks, sequences
    pr("Orchestra Punch", s(1, "Grand Hit", 90, FULL), s(2, "Brass Row", 40, STAB), OPEN, NONE1, fx(2, "Gated", 34, 55, 60, 60), voices=V6),
    pr("Rave Letter", s(1, "Saw", 74, STAB), s(2, "Saw", 66, STAB, semi=7), s(3, "Square", 56, STAB, semi=12), s(4, "Tick", 30, FULL), fil(1, 1800, 50, FPLUCK, res=36), fil(2, 2600, 40, FPLUCK, res=30), CHO, fx(2, "Cross Echo", 30, 70, 50, 46), machine=HYBRID, detune=40, spread=60),
    pr("Minor by Machine", s(1, "Pulse 25", 76, STAB), s(2, "Pulse 25", 66, STAB, semi=3), s(3, "Pulse 25", 64, STAB, semi=7), s(4, "Pulse 33", 50, STAB, semi=10), fil(1, 2200, 44, FPLUCK), fil(2, 2200, 44, FPLUCK), CHO, fx(2, "Echo", 34, 70, 45, 50), machine=SIXTEEN, spread=60, voices=V4),
    pr("Plastic Pluck", s(1, "Pulse 12", 80, STAB), s(2, "Peak High", 44, HIT), s(3, "Saw of 8", 44, STAB, semi=12), fil(1, 1600, 56, FPLUCK, res=44), fil(2, 5000), fx(1, "Cross Echo", 36, 70, 55, 50), ROOM, machine=SIXTEEN, voices=V12),
    pr("Cluster Wire", s(1, "Cluster", 74, STAB), s(2, "Primes", 44, HIT), s(3, "Anvil", 40, HIT, semi=12), fil(1, 6000, 20, FPLUCK), fil(2, 9000), fx(1, "Phaser", 40, 24, 60, 60), fx(2, "Plate", 30), am12=30, voices=V12),
    # ----- splits, layers, drums, loops
    pr("Bass Left Grand Right", s(1, "Fretless", 88, BASS, zone=BELOW), s(3, "House Grand", 84, KEY, zone=ABOVE), s(4, "Strings", 34, SWELL, zone=ABOVE), fil(1, 3500, 26, FENV), fil(2, 9000), fx(1, "Chorus", 20), ROOM, spread=0, detune=0),
    pr("Slap Left Brass Right", s(1, "Slap Bass", 88, BASS, zone=BELOW), s(3, "Stab Brass", 80, BRASS, zone=ABOVE), s(4, "Brass Row", 56, BRASS, zone=ABOVE), fil(1, 7000, 26, FPLUCK), fil(2, 6000, 24, FENV), CHO, PLATE, spread=0),
    pr("Soft Horn Hard Trumpet", s(1, "Soft Horn", 84, BRASS, curve=FADEOUT), s(2, "Trumpet", 84, BRASS, curve=FADEIN), fil(1, 8000), CHO, HALL, spread=0, detune=0, switch=88),
    pr("Studio Kit", s(1, "Kit Studio", 90, DRUM), OPEN, NONE1, fx(2, "Room", 14), voices=V16, bend=12, vel=80),
    pr("Club Kit", s(1, "Kit Club", 90, DRUM), OPEN, fx(1, "Exciter", 20), fx(2, "Gated", 14, 40), voices=V16, bend=12, vel=80),
    pr("Hands and Shakers", s(1, "Kit Hands", 90, DRUM), OPEN, NONE1, fx(2, "Room", 18), voices=V16, bend=12, vel=80),
    pr("Lantern Loop", s(1, "Loop Lantern", 86, FULL, zone=ONE), OPEN, NONE1, ROOM, voices=V4, vel=30),
    pr("Rattle Loop", s(1, "Loop Rattle", 86, FULL, zone=ONE), OPEN, NONE1, ROOM, voices=V4, vel=30),
    pr("Works and Voices", s(1, "Loop Works", 80, FULL, zone=ONE), s(2, "Loop Voices", 60, FULL, zone=ONE), s(3, "Choir", 56, PAD), fil(1, 9000), fil(2, 5000), fx(1, "Phaser", 30, 14), HALL, voices=V6, vel=30),
    pr("Init", s(1, "Saw", 80, FULL), OPEN, fx(1, "Off", 0), fx(2, "Off", 0), detune=0, spread=0, drift=0),
    # ----- added in 0.2.0: Partials. Sampled moments pass untouched, plain waves go through the filter under them.
    pr("Frost and Embers", s(1, "Square", 62, PAD, fine=4), s(2, "Glass Bell", 50, BELL, semi=12), s(3, "Saw", 58, SWELL, semi=-12, fine=-5), s(4, "Vibe Tap", 44, FULL, semi=12), fil(1, 1500, 26, FSLOW, res=20), fil(2, 1100, 24, FSLOW), WIDE, fx(2, "Hall", 40, 68, 55, 75), machine=PARTIALS, width12=30, lwidth=40, lrate=0.35, detune=34, spread=70),
    pr("Phoneme Parade", s(1, "Loop Chatter", 54, FULL, zone=ONE), s(2, "Saw", 58, PAD, semi=-12), s(3, "Square", 46, PAD), s(4, "Shimmer", 22, SWELL), fil(1, 600, 50, FSLOW, res=62), fil(2, 800, 40, FSLOW, res=50), CHO, HALL, machine=PARTIALS, detune=30, spread=60, voices=V6, vel=30),
    pr("Vapor Flute", s(1, "Pipe Spit", 60, FULL), s(2, "Square", 60, (60, 500, 92, 1400, 84, 500)), s(3, "Pan Pipe", 56, (30, 500, 90, 1400, 80, 600)), s(4, "Breath", 16, PAD), fil(1, 1300, 24, FENV, key=60), fx(1, "Cross Echo", 28, 70, 45, 42), fx(2, "Hall", 40, 68, 50, 75), machine=PARTIALS, width12=36, lwidth=20, vdepth=14, vdelay=600),
    pr("Velvet Assembly", s(1, "Choir", 64, PAD), s(2, "Square", 50, SWELL, semi=12, fine=5), s(3, "Oohs", 46, SWELL, semi=-12), s(4, "Saw", 48, SWELL, fine=-6), fil(1, 1600, 20, FSLOW), fil(2, 1200, 26, FSLOW), ENS, fx(2, "Hall", 38, 70, 50, 80), machine=PARTIALS, width12=40, lwidth=30, detune=36, spread=80),
    pr("Bowed Lantern", s(1, "Saw", 64, BOW), s(2, "Square", 52, BOW, semi=-12), s(3, "Bow Bite", 60, FULL), s(4, "Bronze", 36, BELL, semi=12), fil(1, 2100, 30, FENV, res=24), CHO, fx(2, "Hall", 34, 62, 50, 70), machine=PARTIALS, detune=30, spread=60),
    pr("Clipped Orchestra", s(1, "Pizzicato", 80, STAB), s(2, "Square", 48, (1, 160, 40, 500, 0, 160), semi=12), s(3, "Horn Bite", 56, FULL), s(4, "Saw", 56, (1, 200, 46, 700, 0, 200)), fil(1, 2600, 40, FPLUCK), fil(2, 1500, 50, FPLUCK, res=30), WIDE, fx(2, "Hall", 34, 55, 60, 65), machine=PARTIALS, width12=30, detune=30, spread=70, voices=V12),
    pr("Slow Panorama", s(1, "Saw", 64, SWELL), s(2, "Square", 58, SWELL, semi=7), s(3, "Strings", 50, SWELL, semi=12), s(4, "Tine Tap", 40, FULL, semi=12), fil(1, 700, 40, (1600, 2200, 85, 4000, 60, 2200), res=34), fil(2, 2000), ENS, fx(2, "Hall", 44, 76, 50, 85), machine=PARTIALS, width12=46, lwidth=34, lrate=0.24, detune=40, spread=85),
    pr("Nylon in the Mist", s(1, "Nylon", 82, KEY), s(2, "Square", 42, SWELL), s(3, "Whispers", 26, SWELL), s(4, "Saw", 40, SWELL, semi=12, fine=6), fil(1, 1200, 20, FSLOW), fil(2, 900, 26, FSLOW), CHO, fx(2, "Hall", 40, 68, 50, 78), machine=PARTIALS, width12=44, lwidth=30, detune=26, spread=70),
    pr("Carousel at Dusk", s(1, "Loop Carousel", 54, FULL, zone=ONE), s(2, "Square", 48, PAD, semi=-12), s(3, "Women", 40, SWELL), s(4, "Saw", 44, PAD, fine=5), fil(1, 1000, 24, FSLOW, res=20), fil(2, 1400, 20, FSLOW), CHO, HALL, machine=PARTIALS, width12=34, detune=26, spread=60, voices=V6, vel=30),
    pr("Piston Ballet", s(1, "Loop Piston", 56, FULL, zone=ONE), s(2, "Saw", 60, STAB, semi=-12), s(3, "Horn Bite", 40, FULL), s(4, "Square", 48, STAB), fil(1, 700, 54, FPLUCK, res=56), fil(2, 1100, 46, FPLUCK, res=40), fx(1, "Echo", 24, 70, 45, 40), fx(2, "Gated", 20, 45), machine=PARTIALS, spread=60, voices=V6, vel=40),
    pr("Answering Bells", s(1, "Glass Bell", 74, BELL), s(2, "Square", 36, BELL), s(3, "Celeste", 74, BELL, semi=12), s(4, "Saw", 34, BELL), fil(1, 1800, 30, FENV), fil(2, 1800, 30, FENV), CHO, fx(2, "Hall", 34, 62, 55, 70), machine=PARTIALS, chase=ANSWER, ctime=C8D, clevel=76, ccount=5, spread=80, voices=V12),
    pr("Two Room Harp", s(1, "Harp", 80, BELL), s(2, "Tine Tap", 40, FULL), s(3, "Kalimba", 70, STAB, semi=12), s(4, "Square", 30, STAB, semi=12), fil(1, 6000), fil(2, 1600, 40, FPLUCK), CHO, HALL, machine=PARTIALS, chase=FOLLOW, ctime=C8, clevel=72, ccount=4, spread=70, voices=V12),
    pr("Steam Organ", s(1, "Steam", 44, FULL), s(2, "Square", 70, HOLD), s(3, "Blip", 44, FULL), s(4, "Square", 54, HOLD, semi=12), fil(1, 2400, 16, FENV, key=60), fil(2, 3000, key=60), fx(1, "Rotary", 50, 70, 50, 50), ROOM, machine=PARTIALS, width12=20, width34=40, vel=20, detune=16),
    pr("Glass Syllables", s(1, "Glass Tap", 64, FULL, semi=12), s(2, "Saw", 58, (1, 500, 60, 2400, 20, 500)), s(3, "Doo", 60, STAB), s(4, "Square", 44, KEY, fine=5), fil(1, 1300, 40, FENV, res=40), fil(2, 1500, 36, FENV, res=30), WIDE, HALL, machine=PARTIALS, detune=26, spread=70, voices=V12),
    pr("Width and Velvet", s(1, "Square", 70, BOW), s(2, "Square", 66, BOW, fine=7), s(3, "Saw", 56, BOW, semi=-12), s(4, "Bow Bite", 22, FULL), fil(1, 2600, 16, FSLOW), fil(2, 1800, 14, FSLOW), ENS, HALL, machine=PARTIALS, width12=40, lwidth=60, lrate=0.55, detune=40, spread=80),
    pr("Log and Square Bass", s(1, "Log Tap", 66, FULL), s(2, "Square", 78, BASS), s(3, "Saw", 56, BASS, semi=-12), fil(1, 700, 44, FPLUCK, res=34, vel=60), fil(2, 600, 36, FPLUCK), NONE1, fx(2, "Room", 8), machine=PARTIALS, octave=-1, voices=MONO, width12=24, spread=0),
    pr("Vault Whistle", s(1, "Bottle", 72, (24, 500, 92, 1400, 86, 400)), s(2, "Triangle", 50, PAD), s(3, "Chiff", 40, FULL, semi=12), s(4, "Spectrum", 16, SWELL), fil(1, 3000), fil(2, 3000), fx(1, "Cross Echo", 14, 70, 45, 40), fx(2, "Hall", 24, 72, 50, 85), machine=PARTIALS, voices=LEGATO, glide=60, vdepth=22, vdelay=500, spread=0),
    pr("Shimmer Field", s(1, "Shimmer", 50, SWELL), s(2, "Saw", 62, SWELL, semi=-12), s(3, "Spectrum", 52, SWELL), s(4, "Square", 52, SWELL, fine=6), fil(1, 900, 30, FSLOW, res=30), fil(2, 1100, 24, FSLOW, res=20), fx(1, "Phaser", 36, 10, 50, 60), fx(2, "Hall", 46, 78, 60, 88), machine=PARTIALS, width34=40, lbal=70, lrate=0.12, detune=40, spread=85),
    pr("Rain on Metal", s(1, "Oil Drum", 60, BELL), s(2, "Square", 50, SWELL), s(3, "Scrape", 30, FULL, semi=7), s(4, "Saw", 50, SWELL, fine=-7), fil(1, 1100, 26, FSLOW), fil(2, 1500, 20, FSLOW, res=30), fx(1, "Cross Echo", 34, 70, 55, 50), HALL, machine=PARTIALS, am12=16, width12=36, detune=30, spread=80, voices=V12),
    pr("Brass over Water", s(1, "Saw", 68, BRASS), s(2, "Saw", 67, BRASS, fine=8), s(3, "Horn Bite", 62, FULL), s(4, "Glass Tap", 30, FULL, semi=24), fil(1, 1300, 46, (30, 460, 62, 2000, 46, 400), res=16), WIDE, fx(2, "Hall", 32, 60, 50, 70), machine=PARTIALS, detune=36, spread=80),
    # ----- added in 0.2.0: Raw Hybrid. Rough eight-bit cycles under a warm filter.
    pr("Rough Silk", s(1, "Saw", 72, SWELL), s(2, "Synth Thin", 50, SWELL, semi=12), s(3, "Saw", 66, SWELL, fine=8), fil(1, 1700, 24, FSLOW, res=16), fil(2, 1500, 24, FSLOW), ENS, HALL, machine=RAW, detune=40, spread=80),
    pr("Torn Sync", s(1, "Saw", 46, HOLD), s(2, "Synth Hard", 84, HOLD, semi=7), fil(1, 3600, 24, (1, 900, 40, 2600, 20, 300), res=20), fx(1, "Chorus", 24), fx(2, "Cross Echo", 28, 70, 50, 44), machine=RAW, sync12=1, sweep2=26, voices=LEGATO, glide=50, vdepth=24, vdelay=350),
    pr("Formant Walk", s(1, "Formant 1", 66, STAB), s(2, "Formant 3", 60, STAB, delay=90), s(3, "Formant 4", 54, STAB, delay=180), s(4, "Formant 5", 48, STAB, delay=270), fil(1, 3600, 24, FENV), fil(2, 4500, 20, FENV), fx(1, "Cross Echo", 34, 70, 50, 48), ROOM, machine=RAW, spread=80, voices=V12),
    pr("Thump and Buzz", s(1, "Thump Cycle", 86, BASS), s(2, "Reed Buzz", 48, BASS), s(3, "Tick", 26, FULL), fil(1, 800, 50, FPLUCK, res=30, vel=60), NONE1, fx(2, "Off", 0), machine=RAW, octave=-1, voices=MONO, fdrive=26, spread=0),
    pr("Dirty Tines", s(1, "Tine Dirty", 82, KEY), s(2, "Tine Cycle", 50, KEY, fine=5), s(3, "Tine Tap", 34, FULL, semi=12, curve=HARD), fil(1, 3000, 40, FENV, vel=80), fil(2, 7000), fx(1, "Tremolo", 54, 42, 100, 48), ROOM, machine=RAW, detune=20, spread=50),
    pr("Copper Fanfare", s(1, "Saw", 74, BRASS), s(2, "Synth Hollow", 56, BRASS), s(3, "Brass Cycle", 62, BRASS, fine=7), fil(1, 900, 58, (24, 380, 58, 1700, 44, 260), res=14, vel=60), fil(2, 1100, 50, (30, 380, 58, 1700, 44, 260)), CHO, PLATE, machine=RAW, detune=36, spread=70),
    pr("Nasal Solo", s(1, "Formant 2", 80, HOLD), s(2, "Reed Buzz", 50, HOLD), s(3, "Pulse 12", 34, HOLD, semi=12), fil(1, 3200, 24, FENV, res=20), fil(2, 3000), fx(1, "Echo", 26, 70, 45, 42), ROOM, machine=RAW, voices=LEGATO, glide=70, vdepth=28, vdelay=300),
    pr("Night Road Bass", s(1, "Grit Bass", 84, BASS), s(2, "Square", 54, BASS, semi=-12), s(3, "Saw", 46, BASS, fine=6), fil(1, 600, 56, FPLUCK, res=44), fil(2, 700, 40, FPLUCK), fx(1, "Chorus", 18), fx(2, "Off", 0), machine=RAW, octave=-1, voices=MONO, chase=0, fdrive=16),
    pr("Three Voice Haze", s(1, "Voice Low", 66, PAD), s(2, "Voice Mid", 60, SWELL, fine=6), s(3, "Voice High", 50, SWELL, semi=12), s(4, "Aah", 40, PAD, semi=-12), fil(1, 2400, 18, FSLOW), fil(2, 2800, 18, FSLOW), ENS, fx(2, "Hall", 42, 72, 45, 80), machine=RAW, detune=36, spread=80),
    pr("Concrete Stab", s(1, "Synth Hard", 74, STAB), s(2, "Synth Hard", 64, STAB, semi=7), s(3, "Oct and Fifth", 60, STAB), s(4, "Horn Bite", 44, FULL), fil(1, 1300, 56, FPLUCK, res=40), fil(2, 1600, 50, FPLUCK, res=30), CHO, fx(2, "Gated", 34, 50, 50, 60), machine=RAW, detune=30, spread=60),
    pr("Clang Tower", s(1, "Bell 1", 60, BELL, semi=5), s(2, "Bell 3", 78, BELL), s(3, "Oct and Fifth", 40, BELL, semi=12), fil(1, 5200, 20, FENV), fil(2, 3500), fx(1, "Chorus", 30, 25, 45, 40), fx(2, "Hall", 40, 70, 50, 80), machine=RAW, am12=66, voices=V12),
    pr("Thin Ice Relay", s(1, "Synth Thin", 76, STAB), s(2, "Pulse 25", 44, STAB, semi=12), s(3, "Formant 4", 70, STAB, semi=12), s(4, "Glass Tap", 36, FULL, semi=12), fil(1, 2000, 44, FPLUCK, res=40), fil(2, 2600, 36, FPLUCK, res=30), fx(1, "Cross Echo", 20, 85, 50, 40), HALL, machine=RAW, chase=ANSWER, ctime=C16D, clevel=80, ccount=7, spread=85, voices=V12),
    pr("Low Choir Engine", s(1, "Voice Low", 74, PAD, semi=-12), s(2, "Grit Bass", 46, PAD, semi=-12), s(3, "Men", 46, PAD), fil(1, 700, 34, FSLOW, res=34), fil(2, 1500, 20, FSLOW), fx(1, "Phaser", 40, 10, 50, 60), HALL, machine=RAW, lf1=24, lrate=0.3, detune=26, spread=60),
    pr("Reed Bazaar", s(1, "Reed Buzz", 78, (10, 400, 92, 1200, 86, 120)), s(2, "Oboe Cycle", 52, (14, 400, 92, 1200, 86, 120), fine=8), s(3, "Reed Bite", 40, FULL), fil(1, 4200, 16, FENV), fil(2, 6000), NONE1, HALL, machine=RAW, voices=LEGATO, glide=60, vdepth=26, vdelay=350, bstart=-0.8, btime=60),
    pr("Octave Punch", s(1, "Oct and Fifth", 80, STAB), s(2, "Octaves", 50, STAB), s(3, "Saw", 54, STAB, semi=-12), s(4, "Log Tap", 40, FULL), fil(1, 1100, 60, FPLUCK, res=30, vel=70), fil(2, 1200, 44, FPLUCK), CHO, PLATE, machine=RAW, detune=20, spread=50, fdrive=18),
    pr("Sweeping Gates", s(1, "Saw", 72, PAD), s(2, "Synth Hollow", 56, PAD), s(3, "Square", 52, PAD, fine=7), fil(1, 700, res=56), fil(2, 900, res=44), fx(1, "Tremolo", 80, 62, 0, 70), fx(2, "Cross Echo", 28, 70, 50, 46), machine=RAW, lf1=60, lf2=-44, lsync=B2, detune=34, spread=80),
    pr("Worn Chapel", s(1, "Drawbar 4", 72, HOLD), s(2, "Reed Pipe", 44, HOLD), s(3, "Stopped Pipe", 62, (40, 300, 100, 1000, 100, 260), semi=-12), fil(1, 3000, 10, FENV), fil(2, 2600), fx(1, "Rotary", 60, 12, 45, 50), fx(2, "Hall", 36, 70, 40, 78), machine=RAW, vel=0, detune=16),
    pr("Rusted Harp", s(1, "Wire Cycle", 80, KEY), s(2, "Pluck", 44, FULL), s(3, "Comb of 3", 36, STAB, semi=12), fil(1, 2800, 44, FENV, res=24, vel=70), fil(2, 2600, 40, FPLUCK), fx(1, "Flanger", 26, 14, 50, 44), HALL, machine=RAW, grain=14, voices=V12),
    pr("Dust Horizon", s(1, "Synth Hollow", 66, SWELL), s(2, "Saw", 58, SWELL, fine=7), s(3, "Static", 16, SWELL), s(4, "Horn Cycle", 66, SWELL, semi=-12), fil(1, 600, 44, (1800, 2600, 82, 4000, 55, 2200), res=36), fil(2, 800, 34, FSLOW, res=20), WIDE, fx(2, "Hall", 44, 76, 45, 85), machine=RAW, grain=10, detune=44, spread=85),
    pr("Talking Sync", s(1, "Saw", 40, HOLD), s(2, "Formant 3", 84, HOLD, semi=5), s(3, "Square", 38, HOLD, semi=-12), fil(1, 3600, 16, FENV, res=24), fil(2, 1600), fx(1, "Phaser", 30, 24, 50, 50), fx(2, "Echo", 26, 70, 45, 42), machine=RAW, sync12=1, sweep2=18, lf1=20, lsync=E8, voices=LEGATO, glide=60, vdepth=18),
]


def resolve(d):
    vals = {}
    for q, v in d.items():
        assert q in P, q
        lo, hi = P[q][3], P[q][4]
        assert lo <= v <= hi, (q, v)
        vals[q] = v
    return vals


def main():
    lev = HERE / "bank_levels.json"
    trims = json.loads(lev.read_text()) if lev.exists() and "--no-level" not in sys.argv else {}
    names = [e[0] for e in PROGRAMS]
    assert len(set(names)) == len(names) and all(len(n) <= 22 for n in names), [n for n in names if len(n) > 22 or names.count(n) > 1]
    out = ["// Written by tools/bank.py: do not edit.", "#pragma once", '#include "dg_params.h"', "", "namespace dg {",
           "struct ProgramValue { int id; float v; };", "struct Program { const char* name; const ProgramValue* set; int count; };"]
    rows = []
    for n, (name, d) in enumerate(PROGRAMS):
        try:
            vals = resolve(d)
        except AssertionError as e:
            raise SystemExit("%s: %s" % (name, e))
        # measured 12 dB down, so the soft limit does not flatter the loud ones
        vals["volume"] = -18.0 if "--no-level" in sys.argv else max(-40.0, min(6.0, round(-6.0 + trims.get(name, 0.0), 1)))
        out.append("constexpr ProgramValue kSet%d[] = {%s};" % (n, ", ".join("{k%s, %.3ff}" % (k, v) for k, v in vals.items())))
        rows.append('    {"%s", kSet%d, %d},' % (name, n, len(vals)))
    out += ["constexpr Program kPrograms[] = {"] + rows + ["};", "constexpr int kProgramCount = %d;" % len(rows), "} // namespace dg"]
    (HERE.parent / "src/dg_bank.h").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("bank: %d programs, %d trims" % (len(rows), len(trims)))
    unused = [w for w in panel.WAVES if not any(d.get("s%dwave" % k) == W[w] for _, d in PROGRAMS for k in range(1, 5))]
    print("waves in no program: " + ", ".join(unused))


if __name__ == "__main__":
    main()
