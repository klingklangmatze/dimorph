/* The head of the preset list: four tabs, sound A or B, the drum for a single sound, and the buttons. It only shows and reports.
   in: state tab side drum drumsUsed listening trying   out: tab n | side n | drum n | save | accept | dismiss | rename | erase | hear | dock | ink <1 = A, 2 = B> <1 with Shift>   SPDX-License-Identifier: GPL-3.0-only */
autowatch=0;inlets=1;outlets=1;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
var docked=box.varname==="TWX_PanelDock",now={tab:0,side:1,drum:0},drums=0,ears=1,trying=0,over=-1;
var fields=[["tab",0,"Kits",44],["tab",1,"User Kits",56],["tab",2,"Sounds",46],["tab",3,"User Sounds",66],["",0,"",6],["side",1,"A",24],["side",2,"B",24],["",0,"",6],["drum",0,"Drum 1",38],["drum",1,"Drum 2",38],["drum",2,"Drum 3",38],["",0,"",6],["accept",0,"OK",34],["dismiss",0,"Cancel",44],["",0,"",6],["hear",0,"",22],["dock",0,"",22],["",0,"",6],["ink",1,"",22],["ink",2,"",22],["",0,"",6],["rename",0,"Rename",46],["erase",0,"Delete",42],["",0,"",6],["save",0,"Save as",46]];
var HA=[1,.388,.498],HB=[.235,.69,1];   /* the colors of sound A and sound B */
function hues(a,b,c,d,e,f){HA=[a,b,c];HB=[d,e,f];mgraphics.redraw();}
function theme(id,f){try{var c=max.getcolor(id);if(c&&c.length>=4&&c[3]>0)return c;}catch(e){}return f;}
function state(tab,side,drum,used,listening,trial){trying=trial;ears=listening;now={tab:tab,side:side,drum:drum};drums=used;mgraphics.redraw();}
function idle(f){return (f[0]==="accept"||f[0]==="dismiss")&&!trying;}   /* nothing to keep or to take back */
function there(f){return f[0]!==""&&(f[0]!=="drum"||drums);}
/* the fields keep their places; Save as stands at the right end, beside the name */
function place(i){var x=0,j,w=box.rect[2]-box.rect[0];if(i===fields.length-1)return w-fields[i][3];for(j=0;j<i;j++)x+=fields[j][3];return x;}
function hit(x){for(var i=0;i<fields.length;i++){var a=place(i);if(x>=a&&x<a+fields[i][3]&&there(fields[i])&&!idle(fields[i]))return i;}return -1;}
function paint(){
 var h=box.rect[3]-box.rect[1],bg=theme("live_control_bg",[.13,.13,.13,1]),fg=theme("live_control_fg",[.85,.85,.85,1]),i,f,x,on,c,t,s;
 mgraphics.select_font_face("Ableton Sans Medium");
 for(i=0;i<fields.length;i++){
  f=fields[i];if(!there(f))continue;x=place(i);on=(now[f[0]]===f[1]&&f[0] in now)||(f[0]==="hear"&&ears)||(f[0]==="accept"&&trying);c=f[0]==="ink"?(f[1]===2?HB:HA):on?(f[0]==="side"&&f[1]===2||f[0]==="accept"&&now.side===2?HB:HA):i===over?[bg[0]*.85+fg[0]*.15,bg[1]*.85+fg[1]*.15,bg[2]*.85+fg[2]*.15]:bg;t=on?[0,0,0]:fg;
  mgraphics.set_source_rgba(0,0,0,1);mgraphics.rectangle(x,0,f[3]-1,h);mgraphics.fill();
  mgraphics.set_source_rgba(c[0],c[1],c[2],1);mgraphics.rectangle(x+1,1,f[3]-3,h-2);mgraphics.fill();
  mgraphics.set_source_rgba(t[0],t[1],t[2],idle(f)?.35:1);if(f[0]==="ink")continue;if(!f[2]){mgraphics.save();mgraphics.translate(x+(f[3]-1)/2,h/2);if(f[0]==="hear")phones();else windows();mgraphics.restore();continue;}mgraphics.set_font_size(9.5);s=mgraphics.text_measure(f[2]);mgraphics.move_to(x+(f[3]-1-s[0])/2,h/2+3.4);mgraphics.show_text(f[2]);
 }
}
function phones(){   /* headphones */
 mgraphics.set_line_width(1.4);mgraphics.move_to(-5,2);mgraphics.curve_to(-5,-7,5,-7,5,2);mgraphics.stroke();
 mgraphics.rectangle_rounded(-6.2,.4,3,5,1.6,1.6);mgraphics.fill();mgraphics.rectangle_rounded(3.2,.4,3,5,1.6,1.6);mgraphics.fill();
}
function windows(){   /* a frame with an arrow: out of the device, or back into it */
 mgraphics.set_line_width(1.2);mgraphics.move_to(0,-4.5);mgraphics.line_to(-5.5,-4.5);mgraphics.line_to(-5.5,4.8);mgraphics.line_to(4.6,4.8);mgraphics.line_to(4.6,0);mgraphics.stroke();
 mgraphics.move_to(-1.6,1);mgraphics.line_to(5.4,-5.2);mgraphics.stroke();
 if(docked){mgraphics.move_to(1.6,-5.4);mgraphics.line_to(5.6,-5.4);mgraphics.line_to(5.6,-1.6);}else{mgraphics.move_to(-1.8,-2.6);mgraphics.line_to(-1.8,1.2);mgraphics.line_to(2.2,1.2);}
 mgraphics.stroke();
}
function onclick(x,y,but,cmd,shift){var i=hit(x);if(i<0)return;if(fields[i][0]==="ink"){outlet(0,"ink",fields[i][1],shift?1:0);return;}if(fields[i][0] in now)outlet(0,fields[i][0],fields[i][1]);else outlet(0,fields[i][0]);}
function onidle(x,y){var i=hit(x);if(i!==over){over=i;mgraphics.redraw();}}
function onidleout(){over=-1;mgraphics.redraw();}
function onresize(){mgraphics.redraw();}
