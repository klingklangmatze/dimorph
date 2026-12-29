# Dimorph 0.51

**A drum synthesizer for Max for Live that morphs between two kits, by klingklangmatze.**

Seven drum sounds, an effect section, 182 kits, and a fader that takes every knob from kit A to kit B. No samples, no sequencer.

> Independent project, not made or supported by Erica Synths. The sound engine is based on the open-source [LXR-02 firmware](https://github.com/erica-synths/lxr-desktop-app), see [License](#license).
>
> Dimorph is free of charge and not intended for sale.

## Use

Download [Dimorph.amxd](device/Dimorph.amxd) (the button *Download raw file*) and drag it onto a MIDI track. Nothing else is needed. The icons at the top left select a voice, the right side shows all its controls. The last icon opens the effects.

| Voice | Note in Kit mode (can be changed under Mix) |
|---|---|
| Drum 1, Drum 2, Drum 3 | 36, 41, 45 (C1, F1, A1) |
| Snare | 38 (D1) |
| Cymbal / Clap | 39 (D#1) |
| Closed Hat, Open Hat | 42, 46 (F#1, A#1) |

These notes play in every octave, and the keys between them play a neighbouring voice, so in Kit mode no key is silent. Your own notes come first.

- **Keys** plays the selected voice chromatically; note 60 is the pitch set with Coarse and Fine.
- **Preview:** a click on the scope plays the selected voice, and so does a second click on its icon. The icons move with every note.
- **Solo and mute:** shift-click an icon for solo, cmd- or ctrl-click for mute, or use the buttons *S* and *M* on the page of the voice. These can be mapped to MIDI and automated, and the icons follow them. A silent voice is silent at every output and in the effect.
- **Filter:** switching a filter on does not make the sound quieter, as it does in the original; the import of LXR kits takes that into account.
- **Cymbal / Clap:** one voice for both, as in the original. It is a clap when *Repeat* is 2 or more, or with the clap sample in *Transient*; the icon shows which one you hear. The switch *Sound* on its page changes between the two and keeps both sounds until you load another kit.
- The **scope** shows the stereo mix (outputs 1/2).
- **Velocity:** in the init kit it does nothing. Set *To Vol* to On for loudness, or choose a target.
- **LFO:** each voice has one. It can modulate its own or another voice. *Sync* follows Live's tempo.
- **S.Rate:** 127 is the full sample rate, lower values are rougher.
- Closed and open hat share one voice; only decay and note differ.
- A target that a voice does not have (such as Noise on Drum 1) does nothing.
- **Presets:** a click on the name of sound A or sound B opens the list for it, a second click or a voice icon closes it. The button beside the names opens the list at the single sounds for the voice that is chosen, and for sound A or B, whichever is nearer to the fader. The button with the arrow takes the list out into a window of its own and back. The headphones switch off that a chosen sound is played. *A* and *B* choose where a click goes, shift-click goes to the other one. Four tabs:
  - **Kits:** the 182 kits. Each has a character of its own (glass, wood, rubber, metal, dust, a chip ...) and a dry kick of one of 17 kinds. In most of them *Drum 2* and *Drum 3* are deep, slowly moving basses or drums; in the kits 101 to 150 they are synths, tuned to C and a few cents apart: play both together for a chord. The other voices have an LFO, too. A kit replaces all sound and effect settings and leaves notes, mix, solo and mute alone.
  - **User Kits:** your own. Type a name and press return or *Save as*: this keeps sound A or B, whichever is chosen. The same name replaces. *Delete* removes the entry clicked last, after a second click.
  - **Sounds:** every single sound of all kits, sorted by type. A click loads it. Kicks, basses, toms, percussion, synths and pads go to the drum chosen above.
  - **User Sounds:** your own single sounds. *Save as* keeps the voice whose page was open last.
- **Colors:** the two color fields above the list open a color field in the list, the left one for sound A, the right one for sound B. Drag in it, the device follows at once; *Standard* or a shift-click brings the first color back. Icons, dials, lit buttons, fader, scope and list take the colors, and the morph goes around the color circle from one to the other. The choice is kept in the Live Set, and new devices start with the last one.
- **OK and Cancel:** a click in the list is heard at once, also while a pattern is running, but it is only tried out. *OK* or a double click on the entry keeps it and closes the list, *Cancel* brings back everything that was before the first click. Closing the list or going to another page without *OK* is a *Cancel*, too; in its own window the list stays open and waits.
- **Arrow keys:** after a click into the list up and down go to the next entry and try it out, with Shift to the next column. Left and right work only in the window of its own: in the device Live uses them to go to another device. Live gives keys only to the device that was clicked last.
- **Rename:** click one of your own kits or sounds, then *Rename*, change the name at the top right and press return.
- **Manual:** the *?* at the bottom left opens a short manual with the credits, a second click closes it.
- **Lock:** Alt-click on the icon of a voice puts a padlock on it, the kit dice then leave this voice alone. Alt-click again takes it off. The Live Set keeps the locks. (Shift-click: solo, Cmd- or Ctrl-click: mute.)
- **Dice:** three strengths: subtle, medium, wild. On the page of a voice for this voice, at the bottom left for the whole kit. Wild takes another sound of the same type and changes it. The kick stays a kick, notes, mix and effects stay as they are, and every voice stays as loud as before. Shift-click brings back the sound before, up to 30 times. The sound that is nearer to the fader changes, A or B.
- **Custom A, Custom B:** a sound that is not exactly one of the kits has this name. When a kit replaces it, or with the buttons *A* and *B*, it stays at the top of the list of kits, also in the Live Set.
- **Your file:** own kits and sounds are in `Dimorph User.json` in the User Library of Live, for all Live Sets and later versions (files of the earlier names, `Changeling User.json` and `Trommelwerk User.json`, are read once and stay as they are); the state before the last change is in `Dimorph User Backup.json`. The place of the User Library comes from the preferences of Live; without one the file is in a folder *Dimorph* in the application data of the system. Dimorph asks for a folder only if it cannot write in any of these. A file from another folder: *+ LXR kits ...* and choose its folder, what is new in it is added.
- **LXR kits:** the last field in the list (*+ LXR kits ...*) asks for a folder and adds the LXR kit files (`.SND`) in it and its subfolders to the list (up to about 100), with *[imported]* behind the name, until the device is loaded again; *Save as* keeps one as your own kit. The same kit in several folders is listed once. The source contains no such kits; `presets/add_official.py` can build a folder of them into the device, with *[ES]* behind the name.
- **LXR export:** the last field under *User Kits* (*LXR export ...*) writes all your own kits as files for the LXR-02 into a folder you choose, numbered 00 to 63 like the kits of the LXR. Files that are already there are never replaced, so an empty folder is best. Copy the files into a project folder (`PROJ00` ...) on the SD card and remove the old kit file with the same number there, because the LXR goes by the number. Keep a copy of the card. Names have 8 letters on the LXR. Notes, mute and solo are not part of a kit file. **Not tried on a real LXR-02 yet:** checked against its published source code, reports are welcome.
  A kit file has no effect values other than those of its own effect, and no samples: a kit that uses own samples gets the first entry of that list.
- **Morph:** the fader blends from sound A (left) to sound B (right). A is your own kit, B is chosen in the list. The buttons *A* and *B* at the ends of the fader store what you hear at that end, at the same loudness, so B can be any sound: load a kit, press *B*, load another one, move the fader. *Morph On* on the Effects page: the effect goes along too; if A and B have different effects, the fader blends the two and *Dry/Wet* moves. *Morph Off*: the effect stays as in A. All dials move along, and the icons, dials and buttons go from the color of A to that of B. You can turn them meanwhile over their whole range: that changes both sounds, the nearer one more. A built-in preset changed this way becomes *Stored B*. What cannot lie in between (waves, filter types, effect, routing) is played by two engines at once, one with the choices of A and one with those of B, and the fader blends them, so nothing jumps; the menus show the other choice from the middle on. The targets of LFO and velocity stay, as in the firmware. A sound stored in the middle takes the choices of the nearer side. *Morph* can be automated in Live, and a Live Set saves A, B and the fader.
- **Chords:** as on the hardware, play Drum 2 and Drum 3 at the same time. Set the *Note* of a voice to its lowest value, C-2, for "any": the voice then plays every incoming note at its pitch. The firmware works the same way.
- **Multi-out:** each voice also has its own stereo output (see below). *Mix Off* takes a voice out of the stereo mix; with *FX On* it still feeds the effect.
- **Effects:** choose one of five effects on the Effects page. The *FX* button on each voice page sends that voice through it. Every effect keeps its own values.
  *Distortion / Clip* with *Color* is a feedback path and can whistle on its own. The delay time does not follow the tempo. The reverb is in the firmware source, but switched off on the hardware.

## Separate outputs

| Output pair | Content |
|---|---|
| 1/2 | stereo mix with effect |
| 3/4, 5/6, 7/8 | Drum 1, Drum 2, Drum 3 |
| 9/10 | Snare |
| 11/12 | Cymbal / Clap |
| 13/14 | Closed and open hat |
| 15/16 | Effect only (all voices with *FX On*) |

In Live: on an audio track, choose the Dimorph track under *Audio From*, the output pair below it, and set *Monitor* to *In*.
The outputs 3 to 14 are always on and carry the voice after volume and pan, without the effect.
15/16 is the effect alone at full level, like a return track; *Dry/Wet* counts only in the stereo mix. *Mix Off* on the Effects page takes the effect out of the stereo mix, the voices stay in it dry. With the effect type *Off*, 15/16 is a plain send. In a new device the effect and all *FX* buttons are off, so 15/16 is silent until you switch them on or load a kit.

## Change the layout

Change only the pages on the left inside the *pages* box. To the right of them lies the morph view, a copy that is shown while Morph is up; its controls take the places of the originals when the device loads.

All voices lie below each other in one patch inside the bpatcher `pages`; the voice icons only move the view.
Open it by right-clicking the bpatcher in the unlocked patch: Object > New View of ... Each page is 852 x 169 pixels and starts at y = 30, 230, 430, 630, 830, 1030, 1230 (effects), 1430 (the list of all kits).
The presets find the controls by their scripting names, so keep those.
The start and distance are set in `expr ($i1 - ($i1 > 5)) * -200 - 30` in the main patch.

The external carries a number in its name (`dimorph2~`): Max loads an external only once per session, so a new version needs a new name.

## Requirements and state

macOS 11 or later (Apple Silicon or Intel), or 64-bit Windows, with Live and Max for Live (saved for Max 9).
Played in Live on a Mac. The builds for Windows and Intel Macs have not been tried in Live yet, reports are welcome.
macOS may block the external because it is not notarized: System Settings > Privacy & Security > Open Anyway.

## Source

| Path | Content |
|---|---|
| `engine/lxr` | voice engine from [github.com/erica-synths/lxr-desktop-app](https://github.com/erica-synths/lxr-desktop-app), commit a6350a2, with the changes in [CHANGES.md](CHANGES.md) |
| `engine/src` | wrapper and Max external, messages in [docs/MESSAGES.md](docs/MESSAGES.md) |
| `engine/build_*` | builds for macOS and Windows |
| `engine/tests` | `run.sh`, `run_max.sh`, `test_device.cpp`, `test_presets.js`, `test_icons.js`, `test_morph_view.js`, `import_kits.js`, `test_export.js` |
| `presets/kits.py` | the 182 kits in Hz and ms; `make_presets.py` renders, levels and measures them, `check_presets.py`, `check_kicks.py` and `check_low.py` test them; `characters.py` gives every kit a character and chooses voices that no other kit has (`cast.json`), `movement.py` adds the LFOs, `kinds.py` sorts the single sounds by type, `check_dice.py` measures the dice, `check_hold.py` the clicks when a kit changes in a running pattern, `check_store.py` compares stored with heard sounds; `check_morph.py`, `check_clicks.py` and `check_jumps.py` measure the morph; `check_import.py` compares imported LXR kits with the engine fed the raw file, `check_export.py` does the same with exported ones |
| `device/make_device.py` | writes the patch and packs the device |

## More kits

Kit files of the LXR-02 can be loaded: *+ LXR kits ...* at the end of the kit list asks for a folder with `.SND` files. For example the free pack by Hrtl on the [site of Erica Synths](https://www.ericasynths.lv/news/fresh-kits-and-patterns-lxr-02-hrtl/). It is not part of this device.

## License

[GNU GPL version 3](LICENSE), without any warranty. Whoever passes the device on must offer this source with it. That Dimorph is not intended for sale says how this project is meant; it adds no condition to the license.

- Sound engine: [LXR-02 firmware](https://github.com/erica-synths/lxr-desktop-app), Copyright (C) 2012-2026 Erica Synths, written by Julian Schmidt (Sonic Potions), changed as listed in [CHANGES.md](CHANGES.md). Notice: [LICENSES/LXR-NOTICE.md](LICENSES/LXR-NOTICE.md).
- The icons, the click area of the scope, the resampler and the stand-in Max kernel for the tests come from Clonk (MIT, klingklangmatze).
