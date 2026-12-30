import sys, math, os, pickle
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphComponent, Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from otlib import *
from mines import *
import otlib
DEJAVU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "third_party", "dejavu", "")
OUT = sys.argv[1]
MSG = {"TIDLE": "any word works", "TWORD": "space to start", "TPLAY": "type a square", "TGO": "keep digging", "TBOOM": "boom!", "TWIN": "all clear!", "TFLAG": "flag\u2026"}
program(); finish()
# Browsers decide what to reuse while you type from "unsafe to break" flags; make sure the whole run is flagged.
out = {g for g in G.values() if not FIRST <= g < LAST}
rev([Rule({g: g for g in out}, back=[out])], free=False)

# ------------------------------------------------------------ outlines
mono = TTFont(DEJAVU + "DejaVuSansMono-Bold.ttf"); base = TTFont(DEJAVU + "DejaVuSansMono.ttf")
UPM, CELL, TOP, LEFT, EDGE = 1000, 1000, -1180, 620, 90
def text(pen, font, t, x, y, sc):
    gs, cm = font.getGlyphSet(), font.getBestCmap(); s = sc * UPM / font["head"].unitsPerEm
    for c in t:
        r = DecomposingRecordingPen(gs); gs[cm[ord(c)]].draw(r); r.replay(TransformPen(pen, (s, 0, 0, s, x, y))); x += gs[cm[ord(c)]].width * s
def circle(p, x, y, r, cw=True):
    n = 8; k = r / math.cos(math.pi / n); q = [(x + (r if i % 2 == 0 else k) * math.cos(math.pi * i / n), y + (r if i % 2 == 0 else k) * math.sin(math.pi * i / n)) for i in range(2 * n)]
    if cw: q = [q[0]] + q[:0:-1]
    q = [(round(a), round(b)) for a, b in q]
    p.moveTo(q[0]); 
    for i in range(1, 2 * n, 2): p.qCurveTo(q[i], q[(i + 1) % (2 * n)])
    p.closePath()
def rrect(p, x0, y0, x1, y1, r):
    p.moveTo((x0 + r, y0)); p.lineTo((x0 + r, y0))
    p.qCurveTo((x0, y0), (x0, y0 + r)); p.lineTo((x0, y1 - r)); p.qCurveTo((x0, y1), (x0 + r, y1)); p.lineTo((x1 - r, y1))
    p.qCurveTo((x1, y1), (x1, y1 - r)); p.lineTo((x1, y0 + r)); p.qCurveTo((x1, y0), (x1 - r, y0)); p.closePath()
def draw(f):
    p = TTGlyphPen(None); f(p); return p.glyph()
XC = lambda c: LEFT + EDGE + c * CELL + CELL // 2
YC = lambda r: TOP - EDGE - r * CELL - CELL // 2
RIGHT, BOTTOM = LEFT + 9 * CELL + 2 * EDGE, TOP - 9 * CELL - 2 * EDGE
STATUS = BOTTOM - 900
gl, helpers, layers, adv = {}, {}, {}, {}
name = lambda g: "g%05d" % g
s = UPM / base["head"].unitsPerEm; CWD = round(base["hmtx"]["a"][0] * s)
for c, g in CHR.items(): gl[name(g)] = draw(lambda p: text(p, base, c, 0, 0, 1)); adv[g] = CWD
def comp(h, x, y):
    g = Glyph(); g.numberOfContours = -1; c = GlyphComponent(); c.glyphName, c.x, c.y, c.flags = h, x, y, 6; g.components = [c]; return g
def unit(nm, f): helpers[nm] = draw(f)
def poly(p, *q): p.moveTo(q[0]); [p.lineTo(x) for x in q[1:]]; p.closePath()
def names(p):
    for i in range(9): text(p, mono, "abcdefghi"[i], XC(i) - 166, TOP + 120, .55); text(p, mono, str(i + 1), 90, YC(i) - 200, .55)
def mine(p):
    circle(p, 0, 0, 215)
    for a in range(4):
        c, s = math.cos(math.pi * a / 4), math.sin(math.pi * a / 4); q = [(-310, -34), (-310, 34), (310, 34), (310, -34)]
        poly(p, *[(round(x * c - y * s), round(x * s + y * c)) for x, y in q])
def cross(p):
    for t in (1, -1): poly(p, *[(x, y * t) for x, y in ((-330, -270), (-270, -330), (330, 270), (270, 330))][::t])
unit("frame", lambda p: rrect(p, LEFT, BOTTOM, RIGHT, TOP, 160)); unit("names", names)
unit("tile", lambda p: rrect(p, -470, -470, 470, 470, 110)); unit("face", lambda p: rrect(p, -470, -395, 470, 470, 110)); unit("shine", lambda p: rrect(p, -390, 330, 390, 395, 32))
unit("pole", lambda p: (poly(p, (-150, -290), (-150, 330), (-85, 330), (-85, -290)), rrect(p, -270, -330, 60, -260, 30))); unit("cloth", lambda p: poly(p, (-85, 330), (290, 165), (-85, 0)))
unit("mine", mine); unit("glint", lambda p: circle(p, -75, 75, 52)); unit("cross", cross)
for n in range(1, 9): unit("n%d" % n, lambda p: text(p, mono, str(n), -230, -272, .765))
PAL = ["#4B3A9B", "#7B66E0", "#5F4BC4", "#A495F2", "#F6F3FF", "#E8453C", "#241B4A", "#FFFFFF", "#FFC2BC",
       "#2F5FE0", "#17803D", "#D32F2F", "#4527A0", "#9C2F12", "#00798A", "#1D1D25", "#6B6780"]
