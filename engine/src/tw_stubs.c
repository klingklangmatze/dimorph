/* Dimorph: parts of the firmware that do not exist here (menu, sequencer, ports).
   SPDX-License-Identifier: GPL-3.0-only */
unsigned char frontParser_activeTrack, menu_activePage;
volatile unsigned int systick_ticks;
char seq_patternSet[1 << 20]; /* only written by muting messages that are never sent */
#define NOP(name) int name() { return 0; }
NOP(menu_getActiveVoice) NOP(menu_getSubPage) NOP(menu_getViewedPattern) NOP(menu_repaint) NOP(menu_switchSubPage)
NOP(seq_addNote) NOP(seq_getBpm) NOP(seq_getExtSync) NOP(seq_isRunning) NOP(seq_isTrackMuted) NOP(seq_midiNoteOff)
NOP(seq_recordAutomation) NOP(seq_sendMidiNoteOn) NOP(seq_setMute) NOP(seq_setNextPattern) NOP(seq_setRunning)
NOP(seq_sync) NOP(sync_midiResetPosition) NOP(sync_midiStartStop) NOP(uart_sendFrontpanelByte) NOP(uart_sendMidi)
NOP(usb_sendMidi) NOP(voiceControl_noteOn)
