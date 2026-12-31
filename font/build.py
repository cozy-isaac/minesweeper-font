import sys, math, os, pickle
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphComponent, Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from otlib import *
from mines import *
import otlib
DEJAVU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "third_party", "dejavu", "")
OUT = sys.argv[1]
SECOND = program()                                                  # the steps from here on belong to the big board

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
# Both boards fill the same space, so the page can switch between them without changing the size of the text
SCALE = lambda b: 9 / b.W
XC = lambda b, c: LEFT + EDGE + (c + .5) * CELL * SCALE(b)
YC = lambda b, r: TOP - EDGE - (r + .5) * CELL * SCALE(b)
RIGHT, BOTTOM = LEFT + 9 * CELL + 2 * EDGE, TOP - 9 * CELL - 2 * EDGE
STATUS = BOTTOM - 900
gl, helpers, layers, adv = {}, {}, {}, {}
name = lambda g: "g%05d" % g
s = UPM / base["head"].unitsPerEm; CWD = round(base["hmtx"]["a"][0] * s)
for c, g in CHR.items(): gl[name(g)] = draw(lambda p: text(p, base, c, 0, 0, 1)); adv[g] = CWD
def comp(*parts):
    g = Glyph(); g.numberOfContours = -1; g.components = []
    for h in parts: c = GlyphComponent(); c.glyphName, c.x, c.y, c.flags = h, 0, 0, 6; g.components.append(c)
    return g
def unit(nm, f): helpers[nm] = draw(f)
def poly(p, *q): p.moveTo(q[0]); [p.lineTo(x) for x in q[1:]]; p.closePath()
def mine(p):
    circle(p, 0, 0, 215)
    for a in range(4):
        c, s = math.cos(math.pi * a / 4), math.sin(math.pi * a / 4); q = [(-310, -34), (-310, 34), (310, 34), (310, -34)]
        poly(p, *[(round(x * c - y * s), round(x * s + y * c)) for x, y in q])
def cross(p):
    for t in (1, -1): poly(p, *[(x, y * t) for x, y in ((-330, -270), (-270, -330), (330, 270), (270, 330))][::t])
unit("tile", lambda p: rrect(p, -470, -470, 470, 470, 110)); unit("face", lambda p: rrect(p, -470, -395, 470, 470, 110)); unit("shine", lambda p: rrect(p, -390, 330, 390, 395, 32))
unit("pole", lambda p: (poly(p, (-150, -290), (-150, 330), (-85, 330), (-85, -290)), rrect(p, -270, -330, 60, -260, 30))); unit("cloth", lambda p: poly(p, (-85, 330), (290, 165), (-85, 0)))
unit("mine", mine); unit("glint", lambda p: circle(p, -75, 75, 52)); unit("cross", cross)
for n in range(1, 9): unit("n%d" % n, lambda p: text(p, mono, str(n), -230, -272, .765))
PAL = ["#4B3A9B", "#7B66E0", "#5F4BC4", "#A495F2", "#F6F3FF", "#E8453C", "#241B4A", "#FFFFFF", "#FFC2BC",
       "#2F5FE0", "#17803D", "#D32F2F", "#4527A0", "#9C2F12", "#00798A", "#1D1D25", "#6B6780"]
FRAME, TILE, TILE2, SHINE, FLOOR, RED, DARK, WHITE, PINK = range(9); NUM = lambda n: 8 + n; INK = 0xFFFF
PLACE = {}                                                          # where GPOS puts each piece
def piece(g, x, y, L, plain=None):
    """a piece made of color layers; plain is its outline, which browsers also measure"""
    PLACE[name(g)] = (round(x), round(y)); layers[name(g)] = L; gl[name(g)] = plain or comp(*[h for h, _ in L])
# Each square brings its part of the frame. Neighbors overlap a little, so that no gap shows between them.
def frame(p, c, r, hole=False):
    x0, y0, x1, y1 = -500 - (EDGE if c == 0 else 20), -500 - (EDGE if r == 2 else 20), 500 + (EDGE if c == 2 else 20), 500 + (EDGE if r == 0 else 20)
    R = lambda a, b: 160 if (c, r) == (a, b) else 0
    q = R(0, 2); p.moveTo((x0 + q, y0))
    if q: p.qCurveTo((x0, y0), (x0, y0 + q))
    q = R(0, 0); p.lineTo((x0, y1 - q))
    if q: p.qCurveTo((x0, y1), (x0 + q, y1))
    q = R(2, 0); p.lineTo((x1 - q, y1))
    if q: p.qCurveTo((x1, y1), (x1, y1 - q))
    q = R(2, 2); p.lineTo((x1, y0 + q))
    if q: p.qCurveTo((x1, y0), (x1 - q, y0))
    p.closePath()
    if hole: poly(p, (-470, -470), (470, -470), (470, 470), (-470, 470))
def small(h, k):
    """the same drawing at another scale"""
    if k == 1: return h
    n = "%s_x%d" % (h, round(k * 10000))
    if n not in helpers: unit(n, lambda p: helpers[h].draw(TransformPen(p, (k, 0, 0, k, 0, 0)), None))
    return n
side = lambda b, i: 0 if i == 0 else 2 if i == b.W - 1 else 1
for c in range(3):
    for r in range(3): unit("frame%d%d" % (c, r), lambda p: frame(p, c, r)); unit("ring%d%d" % (c, r), lambda p: frame(p, c, r, True))
