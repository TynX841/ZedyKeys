#include <cstdio>
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <memory>
#if defined(__SSE__) || defined(_M_X64)
#include <xmmintrin.h>
#if defined(__SSE2__)
#include <emmintrin.h>
#endif
#endif
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <mmsystem.h>
#define API extern "C" __declspec(dllexport)
#else
#include <dlfcn.h>
#define API extern "C" __attribute__((visibility("default")))
#endif

namespace {
constexpr int rate=48000, maxVoices=256;
constexpr float pi=3.14159265358979323846f;
using Byte=std::vector<uint8_t>;
uint16_t u16(const Byte& b,size_t p){if(p+2>b.size())throw std::runtime_error("SF2");return uint16_t(b[p]|(uint16_t(b[p+1])<<8));}
uint32_t u32(const Byte& b,size_t p){return uint32_t(u16(b,p))|(uint32_t(u16(b,p+2))<<16);}
uint32_t read32(std::istream& f){unsigned char b[4];if(!f.read(reinterpret_cast<char*>(b),4))throw std::runtime_error("SF2");return b[0]|(uint32_t(b[1])<<8)|(uint32_t(b[2])<<16)|(uint32_t(b[3])<<24);}
std::string four(std::istream& f){char b[4];if(!f.read(b,4))throw std::runtime_error("SF2");return std::string(b,4);}
float db(float v){return std::pow(10.f,v/20.f);}
float seconds(int t){return t<=-32768?0.f:std::clamp(std::exp2(t/1200.f),0.f,60.f);}
struct Gen {
    std::array<int,61> v{};
    std::array<bool,61> has{};
    int kl=0,kh=127,vl=0,vh=127;
    void put(int k,int a){
        if(k==43){kl=a&255;kh=(a>>8)&255;}
        else if(k==44){vl=a&255;vh=(a>>8)&255;}
        else if(k>=0&&k<61){has[k]=true;v[k]=int16_t(a);}
    }
    int get(int k,int d=0)const{return has[k]?v[k]:d;}
};
Gen overlay(const Gen& a,const Gen& b){
    Gen r=a;
    for(int k=0;k<61;k++)if(b.has[k]){r.has[k]=true;r.v[k]=b.v[k];}
    r.kl=std::max(a.kl,b.kl);r.kh=std::min(a.kh,b.kh);
    r.vl=std::max(a.vl,b.vl);r.vh=std::min(a.vh,b.vh);
    return r;
}
struct Sample {uint32_t start,end,ls,le,sr;int root,correction,link,type;};
constexpr float damperSeconds(int key){
    return key<=60 ? 1.f-.5f*(key-21)/39.f : .5f-.3f*(key-60)/24.f;
}
struct Region {
    int start,end,ls,le,mode,vl,vh,key,exclusive;
    float step,gain,l,r,delay,attack,hold,decay,sustain,release,filter;
    int blendFrames=0;
};
struct Bank {
    std::vector<int16_t> pcm;
    Byte pcm24;
    std::array<std::vector<Region>,128> notes;
};
void chunks(std::istream& f,uint64_t end,std::map<std::string,Byte>& data,std::vector<int16_t>& pcm,Byte& pcm24,int depth){
    if(depth>3)throw std::runtime_error("SF2 nesting");
    while(uint64_t(f.tellg())+8<=end){
        auto id=four(f);uint64_t n=read32(f),at=uint64_t(f.tellg());
        if(n>end-at||at+n+(n&1)>end)throw std::runtime_error("SF2 size");
        if(id=="LIST"){
            if(n<4)throw std::runtime_error("SF2 list");
            auto kind=four(f);
            if(kind=="pdta"||kind=="sdta")chunks(f,at+n,data,pcm,pcm24,depth+1);
        }else if(id=="smpl"){
            if(n<2||n%2||n>1500000000||!pcm.empty())throw std::runtime_error("SF2 samples");
            pcm.resize(size_t(n/2));
            if(!f.read(reinterpret_cast<char*>(pcm.data()),std::streamsize(n)))throw std::runtime_error("SF2 samples");
        }else if(id=="sm24"){
            if(n>750000000||!pcm24.empty())throw std::runtime_error("SF2 sm24");
            pcm24.resize(size_t(n));if(!f.read(reinterpret_cast<char*>(pcm24.data()),std::streamsize(n)))throw std::runtime_error("SF2 sm24");
        }else if(id=="phdr"||id=="pbag"||id=="pgen"||id=="inst"||id=="ibag"||id=="igen"||id=="shdr"){
            if(n>32000000||data.count(id))throw std::runtime_error("SF2 metadata");
            auto& b=data[id];b.resize(size_t(n));
            if(!f.read(reinterpret_cast<char*>(b.data()),std::streamsize(n)))throw std::runtime_error("SF2 metadata");
        }
        f.seekg(std::streamoff(at+n+(n&1)));
        if(!f)throw std::runtime_error("SF2 seek");
    }
}
std::vector<Gen> zones(const Byte& bags,const Byte& gens,int first,int last){
    if(first<0||last<first||size_t(last)*4+4>bags.size()||last-first>16384)throw std::runtime_error("SF2 bags");
    std::vector<Gen> out;
    for(int i=first;i<last;i++){
        size_t a=u16(bags,size_t(i)*4),b=u16(bags,size_t(i+1)*4);
        if(b<a||b*4>gens.size()||b-a>512)throw std::runtime_error("SF2 generators");
        Gen g;
        for(size_t j=a;j<b;j++)g.put(u16(gens,j*4),u16(gens,j*4+2));
        out.push_back(g);
    }
    return out;
}
std::shared_ptr<Bank> load(const char* path){
    std::ifstream f(std::filesystem::u8path(path),std::ios::binary);
    if(!f||four(f)!="RIFF")throw std::runtime_error("SF2 RIFF");
    uint64_t end=uint64_t(read32(f))+8;
    if(four(f)!="sfbk")throw std::runtime_error("SF2 sfbk");
    f.seekg(0,std::ios::end);if(end>uint64_t(f.tellg()))throw std::runtime_error("SF2 truncated");f.seekg(12);
    auto bank=std::make_shared<Bank>();std::map<std::string,Byte> d;
    chunks(f,end,d,bank->pcm,bank->pcm24,0);
    if(bank->pcm24.size()!=bank->pcm.size())bank->pcm24.clear();
    auto& ph=d.at("phdr");auto& pb=d.at("pbag");auto& pg=d.at("pgen");
    auto& ih=d.at("inst");auto& ib=d.at("ibag");auto& ig=d.at("igen");auto& sh=d.at("shdr");
    if(ph.size()<76||ph.size()%38||ih.size()<44||ih.size()%22||sh.size()<92||sh.size()%46||pb.size()%4||pg.size()%4||ib.size()%4||ig.size()%4||bank->pcm.empty())throw std::runtime_error("SF2 hydra");
    size_t chosen=0;
    for(size_t p=0;p+76<=ph.size();p+=38)if(u16(ph,p+20)==0&&u16(ph,p+22)==0){chosen=p;break;}
    auto pres=zones(pb,pg,u16(ph,chosen+24),u16(ph,chosen+62));
    Gen presetGlobal;
    size_t resolved=0;
    for(auto raw:pres){
        if(!raw.has[41]){presetGlobal=overlay(presetGlobal,raw);continue;}
        auto preset=overlay(presetGlobal,raw);int id=preset.get(41);
        size_t inst=size_t(id)*22;
        if(id<0||inst+44>ih.size())throw std::runtime_error("SF2 instrument");
        auto iz=zones(ib,ig,u16(ih,inst+20),u16(ih,inst+42));Gen instGlobal;
        for(auto rawI:iz){
            if(!rawI.has[53]){instGlobal=overlay(instGlobal,rawI);continue;}
            auto in=overlay(instGlobal,rawI);
            auto add=[&](int k,int def=0){return in.get(k,def)+preset.get(k,0);};
            int sid=in.get(53);size_t pos=size_t(sid)*46;
            if(sid<0||pos+92>sh.size())throw std::runtime_error("SF2 sample id");
            Sample sm{u32(sh,pos+20),u32(sh,pos+24),u32(sh,pos+28),u32(sh,pos+32),u32(sh,pos+36),sh[pos+40],int(int8_t(sh[pos+41])),u16(sh,pos+42),u16(sh,pos+44)};
            if((sm.type!=1&&sm.type!=2&&sm.type!=4&&sm.type!=8)||sm.sr<4000||sm.sr>192000)continue;
            auto off=[&](uint32_t v,int a,int b){return int64_t(v)+in.get(a)+32768ll*in.get(b);};
            int64_t start=off(sm.start,0,4),endp=off(sm.end,1,12),ls=off(sm.ls,2,45),le=off(sm.le,3,50);
            if(start<0||endp<=start+1||endp>int64_t(bank->pcm.size()))continue;
            int mode=in.get(54)&3;if(ls<start||le<=ls+2||le>endp){mode=0;ls=start;le=endp;}
            int root=in.get(58,sm.root<=127?sm.root:60);
            int kmin=std::max(in.kl,preset.kl),kmax=std::min(in.kh,preset.kh);
            int vmin=std::max(in.vl,preset.vl),vmax=std::min(in.vh,preset.vh);
            kmin=std::max(0,kmin);kmax=std::min(127,kmax);
            vmin=std::max(0,vmin);vmax=std::min(127,vmax);
            if(vmin>vmax)continue;
            float pan=std::clamp(add(17)/500.f,-1.f,1.f);
            if((sm.type&7)==4)pan=-1.f;
            if((sm.type&7)==2)pan=1.f;
            float cutoff=std::clamp(8.176f*std::exp2(add(8,13500)/1200.f),30.f,20000.f);
            for(int key=kmin;key<=kmax;key++){
                int played=in.get(46,key);
                Region r{int(start),int(endp),int(ls),int(le),mode,vmin,vmax, key,in.get(57),
                    float(sm.sr)/rate*std::exp2(((played-root)*in.get(56,100)+100*add(51)+add(52)-sm.correction)/1200.f),
                    db(-std::clamp(add(48),0,1440)/10.f)*.19f,
                    std::cos((pan+1)*pi/4),std::sin((pan+1)*pi/4),
                    seconds(add(33,-12000)),std::max(.003f,seconds(add(34,-12000))),
                    seconds(add(35,-12000)+(60-key)*add(39)),
                    seconds(add(36,-12000)+(60-key)*add(40)),
                    db(-std::clamp(add(37),0,1440)/10.f),
                    key>89?0.f:std::exp(-6.907755f/(rate*damperSeconds(key))),
                    1.f-std::exp(-2*pi*cutoff/rate)};
                if(mode==1||mode==3){
                    const auto* data=bank->pcm.data();
                    int slope=0;
                    int width=std::min({96,r.ls-r.start,(r.le-r.ls)/2});
                    for(int i=1;i<=std::min(16,width);++i){
                        slope=std::max({slope,std::abs(data[r.le-i]-data[r.le-i-1]),
                                        std::abs(data[r.ls+i]-data[r.ls+i-1])});
                    }
                    int jump=std::abs(data[r.le-1]-data[r.ls]);
                    if(width>=16&&jump>std::max(96,4*slope))r.blendFrames=width;
                }
                if(!std::isfinite(r.step)||r.step<.0001f||r.step>64.f)continue;
                if(++resolved>100000||bank->notes[key].size()>256)throw std::runtime_error("SF2 regions");
                bank->notes[key].push_back(r);
            }
        }
    }
    if(!resolved)throw std::runtime_error("No piano preset");
    return bank;
}
struct Voice {
    const Region* z=nullptr;
    int ch=0,key=0;bool held=false,releasing=false;
    double pos=0;float age=0,env=0,rel=0,vel=0,lp=0,lastL=0,lastR=0;
    float damper=0,tail=1,body=0,decay=1,shade=1;
    int fadeLeft=0;float level=0;bool wrapped=false;
    uint64_t order=0;
};

struct Capture {
    static constexpr unsigned N=256;
    struct Block {uint64_t time,elapsed,frame;unsigned count,voices;float data[2048][10];};
    std::array<Block,N> blocks{};
    std::atomic<unsigned> write{0},read{0},lost{0};
    Block* current=nullptr;
    unsigned offset=0;
    bool bypass=false;
    void begin(int n,uint64_t cursor){
        unsigned i=write.load(std::memory_order_relaxed);
        if(n>2048||i-read.load(std::memory_order_acquire)>=N){++lost;current=nullptr;return;}
        current=&blocks[i%N];offset=0;current->frame=cursor;current->count=n;
        for(int j=0;j<n;j++){current->data[j][0]=0;current->data[j][1]=0;}
    }
    void tap(int i,int stage,float x,float y) noexcept {
        if(current){auto d=current->data[offset+i];d[stage]=x;d[stage+1]=y;}
    }
};
struct FX {
    Capture* capture=nullptr;
    std::array<std::array<float,2304>,4> room{};
    int taps[4]{1423,1601,1867,2131},index[4]{};
    float wet=0,wetTarget=.05f;
    float volume=.53f,master=0,automatic=1,rms=0,cho=0,wetC=0;
    bool limit=true,norm=true;
    std::array<float,4> eq{1,1,1,1},goal{1,1,1,1};
    float dc[2]{},previous[2]{},protection=1;
    float low[2]{},mid[2]{},high[2]{};
    std::array<float,2048> chorusL{},chorusR{};
    size_t cp=0;float phase=0,peak=0,reduction=0;
    std::array<float,96> lookL{},lookR{},lookA{};
    size_t lookPos=0;float lookPeak=0,limGain=1;
    int warning=0;int64_t ttl=0;
    float a=1-std::exp(-2*pi*180/rate),b=1-std::exp(-2*pi*2400/rate),c=1-std::exp(-2*pi*4800/rate);
    void config(int v,int lim,int normal,int bass,int middle,int treble,int bright,int chorus){
        volume=std::clamp(v,0,100)*.018f;limit=lim;norm=normal;
        goal={db(std::clamp(bass,-12,12)),db(std::clamp(middle,-12,12)),db(std::clamp(treble,-12,12)),db(std::clamp(bright,-12,12))};
        cho=std::clamp(chorus,0,100)*.0035f;
    }
    void reset(){automatic=1;rms=0;}
    void clear(){for(auto& buf:room)buf.fill(0);chorusL.fill(0);chorusR.fill(0);lookL.fill(0);lookR.fill(0);lookA.fill(0);lookPos=0;lookPeak=0;limGain=1;for(int i=0;i<2;i++)low[i]=mid[i]=high[i]=0;}
    void process(float* l,float* r,int n){
        if(n<=0)return;
        float target=norm?(rms>.009f?std::clamp(.090f/rms,.25f,1.55f):automatic):1.f;
        automatic+=(target-automatic)*(1-std::exp(-n/(rate*(target<automatic?.075f:1.75f))));
        float gain=volume*automatic,energy=0,p=0,red=0;int warn=0;
        constexpr float slow=.0015f, smooth=.002f;
        for(int i=0;i<n;i++){
            float x=l[i],y=r[i];energy+=(x*x+y*y)*.5f;
            dc[0]=x-previous[0]+.999216f*dc[0];previous[0]=x;x=dc[0];
            dc[1]=y-previous[1]+.999216f*dc[1];previous[1]=y;y=dc[1];
            for(int k=0;k<4;k++)eq[k]+=(goal[k]-eq[k])*slow;
            float q[2]{x,y};
            for(int k=0;k<2;k++){
                low[k]+=a*(q[k]-low[k]);mid[k]+=b*(q[k]-mid[k]);high[k]+=c*(q[k]-high[k]);
                q[k]=eq[0]*low[k]+eq[1]*(mid[k]-low[k])+eq[2]*(q[k]-mid[k])+(eq[3]-1)*(q[k]-high[k]);
            }
            x=q[0];y=q[1];wetC+=(cho-wetC)*slow;
            if(wetC>.00001f||cho>0){
            chorusL[cp]=x;chorusR[cp]=y;
            float mod=310+90*std::sin(phase),mod2=350-100*std::sin(phase);
            phase+=2*pi*.43f/rate;if(phase>2*pi)phase-=2*pi;
            auto delayed=[&](const auto& buf,float d){int k=int(d);float f=d-k;return buf[(cp+2048-k)%2048]*(1-f)+buf[(cp+2047-k)%2048]*f;};
            float cx=delayed(chorusL,mod),cy=delayed(chorusR,mod2);cp=(cp+1)%2048;
            x+=wetC*cx;y+=wetC*cy;
            }else if(wetC!=0){wetC=0;chorusL.fill(0);chorusR.fill(0);}
            wet+=(wetTarget-wet)*slow;
            float a0=room[0][index[0]],a1=room[1][index[1]],a2=room[2][index[2]],a3=room[3][index[3]];
            float sum=(a0+a1+a2+a3)*.5f;
            float feedback[4]{a0,a1,a2,a3};
            for(int j=0;j<4;j++){
                room[j][index[j]]=(j&1?y:x)*.28f+.64f*(feedback[j]-sum);
                if(++index[j]==taps[j])index[j]=0;
            }
            x+=(a0+a2-x)*wet;y+=(a1+a3-y)*wet;
            master+=(gain-master)*smooth;x*=master;y*=master;
            if(capture)capture->tap(i,4,x,y);
            float amp=std::max(std::abs(x),std::abs(y));
            float oldAmp=lookA[lookPos],oldX=lookL[lookPos],oldY=lookR[lookPos];
            float ahead=std::max(lookPeak,amp);
            lookA[lookPos]=amp;lookL[lookPos]=x;lookR[lookPos]=y;lookPos=(lookPos+1)%lookA.size();
            if(amp>=lookPeak)lookPeak=amp;
            else if(oldAmp>=lookPeak)lookPeak=*std::max_element(lookA.begin(),lookA.end());
            protection+=((limit?1.f:0.f)-protection)*.002f;
            float ceiling=.8912508f-.045f*protection;
            float want=ahead>ceiling?ceiling/ahead:1.f;
            if(want<limGain)limGain+=(want-limGain)*.115f;
            else limGain+=std::min(want-limGain,(1-limGain)*.00016f);
            float scale=std::min(limGain,oldAmp>.8912508f?.8912508f/oldAmp:1.f);
            if(capture&&capture->bypass)scale=1;
            x=oldX*scale;y=oldY*scale;red=std::max(red,1-scale);
            if(scale<.999f)warn=std::max(warn,limit?1:2);
            if(capture)capture->tap(i,6,x,y);
            p=std::max({p,std::abs(x),std::abs(y)});l[i]=x;r[i]=y;
        }
        float level=std::sqrt(energy/n);
        if(level>.006f)rms+=(level-rms)*(1-std::exp(-n/(rate*(level>rms?.04f:.45f))));
        for(int k=0;k<2;k++){
            if(std::abs(low[k])<1e-18f)low[k]=0;
            if(std::abs(mid[k])<1e-18f)mid[k]=0;
            if(std::abs(high[k])<1e-18f)high[k]=0;
        }
        peak=std::max(p,peak*std::exp(-n/(rate*.24f)));reduction=std::max(red,reduction*std::exp(-n/(rate*.3f)));
        if(warn){warning=std::max(warn,warning);ttl=rate*12/10;}else if((ttl-=n)<=0){warning=0;ttl=0;}
    }
};
class Engine {
public:
    std::unique_ptr<Capture> debug;
    struct Event {uint64_t frame; int kind; int a[8];};
    static constexpr unsigned capacity=4096;
    static_assert(std::atomic<uint64_t>::is_always_lock_free && std::atomic<float>::is_always_lock_free && std::atomic<unsigned>::is_always_lock_free);
    std::array<Event,capacity> queue{};
    alignas(64) std::atomic<unsigned> head{0},tail{0},panic{0};
    std::atomic<uint64_t> frame{0};
    std::array<std::atomic<float>,5> meters{};
    Engine(){for(auto& x:meters)x.store(0);}
    uint64_t cursor=0,lastDue=0;
    int frames=0,periods=0;
    int send(Event e) noexcept {
        unsigned w=head.load(std::memory_order_relaxed),r=tail.load(std::memory_order_acquire);
        if(w-r>=capacity){panic.store(1);return -1;}
        if(w!=r && e.frame<lastDue)return -2;
        lastDue=e.frame;queue[w%capacity]=e;head.store(w+1,std::memory_order_release);return 0;
    }
    void apply(const Event& e) noexcept {
        auto a=e.a;
        switch(e.kind){
        case 0:noteOn(a[0],a[1],a[2]);break;
        case 1:noteOff(a[0],a[1]);break;
        case 2:control(a[0],a[1],a[2]);break;
        case 3:all(a[0]);break;
        case 4:fx.config(a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7]);break;
        case 6:fx.wetTarget=std::clamp(a[0],0,100)*.01f;break;
        case 5:velocityCeiling=std::clamp(a[0],80,127);break;
        }
    }
    void publish() noexcept {
        meters[0]=fx.peak;meters[1]=float(fx.warning);meters[2]=fx.automatic;meters[3]=fx.reduction;
        meters[4]=float(std::count_if(voices.begin(),voices.end(),[](auto& v){return v.z!=nullptr;}));
    }
    void run(float* left,float* right,int n,bool bus=false) noexcept {
#if defined(__SSE__) || defined(_M_X64)
        unsigned csr=_mm_getcsr();_mm_setcsr(csr|0x8040);
#endif
        auto end=cursor+n;
        frame.store(end,std::memory_order_release);
        unsigned r=tail.load(std::memory_order_relaxed),w=head.load(std::memory_order_acquire);
        auto part=[&](int size){
            if(size<=0)return;
            if(bus)fx.process(left,right,size);else render(left,right,size);
            if(debug)debug->offset+=size;
            left+=size;right+=size;cursor+=size;
        };
        if(panic.exchange(0)){r=w;all(-1);}
        while(r!=w){
            auto& e=queue[r%capacity];
            if(e.frame>=end)break;
            if(e.frame>cursor)part(int(e.frame-cursor));
            apply(e);++r;
        }
        tail.store(r,std::memory_order_release);
        part(int(end-cursor));publish();
#if defined(__SSE__) || defined(_M_X64)
        _mm_setcsr(csr);
#endif
    }
    std::shared_ptr<Bank> bank;
    std::array<Voice,maxVoices*2> voices{};

