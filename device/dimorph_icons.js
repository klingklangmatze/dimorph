/* Voice buttons with moving icons. From Clonk (MIT, Copyright (c) 2026 kkm), adapted for Dimorph; effects and clap icons, solo and morph colors added.
   SPDX-License-Identifier: MIT
   in: voice n | keys n | map voice note | note pitch velocity | play | tick | themechanged
       tint 0-1 (from the color of sound A to that of B) | hues <rgb of A> <rgb of B> | clap 0/1 (what the cymbal voice plays)
       solo v 0/1 | mute v 0/1 (from the buttons on the pages)
   shift-click: solo   cmd- or ctrl-click: mute
   out 1: number of the chosen button (0-7)   out 2: hit n (plays a voice)   out 3: bang when something starts to move   out 4: colors for the buttons A and B; flip solo v, flip mute v */
autowatch=0;inlets=1;outlets=4;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
var W=182,H=28,slots=8,kinds=[0,1,1,3,6,4,5,7],badge=["","2","3","","","","",""];
var selected=0,last=0,hover=-1,keysOn=0,notes=[36,41,45,38,39,42,46],wasMoving=false;
var tintAt=0,isClap=0,soloed=0,muted=0,guarded=0,sentA="",sentB="",sentDial="";
var hitAt=[],hitVel=[],swing=[],lastSwing=[],DECAY=[340,340,340,300,420,240,700,1];
for(var q=0;q<slots;q++){hitAt[q]=-10000;hitVel[q]=0;swing[q]=0;lastSwing[q]=0;}
function voice(n){if(n>=0&&n<slots){selected=n;if(n<7)last=n;mgraphics.redraw();}}
function keys(n){keysOn=n;}
function map(v,n){if(v>=0&&v<7)notes[v]=n;}
function flash(v,vel){
 var now=Date.now();hitAt[v]=now;hitVel[v]=.45+.55*vel/127;if(now-lastSwing[v]>8)swing[v]++;lastSwing[v]=now;
 outlet(2,"bang");mgraphics.redraw();
}
/* the same choice of voices as in the engine */
function note(n,vel){
 if(vel<1)return;
 if(keysOn){flash(last,vel);return;}
 var v,any=false;
 for(v=0;v<7;v++)if(notes[v]===n||notes[v]===0){any=true;flash(v,vel);}   /* 0 is "any" */
 if(any)return;
 for(v=0;v<7;v++)if(notes[v]%12===n%12){flash(v,vel);return;}
 flash([0,3,3,4,3,1,5,2,5,2,6,1][n%12],vel);
}
/* the colors of sound A and sound B, and one on the way between them */
var COLOR_A=[1,.388,.498],COLOR_B=[.235,.69,1];
function hues(a,b,c,d,e,f){COLOR_A=[a,b,c];COLOR_B=[d,e,f];buttons();mgraphics.redraw();}
/* hue, saturation, value and back: between two colors the way goes around the color circle, so it never gets grey */
function hsv(c){var m=Math.max(c[0],c[1],c[2]),d=m-Math.min(c[0],c[1],c[2]),h=!d?0:m===c[0]?((c[1]-c[2])/d+6)%6:m===c[1]?(c[2]-c[0])/d+2:(c[0]-c[1])/d+4;return [h,m?d/m:0,m];}
function rgb(h,s,v){var k=function(n){var q=(n+h)%6;return v-v*s*Math.max(0,Math.min(q,4-q,1));};return [k(5),k(3),k(1),1];}
function between(a,b,t){
 var x=hsv(a),y=hsv(b),d;if(x[1]<.12)x[0]=y[0];if(y[1]<.12)y[0]=x[0];
 d=((y[0]-x[0])%6+9)%6-3;return rgb(((x[0]+d*t)%6+6)%6,x[1]+(y[1]-x[1])*t,x[2]+(y[2]-x[2])*t);
}
function light(){return lum(theme("live_surface_bg",[.22,.22,.22,1]))>.5;}
function lum(c){return c[0]*.2126+c[1]*.7152+c[2]*.0722;}
function sound(t){var c=between(COLOR_A,COLOR_B,t),l=lum(c);if(t>0&&t<1&&l<.47)c=blend(c,[1,1,1,1],(.47-l)/(1-l));   /* a dark blue on the way gets lighter */
 return light()?blend(c,[0,0,0,1],.28):c;}
