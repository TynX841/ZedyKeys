import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from online import Online
from PyQt5.QtTest import QTest
app=QApplication([])
def until(check):
    end=time.monotonic()+3
    while not check() and time.monotonic()<end:QTest.qWait(8)
    assert check()
p=Piano(True)
p.show();p.studio('free')
p.room.port=0;p.room.host('Yusuf',1)
chat=p.chatbox
b=net.Lobby(port=p.room.port);b.join(p.room.code,'127.0.0.1',name='Işık',color=2)
until(lambda:b.me==1 and len(b.players)==2)
assert chat.isVisible()
log=[]
b.chat.connect(lambda *args:log.append(args))
chat.entry.setFocus()
QTest.keyClicks(chat.entry,'ASDF test')
QTest.keyClick(chat.entry,Qt.Key_Return)
until(lambda:len(log)==1)
assert log==[(0,'ASDF test')] and not p.held
chat.toggle.click()
assert chat.mini and chat.height()<=50
b.say('🎹 <b>Merhaba</b>')
b.send(net.ON,64,100)
until(lambda:chat.unread and 64 in p.held.values())
assert 'Işık  🎹 <b>Merhaba</b>' in chat.history.toPlainText()
chat.toggle.click()
assert not chat.mini and chat.unread==0
b.send(net.OFF,64)
until(lambda:not p.held)
assert not b.say('a'*241) and not b.say('   ')
def drag(widget,dx,dy):
    point=widget.rect().center()
    QTest.mousePress(widget,Qt.LeftButton,pos=point)
    event=QMouseEvent(QEvent.MouseMove,QPointF(point),QPointF(widget.mapToGlobal(point)+QPoint(dx,dy)),Qt.NoButton,Qt.LeftButton,Qt.NoModifier)
    QApplication.sendEvent(widget,event)
    QTest.mouseRelease(widget,Qt.LeftButton,pos=point)
drag(chat.title,30,18);drag(chat.grip,70,20)
assert p.cfg['chat_rect']==[44,32,380,216],p.cfg['chat_rect']
file=Path(work.name)/'settings.json'
file.write_text(json.dumps(p.cfg))
assert read_config(file)['chat_rect']==p.cfg['chat_rect']
b.leave();p.room.leave()
assert not chat.isVisible() and not chat.history.toPlainText()
a=p.room
a.allow_local=b.allow_local=False
with patch.object(Online,'launch',lambda self:None):
    a.internet('Host',1)
    a.rtc.receive('["ready"]')
    b.internet('Guest',2,a.code)
    b.rtc.receive('["ready"]')
    key='dc_'+'a'*32
    def relay(remote):
        def invoke(fn,*args):
            if fn=='zkSend':
                data=json.dumps(['bytes',*args])
                QTimer.singleShot(0,lambda:remote.receive(data))
        return invoke
    a.rtc.call=relay(b.rtc);b.rtc.call=relay(a.rtc)
    for r in (b,a):r.rtc.receive(json.dumps(['peer',key]))
    until(lambda:b.players=={0,1})
    original=a.code
    a.rtc.receive('["lost","WS_1006",true]')
    assert a.message=='reconnecting' and a.rtc.retry.isActive()
    assert a.players=={0,1} and a.code==original and not chat.isHidden()
    b.say('Test online')
    until(lambda:'Guest  Test online' in chat.history.toPlainText())
    b.send(net.ON,63,105)
    until(lambda:63 in p.held.values())
    a.rtc.receive('["ready"]')
    assert not a.message and not a.rtc.retry.isActive() and a.code==original
    assert a.players=={0,1} and 63 in p.held.values()
    a.rtc.receive('["lost","WS_1008",false]')
    assert a.message=='offlinehost' and not a.rtc.retry.isActive() and a.players=={0,1}
    b.leave();a.leave()
    assert not p.held
p.close();work.cleanup()
print('PASS: LAN chat, key focus, drag, resize, collapse, persistence and simulated WebRTC bridge')
