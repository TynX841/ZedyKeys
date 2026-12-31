import os, tempfile, struct, math, time
from pathlib import Path
from engine import Sound,C,DEFAULT_FONT,switch_font

def chunk(name,data):return name+struct.pack('<I',len(data))+data+b'\0'*(len(data)%2)
def named(text,size=20):return text.encode().ljust(size,b'\0')
def riff(data):return chunk(b'RIFF',b'sfbk'+data)
def fixture(path):
    pcm=[];samples=[];igen=[];ibag=[]
    for j in range(4):
        start=len(pcm);n=4096
        amp=1200 if j<2 else 6000
        freq=220 if j<2 else 440
        pcm.extend(round(amp*math.sin(2*math.pi*freq*i/44100)) for i in range(n))
        pcm.extend([0]*46)
        samples.append(named('sample'+str(j))+struct.pack('<IIIIIBbHH',start,start+n,start+100,start+n-100,44100,60,0,j^1,4 if j%2==0 else 2))
        ibag.append(struct.pack('<HH',len(igen),0))
        values=[(44,0x5000 if j<2 else 0x7f51),(54,1),(34,-11000),(38,-1800),(53,j)]
        igen.extend(struct.pack('<Hh',a,b) for a,b in values)
    samples.append(named('EOS')+bytes(26))
    ibag.append(struct.pack('<HH',len(igen),0))
    ph=named('Piano')+struct.pack('<HHHIII',0,0,0,0,0,0)+named('EOP')+struct.pack('<HHHIII',0,0,1,0,0,0)
    inst=named('Keys')+struct.pack('<H',0)+named('EOI')+struct.pack('<H',4)
    sd=chunk(b'LIST',b'sdta'+chunk(b'smpl',struct.pack('<%dh'%len(pcm),*pcm)))
    pd=chunk(b'LIST',b'pdta'+b''.join([chunk(b'phdr',ph),chunk(b'pbag',struct.pack('<HHHH',0,0,1,0)),chunk(b'pmod',bytes(10)),chunk(b'pgen',struct.pack('<HHHH',41,0,0,0)),chunk(b'inst',inst),chunk(b'ibag',b''.join(ibag)),chunk(b'imod',bytes(10)),chunk(b'igen',b''.join(igen)+bytes(4)),chunk(b'shdr',b''.join(samples))]))
    path.write_bytes(riff(sd+pd))

def block(s,n=2048):
    l=(C.c_float*n)();r=(C.c_float*n)();assert s.render_block(n,l,r)==0
    return max(map(abs,l)),max(map(abs,r))

with tempfile.TemporaryDirectory() as work:
    f=Path(work)/'Piyano-çalgı.sf2';fixture(f)
    s=Sound(True,dict(room_mix=0,volume=70,normalize=False,limiter=True,chorus=0))
    switch_font(s,f)
    def strike(v,ceiling):
        s.configure(dict(room_mix=0,volume=70,normalize=False,limiter=True,chorus=0,velocity_ceiling=ceiling))
        s.quiet(s.s,-1);block(s,8192)
        s.on(s.s,16,60,v)
        return max(block(s))
    assert abs(strike(60,104)-strike(60,127))<1e-6
    assert strike(127,80)<strike(127,104)*.7
    assert strike(127,104)<strike(127,127)*.8
    assert strike(120,104)<strike(127,104)
    s.configure(dict(room_mix=0,volume=70,normalize=False,limiter=True,chorus=0))
    s.quiet(s.s,-1);block(s)
    s.on(s.s,16,60,60)
    soft=block(s);assert min(soft)>.001 and s.fx.voices==2
    s.quiet(s.s,-1);block(s)
    s.on(s.s,16,60,115)
    loud=block(s);assert min(loud)>max(soft)*3
    assert s.fx.voices==2
    s.cc(s.s,16,64,127);s.off(s.s,16,60)
    for _ in range(12):assert max(block(s))>.001
    assert s.fx.voices==2
    s.on(s.s,16,60,115);block(s,128);assert s.fx.voices==4
    s.off(s.s,16,60);s.cc(s.s,16,64,0)
    for _ in range(17):block(s)
    assert s.fx.voices==0
    for pedal in (False,True):
        s.cc(s.s,16,64,127 if pedal else 0)
        s.on(s.s,16,60,120);assert min(block(s))>.001
        s.off(s.s,16,60)
        if pedal:
            assert min(block(s))>.001
            s.cc(s.s,16,64,0)
        assert min(block(s,640))>.001 and s.fx.voices==2
        block(s,32768)
        assert s.fx.voices==0 and max(block(s,4096))<1e-7
    s.cc(s.s,16,64,127)
    for i in range(100):
        s.on(s.s,16,60,120);block(s,256);s.off(s.s,16,60)
    block(s,34560)
    assert s.fx.voices<=4
    s.cc(s.s,16,64,0);block(s,32768)
    assert s.fx.voices==0
    s.on(s.s,16,60,127);s.off(s.s,16,60)
    assert min(block(s))>.001 and min(block(s))>.0005
    block(s,36000)
    s.on(s.s,16,60,127)
    x=(C.c_float*22000)();y=(C.c_float*22000)()
    assert s.render_block(22000,x,y)==0
    assert max(abs(a-b) for a,b in zip(x,x[1:]))<.005
    for key in (21,24,60,84,89,90,108):
        s.quiet(s.s,-1);block(s,4096)
        s.on(s.s,16,key,127);block(s,2048)
        s.off(s.s,16,key)
        count=0
        while s.fx.voices and count<48000*10:
            block(s,256);count+=256
        print('Key',key,'release ms',round(count/48))
        assert not s.fx.voices
        if key==21:assert 1325<count/48<1345
        if key==24:assert 1260<count/48<1400
        if key==60:assert 660<count/48<680
        if key==84:assert 260<count/48<280
        if key==89:assert 175<count/48<200
        if key>=90:assert count/48>1200
    before=f.read_bytes();bad=Path(work)/'bad.sf2';bad.write_bytes(before[:-32])
    try:switch_font(s,bad);raise AssertionError('Corrupt SF2 accepted')
    except ValueError:pass
    s.on(s.s,16,60,110);assert min(block(s))>.001
    assert f.read_bytes()==before
    s.quiet(s.s,-1)
    switch_font(s,DEFAULT_FONT)
    s.on(s.s,0,69,100);assert max(block(s))>.001
    s.close()
if os.name!='nt':
    os.environ['SDL_AUDIODRIVER']='dummy'
    s=Sound(False)
    s.on(s.s,16,60,112)
    for _ in range(25):
        if s.fx.peak>.001:break
        time.sleep(.02)
    assert s.fx.peak>.001 and s.fx.voices>0
    assert s.change_buffer(2)
    s.close()
print('PASS: native SF2 zones, stereo, velocity layers, loop, pedal, repeated key, release, invalid SF2, UTF-8 path and audio backend')
