import sys
if not sys.platform.startswith("linux"):raise SystemExit(0)
import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from PyQt5.QtTest import QTest
app=QApplication([])
p=Piano(True)
p.show();p.studio('free');QTest.qWait(20)
def send(kind,time,key=Qt.Key_T,scan=28,repeat=False,mods=Qt.NoModifier):
    event=QKeyEvent(kind,key,mods,scan,0,0,'',repeat)
    event.setTimestamp(time)
    QApplication.sendEvent(p,event)
down,up=QEvent.KeyPress,QEvent.KeyRelease
for extended in (True,False):
    p.cfg['qwerty88']=extended
    with patch.object(p,'press',wraps=p.press) as play:
        send(down,100)
        send(down,260)
        for t in range(600,3600,30):
            send(up,t,repeat=t%90==0)
            send(down,t,repeat=t%90==0,mods=Qt.ShiftModifier)
        print('extended',extended,'starts',play.call_count)
        assert play.call_count==1 and len(p.held)==1
        send(down,3600,Qt.Key_Y,29)
        send(up,3610)
        send(down,3611)
        assert len(p.held)==2 and play.call_count==3
        send(up,3650);send(up,3650,Qt.Key_Y,29)
        QTest.qWait(25)
        assert not p.held
        send(down,3700);send(up,3770);p.stop();send(down,3771)
        QTest.qWait(25)
        assert len(p.held)==1
        p.stop()
p.close()
work.cleanup()
print('PASS: held keys, repeats, independent chord releases, rapid replay and focus reset')
