"""Minesweeper as OpenType GSUB rules. The first word picks a minefield; the squares typed after it dig and flag.

The word becomes a number from 0 to 1715, and that number becomes one of the ready-made fields, numbers and all. Digs and
flags then find their squares, empty patches open up, and the state of the game is read off the board. Nothing happens in
turns, so the length of a game does not matter. Square p = row * W + column.

There are two boards, and each has its own list of steps. The font's SIZE axis picks which list runs.
"""
from otlib import *

LEVELS, MODS = 1716, ((11, 2), (12, 5), (13, 2))                    # each remainder, and what it is multiplied by for every letter
LONGEST = 14                                                        # letters of the word that are drawn
V = lambda f: set(f.values())
pick = lambda f, ok: {g for k, g in f.items() if ok(*k)}
ABC = "abcdefghijklmnop"

alloc(".notdef")
TEXT = [chr(c) for c in range(32, 127)]
CHR = {c: alloc("chr", c) for c in TEXT}
FIRST = len(G)
LATER = {c: alloc("LATER", c) for c in TEXT if c != " "}            # a character after the first word
SP, LEAD, GAP, JUNK, FLAGKEY = (alloc(x) for x in ("SP", "LEAD", "GAP", "JUNK", "FLAGKEY"))
COL, ROW = fam("COL", range(16)), fam("ROW", range(10))
VAL = fam("VAL", range(LEVELS))
HI, IN, DONE = alloc("HI"), alloc("IN"), alloc("DONE")
ENDC, ENDF, ENDFC = fam("ENDC", range(16)), alloc("ENDF"), fam("ENDFC", range(16))      # half a move at the very end: d, x, xd
ENDR, ENDCR, ENDFCR, NOROW = fam("ENDR", range(10)), fam("ENDCR", range(16), range(10)), fam("ENDFCR", range(16), range(10)), alloc("NOROW")     # a digit; d1; xd1; d99
CT = fam("CT", range(51))
HELD = {c: alloc("HELD", c) for c in TEXT + ["\u2026"]}             # the word's letters while the rules run: filters can only skip working glyphs
CH, INP = {c: alloc("CH", c) for c in HELD}, alloc("INP")            # the same letters once space is pressed, and the indent before them
IDLE = alloc("IDLE")                                                # nothing but spaces: no game yet
# ---- what the status line can say. A state is a glyph named after its words
WORDS = {"word": "space to start", "play": "type a square", "go": "keep digging", "boom": "boom!", "win": "all clear!", "norow": "rows 01 to 16"}
def half(c, r=None, flag=False):
    """what to say after half a move. Only the big board has a digit to wait for"""
    if r is None or r < 2: return ("flag " if flag else "dig ") + ABC[c] + ("" if r is None else str(r)) + "\u2026"
    return "try " + "x" * flag + ABC[c] + "0" + str(r)
HALF = {ENDF: "flag\u2026", NOROW: WORDS["norow"]} | {g: half(c) for (c,), g in ENDC.items()} | {g: half(c, None, True) for (c,), g in ENDFC.items()} | \
       {g: half(c, r) for (c, r), g in ENDCR.items()} | {g: half(c, r, True) for (c, r), g in ENDFCR.items()}
STATE = {s: alloc("STATE", s) for s in [*WORDS.values(), *HALF.values()]}
TWORD, TPLAY, TGO, TBOOM, TWIN = (STATE[WORDS[k]] for k in ("word", "play", "go", "boom", "win"))
T = V(STATE)

def number(c):
    """what a character adds; capitals count as small letters"""
    return (ord(c.lower()) * 647 + 101) % LEVELS

