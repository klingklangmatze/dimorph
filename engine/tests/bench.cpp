#include "Synth.hpp"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <algorithm>
using dimorph::Synth;
// CPU load of one instance. SPDX-License-Identifier: GPL-3.0-only
// stdin: events for kit A ("p a b", "fx t i v", "velo", "lfo") then "B" slot value lines; args: rate seconds mode outfile
// mode: idle | play | park (fader in the middle) | move (fader moving) | auto (one dial automated)
int main(int c, char** a){ double sr=atof(a[1]); int secs=atoi(a[2]); std::string mode=a[3]; Synth s; s.configure(sr); s.tempo(130);
 char l[256]; bool B=false; while(fgets(l,256,stdin)){ char k[16]; int x=0,y=0,z=0; sscanf(l,"%15s %d %d %d",k,&x,&y,&z); std::string t=k; if(t=="p")s.param(x,y); else if(t=="fx")s.fx(x,y,z); else if(t=="velo")s.veloTarget(x,y); else if(t=="lfo")s.lfoTarget(x,y,z); else if(t=="b"){s.morphKit(x,y);B=true;} }
 if(B)s.morphOn(true); const int N=128; std::vector<std::vector<double>> o(Synth::kOutputs,std::vector<double>(N)); double* p[Synth::kOutputs]; for(int i=0;i<Synth::kOutputs;i++)p[i]=o[i].data();
 FILE* f=c>4?fopen(a[4],"wb"):nullptr; const char* rows[7]={"x...x...x...x...","..x...x...x...x.","......o....x....","....x.......x...","....x.......x..o","x.o.x.o.x.o.x.o.","..x...x...x...x."};
 if(mode=="park")s.morph(.5); for(int i=0;i<200;i++)s.process(p,N);
 long n=(long)(sr*secs/N); double step=60/130./4*sr; long next=0; double worst=0,tot=0; long pos=0; int q=0;
 for(long i=0;i<n;i++){ auto t0=std::chrono::steady_clock::now(); if(mode!="idle"&&pos>=(long)(q*step)){ for(int v=0;v<7;v++)if(rows[v][q%16]!='.')s.trigger(v,60,rows[v][q%16]=='x'?112:72); q++; }
  if(mode=="move")s.morph(.5-.5*std::cos(i*.01)); if(mode=="auto"&&i%4==0)s.param(150+0,(int)(60+40*std::sin(i*.02)));
  s.process(p,N); double d=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count(); tot+=d; worst=std::max(worst,d); pos+=N; if(f)for(int ch=0;ch<Synth::kOutputs;ch++)fwrite(p[ch],8,N,f); }
 printf("%.2f %% (worst block %.1f %%)\n",100*tot/(n*N/sr),100*worst/(N/sr)); }
