from PyQt5.QtCore import QCoreApplication
from PyQt5.QtTest import QTest
from unittest.mock import patch
from lobby import Lobby
from online import Online
app=QCoreApplication([])
room=Lobby()
with patch.object(Online,'launch',lambda self:None):
    room.internet('Host',2)
    rtc=room.rtc
    calls=[]
    rtc.call=lambda *args:calls.append(args)
    rtc.register()
    rtc.receive('["ready"]')
    code=room.code
    rtc.receive('["lost","WS_1006",true]')
    QTest.qWait(1200)
    assert len(calls)==2 and calls[0]==calls[1] and rtc.deadline.isActive()
    rtc.receive('["ready"]')
    assert room.me==0 and code==room.code and not room.message
    for _ in range(6):
        rtc.receive('["lost","WS_1006",true]')
        assert rtc.retry.isActive()
        rtc.register()
    rtc.receive('["lost","WS_1006",true]')
    assert room.message=='offlinehost' and not rtc.retry.isActive()
    room.leave()
    room.internet('Guest',3,code)
    room.rtc.receive('["fail","ICE_TIMEOUT"]')
    assert room.me is None and room.detail=='ICE_TIMEOUT' and room.message=='webfail'
print('PASS: reconnect timer, code retention, retry limit and guest diagnostics')
