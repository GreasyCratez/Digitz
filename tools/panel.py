"""The one contract of Digitz: the parameter list (order and ids are permanent once released), which page and Q-Link
column each parameter is on, and src/dg_params.h for the engine. tools/make_skin.py imports it to draw the skin.

    python tools/panel.py        writes src/dg_params.h and refreshes plugin.json
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rom_list  # noqa: E402

VERSION = "0.2.0"
UID = "Dgtz"
DESCRIPTION = (
    "Sample-and-synthesis synthesizer in the manner of the digital synths of the late 1980s. Four sources play attack samples, "
    "loops, drums and single-cycle waves; pairs can ring-modulate; two filters run side by side or in series; every source has a "
    "six-stage envelope with its own delay. A Machine switch changes the converters and the filters between six characters of that "
    "time; sources can sync, change their pulse width, trade places and answer each other in time; two effect units with fifteen "
    "types follow. 214 waves, 16 drawable harmonics, up to 16 voices, 140 programs."
)
root = pathlib.Path(__file__).resolve().parents[1]

CYCLES = [
    # plain
    "Sine", "Triangle", "Saw", "Square", "Pulse 33", "Pulse 25", "Pulse 12", "Pulse 5", "Soft Saw", "Warm Saw", "Round Saw", "Fat Saw",
    # few harmonics, peaks
    "Saw of 4", "Saw of 8", "Saw of 16", "Saw of 32", "Odd of 3", "Odd of 7", "Odd of 15", "Even Row", "Peak Low", "Peak Mid", "Peak High", "Twin Peak",
    # organs
    "Drawbar 1", "Drawbar 2", "Drawbar 3", "Drawbar 4", "Drawbar 5", "Third Bar", "Stopped Pipe", "Open Pipe", "Reed Pipe", "Mixture", "Theatre", "Combo",
    # strings and keys, one cycle of each
    "Piano Low", "Piano High", "Tine Cycle", "Reed Cycle", "Clav Cycle", "Quill Cycle", "Gut Cycle", "Wire Cycle", "Bass Cycle", "Slap Cycle", "Bow Cycle", "Bow Bright",
    # winds and voices, one cycle of each
    "Brass Cycle", "Horn Cycle", "Bright Brass", "Sax Cycle", "Cane Cycle", "Oboe Cycle", "Flute Cycle", "Aah", "Eeh", "Ih", "Oh", "Ooh",
    # bells and metal
    "Bell 1", "Bell 2", "Bell 3", "Chime", "Glass", "Fork", "Bar", "Gong Row", "Steel Pan", "Anvil", "Crystal", "Ice",
    # digital
    "Comb of 3", "Comb of 4", "Comb of 5", "Octaves", "Fifths", "Primes", "Spiral", "Band Low", "Band High", "Cluster", "Air", "Hollow",
    # bent and rough
    "Bent 1", "Bent 2", "Bent 3", "Bent 4", "Bent 5", "Synced 2", "Synced 3", "Synced 5", "Stairs", "Two Bits", "Static", "Drawn",
]
# Added in 0.2.0, after everything that was there, so a wave's number never changes.
CYCLES2 = ["Formant 1", "Formant 2", "Formant 3", "Formant 4", "Formant 5", "Voice Low", "Voice Mid", "Voice High", "Reed Buzz", "Oct and Fifth",
           "Synth Hard", "Synth Thin", "Synth Hollow", "Tine Dirty", "Grit Bass", "Thump Cycle"]
PCM1 = rom_list.FIRST                             # samples of 0.1.0
WAVES = CYCLES + rom_list.NAMES[:PCM1] + CYCLES2 + rom_list.NAMES[PCM1:]
assert len(CYCLES) == 96 and len(set(WAVES)) == len(WAVES), [w for w in WAVES if WAVES.count(w) > 1]
MACHINES = ["8 Bit", "Hybrid", "16 Bit", "Station", "Partials", "Raw Hybrid"]
CURVES = ["Linear", "Soft", "Hard", "Flat", "Loud Only", "Soft Only", "Fade In", "Fade Out"]
ZONES = ["All", "Below", "Above", "Fade Low", "Fade High", "One Pitch"]
ROUTES = ["Pairs", "Series", "Filter 1"]
SHAPES = ["Triangle", "Saw", "Square", "Random"]
SYNCS = ["Free", "4 Bars", "2 Bars", "1 Bar", "1/2", "1/4", "1/8 D", "1/8", "1/8 T", "1/16"]
FXTYPES = ["Off", "Hall", "Room", "Plate", "Gated", "Echo", "Cross Echo", "Chorus", "Ensemble", "Flanger", "Phaser", "Tremolo", "Rotary", "Exciter",
           "Overdrive", "Ring"]
PLACES = ["Serial", "Parallel"]
CHASES = ["Off", "Same", "Answer", "Follow"]
STEPS = ["1/2", "1/4 D", "1/4", "1/8 D", "1/4 T", "1/8", "1/16 D", "1/8 T", "1/16"]
VOICES = ["Mono", "Legato", "4", "6", "8", "12", "16"]
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

pages = {}      # page -> list of columns, each (caption, [parameter indices])
params = []     # (id, name, default, lo, hi, unit, kind, choices, decimals)


def page(label):
    global cols
    cols = pages.setdefault(label, [])


def col(caption):
    global slots
    slots = []
    cols.append((caption, slots))


def add(pid, name, val, lo=0, hi=100, unit="%", kind="float", choices=None, dec=0):
    slots.append(len(params))
    params.append((pid, name, val, lo, hi, unit, kind, choices, dec))


def choice(pid, name, opts, index=0):
    add(pid, name, index, 0, len(opts) - 1, "", "choice", opts)


def ms(pid, name, val, lo, hi):
    add(pid, name, val, lo, hi, "ms", "log", dec=1)


def again(pid):
    """A control that also stands on another page."""
    slots.append([p[0] for p in params].index(pid))


# Parameter 0 must be the volume: the MPC nudges it on every load. It stands last in the first page's last column.
page("DIGITZ")
col("OUT")
add("volume", "Volume", -6.0, -40, 6, "dB", dec=1)
out = slots
col("MACHINE")
choice("machine", "Machine", MACHINES, 3)
add("grain", "Grain", 0)
add("am12", "Ring 1 x 2", 0)
add("am34", "Ring 3 x 4", 0)
col("PERFORM")
add("bright", "Bright", 0, -50, 50, "")
add("push", "Filter Push", 0, -50, 50, "")
add("patk", "All Attack", 0, -50, 50, "")
add("prel", "All Release", 0, -50, 50, "")
slots = out
add("fxmix", "Effects", 100)
add("detune", "Detune", 12)
add("spread", "Spread", 40)
slots.append(slots.pop(0))
pages["DIGITZ"] = [pages["DIGITZ"][1], pages["DIGITZ"][2], pages["DIGITZ"][0]]

DEF = [("House Grand", 82), ("Strings", 0), ("Saw", 0), ("Tick", 0)]
for n in range(1, 5):
    s = "s%d" % n
    page("SOURCE %d" % n)
    col("WAVE")
    choice(s + "wave", "S%d Wave" % n, WAVES, WAVES.index(DEF[n - 1][0]))
    add(s + "level", "S%d Level" % n, DEF[n - 1][1])
    add(s + "semi", "S%d Coarse" % n, 0, -36, 36, "st", "int")
    add(s + "fine", "S%d Fine" % n, 0, -50, 50, "ct")
    col("PLACE")
    ms(s + "delay", "S%d Delay" % n, 1, 1, 5000)
    add(s + "pan", "S%d Pan" % n, 0, -100, 100, "")
    choice(s + "curve", "S%d Velocity" % n, CURVES)
    choice(s + "zone", "S%d Keys" % n, ZONES)
    col("ENVELOPE")
    ms(s + "atk", "S%d Attack" % n, 1, 1, 10000)
    ms(s + "dec", "S%d Decay" % n, 900, 2, 20000)
    add(s + "brk", "S%d Break" % n, 60)
    ms(s + "slp", "S%d Slope" % n, 4000, 2, 30000)
    col("HOLD")
    add(s + "sus", "S%d Sustain" % n, 0)
    ms(s + "rel", "S%d Release" % n, 220, 2, 20000)
    add(s + "vib", "S%d Vibrato" % n, 100)
    add(s + "abend", "S%d Auto Bend" % n, 100)

page("MIX")
for n in range(1, 5):
    col("SOURCE %d" % n)
    for q in ("wave", "level", "pan", "delay"):
        again("s%d%s" % (n, q))

page("FILTER")
for n in (1, 2):
    col("FILTER %d" % n)
    add("f%dcut" % n, "F%d Cutoff" % n, 9000, 30, 18000, "Hz", "log")
    add("f%dres" % n, "F%d Resonance" % n, 0)
    add("f%denv" % n, "F%d Envelope" % n, 25, -100, 100)
    add("f%dkey" % n, "F%d Keys" % n, 40, -100, 100)
col("ROUTE")
choice("route", "Route", ROUTES)
add("fdrive", "Filter Drive", 0)
add("fpress", "Press > Filter", 20, -100, 100)
add("fwheel", "Wheel > Filter", 0, -100, 100)

page("FILTER ENV")
for n in (1, 2):
    col("FILTER %d" % n)
    ms("f%datk" % n, "F%d Attack" % n, 1, 1, 10000)
    ms("f%ddec" % n, "F%d Decay" % n, 700, 2, 20000)
    add("f%dbrk" % n, "F%d Break" % n, 45)
    ms("f%dslp" % n, "F%d Slope" % n, 3000, 2, 30000)
    col("FILTER %d HOLD" % n)
    add("f%dsus" % n, "F%d Sustain" % n, 20)
    ms("f%drel" % n, "F%d Release" % n, 400, 2, 20000)
    add("f%dvel" % n, "F%d Velocity" % n, 40)
    add("f%dtim" % n, "F%d Key Time" % n, 0)

page("MOD")
col("VIBRATO")
add("vrate", "Vibrato Rate", 5.3, 0.05, 20, "Hz", "log", dec=2)
choice("vshape", "Vibrato Shape", SHAPES)
ms("vdelay", "Vibrato Delay", 400, 1, 5000)
add("vdepth", "Vibrato Depth", 0)
col("LFO")
add("lrate", "LFO Rate", 0.6, 0.02, 30, "Hz", "log", dec=2)
choice("lshape", "LFO Shape", SHAPES)
choice("lsync", "LFO Sync", SYNCS)
ms("lfade", "LFO Fade", 1, 1, 8000)
col("LFO TO")
add("lf1", "LFO > Filter 1", 0, -100, 100)
add("lf2", "LFO > Filter 2", 0, -100, 100)
add("lamp", "LFO > Level", 0)
add("lpan", "LFO > Pan", 0)
col("AUTO BEND")
add("bstart", "Bend Start", 0, -24, 24, "st", dec=1)
ms("btime", "Bend Time", 80, 1, 5000)
add("bend2", "Bend Release", 0, -24, 24, "st", dec=1)
add("bvel", "Bend Velocity", 0)

HARM = [100, 62, 44, 30, 24, 18, 14, 12, 8, 6, 5, 4, 3, 2, 2, 1]
page("DRAW")
for c in range(4):
    col("%d TO %d" % (c * 4 + 1, c * 4 + 4))
    for h in range(c * 4 + 1, c * 4 + 5):
        add("h%d" % h, "Harmonic %d" % h, HARM[h - 1])

page("FX")
for n in (1, 2):
    col("EFFECT %d" % n)
    choice("x%dtype" % n, "FX%d Type" % n, FXTYPES, 7 if n == 1 else 1)
    add("x%dtime" % n, "FX%d Time" % n, 50)
    add("x%dtone" % n, "FX%d Color" % n, 50)
    add("x%ddepth" % n, "FX%d Depth" % n, 50)
col("BALANCE")
add("x1mix", "FX1 Mix", 30)
add("x2mix", "FX2 Mix", 22)
choice("place", "Placement", PLACES)
again("fxmix")
col("TONE")
add("low", "Low", 0, -12, 12, "dB", dec=1)
add("mid", "Mid", 0, -12, 12, "dB", dec=1)
add("high", "High", 0, -12, 12, "dB", dec=1)
add("width", "Width", 100, 0, 200)

page("PLAY")
col("KEYS")
choice("voices", "Voices", VOICES, 4)
ms("glide", "Glide", 1, 1, 5000)
add("bend", "Bend", 2, 0, 24, "st", "int")
add("octave", "Octave", 0, -3, 3, "", "int")
col("LAYERS")
add("split", "Split Key", 60, 24, 108, "", "int")
add("switch", "Switch Velocity", 90, 1, 127, "", "int")
add("vel", "Velocity", 60)
add("drift", "Drift", 8)
col("TOUCH")
add("wvib", "Wheel > Vibrato", 40)
add("pvib", "Press > Vibrato", 0)
add("plev", "Press > Level", 0)
add("vatk", "Velocity > Attack", 0)

page("LINK")
col("SYNC")
choice("sync12", "Sync 1 > 2", ["Off", "On"])
add("sweep2", "Sweep 2", 0, -48, 48, "st", "int")
choice("sync34", "Sync 3 > 4", ["Off", "On"])
add("sweep4", "Sweep 4", 0, -48, 48, "st", "int")
col("PULSE WIDTH")
add("width12", "Width 1 + 2", 0)
add("width34", "Width 3 + 4", 0)
add("lwidth", "LFO > Width", 0)
add("ewidth", "Env > Width", 0, -100, 100)
col("BALANCE")
add("balpair", "Balance Pairs", 0, -100, 100, "")
add("balin", "Balance Inside", 0, -100, 100, "")
add("lbal", "LFO > Balance", 0)
add("wbal", "Wheel > Balance", 0, -100, 100)
col("CHASE")
choice("chase", "Chase", CHASES)
choice("ctime", "Chase Time", STEPS, 5)
add("clevel", "Chase Level", 70)
add("ccount", "Chase Repeats", 3, 1, 8, "", "int")

# Display parameters, after the sound. Not on a Q-Link, not automatable, no value text; the plugin sets them.
METERS = 12
page("LIVE")
col("LIVE")
for n in range(1, 5):
    add("m%d" % n, "Meter %d" % n, 0, 0, 1, "")

ID = {p[0]: i for i, p in enumerate(params)}
SOUND = ID["m1"]
TABS = [("DIGITZ", 0, 0), ("MIX", 0, 1), ("SOURCE 1", 1, 0), ("SOURCE 2", 1, 1), ("SOURCE 3", 1, 2), ("SOURCE 4", 1, 3),
        ("FILTER", 2, 0), ("FILTER ENV", 2, 1), ("MOD", 3, 0), ("DRAW", 3, 1), ("LINK", 3, 2), ("FX", 4, 0), ("PLAY", 5, 0)]


def generate():
    path = root / "plugin.json"
    p = json.loads(path.read_text(encoding="utf-8"))
    p.update(name="Digitz", version=VERSION, uid=UID, category="Synth", url="https://greasy.wtf/cratez", description=DESCRIPTION, license="MIT",
             kind="instrument", file32="VST/digitz-arm32.so", file64="VST/digitz-arm64.so")
    path.write_text(json.dumps(p, indent=2) + "\n", encoding="utf-8")
    assert len(ID) == len(params) and len({p[1] for p in params}) == len(params)
    used = {i for t, _, _ in TABS for _, c in pages[t] for i in c}
    assert used == set(range(SOUND)), "a control is on no page"
    js = json.dumps
    src = ["// Written by tools/panel.py: do not edit. The order and the ids are permanent.", "#pragma once", '#include "mpc_plugin.h"', "namespace dg {",
           "enum Param { " + ", ".join("k" + a[0] for a in params) + ", Count };",
           "constexpr int kSound = km1, kCycles = %d, kCycles1 = %d, kDrawn = %d, kPcm = %d, kPcm1 = %d, kKits = %d, kLoops = %d, kLoops2 = %d, kWaves = %d, kPerSource = ks2wave - ks1wave, kPerFilter = kf2cut - kf1cut," % (
               len(CYCLES) + len(CYCLES2), len(CYCLES), CYCLES.index("Drawn"), len(rom_list.NAMES), PCM1, WAVES.index("Kit Studio"), WAVES.index("Loop Lantern"),
               WAVES.index("Loop Chatter"), len(WAVES)),
           "              kPerFenv = kf2atk - kf1atk, kPerFx = kx2type - kx1type, kMeterSteps = %d;" % METERS,
           "// a wave's place among the cyclic waves or the samples, or -1",
           "inline int cycleOf(int w) { return w < kCycles1 ? w : w >= kCycles1 + kPcm1 && w < kCycles + kPcm1 ? w - kPcm1 : -1; }",
           "inline int pcmOf(int w) { return w < kCycles1 ? -1 : w < kCycles1 + kPcm1 ? w - kCycles1 : w >= kCycles + kPcm1 ? w - kCycles : -1; }",
           "inline bool isKit(int w) { return w >= kKits && w < kLoops; }",
           "inline bool isLoop(int w) { return (w >= kLoops && w < kLoops + 4) || w >= kLoops2; }",
           "static const std::vector<std::string>& waveNames() {", "    static const std::vector<std::string> n = {%s};" % ", ".join(js(w) for w in WAVES),
           "    return n;", "}", "static const char* const kUnit[Count] = {%s};" % ", ".join(js(a[5]) for a in params),
           "inline mpc::Param descriptor(int i) {", "    switch (i) {"]
    for i, (pid, name, v, lo, hi, u, k, c, dec) in enumerate(params):
        a = '%s,%s,%s,""' % (lo, hi, v)      # the unit comes with the text (Digitz::formatValue); the MPC would print it twice
        if k in ("float", "log"):
            a += ",%d" % dec
        if k == "choice":
            a = ("waveNames()" if c is WAVES else "{" + ",".join(js(t) for t in c) + "}") + "," + str(v)
        src.append('    case %d: return mpc::%sParam("%s","%s",%s);' % (i, k, pid, name, a))
    (root / "src/dg_params.h").write_text("\n".join(src + ["    default: return {};", "    }", "}", "} // namespace dg"]) + "\n", encoding="utf-8")
    print("panel: %d parameters (%d sound + %d display), %d pages, %d waves" % (len(params), SOUND, len(params) - SOUND, len(TABS), len(WAVES)))


if __name__ == "__main__":
    generate()
