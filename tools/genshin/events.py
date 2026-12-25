"""Writes genshin/events.json from paimon.moe's event timeline
(https://github.com/MadeBaruna/paimon-moe, MIT licence, Copyright (c) 2021 Made Baruna).

The timeline is a JavaScript file; it is read as text (never run): each event is a flat
object literal with string fields. Times are kept as written there: server time when
"server_time" is true (each region's own clock), otherwise UTC+8.

Each event's picture is saved once into genshin/icons/ as a PNG of at most 320x180, whole (never
cropped), named Event_<12 hex digits of the picture's file name>. The app downloads it
like any other icon. Needs Pillow.
"""
import hashlib
import io
import os
import urllib.parse
import json
import re
import sys
import urllib.request
import pathlib

SRC = "https://raw.githubusercontent.com/MadeBaruna/paimon-moe/main/src/data/timeline.js"
GAME = pathlib.Path(__file__).resolve().parents[2] / "genshin"
OUT = str(GAME / "events.json")
STR = r"""'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"|`((?:[^`\\]|\\.)*)`"""
IMG_BASE = "https://raw.githubusercontent.com/MadeBaruna/paimon-moe/main/static/images/events/"
ICONS = str(GAME / "icons")
THUMB = (320, 180)
TIME = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


def field(obj: str, key: str):
    m = re.search(r"(?:^|[\s,{])" + key + r"\s*:\s*(?:" + STR + r")", obj)
    if not m:
        return None
    raw = next(g for g in m.groups() if g is not None)
    return re.sub(r"\\(.)", r"\1", raw)


def picture(image: str):
    """Saves the event's picture as icons/Event_<hash>.png once; returns its icon name."""
    if not image or "/" in image or image.startswith("."):
        return None
    name = "Event_" + hashlib.sha1(image.encode("utf-8")).hexdigest()[:12]
    path = os.path.join(ICONS, name + ".png")
    if os.path.exists(path):
        return name
    try:
        from PIL import Image
        with urllib.request.urlopen(IMG_BASE + urllib.parse.quote(image), timeout=60) as r:
            im = Image.open(io.BytesIO(r.read()))
            im.load()
        im = im.convert("RGB")
        im.thumbnail(THUMB, Image.LANCZOS)
        os.makedirs(ICONS, exist_ok=True)
        im.save(path, "PNG")
        print(f"{path}: {im.size[0]}x{im.size[1]} from {image}")
        return name
    except Exception as e:  # a missing picture never stops the event list
        print(f"No picture for {image}: {e}", file=sys.stderr)
        return None


def main() -> int:
    with urllib.request.urlopen(SRC, timeout=60) as r:
        text = r.read().decode("utf-8")
    events, seen = [], set()
    # Flat objects only: from "{" to the next "}" with no "{" between.
    for m in re.finditer(r"\{([^{}]*)\}", text):
        obj = m.group(1)
        name, start, end = field(obj, "name"), field(obj, "start"), field(obj, "end")
        if not name or not start or not end or not TIME.match(start) or not TIME.match(end):
            continue
        if (name, start) in seen:
            continue
        seen.add((name, start))
        e = {"id": hashlib.sha1(f"{name}|{start}".encode("utf-8")).hexdigest()[:12], "name": name, "start": start, "end": end,
             "server_time": re.search(r"timezoneDependent\s*:\s*true", obj) is not None}
        url = field(obj, "url")
        if url and url.startswith("https://"):
            e["url"] = url
        icon = picture(field(obj, "image"))
        if icon:
            e["icon"] = icon
        events.append(e)
    if len(events) < 10:
        print(f"Only {len(events)} events found: the timeline's format may have changed.", file=sys.stderr)
        return 1
    events.sort(key=lambda e: (e["start"], e["name"]))
    out = json.dumps({"schema": 1,
                      "source": "paimon.moe event timeline (MIT licence, Copyright (c) 2021 Made Baruna)",
                      "source_url": SRC, "events": events}, indent=2, ensure_ascii=False) + "\n"
    try:
        old = open(OUT, encoding="utf-8").read()
    except FileNotFoundError:
        old = ""
    if old != out:
        open(OUT, "w", encoding="utf-8").write(out)
        print(f"{OUT}: {len(events)} events")
    else:
        print("No change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
