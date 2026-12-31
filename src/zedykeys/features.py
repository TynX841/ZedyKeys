from engine import *
import sqlite3,datetime,struct
from collections import Counter
_chord_names={}
for _pattern,_name in zip(CHORDS,SYMBOLS):
    _chord_names.setdefault(frozenset(n%12 for n in _pattern),_name)

def chord(notes):
    pitches=sorted(set(notes))
    if len(pitches)<3:return ''
    bass=pitches[0]%12
    for root in sorted(set(n%12 for n in pitches),key=lambda x:x!=bass):
        name=_chord_names.get(frozenset((n-root)%12 for n in pitches))
        if name is not None:
            return NAMES[root]+('' if name=='maj' else name)+('' if root==bass else '/'+NAMES[bass])
    return ''
def vlq(val):
    data=[val&127];val>>=7
    while val:data.insert(0,128|(val&127));val>>=7
    return bytes(data)
def piano_file(events):
    def track(data):
        data+=bytes.fromhex('00 ff 2f 00')
        return b'MTrk'+struct.pack('>I',len(data))+data
    conductor=bytes.fromhex('00 ff 51 03 07 a1 20 00 ff 58 04 04 02 18 08')
    out=bytearray(b'\x00\xff\x03\x05Piano')
    for ch in sorted({cmd&15 for _,_,cmd,_,_ in events}):
        out.extend((0,192|ch,0))
    last=0
    for tick,order,cmd,n,v in sorted(events,key=lambda e:e[:2]):
        if not (0<=tick-last<=0xfffffff and 0<=n<=127 and 0<=v<=127):
            raise ValueError('MIDI event')
        out.extend(vlq(tick-last));out.extend((cmd,n,v));last=tick
    return b'MThd'+struct.pack('>IHHH',6,1,2,480)+track(conductor)+track(out)

def encode_take(rows,pedals=()):
    used={row[4] if len(row)>4 else 0 for row in rows}
    alternate=next((i for i in range(16) if i!=9 and i not in used),0)
    def piano(ch):return alternate if ch==9 else ch
    def ticks(t):return max(0,round((t-1)*960))
    events=[(ticks(t),t,176|piano(ch),64,value) for t,ch,value in pedals if ch in used]
    for a,b,n,v,*channel in rows:
        ch=piano(channel[0]) if channel else 0
        start=ticks(a)
        events.extend([(start,a,144|ch,n,v),(max(start+1,ticks(b)),b,128|ch,n,0)])
    return piano_file(events)

def recording_export(song):
    data=song.original_bytes
    if not (data.startswith(bytes.fromhex('4d546864 00000006 0000 0001 01f4 4d54726b')) and
            data[22:29]==bytes.fromhex('00 ff 51 03 07 a1 20')):return data
    events=[]
    i=29;elapsed=0
    while i<len(data):
        delta=0
        for _ in range(4):
            if i>=len(data):return data
            b=data[i];i+=1
            delta=delta*128+(b&127)
            if b<128:break
        else:return data
        elapsed+=delta
        if i+3>len(data):return data
        cmd,key,v=data[i:i+3];i+=3
        if (cmd,key,v)==(255,47,0) and i==len(data) and delta==0:
            return piano_file(events)
        if cmd>>4 not in (8,9) and not (cmd>>4==11 and key==64):return data
        events.append((round(elapsed*.96),i,cmd,key,v))
    return data

def duration(s):
    s=int(s);return f'{s//3600:02}:{s//60%60:02}:{s%60:02}'
def percent(hits,attempts):
    return f'{100*hits/attempts:.1f}%' if attempts else '—'
class Usage:
    fields='uptime active sessions presses completed hits attempts earhits ears'.split()
    def __init__(self,path):
        self.last=time.monotonic();self.until=0;self.session=0;self.pending=Counter(sessions=1)
        self.day=datetime.date.today().isoformat()
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            self.db=sqlite3.connect(path,timeout=.1)
            self.db.execute('CREATE TABLE IF NOT EXISTS daily(day TEXT PRIMARY KEY,'+','.join(k+' REAL DEFAULT 0' for k in self.fields)+')')
        except (OSError,sqlite3.Error):self.db=None
    def update(self):
        now=time.monotonic()
        if 0<=now-self.last<30:
            self.pending['uptime']+=now-self.last;self.session+=now-self.last
            self.pending['active']+=max(0,min(self.until,now)-self.last)
        self.last=now
    def key(self):
        self.update();self.until=self.last+5;self.pending['presses']+=1
    def flush(self):
        self.update()
        if not self.db:return False
        try:
            with self.db:
                self.db.execute('INSERT OR IGNORE INTO daily(day) VALUES(?)',(self.day,))
                self.db.execute('UPDATE daily SET '+','.join(k+'='+k+'+?' for k in self.fields)+' WHERE day=?',[self.pending[k] for k in self.fields]+[self.day])
            self.pending.clear();self.day=datetime.date.today().isoformat()
            return True
        except sqlite3.Error:return False
    def report(self):
        if not self.flush():return []
        try:return [(r[0],dict(zip(self.fields,r[1:]))) for r in self.db.execute('SELECT * FROM daily ORDER BY day DESC')]
        except sqlite3.Error:return []
