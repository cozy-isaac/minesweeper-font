"""Play random games through HarfBuzz and compare every board with a separate Python version of the game.
usage: python3 check.py Minesweeper.ttf 6000"""
import collections, concurrent.futures as cf, multiprocessing as mp, os, pickle, random, re, sys, time
import uharfbuzz as hb
FONT, N = sys.argv[1], int(sys.argv[2])
KEY = pickle.load(open(FONT.replace(".ttf", ".pkl"), "rb")); FACE = hb.Font(hb.Face(hb.Blob.from_file_path(FONT)))
LEVELS = 1716
FIELDS = [(int(a), b) for a, b in map(str.split, open("fields.txt"))]
name = lambda p: "abcdefghi"[p % 9] + str(p // 9 + 1)
def around(p): return [(p // 9 + y) * 9 + p % 9 + x for y in (-1, 0, 1) for x in (-1, 0, 1) if (x or y) and 0 <= p // 9 + y < 9 and 0 <= p % 9 + x < 9]
def number(word):
    r = [0, 0, 0]
    for c in reversed(word.lower()):
        x = (ord(c) * 647 + 101) % 1716; r = [(x + a * k) % m for k, (m, a) in zip(r, ((11, 2), (12, 5), (13, 2)))]
    return next(t for t in range(1716) if [t % 11, t % 12, t % 13] == r)
def flood(f, todo):
    done = set(todo); todo = list(done)
    while todo:
        p = todo.pop()
        if f[p] == "0": new = [q for q in around(p) if q not in done]; done.update(new); todo += new
    return done
def model(text):
    word, gap, rest = text.lstrip(" ").partition(" ")
    if not word: return ("", "." * 81, "TIDLE", None)
    start, f = FIELDS[number(word)]; dug, flags = {start}, set(); rest = rest.replace(" ", "").lower(); typed = False
    for x, c, r in re.findall(r"([x!]?)([a-i])([1-9])", rest):
        p = (int(r) - 1) * 9 + ord(c) - 97
        if x: flags ^= {p}
        else:
            typed = True
            if p not in flags: dug.add(p)
    dug = flood(f, dug); flags -= dug; boom = any(f[p] == "*" for p in dug); won = not boom and all(p in dug or f[p] == "*" for p in range(81))
    if won: flags |= {p for p in range(81) if f[p] == "*"}
    b = "".join(("B" if f[p] == "*" else f[p]) if p in dug else ("F" if f[p] == "*" or not boom else "W") if p in flags else "*" if boom and f[p] == "*" else "." for p in range(81))
    end = re.search(r"([x!]?)([a-i]?)$", rest); state = "TBOOM" if boom else "TWIN" if won else ("TFCOL" + end[2] if end[1] else "TCOL" + end[2]) if end[2] else "TFLAG" if end[1] else "TGO" if typed and dug_count(rest, flags) else "TPLAY"
    return (word if len(word) < 15 else word[:14] + "\u2026", b, state if gap else "TWORD" if not won else "TWORD", min(20, b.count("F")))
def drawn(m):
    """the same, with the words that should be on the board"""
    word, b, state, n = m
    says = {"TIDLE": "any word works", "TWORD": "space to start", "TPLAY": "type a square", "TGO": "keep digging", "TBOOM": "boom!", "TWIN": "all clear!", "TFLAG": "flag\u2026"}.get(state) or ("flag " if state[:5] == "TFCOL" else "dig ") + state[-1] + "\u2026"
    return word, b, says, "" if n is None else "%d/10" % n
def dug_count(rest, flags):
    """did any dig go through? (a dig on a flagged square does not count)"""
    on = set()
    for x, c, r in re.findall(r"([x!]?)([a-i])([1-9])", rest):
        p = c + r
        if x: on ^= {p}
        elif p not in on: return True
    return False
def fair(i):
    """are the numbers right, and can the field be solved without a guess? (a second solver, separate from make_fields.cpp)"""
    start, f = FIELDS[i]; mines = {p for p in range(81) if f[p] == "*"}
    if len(mines) != 10 or f[start] != "0" or any(f[p] != str(len(mines & set(around(p)))) for p in range(81) if p not in mines): return False
    dug, known = flood(f, [start]), set()
    while True:
        facts = {(frozenset(q for q in around(p) if q not in dug and q not in known), int(f[p]) - len(known & set(around(p)))) for p in dug}
        facts |= {(a - b, m - n) for a, m in facts for b, n in facts if b < a}
        safe = {q for s, n in facts if n == 0 for q in s}; sure = {q for s, n in facts if n == len(s) for q in s}
        safe |= {q for a, m in facts for b, n in facts if a & b and m - n == len(a - b) > 0 for q in b - a}
        sure |= {q for a, m in facts for b, n in facts if a & b and m - n == len(a - b) > 0 for q in a - b}
        if safe & mines or sure - mines: return False
        if not safe - dug and not sure - known: return len(dug) == 71
        dug = flood(f, dug | safe); known |= sure
def shape(text):
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); s = time.perf_counter(); hb.shape(FACE, b); ms = 1000 * (time.perf_counter() - s)
    word, g, state, count, junk, asked, edges, icon = "", ["?"] * 81, [" "] * 16, [" "] * 5, [], "", [], None
    for i in b.glyph_infos:
        k = KEY[i.codepoint]
        if k[0] == "LABEL": word += k[1]
        elif k[0] == "Z": g[k[2]] = {"covered": ".", "flag": "F", "mine": "*", "boom": "B", "wrong": "W"}.get(k[1], str(k[1]))
        elif k[0] == "SAY": state[k[1]] = k[2]
        elif k[0] == "TALLY": count[4 - k[1]] = k[2]
        elif k[0] == "ICON": icon = k[1]
        elif k[0] == "PROMPT": asked += k[1]
        elif k[0] == "EDGES": edges.append(k[1])
        elif k[0] != "INDENT": junk.append(k)
    state, count = "".join(state).rstrip(), "".join(count).strip()
    if asked != ("type a word" if state == "any word works" else ""): junk.append("prompt")
    if edges != list(range(18)) or icon != (len(count) or None): junk.append("edges or flag")
    return (word, "".join(g), state, count), junk, ms
def job(seed):
    R = random.Random(seed); seen = collections.Counter(); bad = []; slow = []
    for _ in range(N // JOBS):
        word = "".join(R.choice("abcdefghijklmnopqrstuvwxyz" * 3 + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.,'-") for _ in range(R.choice((1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 20))))
        start, f = FIELDS[number(word)]; safe = [p for p in range(81) if f[p] != "*"]; mines = [p for p in range(81) if f[p] == "*"]; R.shuffle(safe)
        style = R.random(); moves = [name(p) for p in safe[:R.choice((0, 1, 3, 10, 71, 71))]] + [R.choice("x!X") + name(p) for p in mines if R.random() < .5] + [R.choice(("x", "")) + name(R.randrange(81)) for _ in range(R.choice((0, 0, 0, 2, 5, 40)) if style < .5 else 0)]
        if style > .1: R.shuffle(moves)
        text = " " * (R.random() < .05) + word + (" " + R.choice(("", " ", "  ")).join(moves) + R.choice(("", "", "", " ", "x", "d", "xg", "!b", "7", "zz", "q e", "x x", "dd4")) if R.random() < .95 else "")
        if R.random() < .01: text = " " * R.randrange(1, 9)
        if R.random() < .2: text = text[:R.randrange(1, len(text) + 1)]
        got, junk, ms = shape(text); want = drawn(model(text)); slow.append((len(text), ms)); seen[(want[2] or "none")[:5]] += 1
        if got != want or junk: bad.append((text, got, want, junk[:3]))
    return seen, bad, slow
JOBS = min(10, os.cpu_count() or 1, N)
if __name__ == "__main__":
    with cf.ProcessPoolExecutor(JOBS, mp.get_context("spawn")) as pool: out = list(pool.map(job, range(JOBS))); unfair = LEVELS - sum(pool.map(fair, range(LEVELS), chunksize=40))
    tot = collections.Counter(); bad = []; slow = []
    for s, b, m in out: tot += s; bad += b; slow += m
    for x in sorted(bad, key=lambda x: len(x[0]))[:4]: print(repr(x[0]), "\n font", x[1], "\n want", x[2], x[3])
    print("texts", sum(tot.values()), dict(tot), "mismatched", len(bad)); slow.sort(); k = len(slow) // 10
    print("ms: short texts %.1f, long texts %.1f (about %d characters), worst %.1f" % (sum(m for _, m in slow[:k]) / k, sum(m for _, m in slow[-k:]) / k, slow[-k // 2][0], max(m for _, m in slow)))
    print("fields with a wrong number or a guess", unfair, "of", LEVELS)
    # every patch in every field must open fully within the sweeps the font has
    from mines import SWEEPS
    worst = 0
    for _, f in FIELDS:
        for p in {min(flood(f, [q])) for q in range(81) if f[q] == "0"} | {q for q in range(81) if f[q] == "0"}:
            want, now, n = flood(f, [p]), {p}, 0
            while now != want:
                n += 1
                for order, sign in ((range(80, -1, -1), 1), (range(81), -1)):
                    for q in order:
                        if q not in now and any((r - q) * sign > 0 and r in now and f[r] == "0" for r in around(q)): now.add(q)
            worst = max(worst, n)
    print("sweeps needed at most", worst, "of", SWEEPS); sys.exit(bool(bad) or unfair > 0 or worst > SWEEPS)
