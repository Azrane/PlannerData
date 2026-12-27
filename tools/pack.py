#!/usr/bin/env python3
"""Puts each game's pictures in one file, so that an app's first start is one download instead of thousands.

    python3 tools/pack.py <folder>             write <folder>/<game>-pictures-<version>/pictures.zip
    python3 tools/pack.py <folder> --publish   and put new or changed ones on a release here

Event pictures come and go, so they're left out. The same pictures always make the same file.
"""
import hashlib
import json
import pathlib
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def pack(folder, out):
    version = json.loads((folder / "gamedata.json").read_text("utf-8"))["game_version"]
    path = out / f"{folder.name}-pictures-{version}" / "pictures.zip"
    path.parent.mkdir(parents=True, exist_ok=True)
    # PNGs are compressed already.
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for p in sorted((folder / "icons").glob("*.png")):
            if not p.name.startswith("Event_"):
                z.writestr(zipfile.ZipInfo(p.name), p.read_bytes())
    return path


def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True)


def publish(path):
    tag = path.parent.name
    digest = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
    there = gh("release", "view", tag, "--json", "assets")
    if there.returncode == 0:
        if any(a["name"] == path.name and a.get("digest") == digest for a in json.loads(there.stdout)["assets"]):
            return "already there"
        done = gh("release", "upload", tag, str(path), "--clobber")
    elif "not found" in there.stderr:
        game, version = tag.split("-pictures-")
        done = gh("release", "create", tag, str(path), "--latest=false", "--title", f"{game} pictures {version}",
                  "--notes", "Every picture of this game version in one file, for the app's first start. The app downloads it by itself.")
    else:
        done = there
    if done.returncode:
        raise SystemExit(f"{tag}: {done.stderr.strip()}")
    return "published"


def main():
    out = pathlib.Path(sys.argv[1])
    for folder in sorted(p.parent for p in ROOT.glob("*/gamedata.json")):
        path = pack(folder, out)
        print(f"{path.parent.name}: {path.stat().st_size / 1e6:.1f} MB", publish(path) if "--publish" in sys.argv else "")


if __name__ == "__main__":
    main()
