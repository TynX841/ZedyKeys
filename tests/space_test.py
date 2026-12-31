import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from PyQt5.QtTest import QTest
app=QApplication([])
p=Piano(True)
p.show();p.studio('free');QTest.qWait(20)
assert not p.cfg['toggle_space']
p.cfg['qwerty88']=True
p.detect_repeat=True
def event(kind,key,repeat=False):
    ev=QKeyEvent(kind,key,Qt.NoModifier,key+2,0,0,'',repeat)
    ev.setTimestamp(400)
    app.sendEvent(p.room_button,ev)
down,up=QEvent.KeyPress,QEvent.KeyRelease
keys=list(map(ord,'QWERTYUIOP'))
with patch.object(p,'press',wraps=p.press) as play:
    for key in keys:event(down,key)
    for i in range(100):event(down,keys[i%10],i%3==0)
    assert play.call_count==len(p.held)==len(p.strikes)==10
    for key in reversed(keys):event(up,key)
    assert not p.held and not p.keys_down
p.toggle_take()
event(down,Qt.Key_Space)
assert p.space_active and p.space_button.isChecked()
event(down,Qt.Key_T);QTest.qWait(30);event(up,Qt.Key_T)
assert not p.held and not p.strikes
QTest.qWait(80)
event(up,Qt.Key_Space);p.toggle_take()
assert not p.space_active
song=p.library[-1][1]
assert [ev[-1] for ev in song.pedals]==[127,0] and song.sound_ends[0]>song[0][1]+.05
p.settings()
mode=p.centralWidget().findChild(QComboBox,'spaceMode')
mode.activated[int].emit(1)
p.test=False;p.save();p.test=True
assert read_config(FILE)['toggle_space']
p.resume()
for want in (True,False,True):
    event(down,Qt.Key_Space)
    for i in range(6):event(down,Qt.Key_Space,i%2==0)
    event(up,Qt.Key_Space)
    assert p.space_active==want
p.stop();assert not p.space_active and not p.keys_down
p.close();work.cleanup()
print('PASS: 10 simultaneous keys, 100 repeats, hold, toggle, MIDI CC64, focus reset')
