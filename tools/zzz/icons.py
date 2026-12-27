#!/usr/bin/env python3
"""Downloads the pictures zzz/gamedata.json names and zzz/icons/ doesn't have yet.

Portraits and W-Engines come from Enka.Network, the rest from the Zenless Zone Zero Wiki's public API,
50 names at a time. They're kept as they are, except that boss materials move in the game, so the wiki may have
animated GIFs of them (2 MB each); only the first frame is kept. Needs Pillow. A picture nobody has yet is tried again next time.
"""
import io
import json
import pathlib
import time
import urllib.parse
import urllib.request

from PIL import Image

API = "https://zenless-zone-zero.fandom.com/api.php"
ENKA = "https://enka.network/ui/zzz/"
GAME = pathlib.Path(__file__).resolve().parents[2] / "zzz"
OUT = GAME / "icons"
PNG, GIF = b"\x89PNG", b"GIF8"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "planner-data"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def still(body):
    """A PNG as it is, or an animation's first frame."""
    if body.startswith(PNG):
        return body
    out = io.BytesIO()
    Image.open(io.BytesIO(body)).convert("RGBA").save(out, "PNG", optimize=True)
    return out.getvalue()


def wiki_urls(titles):
    urls = {}
    for i in range(0, len(titles), 50):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url", "titles": "|".join(titles[i:i + 50])})
        for page in json.loads(get(f"{API}?{q}"))["query"]["pages"].values():
            if "imageinfo" in page:
                urls[page["title"]] = page["imageinfo"][0]["url"]
        time.sleep(1)
    return urls


def main():
    data = json.loads((GAME / "gamedata.json").read_text("utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    new = lambda things: [t for t in things if t["icon"] and not (OUT / f"{t['icon']}.png").exists()]
    want = [(t, ENKA + t["icon"] + ".png") for t in new(data["characters"] + data["weapons"])]
    # File names can't hold a colon: "Higher Dimensional Data: X" is "Item Higher Dimensional Data X.png".
    pages = [(t, f"File:Item {t['name'].replace(':', '')}.png") for t in new(data["materials"])]
    pages += [(t, f"File:Drive Disc {t['name']} Icon.png") for t in new(data["gear_sets"])]
    pages += [(t, f"File:Bangboo {t['name']} Icon.png") for t in new(data["bangboo"])]
    try:
        urls = wiki_urls([p for _, p in pages]) if pages else {}
    except OSError as e:
        print(f"the wiki didn't answer: {e}")
        urls = {}
    # Without format=original the wiki's image host may send WebP.
    want += [(t, urls[p] + ("&" if "?" in urls[p] else "?") + "format=original" if p in urls else None) for t, p in pages]
    saved = 0
    for t, url in want:
        try:
            body = get(url) if url else b""
            if not body.startswith((PNG, GIF)):
                raise ValueError("no picture")
            (OUT / f"{t['icon']}.png").write_bytes(still(body))
            saved += 1
        except (OSError, ValueError) as e:
            print(f"{t['icon']} {t['name']}: {e}")
        time.sleep(0.2)
    print(f"{saved} saved, {len(want) - saved} missing")


if __name__ == "__main__":
    main()
