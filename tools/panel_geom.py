"""panel_geom.py - where everything sits on Digitz's thirteen pages, in final screen pixels (1280 x 628).

The print painter (panel_paint.py), the Blender bake (render_plates.py) and the skin (make_skin.py) all read this one
file, so the art, the hardware and the touch areas cannot drift apart. It needs only panel.py (the parameter contract).

The bake's camera is orthographic and tilted TILT degrees, so a rectangle on the panel stays a rectangle on the screen
and a point of the panel's top lands exactly where it is written here. Only things that stand up shift upwards, by
height * sin(TILT) * PPU pixels (a knob's cap: about 9 px).

The instrument: a matte slate-grey panel with white print and pale mint section tabs between two walnut cheeks. Every
Q-Link column is a printed frame with a header tab; in it up to four cells, each a knob on the left, its name in print
and its live value in a small lit liquid-crystal window. DIGITZ adds the big window on the left: a lane for each of the
four sources with its wave's name and picture, its level and what it is playing.
"""
import math

import panel

W, H = 1280, 628
PPU = 100.0
TILT = 15.0
CT = math.cos(math.radians(TILT))    # a circle on the panel is this much flatter on the screen
PANEL_Z = 0.42                    # top of the panel over the chassis
CHEEK = 36                        # each wooden cheek, in screen pixels
KNOB = (0.33, 0.37)               # skirt radius and height, in units (1 unit = PPU pixels)
CAP = 0.56                        # the cap's radius, in skirt radii
SWEEP = 270.0                     # a knob's travel in degrees, centred on 12 o'clock

HEADER_Y = 32                     # centre line of the header print
COL_TOP, COL_BOT = 64, 620        # a column's printed frame
TAB_H = 26                        # its header tab
ROW0, PITCH, CELL_H = 98, 129, 124
WIN_H = 42                        # a read-out's glass

LIVE_PAGES = ("DIGITZ",)                  # the page with the big display on the left


def columns_x(page):
    """(x of the first column, column width, gap)."""
    return (470, 250, 8) if page in LIVE_PAGES else (44, 292, 8)


def cell_rect(page, c, r):
    x0, w, gap = columns_x(page)
    x = x0 + (w + gap) * c
    return (x + 5, ROW0 + PITCH * r, x + w - 5, ROW0 + PITCH * r + CELL_H)


def parts(cell):
    """Where a cell's parts are: knob centre on the panel, the name's left-middle point, the read-out's glass."""
    x0, y0, x1, y1 = cell
    return dict(knob=(x0 + 50, y0 + 66), name=(x0 + 104, y0 + 36), window=(x0 + 100, y0 + 56, x1 - 5, y0 + 56 + WIN_H))


# ---- the big display on the left of DIGITZ: four lanes, one a source ---------------------------------------------------
LIVE_FRAME = (44, COL_TOP, 462, COL_BOT)
GLASS = (60, 100, 446, 606)               # its glass
LIVE_TITLE = {"DIGITZ": "SOURCES"}
LANE_Y, LANE_PITCH, LANE_H = 107, 124, 119
WAVE = (176, 38)                          # a wave's picture; 214 of them stay under 8192 px in one strip
LEVEL = (170, 20)                         # a level bar, 26 frames
METER = (354, 14)                         # what the source is playing now, 13 frames
BAR_FRAMES = 26


def lane_parts(n):
    y = LANE_Y + LANE_PITCH * n
    return dict(box=(68, y, 438, y + LANE_H), chip=(76, y + 7, 28), name=(114, y + 3, 316, 36), wave=(76, y + 48),
                caption=(262, y + 53), value=(338, y + 40, 94, 28), level=(262, y + 69), meter=(76, y + 97))


