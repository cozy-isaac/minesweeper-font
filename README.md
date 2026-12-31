# Minesweeper.ttf

A font that turns any word into a game of Minesweeper. Type a word, press space, then type squares to dig. It does this with ordinary OpenType rules (GSUB). The demo page has no JavaScript.

**[Play it in your browser](https://cozy-isaac.github.io/minesweeper-font/)**

[![A minefield drawn by the font from the word minefield, partly open, with numbers and red flags](docs/preview.png)](https://cozy-isaac.github.io/minesweeper-font/)

## How to play
| Type | To |
|---|---|
| any word, then a space | pick a minefield; the same word always gives the same one |
| `d3` | dig at d3 |
| `xd3` or `!d3` | plant a flag, or take it away |

There are two boards: Easy is 9 by 9 with 10 mines, and Normal is 16 by 16 with 40. On Normal, row numbers have two digits: `d03`, `xd12`. Open every safe square to win. Each board has 1,716 fields, and none of them needs a guess. A flag stops you digging there. Spaces between moves are fine, and capitals count as small letters.

## Use it
Set a text box in the font with `white-space: pre`. It needs no OpenType features turned on. The font's `SIZE` axis picks the board: 9 is Easy, which is what you get if you leave it alone, and `font-variation-settings: "SIZE" 16` is Normal. The two boards take up the same space. The same word gives a different field on each. Each line of text is its own game.

## Build it
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
make PY=$PWD/.venv/bin/python
make test PY=$PWD/.venv/bin/python    # 40,000 random texts on each board against a separate Python version
make serve                              # the page, on port 8000
```

`make fields` makes new minefields for both boards with `font/solver/make_fields.cpp`. It keeps only those that can be solved by logic and that take some thought.

<!--more-->
## More fonts like this
- [ConnectFour.ttf](https://cozy-isaac.github.io/connect-four-font/): plays Connect Four
- [Garden.ttf](https://cozy-isaac.github.io/garden-font/): turns writing into a garden
- [Othello.ttf](https://cozy-isaac.github.io/othello-font/): plays Othello
- [Life.ttf](https://cozy-isaac.github.io/life-font/): brings your words to life
- [Chess.ttf](https://cozy-isaac.github.io/chess-font/): plays chess, as well as you like
- [Broadside.ttf](https://cozy-isaac.github.io/broadside-font/): sinks battleships
<!--/more-->

## License and credits
The code is under the [MIT License](LICENSE). The fonts it builds on keep their own licenses. The letters come from DejaVu Sans Mono; see `third_party/dejavu/LICENSE.txt`. The page's text is set in Rubik, under the SIL Open Font License; see `docs/Rubik-OFL.txt`.
