#!/usr/bin/env python3
"""Writes zzz/events.json from the event pages of the Zenless Zone Zero Wiki, read through its public API.

The picture of an event that isn't over is saved once in zzz/icons/, as it is, as Event_<12 hex digits of the SHA-1 of its
file name>.png. One the wiki doesn't have yet is tried again next time.
"""
import hashlib
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

WIKI = "https://zenless-zone-zero.fandom.com"
QUERY = {"action": "query", "generator": "categorymembers", "gcmtitle": "Category:Events", "gcmlimit": 50, "gcmsort": "timestamp",
         "gcmdir": "desc", "prop": "revisions", "rvprop": "content", "rvslots": "main", "format": "json"}
GAME = pathlib.Path(__file__).resolve().parents[2] / "zzz"
OUT = GAME / "events.json"
ICONS = GAME / "icons"
PNG = b"\x89PNG"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "planner-data"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def moment(text, offset):
    """A time as written on the wiki, and whether it's the server's own. Times with an offset become UTC+8."""
    n = [int(x) for x in re.findall(r"\d+", text)][:6]
    if len(n) < 3:
        return None
    try:
        t = datetime(*n)
    except ValueError:
        return None
    m = re.match(r"^(?:GMT|UTC)([+-]\d+)$", offset or "")
    return (t + timedelta(hours=8 - int(m[1])) if m else t).strftime("%Y-%m-%d %H:%M:%S"), not m


def event(page):
    text = page["revisions"][0]["slots"]["main"]["*"]
    if "{{Event Infobox" not in text:
        return None
    info = {}
    for line in text.split("{{Event Infobox", 1)[1].splitlines():
        if line.startswith("}}"):
            break
        m = re.match(r"^\s*\|([^=]*)=(.*)$", line)
        if m and m[2].strip():
            info.setdefault(m[1].strip(), m[2].strip())
    title = page["title"]
    start = moment(info.get("time_start", ""), info.get("time_start_offset"))
    if not start:
        return None
    end = moment(info.get("time_end", ""), info.get("time_end_offset"))
    name = info.get("name", title)
    # Pages for one round of an event can end in its date.
    if "/" in title:
        name = name.removesuffix(title.rsplit("/", 1)[1]).strip() or title
    out = {"id": title, "name": name, "start": start[0], "end": end[0] if end else None, "server_time": start[1]}
    # Rarely one end of an event is in server time and the other isn't.
    if end and end[1] != start[1]:
        out["end_server_time"] = end[1]
    out["kind"] = info.get("type", "")
    out["group"] = info.get("group", "")
    out["url"] = f"{WIKI}/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe="/:")
    if info.get("image"):
        # The wiki's file names can't hold a colon, but its pages sometimes write one.
        out["image"] = info["image"].replace(":", "").replace("_", " ")
    return out


def pictures(events):
    """Saves the pictures that are new, and puts `icon` on each event whose picture is there."""
    path = lambda image: ICONS / f"Event_{hashlib.sha1(image.encode()).hexdigest()[:12]}.png"
    # Dates are UTC+8 or a server's own time, up to 13 hours behind that. Two months is how long apps list one without an end.
    over = lambda days: (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    current = [e for e in events if (e["end"] > over(1) if e["end"] else e["start"] > over(61))]
    new = sorted({e["image"] for e in current if "image" in e and not path(e["image"]).exists()})
    urls = {}
    for i in range(0, len(new), 50):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url", "titles": "|".join("File:" + n for n in new[i:i + 50])})
        for page in json.loads(get(f"{WIKI}/api.php?{q}"))["query"]["pages"].values():
            if "imageinfo" in page:
                urls[page["title"].removeprefix("File:")] = page["imageinfo"][0]["url"]
    for image in new:
        try:
            if image not in urls:
                raise ValueError("not on the wiki")
            # Without format=original the wiki's image host may send WebP.
            body = get(urls[image] + ("&" if "?" in urls[image] else "?") + "format=original")
            if not body.startswith(PNG):
                raise ValueError("not a PNG")
            path(image).write_bytes(body)
        except (OSError, ValueError) as e:
            print(f"no picture {image}: {e}")
        time.sleep(0.2)
    for e in events:
        image = e.pop("image", None)
        if image and path(image).exists():
            e["icon"] = path(image).stem


def main():
    pages = json.loads(get(f"{WIKI}/api.php?{urllib.parse.urlencode(QUERY)}"))["query"]["pages"].values()
    events = sorted(filter(None, map(event, pages)), key=lambda e: (e["start"], e["id"]))
    if len(events) < 5:
        print(f"only {len(events)} events: the wiki's pages may have changed", file=sys.stderr)
        return 1
    try:
        pictures(events)
    except (OSError, KeyError, ValueError) as e:  # the dates matter more
        print(f"pictures not checked: {e}")
        for x in events:
            x.pop("image", None)
    text = json.dumps({"schema": 1, "game": "zzz", "source": "Zenless Zone Zero Wiki (CC BY-SA)", "source_url": WIKI, "events": events}, indent=2, ensure_ascii=False) + "\n"
    if not OUT.exists() or OUT.read_text("utf-8") != text:
        OUT.write_text(text, "utf-8")
    print(f"{len(events)} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())
