#!/usr/bin/env python3
"""Checks that every game's folder follows the rules in README.md.

    python3 tools/check.py           check
    python3 tools/check.py --write   write the manifests first
"""
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADER = ["schema", "game", "game_version", "source_commit", "built"]
THINGS = ["materials", "characters", "weapons", "gear_sets"]
ICON = re.compile(r"^[A-Za-z0-9_]{1,128}$")
TIME = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")


def load(path):
    return json.loads(path.read_text("utf-8"))


def manifest(folder):
    out = {"schema": 1, "game": folder.name, "game_version": load(folder / "gamedata.json")["game_version"], "files": {}}
    for name in ("gamedata", "lists"):
        body = (folder / f"{name}.json").read_bytes()
        head = json.loads(body)
        out["files"][name] = {"schema": head["schema"], "built": head["built"], "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
    return out


def icons(value):
    """Every `icon` anywhere in a file."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "icon":
                yield v
            else:
                yield from icons(v)
    elif isinstance(value, list):
        for v in value:
            yield from icons(v)


def check(folder):
    """Returns what's wrong, and the pictures that aren't there yet."""
    wrong = []
    data, lists = load(folder / "gamedata.json"), load(folder / "lists.json")
    for name, file in (("gamedata", data), ("lists", lists)):
        if list(file)[:len(HEADER)] != HEADER:
            wrong.append(f"{name}.json doesn't start with {', '.join(HEADER)}")
        if file.get("game") != folder.name:
            wrong.append(f"{name}.json is for {file.get('game')}")
    for key in THINGS:
        ids = [t["id"] for t in data[key]]
        if len(ids) != len(set(ids)):
            wrong.append(f"{key}: an id is there twice")
        for t in data[key]:
            if not t.get("name") or "icon" not in t or not 1 <= t.get("rarity", 0) <= 5:
                wrong.append(f"{key} {t['id']}: no name, icon or rarity")
    known = {m["id"] for m in data["materials"]}
    for r in data["recipes"]:
        if not {r["result"], r["input"]} <= known:
            wrong.append(f"recipe for {r['result']}: unknown material")
    for group in (g for l in lists["lists"] for g in l["groups"]):
        if any("id" not in i or not i.get("name") for i in group["items"]):
            wrong.append(f"list group {group['name']}: an item has no id or name")
    named = set(icons(data)) | set(icons(lists))
    if (folder / "events.json").exists():
        events = load(folder / "events.json")
        for e in events["events"]:
            if not e.get("id") or not e.get("name") or not TIME.match(e["start"]) or not (e["end"] is None or TIME.match(e["end"])) or "server_time" not in e:
                wrong.append(f"event {e.get('id')} is incomplete")
        named |= set(icons(events))
    named.discard("")
    wrong += [f"{n!r} can't be an icon's name" for n in named if not ICON.match(n)]
    for p in (folder / "icons").glob("*"):
        if p.suffix != ".png" or p.open("rb").read(4) != b"\x89PNG":
            wrong.append(f"icons/{p.name} isn't a PNG")
    if load(folder / "manifest.json") != manifest(folder):
        wrong.append("manifest.json doesn't match the data; run tools/check.py --write")
    return wrong, sorted(n for n in named if ICON.match(n) and not (folder / "icons" / f"{n}.png").exists())


def main():
    failed = False
    for folder in sorted(p.parent for p in ROOT.glob("*/gamedata.json")):
        if "--write" in sys.argv:
            (folder / "manifest.json").write_text(json.dumps(manifest(folder), indent=2) + "\n", "utf-8")
        wrong, missing = check(folder)
        print(f"{folder.name}: {load(folder / 'manifest.json')['game_version']}, {'; '.join(wrong) if wrong else 'fine'}")
        if missing:
            print(f"  pictures not found yet: {', '.join(missing)}")
        failed |= bool(wrong)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