for b, (k, p), g in [(b, *z) for b in BOARDS for z in b.Z.items()]:
    up = [("tile", TILE2), ("face", TILE), ("shine", SHINE)]; bomb = [("mine", DARK), ("glint", WHITE)]
    L = {"covered": up, "flag": up + [("pole", WHITE), ("cloth", RED)], "mine": [("tile", PINK)] + bomb, "boom": [("tile", RED)] + bomb, "wrong": up + [("pole", WHITE), ("cloth", RED), ("cross", DARK)]}.get(k) or [("tile", FLOOR)] + ([("n%d" % k, NUM(k))] if k else [])
    f = "%d%d" % (side(b, p % b.W), side(b, p // b.W)); top = {"covered": ["tile"], "flag": ["pole", "cloth"], "mine": ["mine"], "boom": ["mine"], "wrong": ["cross"]}.get(k) or (["n%d" % k] if k else [])
    piece(g, XC(b, p % b.W), YC(b, p // b.W), [(small(h, SCALE(b)), c) for h, c in [("frame" + f, FRAME)] + L], comp(*[small(h, SCALE(b)) for h in ["ring" + f, *top]]))
# Words are color layers too: browsers shift plain glyphs slightly to fit the pixels, which would put them out of line
def letter(c, size):
    h = "t%s_%d" % ("_".join(str(ord(x)) for x in c), size * 100)
    if h not in helpers: unit(h, lambda p: text(p, mono, c, 0, 0, size))
    return h
for b in BOARDS:
    size = .55 if b is EASY else .4
    for (i,), g in b.EDGES.items(): piece(g, *((XC(b, i) - CWD * size / 2, TOP + 120) if i < b.W else (90 if b is EASY else 70, YC(b, i - b.W) - 364 * size)), [(letter(ABC[i] if i < b.W else b.row(i - b.W), size), INK)])
for (i, c), g in SAY.items(): piece(g, LEFT + i * CWD * .7, STATUS, [(letter(c, .7), INK)])
for (i, c), g in TALLY.items(): piece(g, RIGHT - (i + 1) * CWD * .7, STATUS, [(letter(c, .7), INK)])
for (n,), g in ICON.items(): piece(g, RIGHT - round(n * CWD * .7) - 420, STATUS + 262, [("pole", INK), ("cloth", RED)])
for c, g in PROMPT.items():
    adv[g] = CWD
    if c != " ": layers[name(g)] = [(letter(c, 1), TILE)]; gl[name(g)] = comp(letter(c, 1))
for c, g in LABEL.items(): gl[name(g)] = draw(lambda p: text(p, mono, c, 0, 0, 1)); adv[g] = CWD
adv[INDENT] = LEFT
# The tag behind a chosen word comes in pieces, one for each letter. Where two overlap, one is a hair lower, so that their edges don't show twice
TAG, PW, PAD, T_, B_ = .6, round(CWD * .6), 180, 625, -205
def back(p, x0, x1): poly(p, (x0, B_), (x0, T_), (x1, T_), (x1, T_ - 14), (x1 + 60, T_ - 14), (x1 + 60, B_ + 14), (x1, B_ + 14), (x1, B_))
def left(p): p.moveTo((0, 120)); p.lineTo((0, 440)); p.qCurveTo((0, T_), (PAD, T_)); p.lineTo((PAD, T_ - 14)); p.lineTo((PAD + 60, T_ - 14)); p.lineTo((PAD + 60, B_ + 14)); p.lineTo((PAD, B_ + 14)); p.lineTo((PAD, B_)); p.qCurveTo((0, B_), (0, 120)); p.closePath()
def right(p): p.moveTo((0, B_)); p.lineTo((0, T_)); p.qCurveTo((PAD, T_), (PAD, 440)); p.lineTo((PAD, 120)); p.qCurveTo((PAD, B_), (0, B_)); p.closePath()
unit("tagleft", left); unit("tagright", right); unit("tag", lambda p: back(p, 0, PW))
piece(START, LEFT, 0, [("tagleft", TILE2)]); piece(END, 0, 0, [("tagright", TILE2)]); adv[START] = LEFT + PAD
for c, g in PILL.items(): layers[name(g)] = [("tag", TILE2), (letter(c, TAG), WHITE)]; gl[name(g)] = comp("tag"); adv[g] = PW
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
fb.setupFvar([("SIZE", 9, 9, 16, "Board size")], [{"location": {"SIZE": 9}, "stylename": "Easy"}, {"location": {"SIZE": 16}, "stylename": "Normal"}])
fb.setupGvar({n: [] for n in order})                                # no outline changes shape: the axis only picks which rules run
f = fb.font
f["COLR"] = buildCOLR(layers, version=0, glyphMap=f.getReverseGlyphMap())
f["CPAL"] = buildCPAL([[tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1,) for c in PAL]])
addOpenTypeFeaturesFromString(f, "languagesystem DFLT dflt; languagesystem latn dflt; feature dist {" + "".join("pos %s <%d %d 0 0>;" % (n, x, y) for n, (x, y) in PLACE.items()) + "} dist;", tables=["GPOS"])
write_tables(f, range(FIRST, LAST), pad=int(os.environ.get("PADDING", 300000)), switch=SECOND)
print("glyphs", len(order)); assert len(order) < 65536
f.save(OUT + ".ttf"); h = f["head"]; print("largest drawing", h.xMax - h.xMin, "by", h.yMax - h.yMin); assert max(h.xMax - h.xMin, h.yMax - h.yMin) < 1600, "keep every drawing small, or Firefox runs out of memory on phones"; f.flavor = "woff2"; f.save(OUT + ".woff2")
print({e: os.path.getsize(OUT + e) for e in (".ttf", ".woff2")})
pickle.dump({v: k for k, v in G.items()}, open(OUT + ".pkl", "wb"))
