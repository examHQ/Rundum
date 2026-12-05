# Builds Rundum (Medium, SemiBold, Bold) from Rubik: Rubik with rounder corners.
#
# How: a lighter static instance of Rubik's variable font is grown on every side by DELTA units with round
# joins, so every outer corner gets DELTA more radius than Rubik's own. The growth is paid for by starting
# lighter: the source weight is the one whose stem, grown by 2 x DELTA, matches the target weight's stem.
# The grown letters are squeezed back onto Rubik's cap height and get 2 x DELTA wider.
#
#   python3 -m venv env && env/bin/pip install fonttools
#   env/bin/python source/make.py fonts/ttf
#
# Needs a Mac with Xcode's command line tools: embolden.swift (next to this file) grows the outlines with
# CoreGraphics.
import json, math, os, subprocess, sys, tempfile
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.boundsPen import BoundsPen

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, 'Rubik[wght].ttf')

FAMILY = 'Rundum'
VERSION = '1.000'
DELTA = 14.0   # units of 1000 per em on every side: the extra corner radius
# Style: (stem to match, as a weight on Rubik's axis; usWeightClass). Each style matches the stem of a Rubik
# weight 50 lighter than its name: Rundum was made for an app that wanted every weight a little lighter.
STYLES = {'Medium': (450, 500), 'SemiBold': (550, 600), 'Bold': (650, 700)}


# Geometry. A segment is a line ((x, y), (x, y)) or a cubic curve of four points.

def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def norm(a): return math.hypot(a[0], a[1])
def cross(a, b): return a[0] * b[1] - a[1] * b[0]
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

def split(seg, t):
    if len(seg) == 2:
        m = lerp(seg[0], seg[1], t)
        return (seg[0], m), (m, seg[1])
    p0, p1, p2, p3 = seg
    a, b, c = lerp(p0, p1, t), lerp(p1, p2, t), lerp(p2, p3, t)
    d, e = lerp(a, b, t), lerp(b, c, t)
    f = lerp(d, e, t)
    return (p0, a, d, f), (f, e, c, p3)

def point(seg, t):
    return lerp(seg[0], seg[1], t) if len(seg) == 2 else split(seg, t)[0][3]

def seg_len(seg, steps=64):
    if len(seg) == 2:
        return norm(sub(seg[1], seg[0]))
    total, last = 0.0, seg[0]
    for k in range(1, steps + 1):
        p = point(seg, k / steps)
        total += norm(sub(p, last))
        last = p
    return total

def tidy(segs):
    """Without the specks of a segment that path operations leave behind."""
    out, cur = [], segs[0][0]
    for seg in segs:
        if norm(sub(seg[-1], cur)) < 0.75 and seg_len(seg) < 0.75: continue
        out.append((cur,) + tuple(seg[1:]))
        cur = seg[-1]
    if out: out[0] = (cur,) + tuple(out[0][1:])
    return out

def moved(contours, f):
    return [[tuple(f(p) for p in seg) for seg in segs] for segs in contours]

def signed_area(contours):
    total = 0.0
    for segs in contours:
        poly = []
        for seg in segs:
            poly += [seg[0]] if len(seg) == 2 else [point(seg, k / 12) for k in range(12)]
        for i in range(len(poly)):
            total += cross(poly[i], poly[(i + 1) % len(poly)]) / 2
    return total


# Fonts.

def grown(path, delta):
    """Every glyph of the font at `path`, grown by `delta` with round joins (embolden.swift)."""
    tool, data = os.path.join(tempfile.gettempdir(), 'rundum-embolden'), os.path.join(tempfile.gettempdir(), 'rundum.json')
    if not os.path.exists(tool):
        subprocess.run(['xcrun', 'swiftc', '-O', os.path.join(HERE, 'embolden.swift'), '-o', tool], check=True, stderr=subprocess.DEVNULL)
    subprocess.run([tool, path, str(delta), data], check=True, stdout=subprocess.DEVNULL)
    raw = json.load(open(data))
    result = {}
    for gid, contours in raw.items():
        glyph = []
        for contour in contours:
            segs, cur, start = [], None, None
            for item in contour:
                if item[0] == 'M': start = cur = (item[1], item[2])
                elif item[0] == 'L': segs.append((cur, (item[1], item[2]))); cur = (item[1], item[2])
                else: segs.append((cur, (item[1], item[2]), (item[3], item[4]), (item[5], item[6]))); cur = (item[5], item[6])
            if cur and start and norm(sub(cur, start)) > 0.01: segs.append((cur, start))
            segs = [s for s in segs if seg_len(s) > 0.01]
            if segs: glyph.append(segs)
        result[int(gid)] = glyph
    return result