    std::array<bool,32> pedal{};
    int velocityCeiling=127;
    uint64_t serial=0;

    FX fx;float click=0,clickPhase=0,clickFreq=950,clickLevel=0;
    std::array<float,2048> l{},r{};
#ifdef _WIN32
    HWAVEOUT wave=nullptr;HANDLE event=nullptr;std::thread thread;std::atomic<bool> running{false};
    std::vector<std::vector<int16_t>> buffers;std::vector<WAVEHDR> headers;
#else
    struct Spec {int freq;uint16_t format;uint8_t channels,silence;uint16_t samples,padding;uint32_t size;void(*cb)(void*,uint8_t*,int);void* user;};
    void* dl=nullptr;uint32_t device=0;
    int(*init)(uint32_t)=nullptr;void(*quit)(uint32_t)=nullptr;uint32_t(*open)(const char*,int,const Spec*,Spec*,int)=nullptr;void(*pause)(uint32_t,int)=nullptr;void(*closeDev)(uint32_t)=nullptr;
#endif
    ~Engine(){stop();}
    static_assert((maxVoices&(maxVoices-1))==0);
    std::array<unsigned,maxVoices*2> winner{};
    bool indexed=false;
    unsigned choose(unsigned x,unsigned y) const noexcept {
        const auto& a=voices[x];const auto& b=voices[y];
        if(!a.z)return x;
        if(!b.z)return y;
        auto rank=[](const Voice& v){return v.releasing?0:v.held?2:1;};
        if(rank(a)!=rank(b))return rank(a)<rank(b)?x:y;
        float sa=a.age?a.level:1.f,sb=b.age?b.level:1.f;
        if(sa!=sb)return sa<sb?x:y;
        return a.order<=b.order?x:y;
    }
    void changed(Voice& v) noexcept {
        if(!indexed)return;
        unsigned index=unsigned(&v-voices.data());
        if(index>=maxVoices)return;
        for(unsigned j=(index+maxVoices)/2;j;j/=2)
            winner[j]=choose(winner[2*j],winner[2*j+1]);
    }
    Voice* allocateVoice() noexcept {
        if(!indexed){
            for(int j=0;j<maxVoices;j++)if(!voices[j].z)return &voices[j];
            for(int j=0;j<maxVoices;j++)winner[maxVoices+j]=j;
            for(int j=maxVoices-1;j>0;j--)winner[j]=choose(winner[2*j],winner[2*j+1]);
            indexed=true;
        }
        Voice* slot=&voices[winner[1]];
        fade(*slot);
        return slot;
    }
    void fade(const Voice& v){
        if(!v.age)return;
        auto begin=voices.begin()+maxVoices;
        auto to=std::find_if(begin,voices.end(),[](auto& f){return !f.z;});
        if(to==voices.end())to=std::min_element(begin,voices.end(),[](auto&a,auto&b){return a.level*a.fadeLeft<b.level*b.fadeLeft;});
        *to=v;to->fadeLeft=192;to->held=false;
    }
    void release(Voice& v){if(v.z&&!v.releasing&&!v.fadeLeft&&v.key<=89){v.releasing=true;v.rel=1.f;changed(v);}}
    void all(int ch){
        indexed=false;
        for(auto& v:voices)if(v.z&&!v.fadeLeft&&(ch<0||v.ch==ch)){fade(v);v={};}
        if(ch<0){pedal.fill(false);click=0;}
    }
    void noteOn(int ch,int key,int vel){
        if(ch<0||ch>=32||key<0||key>=128)return;
        if(!vel){noteOff(ch,key);return;}
        if(ch==9){click=.26f*vel/127.f;clickFreq=key==76?1500:970;return;}
        if(!bank)return;
        float mapped=vel;
        if(vel>72)mapped=72.f+(vel-72)*(velocityCeiling-72)/55.f;
        int layer=int(std::round(mapped));
        const auto& regions=bank->notes[key];
        if(std::none_of(regions.begin(),regions.end(),[&](const Region& z){return layer>=z.vl&&layer<=z.vh;}))layer=vel;
        float strength=std::pow(mapped/127.f,1.6f);
        int lower=layer,upper=layer;float blend=0;
        for(auto& region:regions){
            int edge=region.vh;
            if(edge>=127||std::abs(mapped-edge-.5f)>4)continue;
            for(auto& next:regions)if(next.vl==edge+1){
                int width=std::min({4,(edge-region.vl+1)/2,(next.vh-edge)/2});
                if(width&&std::abs(mapped-edge-.5f)<width){
                    lower=edge;upper=edge+1;blend=.5f+(mapped-edge-.5f)/(2*width);
                    blend=blend*blend*(3-2*blend);
                }
            }
        }
        uint64_t previous=0;
        for(int i=0;i<maxVoices;i++){
            auto& v=voices[i];if(!v.z||v.ch!=ch||v.key!=key||v.releasing)continue;
            previous=std::max(previous,v.order);v.held=false;if(!pedal[ch]&&v.key<=89)release(v);else changed(v);
        }
        if(previous&&pedal[ch])for(auto& v:voices)if(v.z&&v.ch==ch&&v.key==key&&v.order<previous)release(v);
        ++serial;
        for(auto& z:regions){
            float weight=(lower>=z.vl&&lower<=z.vh?1-blend:0)+(upper>=z.vl&&upper<=z.vh?blend:0);
            if(weight<=0)continue;
            if(z.exclusive)for(auto& old:voices)if(old.z&&old.ch==ch&&old.z->exclusive==z.exclusive&&old.key!=key)release(old);
            Voice* slot=allocateVoice();
            *slot={};slot->z=&z;slot->ch=ch;slot->key=key;slot->held=true;slot->pos=z.start;slot->vel=strength*weight;slot->order=serial;slot->decay=std::exp(-9.21f/(rate*std::clamp(16.f*std::exp2((60-key)/20.f),1.6f,30.f)));
            changed(*slot);
        }
    }
    void noteOff(int ch,int key){
        if(ch<0||ch>=32)return;
        for(int i=0;i<maxVoices;i++){auto& v=voices[i];if(!v.z||v.ch!=ch||v.key!=key||!v.held)continue;v.held=false;if(!pedal[ch]&&v.key<=89)release(v);else changed(v);}
    }
    void control(int ch,int k,int value){
        if(ch<0||ch>=32)return;
        if(k==64){bool down=value>=64;if(!down&&pedal[ch])for(auto& v:voices)if(v.z&&v.ch==ch&&!v.held)release(v);pedal[ch]=down;}
    }
#if defined(__SSE2__) && defined(__GNUC__) && !defined(_WIN32) && !defined(ZK_SCALAR)
    bool packable(const Voice& v,int n) const noexcept {
        if(!v.z||v.tail<.00006f)return false;
        const Region& z=*v.z;
        if(v.releasing&&(v.age<z.delay+.018f||v.rel<.0002f))return false;
        bool looping=z.mode==1||(z.mode==3&&!v.releasing);
        double end=v.pos+double(n+1)*z.step;
        if(v.pos<z.start+1||(v.wrapped&&v.pos<z.ls+1)||end>=z.end-3)return false;
        return looping ? end<z.le-z.blendFrames-3 : end<z.end-64*z.step;
    }
    inline static const std::array<float,193> ramps=[]{
        std::array<float,193> result{};
        for(int i=1;i<=192;++i){float f=i/192.f;result[i]=f*f*(3-2*f);}
        return result;
    }();
    alignas(64) float spill[maxVoices][512]{};
    template<bool lowBits,bool release>
    void packed(Voice** group,float* left,float* right,int n,float** dest=nullptr) noexcept {
        using F=__m128;
        auto fill=[](float x){return _mm_set1_ps(x);};
        auto gather=[&](auto field){return _mm_setr_ps(field(*group[0]),field(*group[1]),field(*group[2]),field(*group[3]));};
        auto load=[&](float Voice::*field){return gather([&](Voice& v){return v.*field;});};
        auto region=[&](float Region::*field){return gather([&](Voice& v){return v.z->*field;});};
        auto store=[&](float Voice::*field,F value){
            float lanes[4];_mm_storeu_ps(lanes,value);
            for(int j=0;j<4;j++)group[j]->*field=lanes[j];
        };
        auto pos0=_mm_setr_pd(group[0]->pos,group[1]->pos);
        auto pos1=_mm_setr_pd(group[2]->pos,group[3]->pos);
        auto step0=_mm_setr_pd(group[0]->z->step,group[1]->z->step);
        auto step1=_mm_setr_pd(group[2]->z->step,group[3]->z->step);
        F lp=load(&Voice::lp),body=load(&Voice::body),shade=load(&Voice::shade);
        F tail=load(&Voice::tail),level=load(&Voice::level),decay=load(&Voice::decay);
        F env=load(&Voice::env),age=load(&Voice::age),rel=load(&Voice::rel),damper=load(&Voice::damper);
        F vel=load(&Voice::vel),amp=region(&Region::gain)*vel;
        F tone=region(&Region::filter)*(fill(.6f)+fill(.4f)*_mm_sqrt_ps(vel));
        F attack=region(&Region::attack),holdTime=region(&Region::hold),hold=attack+holdTime;
        F sustain=region(&Region::sustain),delay=region(&Region::delay);
        F slope=(fill(1)-sustain)/_mm_max_ps(fill(.001f),region(&Region::decay));
        F attackSlope=fill(1)/attack,fac=region(&Region::release);
        F pl=region(&Region::l),pr=region(&Region::r);
        const auto* pcm=bank->pcm.data();
        const auto* low=bank->pcm24.data();
        auto read=[&](int k){
            auto hi=_mm_loadl_epi64(reinterpret_cast<const __m128i*>(pcm+k-1));
            auto bits=_mm_unpacklo_epi16(_mm_setzero_si128(),hi);
            if constexpr(lowBits){
                int lo;std::memcpy(&lo,low+k-1,4);
                auto ext=_mm_unpacklo_epi8(_mm_setzero_si128(),_mm_cvtsi32_si128(lo));
                bits=_mm_or_si128(bits,_mm_unpacklo_epi16(ext,_mm_setzero_si128()));
            }
            return _mm_cvtepi32_ps(bits)*fill(1.f/2147483648.f);
        };
        auto select=[](F mask,F a,F b){return _mm_or_ps(_mm_and_ps(mask,a),_mm_andnot_ps(mask,b));};
        F l{},r{};
        alignas(16) F tmp[512];
        for(int i=0;i<n;++i){
            auto i0=_mm_cvttpd_epi32(pos0),i1=_mm_cvttpd_epi32(pos1);
            F frac=_mm_movelh_ps(_mm_cvtpd_ps(pos0-_mm_cvtepi32_pd(i0)),_mm_cvtpd_ps(pos1-_mm_cvtepi32_pd(i1)));
            pos0+=step0;pos1+=step1;
            F a=read(_mm_cvtsi128_si32(i0)),b=read(_mm_cvtsi128_si32(_mm_srli_si128(i0,4)));
            F c=read(_mm_cvtsi128_si32(i1)),d=read(_mm_cvtsi128_si32(_mm_srli_si128(i1,4)));
            _MM_TRANSPOSE4_PS(a,b,c,d);
            F x=b+fill(.5f)*frac*((c-a)+frac*((fill(2)*a-fill(5)*b+fill(4)*c-d)+frac*(fill(3)*(b-c)+d-a)));
            if constexpr(release)rel*=fac;
            else{
                age+=fill(1.f/rate);F u=age-delay;
                env=select(u<hold,fill(1),_mm_max_ps(sustain,fill(1)-(u-attack-holdTime)*slope));
                env=select(u<attack,u*attackSlope,env);
                env=select(u<=fill(0),fill(0),env);
            }
            lp+=tone*(x-lp);
            lp=_mm_andnot_ps(_mm_cmplt_ps(_mm_andnot_ps(fill(-0.f),lp),fill(1e-18f)),lp);
            F t=lp*amp*env;
            tail*=decay;shade*=fill(.999985f);body+=fill(.18f)*(t-body);
            t=(body+(t-body)*shade)*tail;
            if constexpr(release){
                damper+=(fill(.04f)+fill(.96f)*rel)*(t-damper);
                t=damper*rel;
            }
            level=_mm_max_ps(_mm_andnot_ps(fill(-0.f),t),level*fill(.998f));
            tmp[i]=t;
        }
        l=tmp[n-1]*pl;r=tmp[n-1]*pr;
        int i=0;
        for(;i+4<=n;i+=4){
            F a=tmp[i],b=tmp[i+1],c=tmp[i+2],d=tmp[i+3];
            _MM_TRANSPOSE4_PS(a,b,c,d);
            if(dest){
                _mm_store_ps(dest[0]+i,a);_mm_store_ps(dest[1]+i,b);
                _mm_store_ps(dest[2]+i,c);_mm_store_ps(dest[3]+i,d);
            }else{
                auto add=[&](float* out,F pan){
                    F s=_mm_loadu_ps(out+i);
                    s+=a*fill(pan[0]);s+=b*fill(pan[1]);
                    s+=c*fill(pan[2]);s+=d*fill(pan[3]);
                    _mm_storeu_ps(out+i,s);
                };
                add(left,pl);add(right,pr);
            }
        }
        for(;i<n;i++)for(int j=0;j<4;j++){
            if(dest)dest[j][i]=tmp[i][j];
            else{left[i]+=tmp[i][j]*pl[j];right[i]+=tmp[i][j]*pr[j];}
        }
        if(!dest&&debug&&group[0]==voices.data())
            for(int j=0;j<n;j++)debug->tap(j,0,tmp[j][0]*pl[0],tmp[j][0]*pr[0]);
        group[0]->pos=pos0[0];group[1]->pos=pos0[1];group[2]->pos=pos1[0];group[3]->pos=pos1[1];
        store(&Voice::lp,lp);store(&Voice::body,body);store(&Voice::shade,shade);
        store(&Voice::tail,tail);store(&Voice::level,level);store(&Voice::env,env);
        store(&Voice::age,age);store(&Voice::rel,rel);store(&Voice::damper,damper);
        store(&Voice::lastL,l);store(&Voice::lastR,r);
    }
    void batch(Voice** group,float* left,float* right,int n,float** dest=nullptr) noexcept {
        if(bank->pcm24.empty()){
            if(group[0]->releasing)packed<false,true>(group,left,right,n,dest);
            else packed<false,false>(group,left,right,n,dest);
        }else{
            if(group[0]->releasing)packed<true,true>(group,left,right,n,dest);
            else packed<true,false>(group,left,right,n,dest);
        }
    }
#endif
    void renderVoices(float* left,float* right,int n){

        if(!bank)return;
#if defined(__SSE2__) && defined(__GNUC__) && !defined(_WIN32) && !defined(ZK_SCALAR)
        enum Mode : unsigned char { Scalar, Direct, Buffered };
        Mode mode[maxVoices]{};
        unsigned char lanes[maxVoices];
        if(n>=32&&n<=512){
            Voice* groups[2][4];int count[2]{},first[2]{},live=0;
            for(int j=0;j<maxVoices;++j){
                auto& v=voices[j];
                if(!v.z)continue;
                ++live;
                if(!packable(v,n))continue;
                int type=v.releasing;
                if(!count[type])first[type]=live;
                auto group=groups[type];group[count[type]++]=&v;
                if(count[type]<4)continue;
                count[type]=0;
                if(live-first[type]==3){
                    int headSlot=group[0]-voices.data();
                    mode[headSlot]=Direct;
                    for(int i=1;i<4;i++)lanes[headSlot+i]=static_cast<unsigned char>(group[i]-voices.data());
                    continue;
                }
                float* dest[4];
                for(int lane=0;lane<4;lane++){
                    int slot=group[lane]-voices.data();
                    mode[slot]=Buffered;dest[lane]=spill[slot];
                }
                batch(group,left,right,n,dest);
            }
        }
#endif
        for(size_t slot=0;slot<voices.size();++slot){
            auto& v=voices[slot];
            if(!v.z)continue;
#if defined(__SSE2__) && defined(__GNUC__) && !defined(_WIN32) && !defined(ZK_SCALAR)
            if(slot>=maxVoices&&slot+4<=voices.size()&&v.fadeLeft>=32&&v.fadeLeft<=n){
                int steps=v.fadeLeft-1;
                Voice* group[4]{&v,&v+1,&v+2,&v+3};
                bool ready=true;
                for(auto voice:group)if(voice->fadeLeft!=v.fadeLeft||voice->releasing!=v.releasing||!packable(*voice,steps)){ready=false;break;}
                if(ready){
                    float* dest[4]{spill[0],spill[1],spill[2],spill[3]};
                    batch(group,left,right,steps,dest);
                    for(int j=0;j<4;++j){
                        auto& voice=*group[j];
                        float l=voice.z->l,r=voice.z->r;
                        for(int i=0;i<steps;i++){
                            float t=dest[j][i]*ramps[steps+1-i];
                            left[i]+=t*l;right[i]+=t*r;
                        }
                        voice={};
                    }
                    slot+=3;continue;
                }
            }
            if(slot<maxVoices&&mode[slot]!=Scalar){
                if(mode[slot]==Direct){
                    Voice* group[4]{&v};
                    for(int i=1;i<4;i++)group[i]=&voices[lanes[slot+i]];
                    slot=lanes[slot+3];
                    batch(group,left,right,n);
                }else{
                    const float* __restrict__ t=spill[slot];
                    const float l=v.z->l,r=v.z->r;
                    for(int i=0;i<n;++i){left[i]+=t[i]*l;right[i]+=t[i]*r;}
                    if(debug&&slot==0)for(int i=0;i<n;++i)debug->tap(i,0,t[i]*l,t[i]*r);
                }
                continue;
            }
#endif

            const auto& z=*v.z;const auto* pcm=bank->pcm.data();
            const uint8_t* low=bank->pcm24.empty()?nullptr:bank->pcm24.data();

            float endRamp=1.f/(64*z.step);
            float decaySlope=(1-z.sustain)/std::max(.001f,z.decay);
            float attackSlope=1.f/z.attack;
            float amplitude=z.gain*v.vel;
            float tone=z.filter*(.60f+.40f*std::sqrt(v.vel));
            bool looping=(z.mode==1||(z.mode==3&&!v.releasing));
            for(int i=0;i<n;i++){
                if(v.releasing&&v.age>=z.delay+.018f){v.rel*=z.release;if(v.rel<.0001f){v={};break;}}
                else{
                    v.age+=1.f/rate;float a=v.age-z.delay;
                    if(a<=0)v.env=0;
                    else if(a<z.attack)v.env=a*attackSlope;
                    else if(a<z.attack+z.hold)v.env=1;
                    else v.env=std::max(z.sustain,1-(a-z.attack-z.hold)*decaySlope);
                }
                if(v.pos>=z.end-1&&!(looping&&z.le==z.end)){v={};break;}
                int k=int(v.pos);float frac=float(v.pos-k);
                auto sample=[&](int j){
                    if(looping&&j>=z.le)j-=z.le-z.ls;
                    if(v.wrapped&&j<z.ls)j+=z.le-z.ls;
                    j=std::clamp(j,z.start,z.end-1);
                    auto read=[&](int at){return pcm[at]/32768.f+(low?low[at]/8388608.f:0.f);};
                    float value=read(j);
                    if(looping&&z.blendFrames&&j>=z.le-z.blendFrames&&j<z.le){
                        float w=1-float(z.le-j)/z.blendFrames;
                        value+=w*w*(3-2*w)*(read(z.ls-(z.le-j))-value);
                    }
                    return value;
                };
                float a,b,c,d;
                if(!low&&k>z.start&&k+2<z.end&&(!looping||k+2<z.le-z.blendFrames)&&(!v.wrapped||k>z.ls)){
                    a=pcm[k-1]/32768.f;b=pcm[k]/32768.f;c=pcm[k+1]/32768.f;d=pcm[k+2]/32768.f;
                }else{a=sample(k-1);b=sample(k);c=sample(k+1);d=sample(k+2);}
                float x=b+.5f*frac*((c-a)+frac*((2*a-5*b+4*c-d)+frac*(3*(b-c)+d-a)));
                v.lp+=tone*(x-v.lp);if(std::abs(v.lp)<1e-18f)v.lp=0;float t=v.lp*amplitude*v.env;
                v.tail*=v.decay;
                v.shade*=.999985f;
                v.body+=.18f*(t-v.body);
                t=(v.body+(t-v.body)*v.shade)*v.tail;
                if(v.releasing){
                    v.damper+=(.04f+.96f*v.rel)*(t-v.damper);
                    t=v.damper*v.rel;
                }
                if(v.tail<.00005f){v={};break;}
                if(!looping&&z.end-v.pos<64*z.step)t*=std::max(0.f,float(z.end-v.pos)*endRamp);
                if(v.fadeLeft){
                    float f=v.fadeLeft/192.f;t*=f*f*(3-2*f);
                    if(!--v.fadeLeft){v={};break;}
                }
                v.level=std::max(std::abs(t),v.level*.998f);
                v.lastL=t*z.l;v.lastR=t*z.r;if(debug && &v==voices.data())debug->tap(i,0,v.lastL,v.lastR);left[i]+=v.lastL;right[i]+=v.lastR;
                v.pos+=z.step;
                if(looping)while(v.pos>=z.le){v.pos-=z.le-z.ls;v.wrapped=true;}
            }
        }
    }
    void render(float* left,float* right,int n){
        indexed=false;
        std::fill_n(left,n,0.f);std::fill_n(right,n,0.f);
        int prefix=0;
#if defined(__SSE2__) && defined(__GNUC__) && !defined(_WIN32) && !defined(ZK_SCALAR)
        if(n>=96&&n<=512){
            int starts=0;
            for(const auto& v:voices)if(v.z&&v.pos==v.z->start&&++starts==4){prefix=8;break;}
        }
#endif
        if(prefix){
            renderVoices(left,right,prefix);
            if(debug)debug->offset+=prefix;
        }
        renderVoices(left+prefix,right+prefix,n-prefix);
        if(debug)debug->offset-=prefix;
        for(int i=0;i<n&&(click>.000001f||clickLevel>.000001f);i++){clickLevel+=(click-clickLevel)*.04f;float v=clickLevel*std::sin(clickPhase);left[i]+=v;right[i]+=v;clickPhase+=2*pi*clickFreq/rate;if(clickPhase>2*pi)clickPhase-=2*pi;click*=.995f;}
        if(debug)for(int i=0;i<n;++i)debug->tap(i,2,left[i],right[i]);
        fx.process(left,right,n);
    }
    void output(float* out,int n){
        for(int base=0;base<n;){int take=std::min<int>(l.size(),n-base);run(l.data(),r.data(),take);for(int i=0;i<take;i++){out[2*(base+i)]=l[i];out[2*(base+i)+1]=r[i];}base+=take;}
    }
#ifdef _WIN32
    bool start(int size,int periods){
        stop();frames=size;this->periods=periods;event=CreateEventW(nullptr,FALSE,FALSE,nullptr);if(!event)return false;
        WAVEFORMATEX fmt{};fmt.wFormatTag=WAVE_FORMAT_PCM;fmt.nChannels=2;fmt.nSamplesPerSec=rate;fmt.wBitsPerSample=16;fmt.nBlockAlign=4;fmt.nAvgBytesPerSec=rate*4;
        if(waveOutOpen(&wave,WAVE_MAPPER,&fmt,reinterpret_cast<DWORD_PTR>(event),0,CALLBACK_EVENT)!=MMSYSERR_NOERROR){wave=nullptr;stop();return false;}
        buffers.resize(periods);headers.resize(periods);
        for(int i=0;i<periods;i++){buffers[i].resize(size*2);auto& h=headers[i];h={};h.lpData=reinterpret_cast<LPSTR>(buffers[i].data());h.dwBufferLength=DWORD(size*4);if(waveOutPrepareHeader(wave,&h,sizeof h)!=MMSYSERR_NOERROR){stop();return false;}}
        running=true;
        thread=std::thread([this,size,periods](){
            std::array<float,4096> samples{};
            auto submit=[&](int j){output(samples.data(),size);for(int i=0;i<size*2;i++)buffers[j][i]=int16_t(std::clamp(samples[i],-1.f,1.f)*32767.f);return waveOutWrite(wave,&headers[j],sizeof(WAVEHDR))==MMSYSERR_NOERROR;};
            for(int j=0;j<periods&&running;j++)if(!submit(j)){running=false;break;}
            while(running){WaitForSingleObject(event,50);for(int j=0;j<periods&&running;j++)if(headers[j].dwFlags&WHDR_DONE)if(!submit(j)){running=false;break;}}
        });return true;
    }
    void stop(){running=false;if(event)SetEvent(event);if(thread.joinable())thread.join();if(wave){waveOutReset(wave);for(auto& h:headers)if(h.dwFlags&WHDR_PREPARED)waveOutUnprepareHeader(wave,&h,sizeof h);waveOutClose(wave);wave=nullptr;}if(event){CloseHandle(event);event=nullptr;}headers.clear();buffers.clear();}
#else
    static void callback(void* ptr,uint8_t* out,int length) noexcept {
        auto& e=*static_cast<Engine*>(ptr);
        if(length<=0||length%8){if(length>0)std::memset(out,0,length);return;}
        auto samples=reinterpret_cast<float*>(out);
        int n=length/8;
        if(!e.debug){e.output(samples,n);return;}
        auto& d=*e.debug;
        if(n>2048){++d.lost;e.output(samples,n);return;}
        auto now=[](){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();};
        auto start=now();d.begin(n,e.cursor);e.output(samples,n);
        if(auto p=d.current){
            for(int i=0;i<n;i++){p->data[i][8]=samples[i*2];p->data[i][9]=samples[i*2+1];}
            p->time=start;p->elapsed=now()-start;p->voices=unsigned(e.meters[4].load());
            d.current=nullptr;d.write.fetch_add(1,std::memory_order_release);
        }
    }
    bool start(int size,int){
        stop();frames=size;dl=dlopen("libSDL2-2.0.so.0",RTLD_NOW|RTLD_LOCAL);if(!dl)return false;
        init=reinterpret_cast<decltype(init)>(dlsym(dl,"SDL_InitSubSystem"));quit=reinterpret_cast<decltype(quit)>(dlsym(dl,"SDL_QuitSubSystem"));open=reinterpret_cast<decltype(open)>(dlsym(dl,"SDL_OpenAudioDevice"));pause=reinterpret_cast<decltype(pause)>(dlsym(dl,"SDL_PauseAudioDevice"));closeDev=reinterpret_cast<decltype(closeDev)>(dlsym(dl,"SDL_CloseAudioDevice"));
        if(!init||!quit||!open||!pause||!closeDev){dlclose(dl);dl=nullptr;return false;}
        if(init(0x10)!=0){dlclose(dl);dl=nullptr;return false;}
        Spec wanted{};wanted.freq=rate;wanted.format=0x8120;wanted.channels=2;wanted.samples=uint16_t(size);wanted.cb=callback;wanted.user=this;
        Spec actual{};device=open(nullptr,0,&wanted,&actual,0);
        if(!device||actual.freq!=rate||actual.format!=wanted.format||actual.channels!=2){stop();return false;}
        auto backend=reinterpret_cast<const char*(*)()>(dlsym(dl,"SDL_GetCurrentAudioDriver"));
        std::fprintf(stderr,"ZK SDL backend=%s requested=48000 F32LE interleaved stereo frames=%d obtained=%d format=0x%x channels=%d period_frames=%u buffer_bytes=%u hardware_xruns=unavailable\n",backend?backend():"unknown",size,actual.freq,actual.format,actual.channels,actual.samples,actual.size);
        pause(device,0);return true;
    }
    void stop(){if(dl){if(device){pause(device,1);closeDev(device);device=0;}quit(0x10);dlclose(dl);dl=nullptr;}}
#endif
};
}
API void* zk_new(){try{return new Engine;}catch(...){return nullptr;}}
API void zk_delete(void* p){delete static_cast<Engine*>(p);}
API int zk_font(void* p,const char* path){
    try{
        auto b=load(path);auto& e=*static_cast<Engine*>(p);
        int size=e.frames,num=e.periods;
        if(size)e.stop();
        while(e.tail!=e.head){auto& a=e.queue[e.tail%Engine::capacity];if(a.kind>=4)e.apply(a);++e.tail;}
        e.indexed=false;e.voices={};e.pedal.fill(false);e.bank.swap(b);e.fx.reset();e.fx.clear();e.publish();
        if(size&&!e.start(size,num))return -1;
        return 0;
    }catch(...){return -1;}
}
API int zk_start(void* p,int frames,int periods){try{return static_cast<Engine*>(p)->start(std::clamp(frames,128,2048),std::clamp(periods,2,8))?0:-1;}catch(...){return -1;}}
API void zk_stop(void* p){auto& e=*static_cast<Engine*>(p);e.stop();e.frames=0;}
API uint64_t zk_frame(void* p){return static_cast<Engine*>(p)->frame.load();}
API int zk_event_at(void* p,uint64_t t,int kind,int ch,int key,int value){
    auto& e=*static_cast<Engine*>(p);
    return e.send({t,kind,{ch,key,std::clamp(value,0,127)}});
}
API int zk_on(void* p,int ch,int key,int vel){return zk_event_at(p,zk_frame(p),0,ch,key,vel);}
API int zk_off(void* p,int ch,int key){return zk_event_at(p,zk_frame(p),1,ch,key,0);}
API int zk_cc(void* p,int ch,int k,int value){return zk_event_at(p,zk_frame(p),2,ch,k,value);}
API int zk_quiet(void* p,int ch){return zk_event_at(p,zk_frame(p),3,ch,0,0);}
API int zk_render(void* p,int n,float* left,float* right){if(n<0||n>262144||!left||!right)return -1;static_cast<Engine*>(p)->run(left,right,n);return 0;}
API int zk_process(void* p,int n,float* left,float* right){if(n<0||n>262144||!left||!right)return -1;static_cast<Engine*>(p)->run(left,right,n,true);return 0;}
API int zk_config_at(void* p,uint64_t t,int v,int lim,int norm,int b,int m,int tr,int h,int cho){
    return static_cast<Engine*>(p)->send({t,4,{v,lim,norm,b,m,tr,h,cho}});
}
API void zk_config(void* p,int v,int lim,int norm,int b,int m,int tr,int h,int cho){zk_config_at(p,zk_frame(p),v,lim,norm,b,m,tr,h,cho);}
API void zk_velocity_ceiling(void* p,int ceiling){static_cast<Engine*>(p)->send({zk_frame(p),5,{ceiling}});}
API int zk_wet(void* p,int wet){return static_cast<Engine*>(p)->send({zk_frame(p),6,{wet}});}
API void zk_stats(void* p,float* stats){auto& e=*static_cast<Engine*>(p);for(int i=0;i<5;i++)stats[i]=e.meters[i].load();}

API const char* zk_build(){return "zk-015-pedal-815c";}
API int zk_capture(void* ptr,int bypass){
    auto& e=*static_cast<Engine*>(ptr);if(e.frames||e.debug)return -1;
    try{e.debug=std::make_unique<Capture>();}catch(...){return -1;}
    e.debug->bypass=bypass;e.fx.capture=e.debug.get();return 0;
}
API int zk_read(void* ptr,void* out){
    auto& d=*static_cast<Engine*>(ptr)->debug;
    unsigned i=d.read.load(std::memory_order_relaxed);
    if(i==d.write.load(std::memory_order_acquire))return 0;
    auto& b=d.blocks[i%Capture::N];int size=32+40*b.count;std::memcpy(out,&b,size);
    d.read.store(i+1,std::memory_order_release);return size;
}
API unsigned zk_lost(void* ptr){return static_cast<Engine*>(ptr)->debug->lost.load();}
