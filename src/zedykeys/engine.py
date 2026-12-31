import sys
from array import array
import heapq
import os, json, glob, math, random, time, bisect, re, base64
from pathlib import Path
import ctypes as C
from audiofx import AUDIO_DEFAULTS, BUFFER_PROFILES, audio_config
ROOT=Path(__file__).resolve().parent
if getattr(sys,'frozen',False):ROOT=Path(sys._MEIPASS)/'src'/'zedykeys'
VERSION=(ROOT/'version.txt').read_text(encoding='utf-8').strip()
WINDOWS=os.name=='nt'
WIN_DIR=ROOT.parent.parent/'packaging'/'windows'
BUNDLED=bool(getattr(sys,"frozen",False))
DEFAULT_FONT=WIN_DIR/"sound"/"TimGM6mb.sf2" if WINDOWS or BUNDLED else Path("/usr/share/sounds/sf2/TimGM6mb.sf2")
def load_synth():
    name='zedy_audio.dll' if WINDOWS else 'libzedy_audio.so'
    candidates=[ROOT/name]
    if BUNDLED:candidates.append(Path(sys._MEIPASS)/name)
    for path in candidates:
        if path.is_file():
            lib=C.CDLL(str(path))
            lib.zk_build.restype=C.c_char_p
            build=lib.zk_build().decode()
            if sys.stderr:print('ZedyKeys',build,path.resolve(),file=sys.stderr,flush=True)
            if build!='zk-015-pedal-815c':raise RuntimeError('Stale engine')
            return lib
    raise RuntimeError('ZedyKeys native audio library missing')