# ---- what is on each page -------------------------------------------------------------------------------------------
SUBTITLE = {
    "DIGITZ": "four sources, six machines",
    "MIX": "the four sources side by side",
    "SOURCE 1": "wave, place and envelope",
    "SOURCE 2": "wave, place and envelope",
    "SOURCE 3": "wave, place and envelope",
    "SOURCE 4": "wave, place and envelope",
    "FILTER": "two filters and their route",
    "FILTER ENV": "how the filters move",
    "MOD": "vibrato, LFO and auto bend",
    "DRAW": "sixteen harmonics of the Drawn wave",
    "LINK": "how the sources work on each other",
    "FX": "two effects and the tone",
    "PLAY": "keys, layers and touch",
}
# Notes: (column, lines). A column the page does not have becomes a NOTES frame of its own (first line = its title).
NOTES = {
    "FILTER": [(3, ["THE SIX MACHINES", "8 Bit: rough waves and", "no filters.", "Raw Hybrid: rough waves,", "warm filters.",
                    "Hybrid: clean waves, warm", "filters that can whistle.", "16 Bit: clean filters with", "resonance.",
                    "Station: smooth filters,", "no resonance.", "Partials: filters for the", "waves, samples go past.", "",
                    "Pairs: 1 + 2 into filter 1,", "3 + 4 into filter 2."])],
    "PLAY": [(3, ["GOOD TO KNOW", "Split Key and Switch Vel.", "are where Keys and", "Velocity on the SOURCE", "pages divide.", "",
                  "Keys on One Pitch plays a", "source at one pitch, and", "a Loop wave at the tempo", "of the song.", "",
                  "Kit waves hold 24 drums", "and repeat up the keys.", "", "Wave Drawn is yours to", "shape on page DRAW."])],
}
PREFIX = ("S1 ", "S2 ", "S3 ", "S4 ", "F1 ", "F2 ", "FX1 ", "FX2 ", "Vibrato ", "LFO ", "Bend ", "Harmonic ", "Balance ", "Chase ")
NAMES = {"fpress": "PRESS", "fwheel": "WHEEL", "fdrive": "DRIVE", "x1mix": "EFFECT 1", "x2mix": "EFFECT 2", "fxmix": "EFFECTS", "bend": "BENDER",
         "lf1": "FILTER 1", "lf2": "FILTER 2", "lamp": "LEVEL", "lpan": "PAN", "bend2": "ON RELEASE", "switch": "SWITCH VEL.", "wvib": "WHEEL VIB.",
         "pvib": "PRESS VIB.", "plev": "PRESS LEVEL", "vatk": "VEL. ATTACK", "glide": "GLIDE", "am12": "RING 1 X 2", "am34": "RING 3 X 4", "sweep2": "SWEEP 2", "sweep4": "SWEEP 4",
         "width12": "SOURCE 1 + 2", "width34": "SOURCE 3 + 4", "lwidth": "LFO", "ewidth": "ENVELOPE", "balpair": "PAIRS", "balin": "INSIDE",
         "lbal": "LFO TO PAIRS", "wbal": "WHEEL TO PAIRS"}
ICONS = {"vshape": "lshape", "lshape": "lshape"}
PAGES = [t[0] for t in panel.TABS]


def short(i):
    """A cell's printed name drops the column's own word: 'Amp Attack' under LOUDNESS reads 'ATTACK'."""
    if panel.params[i][0] in NAMES:
        return NAMES[panel.params[i][0]]
    n = panel.params[i][1]
    for pre in PREFIX:
        if n.startswith(pre) and len(n) > len(pre):
            n = n[len(pre):]
            break
    return n.upper()


def columns(page):
    """[(caption, frame rectangle, [(parameter index, cell rectangle)])] for a page's Q-Link columns."""
    x0, w, gap = columns_x(page)
    out = []
    for c, (caption, ids) in enumerate(panel.pages[page]):
        x = x0 + (w + gap) * c
        out.append((caption, (x, COL_TOP, x + w, COL_BOT), [(i, cell_rect(page, c, r)) for r, i in enumerate(ids)]))
    return out


def cells(page):
    """Every knob cell of a page: (parameter index, cell rectangle)."""
    return [q for _, _, col in columns(page) for q in col]


def notes(page):
    """(frame rectangle or None, title or None, x, first baseline y, lines) for each block of notes."""
    x0, w, gap = columns_x(page)
    n = len(panel.pages[page])
    out = []
    for c, lines in NOTES.get(page, []):
        x = x0 + (w + gap) * c
        if c >= n:
            out.append(((x, COL_TOP, x + w, COL_BOT), lines[0], x + 16, COL_TOP + 58, lines[1:]))
        else:
            rows = len(panel.pages[page][c][1])
            out.append((None, None, x + 16, ROW0 + PITCH * rows + 22, lines))
    return out
