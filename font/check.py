"""Play random games through HarfBuzz and compare every board with a separate Python version of the game.
usage: python3 check.py Minesweeper.ttf 6000 [easy|normal]"""
import collections, concurrent.futures as cf, multiprocessing as mp, os, pickle, random, re, sys, time
import uharfbuzz as hb
FONT, N = sys.argv[1], int(sys.argv[2])
KEY = pickle.load(open(FONT.replace(".ttf", ".pkl"), "rb")); FACE = hb.Face(hb.Blob.from_file_path(FONT))
LEVELS = 1716

def number(word):
    r = [0, 0, 0]
    for c in reversed(word.lower()):
        x = (ord(c) * 647 + 101) % 1716; r = [(x + a * k) % m for k, (m, a) in zip(r, ((11, 2), (12, 5), (13, 2)))]
    return next(t for t in range(1716) if [t % 11, t % 12, t % 13] == r)

class Game:
    def __init__(s, name, W, mines, most, sweeps, fields, square):
        s.name, s.W, s.N, s.mines, s.most, s.sweeps, s.square = name, W, W * W, mines, most, sweeps, re.compile(square)
        s.fields = [(int(a), b) for a, b in map(str.split, open(fields))]; s.cols = "abcdefghijklmnop"[:W]
        s.around = [[q for q in range(s.N) if q != p and abs(q // W - p // W) < 2 and abs(q % W - p % W) < 2] for p in range(s.N)]
        s.font = hb.Font(FACE); s.font.set_variations({"SIZE": W})
    def label(s, p): return s.cols[p % s.W] + ("%d" if s.W == 9 else "%02d") % (p // s.W + 1)
    def flood(s, f, todo):
        done = set(todo); todo = list(done)
        while todo:
            p = todo.pop()
            if f[p] == "0": new = [q for q in s.around[p] if q not in done]; done.update(new); todo += new
        return done
    def ending(s, tail):
        """what the board says when the text ends in half a move; tail is what comes after the last whole one"""
        do = lambda x: "flag " if x else "dig "
        if m := re.search(r"([x!]?)([%s])$" % s.cols, tail): return do(m[1]) + m[2] + "\u2026"
        if tail[-1:] in ("x", "!"): return "flag\u2026"
        if s.W == 9: return None
        if m := re.search(r"([x!]?)([a-p])([01])$", tail): return do(m[1]) + m[2] + m[3] + "\u2026"
        if m := re.search(r"([x!]?)([a-p])([2-9])$", tail): return "try " + ("x" if m[1] else "") + m[2] + "0" + m[3]
        if re.search(r"[a-p][0-9][0-9]$", tail): return "rows 01 to 16"
    def model(s, text):
        """the word, the board, the message and the count that should be drawn"""
        word, gap, rest = text.lstrip(" ").partition(" ")
        if not word: return ("", "." * s.N, "any word works", "")
        start, f = s.fields[number(word)]; dug, flags, typed, at = {start}, set(), False, 0; rest = rest.replace(" ", "").lower()
        for m in s.square.finditer(rest):
            p = (int(m[3]) - 1) * s.W + s.cols.index(m[2]); at = m.end()
            if m[1]: flags ^= {p}
            elif p not in flags: typed = True; dug.add(p)
        # a dig before the flag counts too: flags only stop digs that come after them
        dug = s.flood(f, dug); flags -= dug; boom = any(f[p] == "*" for p in dug); won = not boom and all(p in dug or f[p] == "*" for p in range(s.N))
        if won: flags |= {p for p in range(s.N) if f[p] == "*"}
        b = "".join(("B" if f[p] == "*" else f[p]) if p in dug else ("F" if f[p] == "*" or not boom else "W") if p in flags else "*" if boom and f[p] == "*" else "." for p in range(s.N))
        says = "space to start" if not gap else "boom!" if boom else "all clear!" if won else s.ending(rest[at:]) or ("keep digging" if typed else "type a square")
        word = word if len(word) < 15 else word[:14] + "\u2026"
        return ("[%s]" % word if gap else word, b, says, "%d/%d" % (min(s.most, b.count("F")), s.mines))
    def shape(s, text):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); t = time.perf_counter(); hb.shape(s.font, b); ms = 1000 * (time.perf_counter() - t)
        word, g, state, count, junk, asked, edges, icon = "", ["?"] * s.N, [" "] * 16, [" "] * 5, [], "", [], None
        for i in b.glyph_infos:
            k = KEY[i.codepoint]
            if k[0] in ("LABEL", "PILL"): word += k[1]
            elif k[0] in ("START", "END"): word += "[]"[k[0] == "END"]      # a chosen word is drawn as a tag
            elif k[0] == "Z" and k[1] == s.W: g[k[3]] = {"covered": ".", "flag": "F", "mine": "*", "boom": "B", "wrong": "W"}.get(k[2], str(k[2]))
            elif k[0] == "SAY": state[k[1]] = k[2]
            elif k[0] == "TALLY": count[4 - k[1]] = k[2]
            elif k[0] == "ICON": icon = k[1]
            elif k[0] == "PROMPT": asked += k[1]
            elif k[0] == "EDGES" and k[1] == s.W: edges.append(k[2])
            elif k[0] != "INDENT": junk.append(k)
        state, count = "".join(state).rstrip(), "".join(count).strip()
        if asked != ("type a word" if state == "any word works" else ""): junk.append("prompt")
        if edges != list(range(2 * s.W)) or icon != (len(count) or None): junk.append("edges or flag")
        return (word, "".join(g), state, count), junk, ms
    def fair(s, i):
        """are the numbers right, and can the field be solved without a guess? (a second solver, separate from make_fields.cpp)"""
        start, f = s.fields[i]; mines = {p for p in range(s.N) if f[p] == "*"}
        if len(mines) != s.mines or f[start] != "0" or any(f[p] != str(len(mines & set(s.around[p]))) for p in range(s.N) if p not in mines): return False
        dug, known = s.flood(f, [start]), set()
        def pairs(facts):
            by = collections.defaultdict(set)
            for x in facts:
                for q in x[0]: by[q].add(x)
            return ((x, y) for x in facts for y in set().union(*(by[q] for q in x[0])) if x is not y)
        while True:
            facts = {(frozenset(q for q in s.around[p] if q not in dug and q not in known), int(f[p]) - len(known & set(s.around[p]))) for p in dug}
            facts = {x for x in facts if x[0]}; facts |= {(a - b, m - n) for (a, m), (b, n) in pairs(facts) if b < a}
            safe = {q for a, n in facts if n == 0 for q in a}; sure = {q for a, n in facts if n == len(a) for q in a}
            for (a, m), (b, n) in pairs(facts):
                if m - n == len(a - b) > 0: safe |= b - a; sure |= a - b
            if safe & mines or sure - mines: return False
            if not safe - dug and not sure - known: return len(dug) == s.N - s.mines
            dug = s.flood(f, dug | safe); known |= sure
    def sweeps_needed(s, i):
        """the most sweeps any patch in this field needs, from any square in it"""
        f = s.fields[i][1]; worst = 0
        for q in (q for q in range(s.N) if f[q] == "0"):
            want = sorted(s.flood(f, [q])); by = [(p, [r for r in s.around[p] if f[r] == "0"]) for p in want]; now, n = {q}, 0
            while len(now) < len(want):
                n += 1
                for p, near in reversed(by):
                    if any(r > p and r in now for r in near): now.add(p)
                for p, near in by:
                    if any(r < p and r in now for r in near): now.add(p)
            worst = max(worst, n)
        return worst

GAMES = {"easy": Game("easy", 9, 10, 20, 4, "fields.txt", r"([x!]?)([a-i])([1-9])"), "normal": Game("normal", 16, 40, 50, 5, "fields16.txt", r"([x!]?)([a-p])(0[1-9]|1[0-6])")}
ENDS = {"easy": ("", "", "", " ", "x", "d", "xg", "!b", "7", "zz", "q e", "x x", "dd4"), "normal": ("", "", "", " ", "x", "d", "xg", "!b", "7", "zz", "q e", "x x", "dd4", "d0", "xk1", "d4", "!p9", "d17", "xa00", "d99", "d123", "d1 2", "a990")}
def job(a):
    name, seed = a; s = GAMES[name]; R = random.Random(seed); seen = collections.Counter(); bad = []; slow = []
    for _ in range(N // JOBS):
        word = "".join(R.choice("abcdefghijklmnopqrstuvwxyz" * 3 + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.,'-") for _ in range(R.choice((1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 20))))
        start, f = s.fields[number(word)]; safe = [p for p in range(s.N) if f[p] != "*"]; mines = [p for p in range(s.N) if f[p] == "*"]; R.shuffle(safe)
        style = R.random(); moves = [s.label(p) for p in safe[:R.choice((0, 1, 3, 10, s.N, s.N))]] + [R.choice("x!X") + s.label(p) for p in mines if R.random() < .5] + [R.choice(("x", "")) + s.label(R.randrange(s.N)) for _ in range(R.choice((0, 0, 0, 2, 5, 40)) if style < .5 else 0)]
        if style > .1: R.shuffle(moves)
        text = " " * (R.random() < .05) + word + (" " + R.choice(("", " ", "  ")).join(moves) + R.choice(ENDS[name]) if R.random() < .95 else "")
        if R.random() < .01: text = " " * R.randrange(1, 9)
        if R.random() < .2: text = text[:R.randrange(1, len(text) + 1)]
        got, junk, ms = s.shape(text); want = s.model(text); slow.append((len(text), ms)); seen[re.sub(r"[a-p]\d?\d?\u2026$|[a-p]\d\d$", "", want[2]).strip()] += 1
        if got != want or junk: bad.append((text, got, want, junk[:3]))
    return seen, bad, slow
def field(a): s = GAMES[a[0]]; return s.fair(a[1]), s.sweeps_needed(a[1])
JOBS = min(10, os.cpu_count() or 1, N)
if __name__ == "__main__":
    failed = False
    with cf.ProcessPoolExecutor(JOBS, mp.get_context("spawn")) as pool:
        for name in sys.argv[3:] or GAMES:
            s = GAMES[name]; out = list(pool.map(job, [(name, i) for i in range(JOBS)])); looked = list(pool.map(field, [(name, i) for i in range(LEVELS)], chunksize=20))
            tot = collections.Counter(); bad = []; slow = []
            for x, b, m in out: tot += x; bad += b; slow += m
            print(name.upper())
            for x in sorted(bad, key=lambda x: len(x[0]))[:4]: print(repr(x[0]), "\n font", x[1], "\n want", x[2], x[3])
            print("texts", sum(tot.values()), dict(tot), "mismatched", len(bad)); slow.sort(); k = len(slow) // 10
            print("ms: short texts %.1f, long texts %.1f (about %d characters), worst %.1f" % (sum(m for _, m in slow[:k]) / k, sum(m for _, m in slow[-k:]) / k, slow[-k // 2][0], max(m for _, m in slow)))
            unfair = sum(not a for a, _ in looked); worst = max(b for _, b in looked)
            print("fields with a wrong number or a guess", unfair, "of", LEVELS, "| sweeps needed at most", worst, "of", s.sweeps); failed |= bool(bad) or unfair > 0 or worst > s.sweeps
    sys.exit(failed)