class Accuracy:
    def __init__(self,rows,offset):
        self.targets=[(t,n) for t,b,n,v,*_ in rows if t>=offset-.00001]
        self.times=[v[0] for v in self.targets];self.used=set();self.errors=[];self.extra=0;self.missed=0;self.pos=0
    def advance(self,pos,rate):
        before=self.missed
        while self.pos<len(self.times) and self.times[self.pos]<pos-.15*rate:
            if self.pos not in self.used:self.missed+=1
            self.pos+=1
        return self.missed-before
    def key(self,n,pos,rate):
        lo=max(self.pos,bisect.bisect_left(self.times,pos-.15*rate))
        hi=bisect.bisect_right(self.times,pos+.15*rate)
        candidates=[i for i in range(lo,hi) if self.targets[i][1]==n and i not in self.used]
        if not candidates:self.extra+=1;return None
        i=min(candidates,key=lambda i:abs(self.times[i]-pos));self.used.add(i);self.last_hit=i
        delta=(pos-self.times[i])*1000/rate;self.errors.append(abs(delta));return round(delta)
    def summary(self):
        hits=len(self.used);total=hits+self.extra+self.missed
        return f'{hits}/{total}   '+percent(hits,total)+(f'    |Δ| {sum(self.errors)/hits:.0f} ms' if hits else '')

def export_key(data,source,target):
    


    from keychange import pitch_for
    if source==target:return data
    if not (0<=source<24 and 0<=target<24):raise ValueError('key')
    if len(data)<14 or data[:8]!=b'MThd\x00\x00\x00\x06':raise ValueError('header')
    fmt,count,division=struct.unpack('>HHH',data[8:14])
    if fmt>1 or not 0<division<32768:raise ValueError('format')
    def signature(k):
        mode=k//12
        sf=min((i for i in range(-7,8) if (7*i+9*mode)%12==k%12),key=abs)
        return bytes((sf%256,mode))
    offset=14;tracks=[];has_signature=False
    for _ in range(count):
        if data[offset:offset+4]!=b'MTrk':raise ValueError('track')
        size=int.from_bytes(data[offset+4:offset+8],'big');offset+=8
        raw=data[offset:offset+size];offset+=size
        if len(raw)!=size:raise ValueError('length')
        p=0;status=0;out=bytearray()
        def take(n):
            nonlocal p
            if p+n>len(raw):raise ValueError('truncated event')
            v=raw[p:p+n];p+=n;return v
        def var():
            start=p;v=0
            for _ in range(4):
                b=take(1)[0];v=(v<<7)|(b&127)
                if b<128:return v,raw[start:p]
            raise ValueError('VLQ')
        while p<len(raw):
            _,delta=var();out.extend(delta);b=take(1)[0]
            if b<128:
                if not status:raise ValueError('running status')
                p-=1;b=status
            out.append(b)
            if b in (255,240,247):
                kind=take(1) if b==255 else b'';out.extend(kind)
                n,length=var();payload=take(n);out.extend(length)
                if kind==b'\x59' and n==2:
                    sf=int.from_bytes(payload[:1],'big',signed=True);mode=payload[1]
                    if -7<=sf<=7 and mode in (0,1):
                        old=(7*sf+9*mode)%12+12*mode
                        k=((old%12+target%12-source%12)%12)+12*(target//12 if old//12==source//12 else old//12)
                        payload=signature(k);has_signature=True
                out.extend(payload)
            elif 128<=b<240:
                status=b;typ=b>>4;payload=bytearray(take(1 if typ in (12,13) else 2))
                if any(v>=128 for v in payload):raise ValueError('data')
                if typ in (8,9,10) and b&15!=9 and 21<=payload[0]<=108:
                    payload[0]=pitch_for(payload[0],source,target)
                out.extend(payload)
            else:raise ValueError('status')
        tracks.append(out)
    if offset!=len(data):raise ValueError('trailing data')
    if not has_signature and tracks:tracks[0][:0]=b'\x00\xff\x59\x02'+signature(target)
    return data[:14]+b''.join(b'MTrk'+struct.pack('>I',len(t))+t for t in tracks)
