import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from PyQt5.QtTest import QTest

app=QApplication([])
def until(check):
    end=time.monotonic()+3
    while not check() and time.monotonic()<end:QTest.qWait(8)
    assert check()
def render(p,count=4096):
    l=(C.c_float*count)();r=(C.c_float*count)()
    assert p.audio.render_block(count,l,r)==0
    return max(map(abs,l))
assert len(lobby_rows)==14 and all(len(r)==len(lobby_keys) for r in lobby_rows)
a,b=Piano(True),Piano(True)
for p in (a,b):
    p.devices=lambda:[]
    p.studio('free')
b.cfg['bg']='#123456'
a.room.port=0
a.room.host(' ',0)
assert a.room.me is None and a.room.message=='badprofile'
a.room.host('Yusuf',0)
code=a.room.code
assert len(code)==6 and code.isdigit()
port=a.room.port
b.room.port=port
b.room.join(f'{(int(code)+1)%1000000:06d}','127.0.0.1',name='Ada',color=1)
until(lambda:b.room.message=='netfail')
assert a.room.players=={0}
b.room.join(code,name='Çağrı',color=0)
until(lambda:b.room.message=='colortaken')
assert b.room.taken==1 and a.room.players=={0}
b.room.join(code,name='Çağrı',color=1)
until(lambda:b.room.players=={0,1})
a.up_shift.click();b.down_shift.click()
assert (a.transpose,b.transpose)==(1,-1)
a.toggle_take()
a.midi_bytes(bytes([144,60,101]))
until(lambda:b.held.get(('peer',0,61))==61)
assert render(b)>.0001 and b.cfg['bg']=='#123456'
a.shift_reset.click()
b.press('mouse',62,111)
until(lambda:a.held.get(('peer',1,61))==61)
assert a.room.profiles==b.room.profiles=={0:('Yusuf',0),1:('Çağrı',1)}
a.stage.grab()
assert a.stage.key_colors[61]==tuple(sorted(net.COLORS[:2]))
assert a.strikes[(0,60)][3]==net.COLORS[0] and a.strikes[('peer',1,61)][3]==net.COLORS[1]
a.midi_bytes(bytes([128,60,0]))
until(lambda:len(b.held)==1)
assert a.held=={('peer',1,61):61} and b.held=={'mouse':61}
b.release('mouse')
until(lambda:not a.held)
a.toggle_take()
assert [r[2] for r in a.library[a.latest_take][1]]==[61]
a.set_shift(-12);a.press(65,21);assert not a.held
a.set_shift(12);a.press(65,108);assert not a.held
a.shift_reset.click()
c=net.Lobby(port=port);d=net.Lobby(port=port);extra=net.Lobby(port=port)
b.midi_bytes(bytes([176,64,127,144,61,97]))
until(lambda:('peer',1,60) in a.held)
received=[]
c.received.connect(lambda *args:received.append(args))
c.join(code,'127.0.0.1',name='C',color=2)
until(lambda:(1,net.ON,60,97) in received)
assert (1,net.PEDAL,0,127) in received
d.join(code,'127.0.0.1',name='D',color=3)
until(lambda:len(d.players)==4 and len(c.players)==4 and len(b.room.players)==4)
extra.join(code,'127.0.0.1',name='E',color=4)
until(lambda:extra.message=='netfail')
with patch.object(a.audio,'cc',wraps=a.audio.cc) as cc:
    b.midi_bytes(bytes([128,61,0,176,64,0]))
    until(lambda:(1,net.PEDAL,0,0) in received)
    assert (1,net.OFF,60,0) in received
    assert any(call.args[1:]==(4,64,0) for call in cc.call_args_list)
c.send(net.ON,64,121)
until(lambda:('peer',2,64) in a.held and ('peer',2,64) in b.held)
b.room.kick(2)
assert len(b.room.players)==4
a.room.kick(2)
until(lambda:c.message=='kicked' and not b.held and not a.held)
assert a.room.code!=code and a.room.players=={0,1,3}
extra.join(a.room.code,'127.0.0.1',name='E',color=2)
until(lambda:extra.me==2 and b.room.profiles.get(2)==('E',2))
extra.leave()
d.client.write(bytes([0,net.ON,62,100]))
until(lambda:a.room.players=={0,1})
assert not a.held
a.press(65,60)
until(lambda:bool(b.held))
a.home()
until(lambda:not b.held and b.room.me is None)
b.studio('ear');b.press(65,60);assert b.held[65]==60
a.close();b.close();work.cleanup()
print('PASS: LAN discovery, direct IP, code, 4 players, pedal, audio, transpose, recording, kick, disconnect')
