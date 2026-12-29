/* A flat rectangular button, drawn here because live.text and textbutton have round corners in Live.
   The name of the box decides the label. in: fill r g b a | themechanged   out: bang on a click   SPDX-License-Identifier: GPL-3.0-only */
autowatch=0;inlets=1;outlets=1;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
var color=null,down=false;
function me(){return {TWX_StoreA:["A",[1,.388,.498,1]],TWX_StoreB:["B",[.21,.55,.78,1]],TWX_Help:["?",null]}[box.varname]||["",null];}
function theme(id,f){try{var c=max.getcolor(id);if(c&&c.length>=4&&c[3]>0)return c;}catch(e){}return f;}
function fill(r,g,b){color=[r,g,b,1];mgraphics.redraw();}
function themechanged(){mgraphics.redraw();}
function paint(){
 var r=box.rect,w=r[2]-r[0],h=r[3]-r[1],m=me(),c=color||m[1]||theme("live_control_bg",[.13,.13,.13,1]),t=m[1]?[0,0,0,1]:theme("live_control_fg",[.85,.85,.85,1]),s;
 if(down)c=[c[0]+(1-c[0])*.4,c[1]+(1-c[1])*.4,c[2]+(1-c[2])*.4,1];
 mgraphics.set_source_rgba(0,0,0,1);mgraphics.rectangle(0,0,w,h);mgraphics.fill();   /* black border, 1 pixel */
 mgraphics.set_source_rgba(c[0],c[1],c[2],1);mgraphics.rectangle(1,1,w-2,h-2);mgraphics.fill();
 mgraphics.set_source_rgba(t[0],t[1],t[2],1);
 if(!m[0]){for(var i=0;i<4;i++)for(var j=0;j<3;j++){mgraphics.rectangle(w/2-5.1+i*2.75,h/2-4+j*3,1.75,2);mgraphics.fill();}return;}   /* the list of presets */
 mgraphics.select_font_face("Ableton Sans Medium");mgraphics.set_font_size(10);s=mgraphics.text_measure(m[0]);
 mgraphics.move_to((w-s[0])/2,h/2+3.6);mgraphics.show_text(m[0]);
}
function onclick(x,y){down=true;mgraphics.redraw();outlet(0,"bang");}
function ondrag(x,y,button){if(!button&&down){down=false;mgraphics.redraw();}}
function onresize(){mgraphics.redraw();}
