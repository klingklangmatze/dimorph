# Dimorph 0.51

**A drum synth for Max for Live that morphs between two kits, by klingklangmatze.**

Seven drum sounds, 182 kits, five effects, and one fader that takes everything from kit A to kit B. Free of charge and not intended for sale.

## Download

Get [`Dimorph.amxd`](device/Dimorph.amxd) and drag it onto a MIDI track.

You need Ableton Live with Max for Live, on macOS 11 or later or on 64-bit Windows. Played in Live on a Mac so far; reports from Windows and Intel Macs are welcome. If macOS blocks it: System Settings > Privacy & Security > Open Anyway.

## What it does

- **Morph** between any two kits, also automated
- **Dice** for one voice or the whole kit, in three strengths
- **Your own kits and sounds**, in every Live Set
- **Separate outputs** for every voice and the effect
- **LXR-02 kits**: loads them and writes your own for the hardware (not tried on a real LXR-02 yet)

Everything else is in the [manual](docs/MANUAL.md). For developers: [source and layout](docs/BUILDING.md).

## License

[GNU GPL version 3](LICENSE), without any warranty. The sound engine is based on the [LXR-02 firmware](https://github.com/erica-synths/lxr-desktop-app), Copyright (C) 2012-2026 Erica Synths ([changes](CHANGES.md), [notice](LICENSES/LXR-NOTICE.md)). Icons and some code come from [Clonk](https://github.com/klingklangmatze/clonk) (MIT).

Independent project, not made or supported by Erica Synths.