function ink(c){return lum(c)>.4?[.08,.08,.08,1]:[.96,.96,.96,1];}
function buttons(){   /* the button of the sound you hear is lit; its letter is always black, so it never gets dark */
 var off=theme("live_control_bg",[.13,.13,.13,1]),a=blend(off,sound(0),.75+.25*Math.pow(1-tintAt,1.5)),b=blend(off,sound(1),.75+.25*Math.pow(tintAt,1.5)),s;
 s=a.join();if(s!==sentA){sentA=s;color("a",a);}
 s=b.join();if(s!==sentB){sentB=s;color("b",b);}
 s=sound(tintAt).join();if(s!==sentDial){sentDial=s;outlet(3,["dial"].concat(sound(tintAt)));outlet(3,["slider","tricolor"].concat(sound(tintAt)));outlet(3,["slider","trioncolor"].concat(sound(tintAt)));outlet(3,["scope","activelinecolor"].concat(sound(tintAt)));outlet(3,["scope","linecolor"].concat(sound(tintAt)));outlet(3,["tab","activebgoncolor"].concat(sound(tintAt)));}
}
function color(who,c){outlet(3,[who,"fill"].concat(c));}
function tint(t){tintAt=Math.max(0,Math.min(1,t));buttons();mgraphics.redraw();}
function clap(on){if(on!==isClap){isClap=on;mgraphics.redraw();}}
function bit(m,v,on){return v<0||v>6?m:on?m|1<<v:m&~(1<<v);}
function guard(mask){guarded=mask;mgraphics.redraw();}   /* a bit for each voice that the kit dice leave alone */
function solo(v,on){soloed=bit(soloed,v,on);mgraphics.redraw();}
function mute(v,on){muted=bit(muted,v,on);mgraphics.redraw();}
function play(){outlet(1,"hit",last);flash(last,100);}
function energy(s){var t=(Date.now()-hitAt[s])/DECAY[s];return t<0||t>=1?0:hitVel[s]*(1-t)*(1-t);}
function moving(){for(var s=0;s<slots;s++)if(energy(s)>0)return true;return false;}
function tick(){var m=moving();if(m||wasMoving)mgraphics.redraw();wasMoving=m;}
function themechanged(){sentA=sentB=sentDial="";buttons();mgraphics.redraw();}
function theme(id,f){try{var c=max.getcolor(id);if(c&&c.length>=4&&c[3]>0)return c;}catch(e){}return f;}
function rgba(c){mgraphics.set_source_rgba(c[0],c[1],c[2],c[3]);}
function blend(a,b,t){return [a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t,a[2]*(1-t)+b[2]*t,1];}
function line(x1,y1,x2,y2){mgraphics.move_to(x1,y1);mgraphics.line_to(x2,y2);mgraphics.stroke();}
function oval(x,y,w,h){mgraphics.ellipse(x,y,w,h);mgraphics.stroke();}
function curve(x,y,x1,y1,x2,y2,x3,y3){mgraphics.move_to(x,y);mgraphics.curve_to(x1,y1,x2,y2,x3,y3);mgraphics.stroke();}
function path(a){mgraphics.move_to(a[0][0],a[0][1]);for(var i=1;i<a.length;i++)mgraphics.line_to(a[i][0],a[i][1]);mgraphics.stroke();}
/* scenes: k=1 at the moment of the hit, falls to 0 (rest). a=decay, v=hit strength, w=swing */
function since(s){return Date.now()-hitAt[s];}
function progress(s){var t=since(s)/DECAY[s];return t<0||t>=1?1:t;}
function strike(p){if(p<.1)return 1;var q=(1-p)/.9;return q*q*(3-2*q);}
function disc(x,y,r){mgraphics.ellipse(x-r,y-r,2*r,2*r);mgraphics.fill();}
function rays(x,y,r,len,from,to,n){for(var j=0;j<n;j++){var g=from+(to-from)*(n<2?.5:j/(n-1)),c=Math.cos(g),d=Math.sin(g);line(x+c*r,y+d*r,x+c*(r+len),y+d*(r+len));}}
/* stick: px,py grip, angle rest->hit, head drawn as a dot */
function stick(px,py,len,rest,hitA,k,head){var g=rest+(hitA-rest)*k,x=px+Math.cos(g)*len,y=py+Math.sin(g)*len;mgraphics.set_line_width(1.25);line(px,py,x,y);disc(x,y,head);mgraphics.set_line_width(.9);}
function drum(y,rx,depth,dent){
 var ry=1.9;oval(-rx,y-ry,2*rx,2*ry);
 mgraphics.move_to(-rx,y);mgraphics.line_to(-rx+.3,y+depth);mgraphics.curve_to(-rx*.55,y+depth+2.3,rx*.55,y+depth+2.3,rx-.3,y+depth);mgraphics.line_to(rx,y);mgraphics.stroke();
 if(dent>.05)curve(-rx*.6,y,-rx*.2,y+1.6*dent,rx*.2,y+1.6*dent,rx*.6,y);
}
function plate(y,w,up){curve(-w,y,-w*.45,y-2.3*up,w*.45,y-2.3*up,w,y);line(-w,y,w,y);}
function scene(kind,s){
 var p=progress(s),k=strike(p),a=(1-p)*(1-p),v=hitVel[s],ms=since(s),w=p<1?Math.cos(ms*.036)*a:0,left=swing[s]%2===1;
 mgraphics.save();mgraphics.set_line_width(.9);mgraphics.set_line_cap("round");mgraphics.set_line_join("round");
 if(kind===0){ /* kick with pedal */
  var push=1.1*k*v,r=5.6+.5*a*v;
  oval(3-r+push*.4,-.9-r,2*r,2*r);oval(3-1.6*(1+.5*a)+push*.4,-.9-1.6*(1+.5*a),3.2*(1+.5*a),3.2*(1+.5*a));
  line(-.6,4,-2,6.9);line(6.6,4,8,6.9);
  stick(-6.6,6.2,7.4,-1.74,-1.15,k,1.4);
  mgraphics.set_line_width(1.3);line(-9.3,6.9-2.2*(1-k),-4.6,6.9);mgraphics.set_line_width(.9);
 }else if(kind===3){ /* snare with stick */
  mgraphics.translate(0,.5*k);drum(1.2,6.6,3.2,k);line(-6.2,3.1,6.2,3.1);line(-4.6,7.6,4.6,7.6);
  mgraphics.translate(0,-.5*k);stick(9,-4.4,10,3.62,2.58,k,.95);
  if(a>.25)rays(-.2,.2,3.6,1.8*v,-2.75,-1.75,3);
 }else if(kind===1){ /* tom, two mallets taking turns */
  mgraphics.translate(0,.6*k);drum(-.6,5.7,6,k);line(-2.9,1.6,-2.9,5.6);line(2.9,1.6,2.9,5.6);line(-5.4,5.6,-6.8,8.4);line(5.4,5.6,6.8,8.4);
  mgraphics.translate(0,-.6*k);
  stick(-9,-4.6,7,-.5,.62,left?k:0,1.3);stick(9,-4.6,7,Math.PI+.5,Math.PI-.62,left?0:k,1.3);
 }else if(kind===4){ /* closed hat: cymbals close, the stick taps */
  var gap=1.5*(1-k);line(0,-5,0,-2.4-gap);plate(-.3-gap,6.6,1);mgraphics.save();mgraphics.translate(0,.9);mgraphics.scale(1,-1);plate(0,6.6,1);mgraphics.restore();line(0,2.8,0,7);line(0,7,-3,8.4);line(0,7,3,8.4);
  stick(9.2,-7.6,7.4,3.35,2.25,k,.85);
 }else if(kind===5){ /* open hat: the upper cymbal jumps up and swings */
  line(0,-9,0,8);
  mgraphics.save();mgraphics.translate(0,-2.7-2.1*a*v);mgraphics.rotate(.34*w*v);plate(0,6.8,1);mgraphics.restore();
  mgraphics.save();mgraphics.translate(0,2.6);mgraphics.scale(1,-1);plate(0,6.8,1);mgraphics.restore();line(0,8,-3,8.8);line(0,8,3,8.8);
  if(a>.12){var o=.8*Math.sin(ms*.05);curve(-8.3-o,-1.8,-9.3-o,-.6,-9.3-o,.6,-8.3-o,1.8);curve(8.3+o,-1.8,9.3+o,-.6,9.3+o,.6,8.3+o,1.8);}
 }else if(kind===6){ /* cymbal on a stand: the stick hits the edge, the cymbal swings */
  line(0,-.8,0,7);line(0,7,-3.6,8.6);line(0,7,3.6,8.6);
  mgraphics.save();mgraphics.translate(0,-1.6);mgraphics.rotate(-.12+.5*w*v);
  curve(-7.6,0,-3.6,-1.9,3.6,-1.9,7.6,0);curve(-7.6,0,-3.6,1.5,3.6,1.5,7.6,0);curve(-1.7,-1.4,-1.2,-3.6,1.2,-3.6,1.7,-1.4);mgraphics.restore();
  stick(9.3,-7.6,5.6,3.25,2.05,k,.9);
  if(a>.2)rays(-1,-2.4,5.2,1.9*v,-2.6,-1.7,3);
 }else if(kind===8){ /* two hands that clap */
  var open=.40*(1-k);
  for(var h=-1;h<2;h+=2){
   mgraphics.save();mgraphics.translate(0,8.4);mgraphics.scale(h,1);mgraphics.rotate(open);
   mgraphics.move_to(.6,0);mgraphics.line_to(.6,-10.4);mgraphics.curve_to(.6,-12.6,4.7,-12.6,4.7,-10.4);mgraphics.line_to(4.7,-6.6);
   mgraphics.curve_to(6.2,-8.6,7.8,-7.2,6.9,-5.6);mgraphics.curve_to(6,-4,5,-2.6,4.5,0);mgraphics.line_to(.6,0);mgraphics.stroke();
   line(2.65,-11.6,2.65,-7.6);
   mgraphics.restore();
  }
  if(a>.15)rays(0,-3.4,4.2,2.6*v,-2.5,-.64,4);
 }else{ /* effects: a sound and its echoes */
  mgraphics.set_line_width(1.7);var h=[7,5.2,3.6,2.2,1];for(var j=0;j<5;j++)line(-7+3.5*j,-h[j],-7+3.5*j,h[j]);
 }
 mgraphics.restore();
}
function paint(){
 var r=box.rect;mgraphics.save();mgraphics.scale((r[2]-r[0])/W,(r[3]-r[1])/H);
 var bg=theme("live_surface_bg",[.22,.22,.22,1]),fg=theme("live_control_fg",[.92,.92,.92,1]),accent=sound(tintAt);
 if(Math.abs(lum(bg)-lum(fg))<.32)fg=lum(bg)>.5?[.1,.1,.1,1]:[.93,.93,.93,1];if(Math.abs(lum(bg)-lum(accent))<.2)accent=fg;
 for(var s=0;s<slots;s++){
  var x=(s+.5)*W/slots,on=s===selected,e=energy(s),tile=on?accent:blend(bg,fg,s===hover?.20:.09);
  if(e>0)tile=on?blend(tile,lum(tile)>.53?[1,1,1,1]:fg,.6*e):blend(tile,accent,Math.min(1,.95*e));
  var off=s<7&&(muted>>s&1),quiet=off||(soloed&&s<7&&!(soloed>>s&1)),rest=blend(fg,accent,.5);
  if(quiet){tile=blend(bg,tile,on?.45:.35);rest=blend(bg,rest,.4);}
  rgba(tile);mgraphics.rectangle_rounded(x-10.7,1,21.4,26,3,3);mgraphics.fill();
  rgba(on||(e>.35&&!quiet)?ink(tile):rest);
  mgraphics.save();mgraphics.translate(x,badge[s]?12.5:14);mgraphics.scale(.98,.98);scene(s===4&&isClap?8:kinds[s],s);mgraphics.restore();
  if(soloed>>s&1){   /* solo: blue as in Live */
   rgba([.0,.6,1,1]);mgraphics.set_line_width(1.6);mgraphics.rectangle_rounded(x-10,1.8,20,24.4,2.4,2.4);mgraphics.stroke();
   mgraphics.rectangle_rounded(x-10.7,1,8,8,2,2);mgraphics.fill();rgba([1,1,1,1]);mgraphics.select_font_face("Arial Bold");mgraphics.set_font_size(7);mgraphics.move_to(x-9.1,7.6);mgraphics.show_text("S");rgba(on?ink(tile):rest);
  }
  if(off){   /* mute */
   rgba([.93,.3,.25,1]);mgraphics.rectangle_rounded(x+2.7,1,8,8,2,2);mgraphics.fill();rgba([1,1,1,1]);mgraphics.select_font_face("Arial Bold");mgraphics.set_font_size(7);mgraphics.move_to(x+3.8,7.6);mgraphics.show_text("M");rgba(on?ink(tile):rest);
  }
  if(s<7&&(guarded>>Math.min(s,5)&1)){   /* a padlock at the bottom left */
   rgba([.08,.08,.08,1]);mgraphics.rectangle_rounded(x-10.7,16.6,9.4,10.4,2.4,2.4);mgraphics.fill();rgba([1,1,1,1]);
   mgraphics.rectangle(x-9,21.4,6,4.2);mgraphics.fill();mgraphics.set_line_width(1.1);mgraphics.move_to(x-7.8,21.6);mgraphics.line_to(x-7.8,20);mgraphics.curve_to(x-7.8,17.7,x-4.2,17.7,x-4.2,20);mgraphics.line_to(x-4.2,21.6);mgraphics.stroke();rgba(on?ink(tile):rest);
  }
  if(badge[s]){mgraphics.select_font_face("Arial Bold");mgraphics.set_font_size(7);mgraphics.move_to(x+5.6,25.2);mgraphics.show_text(badge[s]);}
 }
 mgraphics.restore();
}
function hit(x){var r=box.rect;return Math.max(0,Math.min(slots-1,Math.floor(x*slots/(r[2]-r[0]))));}
function onclick(x,y,button,cmd,shift,caps,alt){var n=hit(x);if(alt){if(n<7)outlet(3,["flip","guard",n]);}else if(shift||cmd){if(n<7)outlet(3,["flip",shift?"solo":"mute",n]);}else if(n===selected&&n<7)play();else outlet(0,n);}   /* a click on the chosen voice plays it */
function onidle(x,y){var n=hit(x);if(n!==hover){hover=n;mgraphics.redraw();}}
function onidleout(){hover=-1;mgraphics.redraw();}
function onresize(){mgraphics.redraw();}
