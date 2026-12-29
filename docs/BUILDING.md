# Source and layout

[Back to the overview](../README.md)

## Source

| Path | Content |
|---|---|
| `engine/lxr` | voice engine from [github.com/erica-synths/lxr-desktop-app](https://github.com/erica-synths/lxr-desktop-app), commit a6350a2, with the changes in [CHANGES.md](../CHANGES.md) |
| `engine/src` | wrapper and Max external, messages in [docs/MESSAGES.md](MESSAGES.md) |
| `engine/build_*` | builds for macOS and Windows |
| `engine/tests` | `run.sh`, `run_max.sh`, `test_device.cpp`, `test_presets.js`, `test_icons.js`, `test_morph_view.js`, `import_kits.js`, `test_export.js` |
| `presets/kits.py` | the 182 kits in Hz and ms; `make_presets.py` renders, levels and measures them, `check_presets.py`, `check_kicks.py` and `check_low.py` test them; `characters.py` gives every kit a character and chooses voices that no other kit has (`cast.json`), `movement.py` adds the LFOs, `kinds.py` sorts the single sounds by type, `check_dice.py` measures the dice, `check_hold.py` the clicks when a kit changes in a running pattern, `check_store.py` compares stored with heard sounds; `check_morph.py`, `check_clicks.py` and `check_jumps.py` measure the morph; `check_import.py` compares imported LXR kits with the engine fed the raw file, `check_export.py` does the same with exported ones |
| `device/make_device.py` | writes the patch and packs the device |

## Change the layout

Change only the pages on the left inside the *pages* box. To the right of them lies the morph view, a copy that is shown while Morph is up; its controls take the places of the originals when the device loads.

All voices lie below each other in one patch inside the bpatcher `pages`; the voice icons only move the view.
Open it by right-clicking the bpatcher in the unlocked patch: Object > New View of ... Each page is 852 x 169 pixels and starts at y = 30, 230, 430, 630, 830, 1030, 1230 (effects), 1430 (the list of all kits).
The presets find the controls by their scripting names, so keep those.
The start and distance are set in `expr ($i1 - ($i1 > 5)) * -200 - 30` in the main patch.

The external carries a number in its name (`dimorph2~`): Max loads an external only once per session, so a new version needs a new name.
