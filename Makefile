PY ?= python3
CXX ?= g++

all: font
font:                 ## build the font and copy it into the site
	cd font && $(PY) build.py Minesweeper && cp Minesweeper.woff2 ../docs/
	$(PY) tools/stamp.py
test: font            ## random games against a separate Python version, and a second look at every field
	cd font && $(PY) check.py Minesweeper.ttf 40000
fields:               ## make the minefields again (every word will get a different one)
	$(CXX) -std=c++17 -O2 font/solver/make_fields.cpp -o font/solver/make_fields
	cd font && solver/make_fields 1716 > fields.txt
	$(CXX) -std=c++17 -O2 -DSIZE=16 -DBOMBS=40 font/solver/make_fields.cpp -o font/solver/make_fields
	cd font && solver/make_fields 1716 > fields16.txt
serve:
	$(PY) -m http.server -d docs 8000
.PHONY: all font test fields serve
