import os,tempfile,math,time
from ctypes import c_float
from audiofx import AUDIO_DEFAULTS,audio_config
from engine import Sound,C,DEFAULT_FONT
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
app=QApplication([])
assert len(audio_rows)==len(LANG)==14 and all(len(r)==len(audio_keys) and all(r) for r in audio_rows)
assert audio_config({'bass':99,'limiter':'false','audio_buffer':7})['bass']==12
assert audio_config({'bass':99,'limiter':'false','audio_buffer':7})['limiter'] is True
assert audio_config({'bass':99,'limiter':'false','audio_buffer':7})['audio_buffer']==2
count=1024
def arrays(level):
    x=(c_float*count)(*(level*math.sin(2*math.pi*i/71) for i in range(count)))
    y=(c_float*count)(*(level*math.cos(2*math.pi*i/71) for i in range(count)))
    return x,y
d_sound=Sound(True);d=d_sound.fx
d.configure(dict(AUDIO_DEFAULTS,volume=100,normalize=False))
for _ in range(8):
    l,r=arrays(1.7);d.process(l,r,count)
    assert max(map(abs,l))<=.891251 and max(map(abs,r))<=.891251
assert d.status()=='limiting' and d.reduction>0
d.configure(dict(AUDIO_DEFAULTS,volume=100,normalize=False,limiter=False))
l,r=arrays(1.7);d.process(l,r,count)
assert d.status()=='clip'
d.configure(dict(AUDIO_DEFAULTS,volume=0,normalize=False))
for _ in range(30):
    l,r=arrays(1.7);d.process(l,r,count)
assert max(map(abs,l))<.00001
d_sound.close()
def response(freq,key,db):
    sound=Sound(True);fx=sound.fx;cfg=dict(AUDIO_DEFAULTS,volume=50,normalize=False);cfg[key]=db;fx.configure(cfg)
    for k in range(50):
        l=(c_float*count)(*(.04*math.sin(2*math.pi*freq*(i+k*count)/48000) for i in range(count)))
        r=(c_float*count)(*l);fx.process(l,r,count)
    result=math.sqrt(sum(x*x for x in l)/count);sound.close();return result
for freq,key in ((80,'bass'),(800,'mid'),(7500,'treble'),(10000,'brightness')):
    assert response(freq,key,12)>response(freq,key,0)*1.3,key
d_sound=Sound(True);d=d_sound.fx;d.configure(dict(AUDIO_DEFAULTS,volume=50))
for _ in range(150):
    l,r=arrays(.03);d.process(l,r,count)
assert d.auto>1.3
for _ in range(100):
    l,r=arrays(.75);d.process(l,r,count)
assert d.auto<.85
d_sound.close()
s=Sound(True,dict(AUDIO_DEFAULTS,volume=100,bass=10,mid=8,treble=10,brightness=8,chorus=50))
assert s.change_buffer(2)
s.cc(s.s,16,64,127)
t=time.perf_counter();peak=0.
for block in range(160):
    if block%3==0:
        n=36+(block//3)%52;s.on(s.s,16,n,127);s.off(s.s,16,n)
    l=(c_float*count)();r=(c_float*count)();assert s.render_block(count,l,r)==0
    peak=max(peak,max(map(abs,l)),max(map(abs,r)))
    assert peak<=.891251
elapsed=time.perf_counter()-t
assert peak>.01
s.cc(s.s,16,64,0);s.quiet(s.s,-1)
s.close()
p=Piano(True)
p.tab='sound';p.settings()
for k in ('bass','mid','treble','brightness'):p.change(k,6)
p.set_buffer(2);p.test_audio();p.end_audio_test()
assert p.cfg['audio_buffer']==2 and p.audio.config['bass']==6
f=Path(work.name)/'settings.json';f.write_text(json.dumps(p.cfg))
assert read_config(f)['bass']==6 and read_config(f)['audio_buffer']==2
p.reset_audio();assert all(p.cfg[k]==v for k,v in AUDIO_DEFAULTS.items())
p.studio('free')
from unittest.mock import patch
with patch.object(p.audio,'cc',wraps=p.audio.cc) as cc,patch.object(p.audio,'off',wraps=p.audio.off) as off:
    p.midi_bytes(bytes([176,64,127,144,60,100,128,60,0,145,60,100,129,60,0]))
    assert (0,60) in p.sustained and not p.held
    assert [c.args[1] for c in off.call_args_list]==[16,17]
    p.midi_bytes(bytes([176,64,0]))
    assert not p.sustained and cc.call_args.args==(p.audio.s,16,64,0)
p.close()
print('PASS: limiter, clipping indicator, gain normalization, EQ, effects, buffer, 14 locales, config migration, independent sustain')
print('Stress peak %.3f; %.2fs CPU/wall rendering for %.2fs audio'%(peak,elapsed,160*count/48000))
