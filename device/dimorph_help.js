/* The short manual and the credits. Click on the left: another chapter.   in: themechanged   out: nothing   SPDX-License-Identifier: GPL-3.0-only */
autowatch=0;inlets=1;outlets=1;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
var VERSION="0.51",EDGE=84,LINE=12,now=0,over=-1;
var LINKS=["github.com/klingklangmatze/dimorph","www.gnu.org/licenses/gpl-3.0","github.com/erica-synths/lxr-desktop-app"],spots=[];   /* a click opens them */
/* chapter: title, then pairs of a key word and its text; "|" starts the second column */
var book=[
["Start",
 "Icons","Click: open the page of a voice. Click again: play it.",
 "Shift-click","Solo.","Cmd / Ctrl-click","Mute.",
 "Alt-click","Lock: the kit dice leave this voice alone.",
 "Scope","Click plays the chosen voice.","|","",
 "Mix / FX","On every page: is the voice in the mix, does it go through the effect."],
["Browser",
 "Open","Click the name of sound A or B, or the button with the dots: it takes the sound nearer to the fader.",
 "Click","Try out. You hear it at once, also in a running pattern.",
 "Arrow keys","Up, down: next entry. With Shift: next column. Click the list once before.",
 "Double-click, OK","Keep it and close the list.",
 "Cancel","Back to what was before the first click. Closing without OK does the same.",
 "Shift-click","Into the other sound, A or B.","|","",
 "Headphones","Play a single sound when it is clicked.",
 "Save as","Type a name first. Saves a whole kit, or on the Sounds tabs only the open voice.",
 "Rename, Delete","Click one of your own entries first.",
 "LXR export","At the end of User Kits: writes them as files for the LXR-02 into a folder.",
 "Color fields","Choose the colors of A and B. Shift-click: standard."],
["Morph",
 "Fader","Goes from sound A to sound B. In a new device both are Init.",
 "Dials","Show what you hear and can be turned at every place of the fader.","|","",
 "A and B","Store what you hear now as sound A or sound B.",
 "Morph On","On the Effects page. Off: the effect stays as in sound A."],
["Dice",
 "1, 2, 3 dots","Subtle, medium, wild.",
 "Bottom left","The whole kit. Locked voices, notes, mix and effect stay.","|","",
 "On a page","Only this voice.",
 "Shift-click","Back, up to 30 times."],
["MIDI, Audio",
 "Kit","Every voice has its own note: kick C1, drum 2 F1, drum 3 A1, snare D1, cymbal/clap D#1, hats F#1 and A#1. It can be changed on the page of the voice.",
 "Keys","The chosen voice plays all notes at their pitch.",
 "Mapping","Dials belong to sound A: put the fader to the left end to map one. The fader itself can be mapped, too.","|","",
 "Outputs","1/2 mix, 3/4 drum 1, 5/6 drum 2, 7/8 drum 3, 9/10 snare, 11/12 cymbal, 13/14 hats, 15/16 effect.",
 "In Live","On an audio track: Audio From this track, below it the output, Monitor on In.",
 "Effect on 15/16","Choose an effect and switch FX on at a voice; both are off in a new device. The effect comes alone and at full level, Dry/Wet counts only in the mix. Mix off on the Effects page: only there."],
["Credits",
 "Dimorph "+VERSION,"by klingklangmatze. Drum synth for Max for Live that morphs between two kits.",
 "Source code",LINKS[0],
 "License","Free software without any warranty, GNU GPL version 3:",
 "",LINKS[1],
 "Not for sale","Dimorph is free of charge and not intended for sale.","|","",
 "Sound engine","Based on the LXR-02 firmware, changed. Copyright (C) 2012-2026 Erica Synths, GNU GPL version 3:",
 "",LINKS[2],
 "Independent","Not made or supported by Erica Synths."/*ES*/]];
function theme(id,f){try{var c=max.getcolor(id);if(c&&c.length>=4&&c[3]>0)return c;}catch(e){}return f;}
function themechanged(){mgraphics.redraw();}
function wide(){return box.rect[2]-box.rect[0];}
function high(){return box.rect[3]-box.rect[1];}
function tone(c,a){mgraphics.set_source_rgba(c[0],c[1],c[2],a);}
function chapterAt(x,y){var n=Math.floor(y/18);return x>=0&&x<EDGE-8&&n>=0&&n<book.length?n:-1;}
/* writes a text in lines, returns the place of the next one */
function lines(t,x,y,w){
 var a=t.split(" "),l="",i;
 for(i=0;i<a.length;i++){if(l&&mgraphics.text_measure(l+" "+a[i])[0]>w){mgraphics.move_to(x,y);mgraphics.show_text(l);y+=LINE;l=a[i];}else l=l?l+" "+a[i]:a[i];}
 mgraphics.move_to(x,y);mgraphics.show_text(l);return y+LINE;
}
function paint(){
 var fg=theme("live_control_fg",[.85,.85,.85,1]),col=(wide()-EDGE)/2,x=EDGE+6,y=12,i,c=book[now],KEY=96,t;spots=[];
 mgraphics.select_font_face("Ableton Sans Medium");mgraphics.set_font_size(10);
 for(i=0;i<book.length;i++){
  tone(fg,i===now?.9:i===over?.22:.08);mgraphics.rectangle(0,i*18+.5,EDGE-8,17);mgraphics.fill();
  if(i===now)tone([.1,.1,.1],1);else tone(fg,.92);mgraphics.move_to(5,i*18+12.5);mgraphics.show_text(book[i][0]);
 }
 for(i=1;i<c.length;i+=2){
  if(c[i]==="|"){x+=col;y=12;continue;}
  tone(fg,1);lines(c[i],x,y,KEY-6);t=LINKS.indexOf(c[i+1]);tone(fg,t<0?.72:1);
  if(t>=0){spots.push([x+KEY,y-10,mgraphics.text_measure(c[i+1])[0],14,t]);mgraphics.rectangle(x+KEY,y+2,mgraphics.text_measure(c[i+1])[0],.7);mgraphics.fill();}
  y=lines(c[i+1],x+KEY,y,col-KEY-16)+3;
 }
}
function onclick(x,y){
 var n=chapterAt(x,y),i,p;if(n>=0){now=n;mgraphics.redraw();return;}
 for(i=0;i<spots.length;i++){p=spots[i];if(x>=p[0]&&x<p[0]+p[2]&&y>=p[1]&&y<p[1]+p[3])messnamed("max","launchbrowser","https://"+LINKS[p[4]]);}
}
function onidle(x,y){var n=chapterAt(x,y);if(n!==over){over=n;mgraphics.redraw();}}
function onidleout(){over=-1;mgraphics.redraw();}
function onresize(){mgraphics.redraw();}
