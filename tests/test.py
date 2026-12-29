import tempfile,os
work=tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"]=work.name
from main import *
from PyQt5.QtTest import QTest
from unittest.mock import patch
patch.object(Piano,'devices',return_value=[]).start()
def wait_until(predicate):
    for _ in range(60):
        if predicate():return
        QTest.qWait(5)
    assert predicate(), 'Timed out waiting for MIDI event'
import tempfile
app=QApplication([]);app.setStyle('Fusion')
p=Piano(True);p.show()
def shot(name):
    QTest.qWait(260);p.grab().save(work.name+'/'+name+'.png')
shot('main')
s=p.audio
assert s
s.on(s.s,0,60,90)
buf=(C.c_short*8192)()
render=s.lib.fluid_synth_write_s16
render.argtypes=[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_int,C.c_int]
assert render(s.s,4096,buf,0,2,buf,1,2)==0 and max(buf)>0
print('Audio peak',max(buf))
for i in range(14):
    assert len(strings[i])==73 and len(scalenames[i])==16
    p.language(i);p.settings();app.processEvents()
    assert p.stage.layoutDirection()==Qt.LeftToRight and p.isRightToLeft()==(i==9)
    p.tab='theme';p.settings();app.processEvents();p.tab='sound';p.settings();app.processEvents();p.tab='style';p.home()
p.language(3);p.settings();shot('settings2')
p.tab='theme';p.settings();shot('theme2')
p.academy()
for k in ['scale','arp','jump','oct']:
    p.lesson(k);app.processEvents()
    for r in range(36,48):
        for j in range(16 if k in ['scale','oct'] else 18):
            arr=drill(k,r,j,3,90)
            assert all(21<=a[2]<=108 for a in arr)
            if k=='oct':assert len(arr)==2*(3*len(SCALES[j])+1)
p.studio('ear');p.target=60;p.press('foo',72);assert p.pts==0 and p.total==1
p.new_question();p.press('bar',p.target);assert p.pts==1 and p.total==2
p.settings();p.resume();assert p.total==2
p.select(1,True);p.toggle();p.prev-=1.01;p.tick();assert p.wait=={48,60}
p.press(1,48);p.settings();p.resume();assert p.wait=={60}
p.toggle();p.press(2,60);assert p.pts==20 and not p.wait
p.lastmove-=3;p.tick();assert p.rest
p.reveal();assert not p.rest
p.home();p.resume()
track=[(i*.065+.5,i*.065+.68,[60,61,60,60,62,63,64,62,65][i%9],83) for i in range(70)]
base,keys=geometry(870,410,True,23)
blocks=list(bars(track,keys,base,0,86))
assert not any(r.intersects(q) for i,(_,_,r) in enumerate(blocks) for _,_,q in blocks[i+1:])
print('dense bars',len(blocks))
p.library.append(('MIDI',track));p.select(2);shot('dense')
p.studio('free');QTest.keyPress(p,Qt.Key_A);assert 60 in p.held.values();QTest.keyRelease(p,Qt.Key_A)
assert not p.held
p.studio('free')
reader,writer=os.pipe();os.set_blocking(reader,False)
import select as io_select
node='/dev/snd/midiC42D0'
real_open=os.open
def fd(path,*args,**kwargs):
    if path==node:return reader
    return real_open(path,*args,**kwargs)
with patch.object(p,'devices',return_value=[node]),patch.object(os,'open',side_effect=fd):
    p.scan_live();assert p.connected==node and p.fd==reader
    p.toggle_take()
    os.write(writer,bytes([144,61,99,63,90,66,100]));wait_until(lambda:not io_select.select([reader],[],[],0)[0]);QTest.qWait(120)
    assert sorted(p.held.values())==[61,63,66]
    os.write(writer,bytes([176,64,127,128,61,0,63,0,66,0]));wait_until(lambda:not io_select.select([reader],[],[],0)[0]);QTest.qWait(45)
    assert len(p.sustained)==3
    assert not p.held and not p.strikes and len(p.trails)==3
    frozen=list(p.trails)
    QTest.qWait(70)
    assert p.trails==frozen and not p.capture
    os.write(writer,bytes([176,64,0]));wait_until(lambda:not io_select.select([reader],[],[],0)[0]);QTest.qWait(25)
    assert not p.held and not p.sustained and p.trails==frozen
    assert len(p.take)==3 and [t[1] for t in p.take]==[r[1] for r in frozen]
    p.toggle_take();assert len(p.library[-1][1])==3
    saved=midi(next(p.recdir.glob('*.mid')))
    for row,tail in zip(saved,saved.sound_ends):
        trail=next(r for r in frozen if r[2]==row[2])
        assert abs((row[1]-row[0])-(trail[1]-trail[0]))<.002
        assert tail>row[1]+.06
    with patch.object(p.audio,'off',wraps=p.audio.off) as off:
        def send(*events):
            os.write(writer,bytes(events));wait_until(lambda:not io_select.select([reader],[],[],0)[0]);QTest.qWait(30)
        send(176,64,127,144,60,95,60,0)
        assert not p.strikes and (0,60) in p.sustained and off.call_count==0
        send(144,60,100)
        assert (0,60) in p.strikes and not p.sustained
        off.reset_mock()
        send(176,64,0)
        assert (0,60) in p.strikes and off.call_count==0
        send(128,60,0)
        assert not p.strikes and off.call_count==1
        off.reset_mock()
        send(176,64,127,144,65,112,128,65,0)
        assert not p.strikes and off.call_count==0
        send(176,64,0)
        assert off.call_count==1
    os.close(writer);wait_until(lambda:p.fd is None);assert p.fd is None
p.select(len(p.library)-1);p.toggle();p.prev-=1.01;p.tick();assert sorted(p.active)==[61,63,66]
p.studio('free')
assert list(Raw().feed([144,60,98,61,88,128,60,0]))==[(144,60,98),(144,61,88),(128,60,0)]
with tempfile.TemporaryDirectory() as d:
    f=Path(d)/'song.mid';f.write_bytes(bytes.fromhex('4d546864000000060000000100604d54726b0000000c00903c6460803c0000ff2f00'))
    assert midi(f)==[(1.,1.5,60,100,UNKNOWN)]
    p.open_file(f)
    img=encode(Path(work.name)/'main.png');assert not decode(img).isNull()
    t=preset(1);t.update(image=img);f.write_text(json.dumps(t));assert read_config(f,True)==t
    p.apply(t);p.home();p.settings();shot('preview')
    t.update(bg='no');f.write_text(json.dumps(t))
    try:read_config(f,True);raise AssertionError
    except ValueError:pass
p.close();print('PASS')
