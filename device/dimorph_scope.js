autowatch=0;inlets=1;outlets=1;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
/* From Clonk (MIT, Copyright (c) 2026 kkm). SPDX-License-Identifier: MIT
   transparent layer above the scope: a click plays the voice, the tooltip is dark grey with white text */
var TEXT="Click to play the selected voice",DELAY=600,inside=false,since=0,shown=false,done=false,mx=0,my=0,tipTask=null;
function stop(){if(tipTask)tipTask.cancel();tipTask=null;}
function showTip(){tipTask=null;if(inside&&!done&&!shown){shown=true;mgraphics.redraw();}}
function onidle(x,y){
 if(!inside){inside=true;done=false;since=Date.now();stop();tipTask=new Task(showTip,this);tipTask.schedule(DELAY);}
 if(shown)return;
 mx=x;my=y;if(Date.now()-since>=DELAY)showTip();
}
function close(){stop();if(shown){shown=false;mgraphics.redraw();}}
function onidleout(){inside=false;close();}
function onclick(){inside=true;done=true;close();outlet(0,"bang");}
function onresize(){mgraphics.redraw();}
function notifydeleted(){stop();}
function paint(){
 if(!shown)return;
 var r=box.rect,W=r[2]-r[0],H=r[3]-r[1],h=17;
 mgraphics.select_font_face("Arial");mgraphics.set_font_size(9.5);
 var m=mgraphics.text_measure(TEXT),w=Math.min(W-4,(m&&m[0]>0?m[0]:140)+12),x=Math.max(2,Math.min(W-w-2,mx-w*.5)),y=my+14+h<=H-2?my+14:Math.max(2,my-h-6);
 mgraphics.set_source_rgba(.16,.16,.16,1);mgraphics.rectangle_rounded(x,y,w,h,5,5);mgraphics.fill();
 mgraphics.set_source_rgba(.38,.38,.38,1);mgraphics.set_line_width(1);mgraphics.rectangle_rounded(x+.5,y+.5,w-1,h-1,5,5);mgraphics.stroke();
 mgraphics.set_source_rgba(1,1,1,1);mgraphics.move_to(x+6,y+12);mgraphics.show_text(TEXT);
}
