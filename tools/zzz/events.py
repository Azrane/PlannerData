#!/usr/bin/env python3
"""Writes zzz/events.json from the event pages of the Zenless Zone Zero Wiki, read through its public API."""
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

WIKI = "https://zenless-zone-zero.fandom.com"
QUERY = {"action": "query", "generator": "categorymembers", "gcmtitle": "Category:Events", "gcmlimit": 50, "gcmsort": "timestamp",
         "gcmdir": "desc", "prop": "revisions", "rvprop": "content", "rvslots": "main", "format": "json"}
OUT = pathlib.Path(__file__).resolve().parents[2] / "zzz" / "events.json"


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
    return out


def main():
    req = urllib.request.Request(f"{WIKI}/api.php?{urllib.parse.urlencode(QUERY)}", headers={"User-Agent": "planner-data"})
    with urllib.request.urlopen(req, timeout=60) as r:
        pages = json.loads(r.read())["query"]["pages"].values()
    events = sorted(filter(None, map(event, pages)), key=lambda e: (e["start"], e["id"]))
    if len(events) < 5:
        print(f"only {len(events)} events: the wiki's pages may have changed", file=sys.stderr)
        return 1
    text = json.dumps({"schema": 1, "game": "zzz", "source": "Zenless Zone Zero Wiki (CC BY-SA)", "source_url": WIKI, "events": events}, indent=2, ensure_ascii=False) + "\n"
    if not OUT.exists() or OUT.read_text("utf-8") != text:
        OUT.write_text(text, "utf-8")
    print(f"{len(events)} events")
    return 0


if __name__ == "__main__":
    sys.exit(main())
