import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from keylayout import ROW,LAYOUTS,LAYOUT_NAMES,LABELS,CTRL
from keytest import KeyTest
from PyQt5.QtTest import QTest
app=QApplication([])
p=Piano(True)
p.show();p.studio('free');QTest.qWait(20)
assert p.cfg['keymap']==0
p.cfg['qwerty88']=True
p.detect_repeat=True
expected=[
('1!345%^8*0qwWEtTuioOPsSfghHJlLxcvVBm','1224557890qwwrryyiopasddggjkkzxcvbnn'),
('12@45%^89(qwWEtyYioOPsdDghHJlzZcvVBm','1224567790qwwrryuiipasddggjklzzcvbnn'),
('1234%67890qWertyuiOpasdfgHjklzxcVbnm','1234567890wwertyuiopaddfghjklzxcvnnm')]
plain={g:n for n,(g,u) in LABELS.items() if not u}
control={**CTRL,**dict(zip('klzxcvbnm',range(97,106)))}
def event(widget,kind,key,mods=Qt.NoModifier,repeat=False):
    ev=QKeyEvent(kind,ord(key.upper()),mods,10+ROW.index(key),0,0,'',repeat)
    ev.setTimestamp(400)
    app.sendEvent(widget,ev)
down,up=QEvent.KeyPress,QEvent.KeyRelease
for idx in range(4):
    p.settings()
    picker=p.centralWidget().findChild(QComboBox,'keymap')
    assert picker.count()==4 and picker.itemText(idx)==LAYOUT_NAMES[idx]
    picker.setCurrentIndex(idx);picker.activated[int].emit(idx)
    p.test=False;p.save();p.test=True
    assert read_config(FILE)['keymap']==idx
    p.resume();p.stage.grab()
    assert len(LAYOUTS[idx][3])==88
    for n,(glyphs,ctrl) in LAYOUTS[idx][3].items():
        for g in glyphs:
            symbols='!@#$%^&*()'
            key=ROW[symbols.index(g)] if g in symbols else g.lower()
            mod=Qt.ControlModifier if ctrl else Qt.ShiftModifier if g.isupper() or g in symbols else Qt.NoModifier
            event(p,down,key,mod)
            assert list(p.held.values())==[n],(idx,n,g,p.held)
            event(p,up,key)
    if idx:
        for glyphs,lookup,mods in zip(expected[idx-1],(plain,control),(Qt.NoModifier,Qt.ControlModifier)):
            assert len(glyphs)==36
            for key,g in zip(ROW,glyphs):
                event(p,down,key,mods)
                assert list(p.held.values())==[lookup[g]],(idx,key,g,p.held)
                event(p,up,key)
                assert not p.held
    d=KeyTest(p,idx);d.show();QTest.qWait(10)
    for key in ROW:event(d,down,key)
    assert d.peak==len(d.pressed)==36
    for key in ROW:event(d,up,key)
    assert not d.pressed
    d.close();QTest.qWait(10)
    p.stop()
    silence=(C.c_float*2048)();right=(C.c_float*2048)()
    assert p.audio.render_block(2048,silence,right)==0
    with patch.object(p,'press',wraps=p.press) as play:
        for key in ROW:event(p.room_button,down,key)
        for key in ROW:event(p.room_button,down,key,repeat=True)
        assert play.call_count==len(p.held)==len(p.strikes)==len(set(p.held.values()))==36
        l=(C.c_float*512)();r=(C.c_float*512)()
        for i in range(4):assert p.audio.render_block(512,l,r)==0
        assert p.audio.fx.voices>=36 and max(map(abs,l))>0
        print(LAYOUT_NAMES[idx],len(p.held),'held, voices',p.audio.fx.voices)
        for key in ROW[::-1]:event(p.room_button,up,key)
        assert not p.held
    p.stop()
p.close();work.cleanup()
print('PASS: 216 reference bindings, 4 layouts, keyboard monitor, 36-key chords and audio')
