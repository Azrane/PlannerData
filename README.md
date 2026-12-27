# PlannerData

Game data, pictures, events and releases for the planner apps. Each game has its own folder, and every
folder is laid out the same way.

| Folder | Game | App |
| --- | --- | --- |
| `genshin/` | Genshin Impact | Genshin Planner |
| `zzz/` | Zenless Zone Zero | Zenless Planner |

## A game's folder

| File | Contents | Changed by |
| --- | --- | --- |
| `manifest.json` | Versions, sizes and checksums of the two data files. Apps read this first | `tools/check.py --write` |
| `gamedata.json` | What upgrades cost: materials, recipes, characters, weapons, stages | The game's data tool, once a patch |
| `lists.json` | Checklists, such as achievements | The game's data tool, once a patch |
| `events.json` | Event dates | The Update action, every 6 hours |
| `app.json` | The newest release of the app. Missing until there is one | A release |
| `icons/` | Every picture the data names, as `<icon>.png` | The Update action |

## Rules every game follows

- **Header:** `gamedata.json` and `lists.json` start with `schema`, `game`, `game_version`, `source_commit` and
  `built` (Unix seconds). `schema` goes up only when older apps can't read the file any more. Adding a
  field doesn't change it.
- **Names:** the same idea has the same name in every game: `materials`, `recipes`, `characters`, `weapons`, `gear_sets`,
  `stages`, `character_exp`, `weapon_exp`, `gear_exp`. What only one game has keeps the game's name, such as `bangboo`.
- **Things** have a stable `id` from the game, a `name`, an `icon` and a `rarity` from 1 to 5.
- **Icons:** `icon` is always the name of a file in `icons/`, without `.png`. Letters, digits and underscores only.
- **Costs** are lists of `[material id, amount]`. Money is a material too.
- **Recipes** are `result`, `input`, `count` and `fee`.
- **EXP** lists hold what each next level takes, lowest level first.
- **Lists** have a `key`, a `title` and `groups` of `items`, each with an `id`, a `name`, and maybe `desc`, `reward` and `version` (the game version it came with).
- **Events** have an `id`, a `name`, a `start` and an `end` (or null) as `YYYY-MM-DD HH:MM:SS`. With `server_time` that's
  the clock of each server; without, it's UTC+8. `end_server_time` is there when
  the end differs from the start in that. `kind`, `group`, `url` and `icon` are optional.
- **Pictures are kept as they come**, never shrunk. An app scales them itself.
- **Pictures in one file:** every game version has a release `<game>-pictures-<version>` with `pictures.zip`, which has
  everything in `icons/` except event pictures (`Event_*`). Apps get it when many pictures are missing, and
  single files otherwise. The Update action makes it, and replaces it when a picture is added or changed.
- **Releases** of the apps are tagged `<game>-v<version>`.

`tools/check.py` checks these rules, and runs on every push.

## Updating a game after a patch

1. Build `gamedata.json` and `lists.json` with the app's data tool and copy them here.
2. Run `python3 tools/check.py --write`, commit and push. The Update action adds new pictures.

## Adding a game

Make its folder with the two data files, add `tools/<game>/events.py` and `tools/<game>/icons.py`, and add it to the table above.

## Sources

- Genshin Impact: [AnimeGameData](https://github.com/DimbreathBot/AnimeGameData), pictures from [Project Amber](https://gi.yatta.moe/)
  and [Enka.Network](https://enka.network/), some from the [Genshin Impact Wiki](https://genshin-impact.fandom.com/) (CC BY-SA),
  and event dates and pictures from [paimon.moe](https://github.com/MadeBaruna/paimon-moe)'s timeline (MIT, Copyright (c) 2021 Made Baruna).
- Zenless Zone Zero: [ZenlessData](https://git.mero.moe/dimbreath/ZenlessData), [Enka.Network](https://enka.network/) for portraits,
  and the [Zenless Zone Zero Wiki](https://zenless-zone-zero.fandom.com/) (CC BY-SA) for event dates and pictures, and other pictures.
  Until the wiki has them, 110012 and 110517 are crops of [Game8](https://game8.co/games/Zenless-Zone-Zero)'s pictures.
  Delete the two files once it does, and the Update action gets the wiki's.

The games and their content belong to HoYoverse. This project isn't affiliated with them.
