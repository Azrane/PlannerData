#!/usr/bin/env python3
"""Downloads the pictures genshin/ names and genshin/icons/ doesn't have yet.

Every picture comes from the community game-asset hosts (tried in order, including yatta's
furniture/ and furnitureSuite/ folders for the blueprint lists). A few that the app
draws for itself (element and weapon-type badges, the other Traveler) aren't named in the data,
so they're listed here. A picture nobody has yet is tried again next time. Event pictures are
saved by events.py.
"""
import json
import pathlib
import time
import urllib.request

GAME = pathlib.Path(__file__).resolve().parents[2] / "genshin"
OUT = GAME / "icons"
# yatta keeps furnishing, set and achievement pictures in subfolders of assets/UI/.
HOSTS = ["https://gi.yatta.moe/assets/UI/{}.png", "https://gi.yatta.moe/assets/UI/furniture/{}.png",
         "https://gi.yatta.moe/assets/UI/furnitureSuite/{}.png", "https://enka.network/ui/{}.png"]
PNG = b"\x89PNG\r\n\x1a\n"
# Shown by the app without being in the data (see GameData::icon_names in GC-Rust).
APP = ["UI_AvatarIcon_PlayerBoy", "UI_Icon_DailyCommission", "UI_ItemIcon_106", "UI_ItemIcon_107012", "UI_ItemIcon_201", "UI_ItemIcon_210", "UI_ItemIcon_211", "UI_ItemIcon_BGM_Common"] + \
      [f"UI_Buff_Element_{e}" for e in ("Electric", "Fire", "Grass", "Ice", "Rock", "Water", "Wind")] + \
      [f"UI_GachaTypeIcon_{w}" for w in ("Bow", "Catalyst", "Claymore", "Pole", "Sword")]


def named(value):
    """Every `icon` and `icons` entry anywhere in a file."""
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "icon" and isinstance(v, str):
                yield v
            elif k == "icons" and isinstance(v, list):
                yield from (i for i in v if isinstance(i, str))
            else:
                yield from named(v)
    elif isinstance(value, list):
        for v in value:
            yield from named(v)


def fetch(name):
    # Furnishing and set pictures are named UI_Homeworld_*: try their folders first.
    hosts = sorted(HOSTS, key=lambda h: "/furniture" not in h) if name.startswith("UI_Homeworld") else HOSTS
    for host in hosts:
        try:
            req = urllib.request.Request(host.format(name), headers={"User-Agent": "planner-data"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
            if body.startswith(PNG):
                return body
        except OSError:
            pass  # not there: try the next host
    return None


def main():
    names = set(APP)
    for f in ("gamedata", "lists"):
        names |= set(named(json.loads((GAME / f"{f}.json").read_text("utf-8"))))
    names.discard("")
    OUT.mkdir(parents=True, exist_ok=True)
    todo = sorted(n for n in names if not (OUT / f"{n}.png").exists())
    missing = []
    for n in todo:
        body = fetch(n)
        if body:
            (OUT / f"{n}.png").write_bytes(body)
        else:
            missing.append(n)
        time.sleep(0.05)
    print(f"{len(todo) - len(missing)} saved, {len(missing)} missing" + (f": {', '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