class Board:
    def __init__(s, W, mines, most, digits, sweeps, fields):
        s.W, s.N, s.mines, s.most, s.digits, s.sweeps = W, W * W, mines, most, digits, sweeps     # most: flags counted. digits: in a row's number. sweeps: passes each way to open a patch; check.py proves this is enough
        s.fields = [(int(a), [9 if c == "*" else int(c) for c in b]) for a, b in map(str.split, open(fields))]; assert len(s.fields) == LEVELS
        P = range(s.N); f = lambda tag, *ax: {k[1:]: g for k, g in fam(tag, (W,), *ax).items()}
        s.DIG = f("DIG", P)
        s.MARK, s.OFF, s.KEPT = f("MARK", P), f("OFF", P), f("KEPT", P)     # a flag; a flag taken away; a dig that a flag stopped
        s.RAISE = f("RAISE", P)                                     # a flag not looked at yet
        s.H = f("H", P, range(10))                                  # covered, with what is under it; 9 is a mine
        s.O = f("O", P, range(10))                                  # open
        s.F = f("F", P, range(10))                                  # flagged
        s.FC = f("FC", P, (0, 1), range(1, most + 1))               # flagged, over a mine or not, and the count so far
        s.SHOWN, s.WRONG = f("SHOWN", P), f("WRONG", P)             # after an explosion: the other mines, and flags in the wrong place
        s.AUTO = f("AUTO", P)                                       # a mine the font flags for you after a win
    def draw(s):
        """glyphs that are drawn; they come after all the working ones"""
        f = lambda tag, *ax: {k[1:]: g for k, g in fam(tag, (s.W,), *ax).items()}
        s.Z = f("Z", ("covered", "flag", "mine", "boom", "wrong"), range(s.N)) | f("Z", range(9), range(s.N))
        s.EDGES = f("EDGES", range(2 * s.W))                        # the names of the columns, then the rows
    def row(s, r): return "%0*d" % (s.digits, r + 1)
    def near(s, p): return [(dr * s.W + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr or dc) and 0 <= p // s.W + dr < s.W and 0 <= p % s.W + dc < s.W]
    def tally(s, k): return "%d/%d" % (k, s.mines)

    def program(s):
        W, POS, H, O, F, FC = s.W, range(s.N), s.H, s.O, s.F, s.FC
        # ---- split the text into the word and what comes after it
        sp = CHR[" "]; word = {g for c, g in CHR.items() if c != " "}
        single({sp: SP})
        fwd([Rule({SP: LEAD}, back=[{LEAD}]), Rule({SP: SP}, back=[ALL]), Rule({SP: LEAD})])
        rev([Rule({LEAD: LEAD}, ahead=[ALL]), Rule({LEAD: IDLE})], free=False)
        fwd([Rule({CHR[c]: g for c, g in LATER.items()}, back=[{SP} | V(LATER)])])
        rev([Rule({SP: GAP}, back=[word])], free=False)
        row = "123456789" if s.digits == 1 else "0123456789"
        kind = lambda c: COL[ABC.index(c),] if c in ABC[:W] else ROW[int(c),] if c in row else FLAGKEY if c in "x!" else JUNK
        single({g: kind(c.lower()) for c, g in LATER.items()})
        multiple({SP: [], LEAD: []})
        square = {(COL[c,], *(ROW[int(d),] for d in s.row(r))): r * W + c for r in range(W) for c in range(W)}
        ligature({(FLAGKEY, *k): s.RAISE[p,] for k, p in square.items()} | {k: s.DIG[p,] for k, p in square.items()})
        # half a move at the very end is shown in the status line
        last = {COL[c,]: ENDC[c,] for c in range(W)} | {FLAGKEY: ENDF} | ({ROW[r,]: ENDR[r,] for r in range(10)} if s.digits == 2 else {})
        rev([Rule({g: g for g in last}, ahead=[ALL]), Rule(last)], free=False)
        rev([Rule({ENDC[c,]: ENDFC[c,] for c in range(W)}, back=[{FLAGKEY}])], free=False)
        if s.digits == 2:
            ligature({(COL[c,], ENDR[r,]): ENDCR[c, r] for c in range(W) for r in range(10)} | {(FLAGKEY, COL[c,], ENDR[r,]): ENDFCR[c, r] for c in range(W) for r in range(10)} |
                     {(COL[c,], ROW[q,], ENDR[r,]): NOROW for c in range(W) for q in range(10) for r in range(10)})
        # ---- the word becomes a number, from its last letter to its first
        multiple({CHR[c]: [VAL[number(c),], HELD[c]] for c in TEXT if c != " "})
        for m, a in MODS:
            put = lambda t, r: next(v for v in range(t % (LEVELS // m), LEVELS, LEVELS // m) if v % m == (t + a * r) % m)
            rev([Rule({g: VAL[put(t, r),] for (t,), g in VAL.items()}, ahead=[pick(VAL, lambda t: t % m == r)]) for r in range(1, m)], V(VAL))
        rev([Rule({g: DONE for g in V(VAL)}, back=[ALL])], free=False)
        multiple({VAL[t,]: [HI] + [(O if p == at else H)[p, v] for p, v in enumerate(f)] + [TWORD, IN] for t, (at, f) in enumerate(s.fields)} | {DONE: []})
        # a long word is cut short, so that the text box never has to scroll
        held = V(HELD)
        rev([Rule({g: DONE for g in held}, back=[held] * (LONGEST + 1)), Rule({g: HELD["\u2026"] for g in held}, back=[held] * LONGEST)], held)
        # once the word is chosen, it's drawn as a tag
        rev([Rule({HELD[c]: CH[c] for c in HELD}, ahead=[{GAP} | V(CH)])], held | V(CH) | {GAP}); rev([Rule({IN: INP}, ahead=[V(CH)])], {IN} | V(CH))
        # ---- dig and flag. For one square: a second flag takes the first away, and a flag stops a dig
        for p in POS:
            dig, mark, off, kept, up = s.DIG[p,], s.MARK[p,], s.OFF[p,], s.KEPT[p,], s.RAISE[p,]
            fwd([Rule({up: off, dig: kept}, back=[{mark, kept}]), Rule({up: mark})], {dig, mark, off, kept, up})
            cell = {H[p, v] for v in range(10)}
            rev([Rule({H[p, v]: O[p, v] for v in range(10)}, ahead=[{dig}])], cell | {dig})
            rev([Rule({g: DONE for g in (mark, off, kept)}, ahead=[{mark, off, kept}])], {mark, off, kept})
            rev([Rule({H[p, v]: F[p, v] for v in range(10)}, ahead=[{mark, kept}])], cell | {mark, off, kept})
        # ---- open the squares around every open 0, sweeping both ways
        empty = pick(O, lambda p, v: v == 0)
        def spread(ways):
            out = []
            for d in ways:
                sub = {f[p, v]: O[p, v] for f in (H, F) for p in POS if d in s.near(p) for v in range(9)}
                ctx = [ALL] * (abs(d) - 1) + [empty]
                out.append(Rule(sub, **{"ahead" if d > 0 else "back": ctx}))
            return out
        ways = (1, W - 1, W, W + 1)
        for _ in range(s.sweeps):
            rev(spread(ways), free=False); fwd(spread([-d for d in ways]))
        # ---- how is it going?
        boom = pick(O, lambda p, v: v == 9)
        left = pick(H, lambda p, v: v < 9) | pick(F, lambda p, v: v < 9)
        rev([Rule({TWORD: TPLAY}, ahead=[{GAP}])], {TWORD, GAP})
        rev([Rule({TPLAY: TGO}, ahead=[V(s.DIG)])], {TPLAY} | V(s.DIG))
        rev([Rule({g: TBOOM for g in (TPLAY, TGO)}, back=[boom])], boom | T)
        rev([Rule({g: TWIN for g in (TPLAY, TGO)}, back=[{HI}])], left | T | {HI})
        said = {}
        for e, w in HALF.items(): said.setdefault(w, set()).add(e)
        if s.digits == 1: said = {w: e for w, e in said.items() if e & ({ENDF} | {ENDC[c,] for c in range(W)} | {ENDFC[c,] for c in range(W)})}
        rev([Rule({g: STATE[w] for g in (TPLAY, TGO)}, ahead=[e]) for w, e in said.items()], T | set(HALF))
        # after an explosion, show every mine and cross out the wrong flags; after a win, flag what is left
        hide = {H[p, 9]: s.SHOWN[p,] for p in POS} | {F[p, v]: s.WRONG[p,] for p in POS for v in range(9)}
        seen = boom | V(s.SHOWN) | V(s.WRONG)
        rev([Rule(hide, ahead=[seen])], set(hide) | seen); fwd([Rule(hide, back=[seen])], set(hide) | seen)
        won = {H[p, 9]: s.AUTO[p,] for p in POS}
        rev([Rule(won, ahead=[{TWIN} | V(s.AUTO)])], set(won) | V(s.AUTO) | T)
        single({s.AUTO[p,]: F[p, 9] for p in POS})
        # count the flags from right to left
        flat = lambda k: {F[p, v]: FC[p, int(v == 9), k] for p in POS for v in range(10)}
        upto = lambda k: pick(FC, lambda p, m, n: n == k) | (pick(FC, lambda p, m, n: n == s.most) if k == s.most - 1 else set())
        rev([Rule(flat(k + 1), ahead=[upto(k)]) for k in range(1, s.most)] + [Rule(flat(1))], V(F) | V(FC))
        # ---- draw it. The count sits left of the board, where the first flag can be seen
        Z = s.Z; edges = [*s.EDGES.values()]
        rev([Rule({HI: CT[k,]}, ahead=[pick(FC, lambda p, m, n: n == k)]) for k in range(1, s.most + 1)] + [Rule({HI: CT[0,]})], {HI} | V(FC))
        multiple({CT[k,]: edges + count(s.tally(k)) for k in range(s.most + 1)} | {IDLE: edges + [Z["covered", p] for p in POS] + say(IDLE_SAYS) + [INDENT] + [PROMPT[c] for c in ASKS]} | {t: say(w) for w, t in STATE.items()})
        single({g: Z["covered", p] for (p, v), g in H.items()} | {g: Z["boom" if v == 9 else v, p] for (p, v), g in O.items()} | {g: Z["flag", p] for (p, m, k), g in FC.items()} |
               {g: Z["mine", p] for (p,), g in s.SHOWN.items()} | {g: Z["wrong", p] for (p,), g in s.WRONG.items()} | {IN: INDENT} | {HELD[c]: LABEL[c] for c in HELD} | {INP: START, GAP: END} | {CH[c]: PILL[c] for c in CH})
        multiple({g: [] for g in V(s.DIG) | V(s.MARK) | V(s.OFF) | V(s.KEPT) | V(s.RAISE) | V(COL) | V(ROW) | V(ENDR) | set(HALF) | {FLAGKEY, JUNK, DONE}})
        # Browsers decide what to reuse while you type from "unsafe to break" flags; make sure the whole run is flagged.
        out = {g for g in G.values() if not FIRST <= g < LAST}
        rev([Rule({g: g for g in out}, back=[out])], free=False)

EASY = Board(9, 10, 20, 1, 4, "fields.txt")
NORMAL = Board(16, 40, 50, 2, 5, "fields16.txt")
BOARDS = (EASY, NORMAL)
LAST = len(G)
LABEL = {c: alloc("LABEL", c) for c in TEXT + ["\u2026"]}           # the word, as it is drawn
PILL, START, END = {c: alloc("PILL", c) for c in LABEL}, alloc("START"), alloc("END")     # and as a tag: its letters and its two ends
for b in BOARDS: b.draw()
INDENT = alloc("INDENT")
# Everything is drawn in small pieces that GPOS moves into place, because Firefox sets aside room for the font's largest drawing for every colored piece
IDLE_SAYS, ASKS = "any word works", "type a word"                   # the board before there is a word
SAY = {(i, c): alloc("SAY", i, c) for i, c in sorted({x for w in [*STATE, IDLE_SAYS] for x in enumerate(w) if x[1] != " "})}     # letter c, i letters from the left
TALLY = {(i, c): alloc("TALLY", i, c) for i, c in sorted({x for b in BOARDS for k in range(b.most + 1) for x in enumerate(reversed(b.tally(k)))})}     # and the count, i from the right
ICON = fam("ICON", (4, 5))                                          # the flag beside the count, by how long the count is
PROMPT = {c: alloc("PROMPT", c) for c in sorted(set(ASKS))}
say = lambda w: [SAY[x] for x in enumerate(w) if x[1] != " "]
count = lambda w: [ICON[len(w),]] + [TALLY[len(w) - 1 - i, c] for i, c in enumerate(w)]

def program():
    """both lists of steps; returns where the second one starts"""
    EASY.program(); second = len(PROGRAM); NORMAL.program(); return second
