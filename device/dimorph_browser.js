/* The names in the preset list. Click: for the sound (A or B) that is chosen above, shift-click: for the other one.
   in: items <first> <id> <name> ... | types <chosen> <names...> | marks <id for A> <id for B> | side 1/2 | say <text> | step <columns> <rows> <1 = the list in the window> | hues <rgb of A> <rgb of B> | picker 0/1/2 (nothing, or the color field for A or B)
   out: pick id | pickother id | accept (double click) | type n | shade side r g b (while dragging) | chosen side r g b | ink side 0/1 (close, standard color)   SPDX-License-Identifier: GPL-3.0-only */
autowatch=0;inlets=1;outlets=1;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
var ids=[],names=[],kindsOf=[],chosen=0,markA="",markB="",sideNow=1,over=-1,overType=-1,page=0,note="",wipe=null,MORE="More ...";
var HA=[1,.388,.498],HB=[.235,.69,1];   /* the colors of sound A and sound B */
function hues(a,b,c,d,e,f){HA=[a,b,c];HB=[d,e,f];mgraphics.redraw();}
function isDoor(id){return id==="add"||id==="lxr";}   /* these open a folder and are no sounds */
function theme(id,f){try{var c=max.getcolor(id);if(c&&c.length>=4&&c[3]>0)return c;}catch(e){}return f;}
function items(first){var a=arrayfromargs(arguments),i;if(first===0){ids=[];names=[];page=0;}for(i=1;i+1<a.length;i+=2){ids[first+(i-1)/2]=String(a[i]);names[first+(i-1)/2]=String(a[i+1]);}mgraphics.redraw();}
function types(n){kindsOf=arrayfromargs(arguments).slice(1);chosen=n;mgraphics.redraw();}
function marks(a,b){markA=String(a);markB=String(b);mgraphics.redraw();}
function side(n){sideNow=n;mgraphics.redraw();}
function say(t){note=String(t);if(!wipe)wipe=new Task(quiet,this);wipe.cancel();wipe.schedule(6000);mgraphics.redraw();}
/* the color field: hue from left to right, from pale to strong downwards. Dark colors are left out, the buttons have black letters. */
var picking=0,held=false,last="",BAR=84;
function picker(n){picking=n;held=false;over=overType=-1;mgraphics.redraw();}
function full(h){var k=function(n){return 1-Math.max(0,Math.min((n+h)%6,4-(n+h)%6,1));};return [k(5),k(3),k(1)];}
function light(c){return c[0]*.2126+c[1]*.7152+c[2]*.0722;}
function strongest(f){return Math.min(1,.525/(1-light(f)+.0001));}   /* so much saturation, and the letter can still be read */
function mix(h,t){var f=full(h),s=.06+(strongest(f)-.06)*t;return [1-s*(1-f[0]),1-s*(1-f[1]),1-s*(1-f[2])];}
function area(){return [BAR,2,Math.max(60,wide()-2*BAR),Math.min(high()-4,300)];}
function colorAt(x,y){var a=area();return mix(6*Math.max(0,Math.min(.9999,(x-a[0])/a[2])),Math.max(0,Math.min(1,(y-a[1])/a[3])));}
function placeOf(c){
 var a=area(),m=Math.max(c[0],c[1],c[2]),d=m-Math.min(c[0],c[1],c[2]),h=!d?0:m===c[0]?((c[1]-c[2])/d+6)%6:m===c[1]?(c[2]-c[0])/d+2:(c[0]-c[1])/d+4,s=m?d/m:0;
 return [a[0]+h/6*a[2],a[1]+Math.max(0,Math.min(1,(s-.06)/(strongest(full(h))-.06)))*a[3]];
}
function pickerButton(x,y){var a=area();if(x<a[0]+a[2]+8)return -1;return y>=2&&y<20?0:y>=24&&y<42?1:-1;}
function paintPicker(fg){
 var a=area(),nx=60,ny=12,i,k,w=a[2]/nx,h=a[3]/ny,c=picking===2?HB:HA,p=placeOf(c),x=a[0]+a[2]+8;
 color([0,0,0],1);mgraphics.rectangle(a[0]-1,a[1]-1,a[2]+2,a[3]+2);mgraphics.fill();
 for(i=0;i<nx;i++)for(k=0;k<ny;k++){color(mix(6*(i+.5)/nx,(k+.5)/ny),1);mgraphics.rectangle(a[0]+i*w,a[1]+k*h,w+(i<nx-1?.6:0),h+(k<ny-1?.6:0));mgraphics.fill();}
 color([0,0,0],1);mgraphics.rectangle(p[0]-6,p[1]-6,12,12);mgraphics.fill();color([1,1,1],1);mgraphics.rectangle(p[0]-5,p[1]-5,10,10);mgraphics.fill();color(c,1);mgraphics.rectangle(p[0]-3,p[1]-3,6,6);mgraphics.fill();
 color(fg,.92);mgraphics.set_font_size(12);mgraphics.move_to(4,16);mgraphics.show_text(picking===2?"Color of B":"Color of A");
 color([0,0,0],1);mgraphics.rectangle(4,25,64,34);mgraphics.fill();color(c,1);mgraphics.rectangle(5,26,62,32);mgraphics.fill();
 for(i=0;i<2;i++){color([0,0,0],1);mgraphics.rectangle(x,2+22*i,70,18);mgraphics.fill();color(theme("live_control_bg",[.13,.13,.13,1]),1);mgraphics.rectangle(x+1,3+22*i,68,16);mgraphics.fill();color(fg,.92);mgraphics.set_font_size(9.5);mgraphics.move_to(x+8,14.4+22*i);mgraphics.show_text(i?"Standard":"Done");}
}
function take(word,x,y){var c=colorAt(x,y),k=word+c.join();if(k===last)return;last=k;outlet(0,word,picking,c[0],c[1],c[2]);}
function ondrag(x,y,button){if(!picking||!held)return;take(button?"shade":"chosen",x,y);if(!button)held=false;}
function quiet(){note="";mgraphics.redraw();}
function wide(){return box.rect[2]-box.rect[0];}
function high(){return box.rect[3]-box.rect[1];}
function big(){return high()>260;}
function rows(){return Math.max(1,Math.floor(high()/(big()?16:12.5)));}
function leftEdge(){return kindsOf.length?76:0;}
function most(){return Math.max(1,Math.floor((wide()-leftEdge())/(big()?98:70)));}   /* columns that fit */
function paged(){return names.length>rows()*most();}
function room(){return rows()*most()-1;}
function shown(){return paged()?Math.min(room(),names.length-page*room()):names.length;}
function fieldCount(){return shown()+(paged()?1:0);}
function cols(){return paged()?most():Math.max(Math.min(most(),big()?6:8),Math.ceil(fieldCount()/rows()));}
function at(x,y){var w=(wide()-leftEdge())/cols(),r=rows(),n;x-=leftEdge();n=Math.floor(x/w)*r+Math.floor(y/(high()/r));return x>=0&&y>=0&&y<high()&&Math.floor(x/w)<cols()&&n<fieldCount()?n:-1;}
function typeAt(x,y){var n=Math.floor(y/(high()/rows()));return kindsOf.length&&x>=0&&x<leftEdge()-4&&n>=0&&n<kindsOf.length?n:-1;}
function color(c,a){mgraphics.set_source_rgba(c[0],c[1],c[2],a);}
/* a mark at the end, such as [imported], is smaller than the name */
function word(t,x,y,w,h){
 var f=big()?11:9.5,p=/^(.*\S)( \[[^\]]*\])$/.exec(t),a=p?p[1]:t,b=p?p[2]:"",S=.72,m,n=0;
 mgraphics.set_font_size(f);m=mgraphics.text_measure(a)[0];if(b){mgraphics.set_font_size(f*S);n=mgraphics.text_measure(b)[0];}
 if(m+n>w-7){f*=(w-7)/(m+n);m*=(w-7)/(m+n);}
 mgraphics.set_font_size(f);mgraphics.move_to(x+4,y+h/2+f*.36);mgraphics.show_text(a);
 if(b){mgraphics.set_font_size(f*S);mgraphics.move_to(x+4+m,y+h/2+f*.36);mgraphics.show_text(b);}
}
function paint(){
 var r=rows(),e=leftEdge(),w=(wide()-e)/cols(),h=high()/r,fg=theme("live_control_fg",[.85,.85,.85,1]),A=HA,B=HB,i,k,x,y,t,isA,isB,n=shown();
 mgraphics.select_font_face("Ableton Sans Medium");
 if(picking){paintPicker(fg);return;}
 for(i=0;i<kindsOf.length;i++){
  y=i*h;color(fg,i===chosen?.9:i===overType?.22:.08);mgraphics.rectangle(0,y+.5,e-6,h-1);mgraphics.fill();
  if(i===chosen)color([.1,.1,.1],1);else color(fg,.92);word(kindsOf[i],0,y,e-6,h);
 }
 for(i=0;i<fieldCount();i++){
  x=e+Math.floor(i/r)*w;y=(i%r)*h;k=page*room()+i;if(!paged())k=i;t=i<n?names[k]:MORE;isA=i<n&&ids[k]===markA;isB=i<n&&ids[k]===markB;
  if(isA||isB||i===over){
   if(isA||isB)color(isA?A:B,1);else color(sideNow===2?B:A,.35);
   mgraphics.rectangle(x+1,y+.5,w-3,h-1);mgraphics.fill();
   if(isA&&isB){color(B,1);mgraphics.rectangle(x+w/2,y+.5,w/2-2,h-1);mgraphics.fill();}
  }
  if(isA||isB)color([0,0,0],1);else color(fg,i<n&&!isDoor(ids[k])?.92:.6);
  word(t,x,y,w,h);
 }
 if(note){   /* an answer to a button, for a few seconds */
  mgraphics.set_font_size(11);t=mgraphics.text_measure(note)[0];color([0,0,0],.92);mgraphics.rectangle(wide()-t-18,high()-20,t+18,20);mgraphics.fill();color([1,1,1],1);mgraphics.move_to(wide()-t-9,high()-6);mgraphics.show_text(note);
 }
}
/* a double click is OK: the first click has chosen the entry. Elsewhere the second press counts as a click, unless Max has already sent it as one. */
var clicked=0,closing=null;
function close(){outlet(0,"accept");}   /* later, when the mouse button is up: else the second click would also hit the dial that appears under it */
function ondblclick(x,y,button,cmd,shift){
 var n=picking?-1:at(x,y);
 if(n>=0&&n<shown()){if(!isDoor(ids[(paged()?page*room():0)+n])){if(!closing)closing=new Task(close,this);closing.cancel();closing.schedule(300);}}
 else if(new Date().getTime()-clicked>40)onclick(x,y,button,cmd,shift);
}
function onclick(x,y,button,cmd,shift){
 clicked=new Date().getTime();
 if(picking){var q=pickerButton(x,y),a=area();if(q>=0)outlet(0,"ink",picking,q);else if(x>=a[0]&&x<=a[0]+a[2]&&y>=a[1]&&y<=a[1]+a[3]){held=true;last="";take("chosen",x,y);}return;}
 var n=typeAt(x,y);if(n>=0){outlet(0,"type",n);return;}
 n=at(x,y);if(n<0)return;
 if(n<shown())outlet(0,shift?"pickother":"pick",ids[(paged()?page*room():0)+n]);
 else{page=(page+1)%Math.ceil(names.length/room());over=-1;mgraphics.redraw();}
}
/* an arrow key: to the entry beside the one that is chosen, and try that one out */
function step(dx,dy,inWindow){
 var last=ids.length-1,r=rows(),n=ids.indexOf(sideNow===2?markB:markA),to;
 if((box.varname==="TWX_BrowserWindow")!==(inWindow===1)||last<0)return;
 if(isDoor(ids[last]))last--;
 if(n<0)to=paged()?page*room():0;else{to=n+dy+dx*r;if(to<0||to>last){if(dx)return;to=n;}}
 if(to>last||to===n)return;
 if(paged())page=Math.floor(to/room());over=-1;mgraphics.redraw();outlet(0,"pick",ids[to]);
}
function onidle(x,y){if(picking)return;var n=at(x,y),t=typeAt(x,y);if(n!==over||t!==overType){over=n;overType=t;mgraphics.redraw();}}
function onidleout(){over=overType=-1;mgraphics.redraw();}
function onresize(){mgraphics.redraw();}
