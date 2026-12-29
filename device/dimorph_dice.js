/* Three dice: subtle, medium, wild. The name of the box says for what: TWX_Dice1 to 6 for a voice, TWX_DiceKit for all.
   Click: roll. Shift-click: back to the sound before. in: heard r g b   out: roll <voice 0-5, 6 = kit> <1-3> | unroll   SPDX-License-Identifier: GPL-3.0-only */
autowatch=0;inlets=1;outlets=1;
mgraphics.init();mgraphics.relative_coords=0;mgraphics.autofill=0;
var which=/DiceKit/.test(box.varname)?6:Number(/Dice(\d)/.exec(box.varname)[1])-1,over=-1,thrown=-1,since=0,timer=null;
var PIPS=[[[0,0]],[[-1,-1],[1,1]],[[-1,-1],[0,0],[1,1]]];
var lamp=[1,.388,.498];   /* the color of the sound you hear, between those of A and B */
function heard(r,g,b){lamp=[r,g,b];if(Date.now()-since<420)mgraphics.redraw();}
function theme(id,f){try{var c=max.getcolor(id);if(c&&c.length>=4&&c[3]>0)return c;}catch(e){}return f;}
function size(){return [box.rect[2]-box.rect[0],box.rect[3]-box.rect[1]];}
function paint(){
 var s=size(),a=Math.min(s[1]-1,s[0]/3-2),bg=theme("live_control_bg",[.13,.13,.13,1]),fg=theme("live_control_fg",[.85,.85,.85,1]),A=lamp,i,j,t,c,p;
 for(i=0;i<3;i++){
  t=i===thrown?Math.max(0,1-(Date.now()-since)/350):0;c=t>0?A:i===over?[bg[0]*.8+fg[0]*.2,bg[1]*.8+fg[1]*.2,bg[2]*.8+fg[2]*.2]:bg;p=t>0?[0,0,0]:fg;
  mgraphics.save();mgraphics.translate((i+.5)*s[0]/3,s[1]/2);if(t>0)mgraphics.rotate(t*t*3.1);
  mgraphics.set_source_rgba(0,0,0,1);mgraphics.rectangle_rounded(-a/2,-a/2,a,a,3,3);mgraphics.fill();
  mgraphics.set_source_rgba(c[0],c[1],c[2],1);mgraphics.rectangle_rounded(-a/2+1,-a/2+1,a-2,a-2,2.4,2.4);mgraphics.fill();
  mgraphics.set_source_rgba(p[0],p[1],p[2],1);for(j=0;j<PIPS[i].length;j++){mgraphics.ellipse(PIPS[i][j][0]*a*.25-1.3,PIPS[i][j][1]*a*.25-1.3,2.6,2.6);mgraphics.fill();}
  mgraphics.restore();
 }
}
function turn(){mgraphics.redraw();if(Date.now()-since>420&&timer)timer.cancel();}
function hit(x){return Math.max(0,Math.min(2,Math.floor(x*3/size()[0])));}
function onclick(x,y,button,cmd,shift){
 if(shift){outlet(0,"unroll");return;}
 thrown=hit(x);since=Date.now();if(!timer){timer=new Task(turn,this);timer.interval=30;}timer.repeat();outlet(0,"roll",which,thrown+1);
}
function onidle(x,y){var n=hit(x);if(n!==over){over=n;mgraphics.redraw();}}
function onidleout(){over=-1;mgraphics.redraw();}
function onresize(){mgraphics.redraw();}
