import os,tempfile
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from PyQt5.QtTest import QTest
from unittest.mock import patch
patch.object(Piano,'devices',return_value=[]).start()
def wait_until(predicate):
    for _ in range(60):
        if predicate():return
        QTest.qWait(5)
    assert predicate(), 'Timed out waiting for MIDI event'
app=QApplication([]);app.setStyle('Fusion')
p=Piano(True);p.show();p.language(3)
buf=(C.c_short*4096)()
render=p.audio.lib.fluid_synth_write_s16
render.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_int,C.c_int]
def drain():render(p.audio.s,2048,buf,0,2,buf,1,2)
def shot(k):
    QTest.qWait(240)
    if os.getenv('SNAPS'):p.grab().save('/tmp/zk'+k+'.png')
shot('home')
assert chord([57,60,64,67])=='Am7' and chord([64,67,72])=='C/E'
assert len(more)==14 and all(len(i)==len(extra) for i in more)
p.studio('free')
reader,writer=os.pipe();os.set_blocking(reader,False)
real=os.open
node='/dev/snd/midiC44D0'
def op(path,*args,**kwargs):return reader if path==node else real(path,*args,**kwargs)
with patch.object(p,'devices',return_value=[node]),patch.object(os,'open',side_effect=op):
    p.scan_live();assert p.connected==node and p.fd==reader
    for j in range(5):
        p.lesson('scale');p.library.append((('scale',60,0),drill('scale',60,0,1,100)));p.select(len(p.library)-1,True);p.toggle()
        for a,b,n,v,h in p.rows:
            drain();p.prev-=1;p.tick();assert p.wait=={n}
            os.write(writer,bytes([144,n,81,128,n,0]));wait_until(lambda:not p.wait);assert not p.wait
        drain();p.prev-=1.5;p.tick();assert not p.playing and p.pos==p.end
        os.write(writer,bytes([144,65,90]));wait_until(lambda:65 in p.held.values());assert 65 in p.held.values()
        os.write(writer,bytes([128,65,0]));wait_until(lambda:not p.held);assert not p.held
        p.toggle();assert p.playing and p.pos<p.end;p.stop()
    print('5 complete scale cycles and subsequent MIDI passed')
    drain();p.select(0);p.toggle();p.prev-=50;p.tick();assert not p.playing
    p.toggle();p.loop=True;p.prev-=50;p.tick();assert p.playing and p.pos==0;p.loop=False
    p.select(1,True);p.hand=2;p.studio('practice');p.toggle();p.prev-=1.02;p.tick()
    assert p.wait=={60} and 48 in p.active
    p.start_accuracy(1);p.hand=2;p.studio('accuracy');p.toggle();p.prev-=1.01;p.tick()
    assert 48 in p.active and 60 not in p.active
    p.press(1,60);p.release(1);p.press(2,61);p.release(2)
    assert len(p.judge.used)==1 and p.judge.extra==1
    p.prev-=100;p.tick();assert p.judge.missed==len(p.targets)-1
    drain();p.studio('free');p.toggle_click();p.tick();assert p.beat==1;p.toggle_click()
    p.toggle_take()
    for n in (57,60,64,67):p.press(n,n,87)
    assert 'Am7' in p.chordname.text()
    p.show_visual();shot('visual');p.show_visual()
    for n in (57,60,64,67):p.release(n)
    p.toggle_take();f=next(p.recdir.glob('*.mid'));assert len(midi(f))==4
    p.settings();p.tab='sound';p.settings();p.set_font('/usr/share/sounds/sf2/TimGM6mb.sf2')
    assert p.cfg['font'];p.set_font('');assert not p.cfg['font'];shot('sound')
    p.stats();shot('stats')
    assert p.usage.report()[0][1]['completed']==6
    os.close(writer)
p.close()
q=Piano(True);assert q.usage.report()[0][1]['sessions']==2
assert q.library[-1][0]==f.stem;q.close()
print('PASS: finish, replay, loop, hand, accuracy, metronome, chord, fullscreen, SF2, .mid, persistent stats')
