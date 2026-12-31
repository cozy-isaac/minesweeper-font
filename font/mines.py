"""Minesweeper as OpenType GSUB rules. The first word picks a minefield; the squares typed after it dig and flag.

The word becomes a number from 0 to 1715, and that number becomes one of the ready-made fields in fields.txt, numbers and
all. Digs and flags then find their squares, empty patches open up, and the state of the game is read off the board.
Nothing happens in turns, so the length of a game does not matter. Square p = row * 9 + column.
"""
from otlib import *

W, N = 9, 81
POS, LEVELS, MODS = range(N), 1716, ((11, 2), (12, 5), (13, 2))     # each remainder, and what it is multiplied by for every letter
FIELDS = [(int(a), [9 if c == "*" else int(c) for c in b]) for a, b in map(str.split, open("fields.txt"))]
assert len(FIELDS) == LEVELS
SWEEPS = 4                                                          # passes each way to open a patch; check.py proves this is enough
LONGEST = 14                                                        # letters of the word that are drawn
MOST = 20                                                           # flags counted
V = lambda f: set(f.values())
near = lambda p: [(dr * W + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr or dc) and 0 <= p // W + dr < W and 0 <= p % W + dc < W]

alloc(".notdef")
TEXT = [chr(c) for c in range(32, 127)]
CHR = {c: alloc("chr", c) for c in TEXT}
FIRST = len(G)
LATER = {c: alloc("LATER", c) for c in TEXT if c != " "}            # a character after the first word
SP, LEAD, GAP, JUNK, FLAGKEY = (alloc(x) for x in ("SP", "LEAD", "GAP", "JUNK", "FLAGKEY"))
COL, ROW = fam("COL", range(W)), fam("ROW", range(W))
DIG = fam("DIG", POS)
MARK, OFF, KEPT = fam("MARK", POS), fam("OFF", POS), fam("KEPT", POS)     # a flag; a flag taken away; a dig that a flag stopped
RAISE = fam("RAISE", POS)                                           # a flag not looked at yet
VAL = fam("VAL", range(LEVELS))
H = fam("H", POS, range(10))                                        # covered, with what is under it; 9 is a mine
O = fam("O", POS, range(10))                                        # open
F = fam("F", POS, range(10))                                        # flagged
FC = fam("FC", POS, (0, 1), range(1, MOST + 1))                     # flagged, over a mine or not, and the count so far
SHOWN, WRONG = fam("SHOWN", POS), fam("WRONG", POS)                 # after an explosion: the other mines, and flags in the wrong place
AUTO = fam("AUTO", POS)                                             # a mine the font flags for you after a win
HI, IN, DONE = alloc("HI"), alloc("IN"), alloc("DONE")
TN = ("TWORD", "TPLAY", "TGO", "TBOOM", "TWIN", "TFLAG")
TWORD, TPLAY, TGO, TBOOM, TWIN, TFLAG = (alloc(x) for x in TN)
TCOL, TFCOL = fam("TCOL", range(W)), fam("TFCOL", range(W))         # half a move typed: d..., or xd...
ENDC, ENDF, ENDFC = fam("ENDC", range(W)), alloc("ENDF"), fam("ENDFC", range(W))
CT = fam("CT", range(MOST + 1))
HELD = {c: alloc("HELD", c) for c in TEXT + ["\u2026"]}                          # the word's letters while the rules run: filters can only skip working glyphs
IDLE = alloc("IDLE")                                                # nothing but spaces: no game yet
LAST = len(G)
LABEL = {c: alloc("LABEL", c) for c in TEXT + ["\u2026"]}                        # the word, as it is drawn
T = {G[t,] for t in TN} | V(TCOL) | V(TFCOL)
pick = lambda f, ok: {g for k, g in f.items() if ok(*k)}

def number(c):
    """what a character adds; capitals count as small letters"""
    return (ord(c.lower()) * 647 + 101) % LEVELS
def seed(word):
    """the same sum in Python: from the last letter to the first, in each remainder"""
    t = 0
    for i, c in enumerate(reversed(word)):
        x = number(c)
        t = x if i == 0 else next(v for v in range(LEVELS) if all(v % m == (x + a * t) % m for m, a in MODS))
    return t

def program():
    # ---- split the text into the word and what comes after it
    sp = CHR[" "]; word = {g for c, g in CHR.items() if c != " "}
    single({sp: SP})
    fwd([Rule({SP: LEAD}, back=[{LEAD}]), Rule({SP: SP}, back=[ALL]), Rule({SP: LEAD})])
    rev([Rule({LEAD: LEAD}, ahead=[ALL]), Rule({LEAD: IDLE})], free=False)
    fwd([Rule({CHR[c]: g for c, g in LATER.items()}, back=[{SP} | V(LATER)])])
    rev([Rule({SP: GAP}, back=[word])], free=False)
    kind = lambda c: COL[ord(c) - 97,] if "a" <= c <= "i" else ROW[int(c) - 1,] if "1" <= c <= "9" else FLAGKEY if c in "x!" else JUNK
    single({g: kind(c.lower()) for c, g in LATER.items()})
    multiple({SP: [], LEAD: []})
    ligature({(FLAGKEY, COL[c,], ROW[r,]): RAISE[r * W + c,] for r in range(W) for c in range(W)} | {(COL[c,], ROW[r,]): DIG[r * W + c,] for r in range(W) for c in range(W)})
    # half a move at the very end is shown in the status line
    rev([Rule({g: g for g in V(COL) | {FLAGKEY}}, ahead=[ALL]), Rule({COL[c,]: ENDC[c,] for c in range(W)} | {FLAGKEY: ENDF})], free=False)
    rev([Rule({ENDC[c,]: ENDFC[c,] for c in range(W)}, back=[{FLAGKEY}])], free=False)
    # ---- the word becomes a number, from its last letter to its first
    multiple({CHR[c]: [VAL[number(c),], HELD[c]] for c in TEXT if c != " "})
    for m, a in MODS:
        put = lambda t, r: next(v for v in range(t % (LEVELS // m), LEVELS, LEVELS // m) if v % m == (t + a * r) % m)
        rev([Rule({g: VAL[put(t, r),] for (t,), g in VAL.items()}, ahead=[pick(VAL, lambda t: t % m == r)]) for r in range(1, m)], V(VAL))
    rev([Rule({g: DONE for g in V(VAL)}, back=[ALL])], free=False)
    multiple({VAL[t,]: [HI] + [(O if p == at else H)[p, v] for p, v in enumerate(f)] + [TWORD, IN] for t, (at, f) in enumerate(FIELDS)} | {DONE: []})
    # a long word is cut short, so that the text box never has to scroll
    held = V(HELD)
    rev([Rule({g: DONE for g in held}, back=[held] * (LONGEST + 1)), Rule({g: HELD["\u2026"] for g in held}, back=[held] * LONGEST)], held)
    # ---- dig and flag. For one square: a second flag takes the first away, and a flag stops a dig
    for p in POS:
        dig, mark, off, kept, up = DIG[p,], MARK[p,], OFF[p,], KEPT[p,], RAISE[p,]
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
            sub = {f[p, v]: O[p, v] for f in (H, F) for p in POS if d in near(p) for v in range(9)}
            ctx = [ALL] * (abs(d) - 1) + [empty]
            out.append(Rule(sub, **{"ahead" if d > 0 else "back": ctx}))
        return out
    ways = (1, 8, 9, 10)
    for _ in range(SWEEPS):
        rev(spread(ways), free=False); fwd(spread([-d for d in ways]))
    # ---- how is it going?
    boom = pick(O, lambda p, v: v == 9)
    left = pick(H, lambda p, v: v < 9) | pick(F, lambda p, v: v < 9)
    rev([Rule({TWORD: TPLAY}, ahead=[{GAP}])], {TWORD, GAP})
    rev([Rule({TPLAY: TGO}, ahead=[V(DIG)])], {TPLAY} | V(DIG))
    rev([Rule({g: TBOOM for g in (TPLAY, TGO)}, back=[boom])], boom | T)
    rev([Rule({g: TWIN for g in (TPLAY, TGO)}, back=[{HI}])], left | T | {HI})
    ends = V(ENDC) | V(ENDFC) | {ENDF}
    rev([Rule({g: s for g in (TPLAY, TGO)}, ahead=[{e}]) for e, s in [(ENDF, TFLAG)] + [(ENDC[c,], TCOL[c,]) for c in range(W)] + [(ENDFC[c,], TFCOL[c,]) for c in range(W)]], T | ends)
    # after an explosion, show every mine and cross out the wrong flags; after a win, flag what is left
    hide = {H[p, 9]: SHOWN[p,] for p in POS} | {F[p, v]: WRONG[p,] for p in POS for v in range(9)}
    seen = boom | V(SHOWN) | V(WRONG)
    rev([Rule(hide, ahead=[seen])], set(hide) | seen); fwd([Rule(hide, back=[seen])], set(hide) | seen)
    won = {H[p, 9]: AUTO[p,] for p in POS}
    rev([Rule(won, ahead=[{TWIN} | V(AUTO)])], set(won) | V(AUTO) | T)
    single({AUTO[p,]: F[p, 9] for p in POS})
    # count the flags from right to left
    flat = lambda k: {F[p, v]: FC[p, int(v == 9), k] for p in POS for v in range(10)}
    upto = lambda k: pick(FC, lambda p, m, n: n == k) | (pick(FC, lambda p, m, n: n == MOST) if k == MOST - 1 else set())
    rev([Rule(flat(k + 1), ahead=[upto(k)]) for k in range(1, MOST)] + [Rule(flat(1))], V(F) | V(FC))

Z = fam("Z", ("covered", "flag", "mine", "boom", "wrong"), POS) | fam("Z", range(9), POS)
INDENT = alloc("INDENT")
# Everything is drawn in small pieces that GPOS moves into place, because Firefox sets aside room for the font's largest drawing for every colored piece
MSG = {"TWORD": "space to start", "TPLAY": "type a square", "TGO": "keep digging", "TBOOM": "boom!", "TWIN": "all clear!", "TFLAG": "flag\u2026"}
said = lambda k: MSG.get(k[0]) or ("flag " if k[0] == "TFCOL" else "dig ") + "abcdefghi"[k[1]] + "\u2026"
SAYS = {t: said(k) for k, t in G.items() if t in T}
IDLE_SAYS, ASKS = "any word works", "type a word"                    # the board before there is a word
SAY = {(i, c): alloc("SAY", i, c) for i, c in sorted({x for s in [*SAYS.values(), IDLE_SAYS] for x in enumerate(s) if x[1] != " "})}     # letter c, i letters from the left
TALLY = {(i, c): alloc("TALLY", i, c) for i, c in sorted({x for k in range(MOST + 1) for x in enumerate(reversed("%d/10" % k))})}          # and the count, i from the right
ICON = fam("ICON", (4, 5))                                          # the flag beside the count, by how long the count is
PROMPT = {c: alloc("PROMPT", c) for c in sorted(set(ASKS))}
EDGES = fam("EDGES", range(18))                                     # the names of the columns, then the rows
say = lambda s: [SAY[x] for x in enumerate(s) if x[1] != " "]
count = lambda s: [ICON[len(s),]] + [TALLY[len(s) - 1 - i, c] for i, c in enumerate(s)]
def finish():
    # the count sits left of the board, where the first flag can be seen
    rev([Rule({HI: CT[k,]}, ahead=[pick(FC, lambda p, m, n: n == k)]) for k in range(1, MOST + 1)] + [Rule({HI: CT[0,]})], {HI} | V(FC))
    multiple({CT[k,]: [*EDGES.values(), *count("%d/10" % k)] for k in range(MOST + 1)} | {IDLE: [*EDGES.values()] + [Z["covered", p] for p in POS] + say(IDLE_SAYS) + [INDENT] + [PROMPT[c] for c in ASKS]} | {t: say(s) for t, s in SAYS.items()})
    single({g: Z["covered", p] for (p, v), g in H.items()} | {g: Z["boom" if v == 9 else v, p] for (p, v), g in O.items()} | {g: Z["flag", p] for (p, m, k), g in FC.items()} |
           {g: Z["mine", p] for (p,), g in SHOWN.items()} | {g: Z["wrong", p] for (p,), g in WRONG.items()} | {IN: INDENT} | {HELD[c]: LABEL[c] for c in HELD})
    multiple({g: [] for g in V(DIG) | V(MARK) | V(OFF) | V(KEPT) | V(RAISE) | V(COL) | V(ROW) | V(ENDC) | V(ENDFC) | {ENDF, FLAGKEY, JUNK, GAP, DONE}})
