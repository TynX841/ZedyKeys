import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
app=QApplication([])
p=Piano(True)
p.devices=lambda:[]
p.show()
path=Path(work.name)/'test.mid'
notes=[(1,1.1,60,101,2),(1,1.1,60,100,5),(2.6,2.7,64,100,2)]
def load(pedal):
    path.write_bytes(encode_take(notes,pedal))
    src=midi(path)
    p.library.append((path.name,src))
    p.select(len(p.library)-1)
    return src
def advance(pos):
    p.prev=time.monotonic()-(pos-p.pos)
    p.tick()
def render(n):
    l=(C.c_float*n)();r=(C.c_float*n)()
    assert p.audio.render_block(n,l,r)==0
    return p.audio.fx.voices
def song_events(mock):
    return [c.args[1:] for c in mock.call_args_list if c.args[1]<16]
song=load([(1,2,100),(2.25,2,0)])
assert p.pedal_button is None and list(song.channels)==[2,5,2]
assert abs(song.sound_ends[0]-2.25)<1e-6 and abs(song[0][1]-1.1)<1e-6
with patch.object(p.audio,'cc',wraps=p.audio.cc) as cc,patch.object(p.audio,'off',wraps=p.audio.off) as off:
    p.toggle();advance(1.03)
    assert song_events(cc)==[(2,64,100)]
    assert render(4096)>0
    advance(1.16)
    assert song_events(off)==[(2,60),(5,60)]
    assert render(40000)>0
    p.midi_bytes(bytes([179,64,127]))
    advance(2.3)
    assert song_events(cc)[-2:]==[(2,64,127),(5,64,127)]
    p.midi_bytes(bytes([179,64,0]))
    assert song_events(cc)[-2:]==[(2,64,0),(5,64,0)]
    assert render(40000)==0
    p.seek(1.5);cc.reset_mock();p.toggle()
    assert song_events(cc)==[(2,64,100)]
    p.toggle();p.toggle();advance(2.31)
    assert song_events(cc)[-1]==(2,64,0)
    p.change_key(0,2)
    assert p.playback.automatic and p.pedal_button is None
    p.stop()
song=load([])
assert p.pedal_button is not None
with patch.object(p.audio,'cc',wraps=p.audio.cc) as cc:
    p.pedal_button.click();p.toggle();advance(1.03)
    assert p.playback.manual and song_events(cc)==[(2,64,127),(5,64,127)]
    render(4096);advance(1.2)
    assert render(40000)>0
    p.midi_bytes(bytes([176,64,64]));p.pedal_button.click()
    assert p.pedal_button.isChecked() and p.playback.manual
    p.midi_bytes(bytes([176,64,63]))
    assert not p.pedal_button.isChecked() and render(40000)==0
    p.midi_bytes(bytes([177,64,127]))
    assert p.pedal_button.isChecked() and song_events(cc)[-2:]==[(2,64,127),(5,64,127)]
    p.seek(0)
    assert not p.pedal_button.isChecked() and not p.playback.manual
    p.toggle();advance(1.02);render(3000);advance(1.17)
    assert render(40000)==0
for mode in ('listen','practice','accuracy'):
    p.studio(mode)
    assert p.pedal_button is not None
    p.pedal_button.click();p.stop()
    assert not p.playback.manual
p.studio('free')
assert p.pedal_button is None and p.playback is None
p.close()
work.cleanup()
print('PASS: channel CC64, playback, physical pedal, button, seek, transposition and actual release')
