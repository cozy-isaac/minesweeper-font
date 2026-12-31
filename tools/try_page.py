"""Open the local site in Chrome, type into both games and save screenshots to shots/.
usage: python3 tools/try_page.py index.html "garden d3xa1" "garden d12xa01"
setup: pip install playwright && playwright install chromium"""
import os, sys
from playwright.sync_api import sync_playwright
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
page, easy, normal = (sys.argv[1:] + ["index.html", "garden d3xa1", "garden d12xa01"][len(sys.argv) - 1:])[:3]
os.makedirs(root + "/shots", exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME"))
    for name, w, h, scheme in (("desktop", 1100, 800, "light"), ("phone-dark", 390, 780, "dark")):
        t = b.new_page(viewport={"width": w, "height": h}, color_scheme=scheme)
        t.goto("file://" + os.path.abspath(root + "/docs/" + page)); t.evaluate("document.fonts.ready"); t.wait_for_timeout(500)
        t.screenshot(path="%s/shots/%s-before.png" % (root, name))
        for level, box, keys in (("easy", "#game", easy), ("normal", "#game2", normal)):
            t.locator("#" + level).check(); t.locator(box).focus(); t.keyboard.press("Control+End"); t.keyboard.type(keys); t.wait_for_timeout(500)
            assert t.evaluate("document.documentElement.scrollWidth <= innerWidth"), "page scrolls sideways"
            t.screenshot(path="%s/shots/%s-%s.png" % (root, name, level), full_page=True)
print("saved four pictures in shots/")