FRAME, TILE, TILE2, SHINE, FLOOR, RED, DARK, WHITE, PINK = range(9); NUM = lambda n: 8 + n; INK = 0xFFFF
def put(h, p):
    n = "%s_%d" % (h, p)
    if n not in helpers: helpers[n] = comp(h, XC(p % 9), YC(p // 9))
    return n
for (k, p), g in Z.items():
    up = [("tile", TILE2), ("face", TILE), ("shine", SHINE)]; bomb = [("mine", DARK), ("glint", WHITE)]
    L = {"covered": up, "flag": up + [("pole", WHITE), ("cloth", RED)], "mine": [("tile", PINK)] + bomb, "boom": [("tile", RED)] + bomb, "wrong": up + [("pole", WHITE), ("cloth", RED), ("cross", DARK)]}.get(k) or [("tile", FLOOR)] + ([("n%d" % k, NUM(k))] if k else [])
    layers[name(g)] = [(put(h, p), c) for h, c in L]; gl[name(g)] = comp(L[-1][0] if len(L) > 1 else "tile", XC(p % 9), YC(p // 9))
layers[name(BOARD)] = [("frame", FRAME), ("names", INK)]; gl[name(BOARD)] = helpers["frame"]     # Firefox measures this outline, so it has to be the full size of the board
for k, g in list(G.items()):
    if k[0] == "STAT":
        t = MSG.get(k[1]) or ("flag " if k[1] == "TFCOL" else "dig ") + "abcdefghi"[k[2]] + "\u2026"
        # drawn as a color layer: browsers shift plain glyphs slightly to fit the pixels, which would put it out of line with the count
        h = "say%d" % g; helpers[h] = gl[name(g)] = draw(lambda p: text(p, mono, t, LEFT, STATUS, .7)); layers[name(g)] = [(h, INK)]
for (n,), g in COUNT.items():
    t = "%d/10" % n; h = "count%d" % n; helpers[h] = draw(lambda p: text(p, mono, t, RIGHT - round(len(t) * CWD * .7), STATUS, .7))
    for part in ("pole", "cloth"): helpers.setdefault("%s_at%d" % (part, len(t)), comp(part, RIGHT - round(len(t) * CWD * .7) - 420, STATUS + 262))
    layers[name(g)] = [("pole_at%d" % len(t), INK), ("cloth_at%d" % len(t), RED), (h, INK)]; gl[name(g)] = helpers[h]
for c, g in LABEL.items(): gl[name(g)] = draw(lambda p: text(p, mono, c, 0, 0, 1)); adv[g] = CWD
adv[INDENT] = LEFT
helpers["prompt"] = gl[name(PROMPT)] = draw(lambda p: text(p, mono, "type a word", 0, 0, 1)); layers[name(PROMPT)] = [("prompt", TILE)]; adv[PROMPT] = 11 * CWD
# Firefox skips the rules for a text of one single space, unless that space is wide. The width never shows: the first rule replaces every space.
adv[CHR[" "]] = 4 * UPM

order = [name(i) for i in range(len(G))] + sorted(helpers)
empty = TTGlyphPen(None).glyph(); full = {n: empty for n in order}; full.update(gl); full.update(helpers)
fb = FontBuilder(UPM, isTTF=True); fb.setupGlyphOrder(order); fb.setupCharacterMap({ord(c): name(g) for c, g in CHR.items()}); fb.setupGlyf(full)
ASC, DESC = 960, STATUS - 330
fb.setupHorizontalMetrics({n: (adv.get(i, 0), getattr(full[n], "xMin", 0) or 0) for i, n in enumerate(order)})
fb.setupHorizontalHeader(ascent=ASC, descent=DESC)
fb.setupNameTable({"familyName": "Minesweeper", "styleName": "Regular", "copyright": "Letter outlines derived from DejaVu Sans Mono (Bitstream Vera license)."})
fb.setupOS2(sTypoAscender=ASC, sTypoDescender=DESC, sTypoLineGap=0, usWinAscent=ASC, usWinDescent=-DESC, fsSelection=0xC0, version=4); fb.setupPost(keepGlyphNames=False)
f = fb.font
f["COLR"] = buildCOLR(layers, version=0, glyphMap=f.getReverseGlyphMap())
f["CPAL"] = buildCPAL([[tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1,) for c in PAL]])
write_tables(f, range(FIRST, LAST), pad=int(os.environ.get("PADDING", 300000)))
print("glyphs", len(order)); assert len(order) < 65536
f.save(OUT + ".ttf"); f.flavor = "woff2"; f.save(OUT + ".woff2")
print({e: os.path.getsize(OUT + e) for e in (".ttf", ".woff2")})
pickle.dump({v: k for k, v in G.items()}, open(OUT + ".pkl", "wb"))
