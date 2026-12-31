# Minesweeper in a font

A font that turns a word into a minefield through OpenType GSUB rules, plus the demo page in `docs/`. See README.md for the commands. This folder is its own git repo and must work without anything outside it.

## Layout
- `font/mines.py`: the rules. `font/build.py`: drawings, colors, saving. `font/otlib.py`: the assembler, copied from Othello.
- `font/fields.txt` (9 by 9) and `font/fields16.txt` (16 by 16): 1,716 fields each. Each line is the square that starts open, then the field row by row. `font/solver/make_fields.cpp` makes it.
- `font/mines.py` describes a board with the class `Board`. `EASY` and `NORMAL` each write their own list of steps.
- `font/check.py`: a separate Python version of the game, compared with the font on random texts. It also checks every field with a second solver.
- `docs/`: static site. `Minesweeper.woff2` there is a build output that is kept on purpose. `preview.png` (1200×630) is the link preview and README picture: `minefield g1h1i1g3d4e4e5f5g5d6e7xg2xc4xf4xg4xd5xg6` drawn with the font. Its address in the page's `og:image` tag must be a full URL.

## Rules for changes
- "How this works" on the page gives exact figures (steps, rules, symbols, file size). Check them again after changing the rules. The `cat f5xe1` example there is a real trace.
- Keep the demo page free of JavaScript.
- After changing `mines.py`, change `check.py` to match and run `make test`. There is no acceptable mismatch rate.
- Running `make fields` after changing the generator, or changing `number()`, gives every word a different field. Then the examples on the page, the preview and the "New to Minesweeper?" lesson need new moves. The lesson's orange circles are placed by column and row in the page's CSS.
- `make` runs `tools/stamp.py`, which puts the font's fingerprint in its address on the page. Copy the font into `docs/` with `make`, not by hand.
- Each board has its own text box, because the same word is a different game on the other board.
- The text box starts empty, with one space as its placeholder (a text of only spaces draws the covered board that asks for a word), and ignores clicks so that the cursor stays at the end.
- Before finishing a change, type into the real page in Chrome (`tools/try_page.py`).

## How the rules work
- There are no turns. The whole text is read at once, so a long game costs about the same as a short one.
- The first space splits the word from the moves. `d3` becomes one glyph (`DIG`) and `xd3` another (`RAISE`).
- The word's letters add up from last to first as remainders of 11, 12 and 13, which together give 1,716 numbers. One type 2 rule turns that number into the whole field, with the numbers already in it.
- Every square's glyph knows its position and what is under it. For each square, one group of lookups sees only that square and its moves: a second flag cancels the first, and a flag stops a dig.
- Empty patches open in sweeps, right to left and then left to right. The worst easy field needs 3 and that board has 4; the worst normal field needs all 5 it has. `check.py` tries every empty square in every field and prints this.
- The `SIZE` axis (9 to 16) picks the list of steps. `write_tables(switch=...)` in `otlib.py` puts the first list in `calt`, and a FeatureVariations record swaps in the second when the axis is past its middle, 12.5. This works in Chrome, Chromium 108 and Firefox.
- The normal board needs two digits, because `d1` could be the start of `d12`. Half a move, `d4` and `d17` each get an answer in the status line (`HALF`).
- Both boards are drawn in the same space: normal's pieces are scaled by 9/16.
- `ligature()` lists longer sequences first. A shorter one listed first would always win.
- After that: explosion, win, showing the mines, and counting the flags from right to left, up to 20 on easy and 50 on normal.
- A filter can only skip working glyphs, never plain characters. That is why the word's letters are `HELD` until the end. Once space is pressed they become `CH`, which is drawn as a tag, like in Broadside.
- The mines flagged for you after a win are `AUTO` until the pass is over. When they were ordinary flags, any flag set off the pass.

## Limits
- HarfBuzz rejects a table past 16,384 subtable visits. This font uses about 3,100. Glyphs are the tighter limit: about 49,900 of 65,535. Lookup headers must start within the first 65,536 bytes, and end at about 49,600 (`build.py` prints this).
- The last lookup touches every neighboring pair, which stops Chrome reusing old shaping while you type. Keep it last.
- Every piece of the board is drawn small, near the origin, and GPOS (the `dist` feature) moves it into place. For each colored glyph, Firefox sets aside room for the font's largest drawing. When squares were drawn at their place on the board, that was a board's worth of memory for each of the 81, over 3 GB at a phone's sharpness, and the page crashed in Firefox on Android. `build.py` stops if a drawing gets too large. Understating the font's declared box instead makes Firefox cut the board off.
- When testing memory, cap it (`systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=0 ...`), or a bad font can fill the whole computer.
- Words and labels are drawn as color layers. As plain glyphs, Chrome moved them a few pixels out of line.
- Firefox skips the rules for a text of one single space, unless that space is wide. That is why the plain space glyph is 4 em wide in `build.py`. The width never shows, because the first rule replaces every space.
- A font over any HarfBuzz limit fails silently, as plain letters.