SCALES,CHORDS,_=json.loads((ROOT/'patterns.json').read_text(encoding='utf-8'))
NAMES='C C# D Eb E F F# G Ab A Bb B'.split()
SYMBOLS='maj m dim aug sus2 sus4 maj7 m7 7 dim7 ø7 mMaj7 maj9 m9 9 add9 6 m6'.split()
def note(n):return NAMES[n%12]+str(n//12-1)
def black(n):return n%12 in (1,3,6,8,10)
def drill(mode,root,index,count,bpm):
    pat=(SCALES if mode in ('scale','oct') else CHORDS)[index]
    groups=[]
    if mode=='jump':
        for o in range(count):
            r=root+12*o
            groups.extend([[r],[r+12+x for x in pat],[r]])
    else:
        up=sorted(set([root+12*count]+[root+12*o+x for o in range(count) for x in pat]))
        if mode=='oct':groups=[[x,x+12] for x in up]
        else:
            down=up
            if mode=='scale' and index==3:
                down=[root+12*o+x for o in range(count) for x in SCALES[1]]+[up[-1]]
            groups=[[x] for x in up+down[-2::-1]]
    if any(max(g)>108 for g in groups):raise ValueError()
    step=60/bpm
    return [(1+i*step,1+(i+.82)*step,n,90) for i,g in enumerate(groups) for n in g]


LEFT,RIGHT,UNKNOWN=1,2,3
HAND_KEYS=('allnotes','left','right','unknown')
def explicit_hands(raw):
    import unicodedata
    if len(raw)>1024:return set()
    try:txt=raw.decode('utf-8-sig')
    except UnicodeError:txt=raw.decode('latin1')
    txt=unicodedata.normalize('NFKC',txt).casefold()
    txt=' '.join(re.sub(r'[^\w]+|_', ' ',txt).split())
    labels=[
        r'left(?: hand)?|lefthand|l h|lh|sol el|solel|linke hand|links|mano izquierda|mano sinistra|main gauche|mão esquerda|левая рука|左手|왼손|اليد اليسرى',
        r'right(?: hand)?|righthand|r h|rh|sağ el|sag el|sağel|rechte hand|rechts|mano derecha|mano destra|main droite|mão direita|правая рука|右手|오른손|اليد اليمنى']
    return {i for i,pat in enumerate(labels,1) if re.search(r'\b(?:'+pat+r')\b',txt)}
class MidiRows(list):
    pass
def midi(path):
    if Path(path).stat().st_size>16000000:raise ValueError()
    data=Path(path).read_bytes()
    p=0
    limit=len(data)
    def take(k):
        nonlocal p
        p+=k
        if p>limit:raise ValueError()
        return int.from_bytes(data[p-k:p],'big')
    def var():
        v=0
        for _ in range(4):
            b=take(1);v=v*128+(b&127)
            if b<128:return v
        raise ValueError()
    if take(4)!=0x4d546864 or take(4)!=6 or take(2)>1:raise ValueError()
    tracks,div=take(2),take(2)
    if not 0<div<32768:raise ValueError()
    events=[];hands=[];signatures=[]
    for track in range(tracks):
        if take(4)!=0x4d54726b:raise ValueError()
        length=take(4);limit=p+length
        if limit>len(data):raise ValueError()
        tick=status=0;tags=set()
        while p<limit:
            tick+=var();b=take(1)
            if b<128:
                if not status:raise ValueError()
                p-=1;b=status
            if b in (255,240,247):
                kind=take(1) if b==255 else -1
                size=var()
                if kind in (3,4) and size<=1024:
                    tags.update(explicit_hands(data[p:p+size]));p+=size
                elif kind==89 and size==2:
                    sf=take(1);mode=take(1);sf=sf-256 if sf>127 else sf
                    if -7<=sf<=7 and mode in (0,1):signatures.append((tick,((7*sf+9*mode)%12)+12*mode))
                elif kind==81 and size==3:events.append((tick,None,0,take(3)))
                else:p+=size
                if p>limit:raise ValueError()
            else:
                if b>=240:raise ValueError()
                status=b;typ=b>>4;ch=b&15
                n=take(1);v=0 if typ in (12,13) else take(1)
                if v>127 or n>127:raise ValueError()
                if typ==11 and n==64:events.append((tick,ch,64,v))
                if typ in (8,9) and ch!=9 and 21<=n<=108:
                    events.append((tick,(track,ch,n),n,v if typ==9 else 0))
            if len(events)>400000:raise ValueError()
        hands.append(next(iter(tags)) if len(tags)==1 else UNKNOWN)
        limit=len(data)
    t=1.;prev=0;tempo=500000;active={};out=[]
    
    down=set();tails={};sound=[]
    channels=bytearray();starts=array('I');stops=array('I');pedals=[]
    def lift(ch):
        down.discard(ch)
        for i in tails.pop(ch,[]):sound[i]=t
    for order,(tick,key,n,v) in enumerate(sorted(events,key=lambda e:e[0])):
        t+=(tick-prev)*tempo/(div*1e6);prev=tick
        if key is None:tempo=v or tempo;continue
        if isinstance(key,int):
            pedals.append((t,order,key,v))
            if v>=64:down.add(key)
            else:lift(key)
            continue
        if key in active:
            i=active.pop(key);out[i][1]=t;stops[i]=order
            if key[1] in down:tails.setdefault(key[1],[]).append(i)
        if v:
            channels.append(key[1]);starts.append(order);stops.append(len(events))
            active[key]=len(out);out.append([t,t+.45,n,v,hands[key[0]]]);sound.append(0.)
    if not out:raise ValueError()
    for ch in list(down):lift(ch)
    result=MidiRows((a,max(b,a+.001),n,v,h) for a,b,n,v,h in out)
    result.sound_ends=[max(end,row[1]) for row,end in zip(result,sound)]
    result.channels=bytes(channels)
    result.starts=starts;result.stops=stops
    used=set(channels)
    result.pedals=[event for event in pedals if event[2] in used]
    result.original_bytes=data
    result.key_signature=min(signatures,key=lambda x:x[0])[1] if signatures else None
    return result

class SongPlayback:
    def __init__(self,source):
        self.channels=getattr(source,'channels',None)
        self.used=sorted(set(self.channels or [0]))
        self.starts=getattr(source,'starts',None)
        self.stops=getattr(source,'stops',None)
        self.pedals=getattr(source,'pedals',())
        self.automatic=any(v>=64 for _,_,_,v in self.pedals)
        self.by_channel={}
        for t,order,ch,v in self.pedals:
            self.by_channel.setdefault(ch,[]).append((t,order,v))
        self.reset()

    def reset(self):
        self.off_queue=[]
        self.pressed={}
        self.index=0
        self.manual=False
        self.recorded={}

    def resume(self,audio,pos):
        self.index=bisect.bisect_left(self.pedals,(pos,))
        if self.automatic:
            for ch,values in self.by_channel.items():
                i=bisect.bisect_left(values,(pos,))
                value=values[i-1][2] if i else 0
                self.recorded[ch]=value
                if audio and not self.manual and i:audio.cc(audio.s,ch,64,value)

    def manual_pedal(self,audio,down):
        if self.manual==down:return
        self.manual=down
        if audio:
            for ch in self.used:audio.cc(audio.s,ch,64,127 if down else self.recorded.get(ch,0))

    def advance(self,audio,pos,order=1000000):
        limit=(pos,order)
        while True:
            cc=self.pedals[self.index] if self.automatic and self.index<len(self.pedals) else None
            off=self.off_queue[0] if self.off_queue else None
            if cc and (not off or cc[:2]<=off[:2]):
                if cc[:2]>limit:break
                self.index+=1
                self.recorded[cc[2]]=cc[3]
                if audio and not self.manual:audio.cc(audio.s,cc[2],64,cc[3])
            elif off:
                if off[:2]>limit:break
                _,_,ch,key,idx=heapq.heappop(self.off_queue)
                if self.pressed.get((ch,key))!=idx:continue
                del self.pressed[ch,key]
                if audio:audio.off(audio.s,ch,key)
            else:break

    def strike(self,audio,idx,row):
        start,end,key,velocity,_=row
        ch=self.channels[idx] if self.channels else 0
        self.advance(audio,start,self.starts[idx] if self.starts else idx)
        if audio:audio.on(audio.s,ch,key,velocity)
        self.pressed[ch,key]=idx
        heapq.heappush(self.off_queue,(end,self.stops[idx] if self.stops else idx,ch,key,idx))

class NativeFX:
    def __init__(self,sound):self.sound=sound
    def configure(self,cfg):self.sound.configure(cfg)
    def process(self,left,right,count):return self.sound.process(self.sound.s,count,left,right)
    def stats(self):
        values=(C.c_float*5)();self.sound.get_stats(self.sound.s,values);return values
    @property
    def peak(self):return self.stats()[0]
    @property
    def auto(self):return self.stats()[2]
    @property
    def reduction(self):return self.stats()[3]
    @property
    def voices(self):return int(self.stats()[4])
    def status(self):return ('clean','limiting','clip')[int(self.stats()[1])]

class Sound:
    def __init__(self,test=False,config=None):
        self.lib=L=load_synth();self.test=test;self.driver=None;self.processed=True
        self.config=audio_config(config or {});self.config['volume']=(config or {}).get('volume',53)
        P,I,S=C.c_void_p,C.c_int,C.c_char_p
        def fn(name,ret,*args):
            f=getattr(L,name);f.restype=ret;f.argtypes=args;return f
        self.s=fn('zk_new',P)()
        self.drop=fn('zk_delete',None,P)
        self.font=fn('zk_font',I,P,S)
        self.on=fn('zk_on',I,P,I,I,I)
        self.off=fn('zk_off',I,P,I,I)
        self.cc=fn('zk_cc',I,P,I,I,I)
        self.quiet=fn('zk_quiet',I,P,I)
        self.render=fn('zk_render',I,P,I,P,P)
        self.process=fn('zk_process',I,P,I,P,P)
        self.get_stats=fn('zk_stats',None,P,P)
        self.set_wet=fn('zk_wet',I,P,I)
        self.set_ceiling=fn('zk_velocity_ceiling',None,P,I)
        self.config_native=fn('zk_config',None,P,*([I]*8))
        self.start_native=fn('zk_start',I,P,I,I)
        self.stop_native=fn('zk_stop',None,P)
        try:
            if not self.s or self.font(self.s,str(DEFAULT_FONT).encode('utf-8'))!=0:raise RuntimeError('Default SoundFont could not load')
            self.fx=NativeFX(self);self.configure(self.config)
            if not test and not self.start_driver():raise RuntimeError('Audio device unavailable')
        except BaseException:
            self.close()
            raise
    def configure(self,config):
        self.config.update(audio_config(config));self.config['volume']=config.get('volume',self.config['volume'])
        self.set_wet(self.s,self.config['room_mix'])
        self.set_ceiling(self.s,self.config['velocity_ceiling'])
        self.config_native(self.s,*[self.config[k] for k in ('volume','limiter','normalize','bass','mid','treble','brightness','chorus')])
    def render_block(self,count,left,right):return self.render(self.s,count,left,right)
    def start_driver(self):
        size,periods=BUFFER_PROFILES[self.config['audio_buffer']]
        self.driver=self.start_native(self.s,size,periods)==0
        return self.driver
    def change_buffer(self,index):
        old=self.config['audio_buffer']
        if index==old:return True
        self.config['audio_buffer']=index
        if self.test or self.start_driver():return True
        self.config['audio_buffer']=old;self.start_driver();return False
    def close(self):
        if self.s:self.drop(self.s);self.s=None
        self.driver=None

class Raw:
    def __init__(self):self.st=0;self.data=[]
    def feed(self,data):
        for b in data:
            if b>=248:continue
            if b>=128:self.st=b;self.data=[];continue
            if self.st>>4 not in (8,9,11):continue
            self.data.append(b)
            if len(self.data)==2:
                n,v=self.data;self.data=[]
                yield self.st,n,v

def switch_font(sound,path):
    if sound.font(sound.s,str(path).encode('utf-8'))!=0:raise ValueError('Invalid or unsupported SF2')
