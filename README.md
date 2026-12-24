# Atelier Marie: The Alchemist of Salburg — English translation (v1)

English patch for the original PlayStation release, *Marie no Atelier: Salburg no Renkinjutsushi* (SLPS-00856).

![demo](docs/demo.gif)

Trailer: https://youtu.be/JEGMvK8p8DU

## What is translated

- The whole script and all menu/system text (1,907 strings), with a new proportional font and word wrap. Honorifics are dropped.
- Graphics: speaker name plates, main menu, status labels, title ribbon, opening narration, item encyclopedia, synthesis-screen item names, and the five mini-games (rules pages, speech bubbles, letter tiles).
- The staff roll and the narration of all six endings.

Voices and songs stay in Japanese. Two hand-drawn sound effects in the crayon flashback are untouched.

## Applying the patch

You need your own dump of the game. The patch contains no game data that can be used without it.

1. Download `atelier-marie-en-v1.xdelta` from the [releases page](../../releases).
2. Apply it to **Track 1** of the disc image with [xdelta3](https://github.com/jmacd/xdelta) or Delta Patcher:

   ```
   xdelta3 -d -s "Marie no Atelier - Salburg no Renkinjutsushi (Japan) (Track 1).bin" atelier-marie-en-v1.xdelta marie_en.bin
   ```
3. Keep Track 2 (audio) as it is and point a cue sheet at both files.

| | SHA-1 |
|---|---|
| Track 1, original | `ed4fb37b591bee31631f2d13f0001206b4a79c37` |
| Track 1, patched | `d753e56c6b638163443fda95412aa10b7b5700e8` |

## Status

v1 is a first release. Play-tested so far: the intro, workshop menus, town, tavern, weapon shop, a gathering trip, and ending 1 with the staff roll. **Not yet play-tested:** battles, the synthesis screen, the Academy shop, tavern jobs, fairies, the mini-games in motion, endings 2–6, memory-card saves, and the mid and late game. Expect some clipped or oddly spaced text there; reports are welcome.

Staff-roll names are romanised from the kanji and some readings may be wrong.

## Screenshots

| | |
|---|---|
| ![](docs/01-opening.png) | ![](docs/02-title.png) |
| ![](docs/03-ingrid.png) | ![](docs/04-schia.png) |
| ![](docs/05-status.png) | ![](docs/06-town.png) |
| ![](docs/07-tavern.png) | ![](docs/08-gathering.png) |

## Building from source

These are the tools as they were used, not a one-command build. Run everything from the repository root with the disc image folder next to `tools/`.

- `tools/iso.py`, `tools/strdb.py`, `tools/mkchunks.py`: extract files and the string database from your disc.
- `tl/*.json`: the translation, keyed by string address. `tl/GLOSSARY.md` holds the terminology.
- `src/text.c` + `tools/mkfont.py` + `tools/mkblob.py`: the replacement text renderer (needs `python3 -m ziglang`).
- `tools/gfx.py`, `tools/ending.py`: redrawn textures and the ending executables.
- `tools/build.py`: writes everything into a copy of the disc image. `tools/fit.py` checks for text overflow.
- `tools/emu.py`, `tools/play.py`, `tools/record.py`: headless test harness on the Beetle PSX libretro core.

This is an unofficial fan project, not affiliated with Gust or Koei Tecmo.
