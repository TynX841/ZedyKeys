import os,sys,tempfile
from unittest.mock import patch
from PyQt5.QtCore import QCoreApplication
from PyQt5.QtTest import QTest
from online import Online
from lobby import Lobby,ON,OFF
if sys.platform!='linux':sys.exit(0)
app=QCoreApplication([])
def until(check):
    for _ in range(150):
        if check():return
        QTest.qWait(8)
    assert check()
with tempfile.TemporaryDirectory() as work,patch.dict(os.environ,XDG_RUNTIME_DIR=work),patch.object(Online,'launch',lambda self:None):
    a,b,c=Lobby(),Lobby(),Lobby()
    a.internet('Host',4)
    a.rtc.receive('["ready"]')
    assert a.local.serverAddress().toString()=='127.0.0.1'
    marker=a.marker
    code=a.code
    b.internet('ZedyBot',4,code)
    until(lambda:b.message=='colortaken')
    assert b.taken==16
    b.internet('ZedyBot',0,code)
    until(lambda:b.players=={0,1})
    assert b.rtc is None and a.me==0
    received=[]
    a.received.connect(lambda *args:received.append(args))
    b.send(ON,60,117)
    until(lambda:(1,ON,60,117) in received)
    a.rtc.receive('["lost","WS_1008",false]')
    b.send(OFF,60)
    until(lambda:(1,OFF,60,0) in received)
    assert a.message=='offlinehost'
    c.allow_local=False
    c.internet('WebTest',3,code)
    assert c.rtc and not c.client
    c.leave()
    a.kick(1)
    until(lambda:b.message=='kicked')
    assert not marker.exists() and a.marker.exists() and a.code!=code
    a.leave()
    assert not a.marker.exists()
print('PASS: same-device guest, independent Internet diagnostic, conflict, kick, cleanup')
