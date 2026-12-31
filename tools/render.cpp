#include "../src/native/zedy_audio.cpp"
#include <iostream>
#include <random>
#include <ctime>
#include <cstdio>
#include <sstream>
using namespace std;
struct Event {int frame,ch,key,vel;};
long rss(){ifstream f("/proc/self/statm");long a=0,b=0;f>>a>>b;return b*4;}
int main(int argc,char** argv){
 if(argc<3)return 2;
 string mode=argv[2];auto p=zk_new();if(zk_font(p,argv[1]))return 3;
 int seconds=mode=="dense"?600:3;
 vector<Event> ev;
 auto add=[&](int f,int c,int k,int v){ev.push_back({f,c,k,v});};
 if(mode=="dense"){
  mt19937 gen(741);
  for(int t=0;t<seconds*rate;t+=rate/32){
   if(t%rate==0)add(t,0,-1,(t/rate)%4==3?0:127);
   for(int j=0;j<3;j++){int k=21+gen()%88;add(t,0,k,80+gen()%48);add(t+rate/50,0,k,0);}
  }
 }else if(mode=="short"){add(0,0,60,127);add(rate/10,0,60,0);}
 else if(mode=="steal"||mode=="128"||mode=="88"){
  int count=mode=="88"?88:128;
  for(int j=0;j<count;j++)add(0,j/88,j%88+21,127);
  if(mode=="steal")for(int j=0;j<300;j++)add(rate/8+j*32,2+j/88,21+j%88,127);
  if(mode=="88")ev.insert(ev.begin(),{0,0,-1,127});
 }else if(mode=="hot"){for(int j=0;j<16;j++)add(0,j+10,60,127);}
 else {ifstream f(mode);if(!f)return 4;Event e;while(f>>e.frame>>e.ch>>e.key>>e.vel){add(e.frame,e.ch,e.key,e.vel);seconds=max(seconds,e.frame/rate+4);}}
 stable_sort(ev.begin(),ev.end(),[](auto a,auto b){return a.frame<b.frame;});
 zk_velocity_ceiling(p,127);zk_config(p,100,mode!="hot",0,mode=="hot"?12:0,mode=="hot"?12:0,mode=="hot"?12:0,0,0);
 vector<double> us(seconds*rate/256+100);us.clear();float peak=0,jump=0,prev[2]{},stats[5]{};int cpuLate=0;double worstCPU=0;int late=0,full=0,last=0,mx=0;size_t idx=0;
 ofstream wav;if(argc>3){wav.open(argv[3],ios::binary);wav.write("RIFF",4);auto w=[&](int x,int n=4){wav.write((char*)&x,n);};w(seconds*rate*4+36);wav.write("WAVEfmt ",8);w(16);w(1,2);w(2,2);w(rate);w(rate*4);w(4,2);w(16,2);wav.write("data",4);w(seconds*rate*4);}
 long start=0,finish=0;float l[256],r[256];
 for(int t=0;t<seconds*rate;){
  int n=min(256,seconds*rate-t);if(t>=rate&&!start)start=rss();
  timespec before{},after{};clock_gettime(CLOCK_THREAD_CPUTIME_ID,&before);auto a=chrono::steady_clock::now();int at=0;
  while(idx<ev.size()&&ev[idx].frame<t+n){
   auto e=ev[idx++];int pos=max(0,e.frame-t);
   if(pos>at)zk_render(p,pos-at,l+at,r+at);at=pos;
   if(e.key<0)zk_cc(p,e.ch,64,e.vel);else if(e.vel)zk_on(p,e.ch,e.key,e.vel);else zk_off(p,e.ch,e.key);
  }
  zk_render(p,n-at,l+at,r+at);
  double dt=chrono::duration<double,micro>(chrono::steady_clock::now()-a).count();clock_gettime(CLOCK_THREAD_CPUTIME_ID,&after);
  double cpu=(after.tv_sec-before.tv_sec)*1e6+(after.tv_nsec-before.tv_nsec)*.001;
  worstCPU=max(cpu,worstCPU);cpuLate+=cpu>256e6/rate;
  us.push_back(dt);late+=dt>256e6/rate;
  zk_stats(p,stats);mx=max(mx,int(stats[4]));
  for(int i=0;i<n;i++)for(int c=0;c<2;c++){float x=c?r[i]:l[i];if(!isfinite(x))return 5;peak=max(peak,abs(x));full+=abs(x)>=1; jump=max(jump,abs(x-prev[c]));prev[c]=x;if(abs(x)>1e-5)last=t+i;if(wav.is_open()){int16_t y=int16_t(clamp(x,-1.f,1.f)*32767);wav.write((char*)&y,2);}}
  t+=n;
 }
 finish=rss();zk_cc(p,0,64,0);if(mode=="dense")for(int i=0;i<rate*20/256;i++)zk_render(p,256,l,r);
 zk_stats(p,stats);zk_delete(p);sort(us.begin(),us.end());
 cout<<mode<<" peak "<<peak<<" jump "<<jump<<" full "<<full<<" p50/p99/max_us "<<us[us.size()/2]<<" "<<us[us.size()*99/100]<<" "<<us.back()<<" cpuMax_us "<<worstCPU<<" cpuOver "<<cpuLate<<" late "<<late<<" voices "<<mx<<" end "<<stats[4]<<" last_ms "<<last*1000./rate<<" rssKiB "<<start<<" "<<finish<<endl;
 return (mode=="dense"&&stats[4])||(mode=="88"&&peak>.891251f);
}