def stem(font, glyph='I'):
    gs = font.getGlyphSet(); b = BoundsPen(gs); gs[glyph].draw(b)
    return b.bounds[2] - b.bounds[0]

_stems = {}
def source_weight_for(target):
    """The weight whose stem, grown by 2 x DELTA, equals the target weight's stem. Rubik's weight axis is far
    from linear (the stem of I: 63 at 300, 142 at 500, 185 at 700), so it is read off the font itself."""
    if not _stems:
        for w in range(300, 701, 25):
            _stems[w] = stem(instancer.instantiateVariableFont(TTFont(SOURCE), {'wght': w}, inplace=False))
    want = _stems[target] - 2 * DELTA
    ws = sorted(_stems)
    for a, b in zip(ws, ws[1:]):
        if _stems[a] <= want <= _stems[b]:
            return a + (want - _stems[a]) / (_stems[b] - _stems[a]) * (b - a)
    raise ValueError(f'no weight with a stem of {want}')

def build(style, dst):
    target, weight_class = STYLES[style]
    source_weight = source_weight_for(target)
    static = instancer.instantiateVariableFont(TTFont(SOURCE), {'wght': source_weight}, inplace=False)
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'static.ttf')
        static.save(src)
        font = TTFont(src)
        order = font.getGlyphOrder()
        fat = grown(src, DELTA)
    glyph_set = font.getGlyphSet()
    cap = BoundsPen(glyph_set); glyph_set['H'].draw(cap); cap = cap.bounds[3]
    squeeze = cap / (cap + 2 * DELTA)
    place = lambda p: (p[0] + DELTA, (p[1] - cap / 2) * squeeze + cap / 2)
    glyf, hmtx = font['glyf'], font['hmtx']
    count = 0
    for gid, name in enumerate(order):
        contours = fat.get(gid)
        if not contours:
            continue
        contours = [c for c in (tidy(segs) for segs in moved(contours, place)) if len(c) > 1]
        # TrueType outer contours run clockwise (negative signed area).
        if signed_area(contours) > 0:
            contours = [[tuple(reversed(seg)) for seg in reversed(segs)] for segs in contours]
        tt = TTGlyphPen(None)
        pen = Cu2QuPen(tt, max_err=1.0, reverse_direction=False)
        for segs in contours:
            pen.moveTo(segs[0][0])
            for seg in segs:
                if len(seg) == 2: pen.lineTo(seg[1])
                else: pen.curveTo(seg[1], seg[2], seg[3])
            pen.closePath()
        glyph = tt.glyph()
        glyph.recalcBounds(glyf)
        glyf[name] = glyph
        width = hmtx[name][0]
        hmtx[name] = (round(width + 2 * DELTA) if width > 0 else 0, glyph.xMin)
        count += 1
    for tag in ('STAT', 'fvar', 'gvar', 'avar', 'HVAR', 'MVAR', 'VVAR', 'cvar'):
        if tag in font: del font[tag]
    font['OS/2'].usWeightClass = weight_class
    full, ps = f'{FAMILY} {style}', f'{FAMILY}-{style}'
    names = {
        0: 'Copyright 2015 The Rubik Project Authors (https://github.com/googlefonts/rubik). Rundum is a modified version of Rubik with rounder corners by examHQ (2026).',
        1: full, 2: 'Regular', 3: f'{VERSION};{ps}', 4: full, 5: f'Version {VERSION}', 6: ps,
        10: 'Rundum is Rubik with rounder corners: grown on all sides from a lighter instance with round joins, so its corners are rounder at the same weight.',
        13: 'This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org',
        14: 'https://openfontlicense.org',
        16: FAMILY, 17: style,
    }
    table = font['name']
    for record in list(table.names):
        if record.nameID in (0, 1, 2, 3, 4, 5, 6, 10, 13, 14, 16, 17, 18, 21, 22, 25): table.names.remove(record)
    for name_id, text in names.items():
        table.setName(text, name_id, 3, 1, 0x409)
        table.setName(text, name_id, 1, 0, 0)
    font['OS/2'].fsSelection = (font['OS/2'].fsSelection & ~0b100001) | 0b1000000
    font['head'].macStyle = 0
    font['head'].fontRevision = float(VERSION)
    font.save(dst)
    check = TTFont(dst)
    print(f'wrote {dst}: {count} glyphs from wght {source_weight:.0f} + {DELTA}; {check["name"].getDebugName(4)} / {check["name"].getDebugName(6)}')

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'fonts', 'ttf')
    os.makedirs(out, exist_ok=True)
    for style in STYLES:
        build(style, os.path.join(out, f'{FAMILY}-{style}.ttf'))
