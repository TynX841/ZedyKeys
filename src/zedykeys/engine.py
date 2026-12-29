import sys
import os, json, glob, math, random, time, bisect, re, base64
from pathlib import Path
import ctypes as C
ROOT=Path(__file__).resolve().parent
if getattr(sys,'frozen',False):ROOT=Path(sys._MEIPASS)/'src'/'zedykeys'
WINDOWS=os.name=='nt'
WIN_DIR=ROOT.parent.parent/'packaging'/'windows'
BUNDLED=bool(getattr(sys,"frozen",False))
DEFAULT_FONT=WIN_DIR/"sound"/"TimGM6mb.sf2" if WINDOWS or BUNDLED else Path("/usr/share/sounds/sf2/TimGM6mb.sf2")
def load_synth():
    if not WINDOWS:return C.CDLL('libfluidsynth.so.3')
    runtime=WIN_DIR/'runtime'
    dll=next(f for f in runtime.glob('*.dll') if f.name.lower().startswith(('fluidsynth','libfluidsynth')))
    with os.add_dll_directory(str(runtime)):
        return C.CDLL(str(dll))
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
    def lift(ch):
        down.discard(ch)
        for i in tails.pop(ch,[]):sound[i]=t
    for tick,key,n,v in sorted(events,key=lambda e:e[0]):
        t+=(tick-prev)*tempo/(div*1e6);prev=tick
        if key is None:tempo=v or tempo;continue
        if isinstance(key,int):
            if v>=64:down.add(key)
            else:lift(key)
            continue
        if key in active:
            i=active.pop(key);out[i][1]=t
            if key[1] in down:tails.setdefault(key[1],[]).append(i)
        if v:
            active[key]=len(out);out.append([t,t+.45,n,v,hands[key[0]]]);sound.append(0.)
    if not out:raise ValueError()
    for ch in list(down):lift(ch)
    result=MidiRows((a,max(b,a+.001),n,v,h) for a,b,n,v,h in out)
    result.sound_ends=[max(end,row[1]) for row,end in zip(result,sound)]
    result.original_bytes=data
    result.key_signature=min(signatures,key=lambda x:x[0])[1] if signatures else None
    return result

class Sound:
    def __init__(self,test=False):
        self.lib=L=load_synth()
        P,I,S=C.c_void_p,C.c_int,C.c_char_p
        def fn(name,ret,*args):
            f=getattr(L,name);f.restype=ret;f.argtypes=args;return f
        self.settings=fn('new_fluid_settings',P)()
        fn('fluid_settings_setint',I,P,S,I)(self.settings,b'synth.polyphony',96)
        self.s=fn('new_fluid_synth',P,P)(self.settings)
        if not self.s:raise RuntimeError()
        sf=fn('fluid_synth_sfload',I,P,S,I)(self.s,os.fsencode(DEFAULT_FONT),1)
        if sf<0:raise RuntimeError()
        self.on=fn('fluid_synth_noteon',I,P,I,I,I)
        self.off=fn('fluid_synth_noteoff',I,P,I,I)
        self.quiet=fn('fluid_synth_all_sounds_off',I,P,I)
        self.gain=fn('fluid_synth_set_gain',None,P,C.c_float)
        self.release=fn('delete_fluid_synth',None,P)
        self.drop=fn('delete_fluid_settings',None,P)
        self.close_driver=fn('delete_fluid_audio_driver',None,P)
        self.driver=None
        if not test:
            drivers=(b'wasapi',b'dsound',b'waveout') if WINDOWS else (b'pulseaudio',b'alsa')
            for driver in drivers:
                fn('fluid_settings_setstr',I,P,S,S)(self.settings,b'audio.driver',driver)
                self.driver=fn('new_fluid_audio_driver',P,P,P)(self.settings,self.s)
                if self.driver:break
            if not self.driver:self.close();raise RuntimeError()
    def close(self):
        if self.driver:self.close_driver(self.driver)
        self.release(self.s);self.drop(self.settings)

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
    lib=sound.lib;s=sound.s
    sf=lib.fluid_synth_sfload(s,os.fsencode(path),0)
    if sf<0:raise ValueError()
    select=lib.fluid_synth_program_select
    select.argtypes=[C.c_void_p,C.c_int,C.c_int,C.c_int,C.c_int]
    drop=lib.fluid_synth_sfunload;drop.argtypes=[C.c_void_p,C.c_int,C.c_int]
    if select(s,0,sf,0,0)<0:
        drop(s,sf,0);raise ValueError()
    for channel in (1,2):select(s,channel,sf,0,0)
    if hasattr(sound,'custom'):drop(s,sound.custom,0)
    sound.custom=sf
