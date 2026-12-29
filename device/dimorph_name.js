/* A field that shows the name of sound A or sound B; a click opens the list of all kits for it. The name of the box decides which one.
   in: caption <text> | lit 0/1 | hues <rgb of A> <rgb of B> | themechanged   out: bang on a click   SPDX-License-Identifier: GPL-3.0-only */
autowatch=0;inlets=1;outlets=1;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
var isB=box.varname==="TWX_NameB",text="Init",opened=0,hover=0;
var HA=[1,.388,.498],HB=[.235,.69,1];   /* the colors of sound A and sound B */
function hues(a,b,c,d,e,f){HA=[a,b,c];HB=[d,e,f];mgraphics.redraw();}
function theme(id,f){try{var c=max.getcolor(id);if(c&&c.length>=4&&c[3]>0)return c;}catch(e){}return f;}
function caption(t){text=String(t);mgraphics.redraw();}
function lit(on){opened=on;mgraphics.redraw();}
function themechanged(){mgraphics.redraw();}
function paint(){
 var r=box.rect,w=r[2]-r[0],h=r[3]-r[1],c=isB?HB:HA,bg=theme("live_control_bg",[.13,.13,.13,1]),fg=theme("live_control_fg",[.85,.85,.85,1]),f=9.5,m;
 mgraphics.set_source_rgba(0,0,0,1);mgraphics.rectangle(0,0,w,h);mgraphics.fill();
 if(opened)bg=c;else if(hover)bg=[bg[0]*.85+fg[0]*.15,bg[1]*.85+fg[1]*.15,bg[2]*.85+fg[2]*.15];
 mgraphics.set_source_rgba(bg[0],bg[1],bg[2],1);mgraphics.rectangle(1,1,w-2,h-2);mgraphics.fill();
 mgraphics.set_source_rgba(c[0],c[1],c[2],1);mgraphics.rectangle(1,1,3,h-2);mgraphics.fill();
 if(opened)fg=[0,0,0];mgraphics.set_source_rgba(fg[0],fg[1],fg[2],1);
 mgraphics.select_font_face("Ableton Sans Medium");mgraphics.set_font_size(f);m=mgraphics.text_measure(text)[0];if(m>w-18){f*=(w-18)/m;mgraphics.set_font_size(f);}
 mgraphics.move_to(7,h/2+3.4);mgraphics.show_text(text);
 mgraphics.move_to(w-9.5,h/2-1.6);mgraphics.line_to(w-3.5,h/2-1.6);mgraphics.line_to(w-6.5,h/2+2.2);mgraphics.close_path();mgraphics.fill();
}
function onclick(){outlet(0,"bang");}
function onidle(){if(!hover){hover=1;mgraphics.redraw();}}
function onidleout(){hover=0;mgraphics.redraw();}
function onresize(){mgraphics.redraw();}
