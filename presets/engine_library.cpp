#include <atomic>
#include <memory>
#include <vector>
#define private public // for the checks only
#include "Synth.hpp"
#include <vector>
using dimorph::Synth;
extern "C" {
__attribute__((visibility("default"))) void weigh(void*s,double*r){((Synth*)s)->weigh(r);}
__attribute__((visibility("default"))) void mutev(void*s,int m){((Synth*)s)->muteVoices(m);}
__attribute__((visibility("default"))) void rawlfo(void*s,int v,int p){auto x=(Synth*)s;x->lfoT[v]=p;x->fresh=1;}
__attribute__((visibility("default"))) void rawvelo(void*s,int v,int p){auto x=(Synth*)s;x->veloT[v]=p;x->fresh=1;}

__attribute__((visibility("default"))) void* mk(double sr){auto s=new Synth;s->configure(sr);return s;}
__attribute__((visibility("default"))) void del(void*s){delete (Synth*)s;}
__attribute__((visibility("default"))) void par(void*s,int p,int v){((Synth*)s)->param(p,v);}
__attribute__((visibility("default"))) void fx(void*s,int t,int i,int v){((Synth*)s)->fx(t,i,v);}
__attribute__((visibility("default"))) void lfo(void*s,int v,int tv,int t){((Synth*)s)->lfoTarget(v,tv,t);}
__attribute__((visibility("default"))) void velo(void*s,int v,int t){((Synth*)s)->veloTarget(v,t);}
__attribute__((visibility("default"))) void trig(void*s,int v,int n,int vel){((Synth*)s)->trigger(v,n,vel);}
__attribute__((visibility("default"))) void tempo(void*s,double b){((Synth*)s)->tempo(b);}
__attribute__((visibility("default"))) void run(void*s,double*l,double*r,long n){for(long i=0;i<n;i+=64)((Synth*)s)->process(l+i,r+i,n-i<64?n-i:64);}
__attribute__((visibility("default"))) void morphkit(void*s,int i,int v){((Synth*)s)->morphKit(i,v);}
__attribute__((visibility("default"))) void hold(void*s,int on){((Synth*)s)->hold(on);}
__attribute__((visibility("default"))) void morphon(void*s,int on){((Synth*)s)->morphOn(on);}
__attribute__((visibility("default"))) void morph(void*s,double m){((Synth*)s)->morph(m);}
}
