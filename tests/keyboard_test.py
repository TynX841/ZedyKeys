import os,tempfile
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from keylayout import LABELS
from PyQt5.QtTest import QTest
app=QApplication([])
p=Piano(True)
p.show();p.studio('free')
assert not p.cfg['qwerty88']
QTest.keyPress(p,Qt.Key_A)
assert list(p.held.values())==[60]
QTest.keyRelease(p,Qt.Key_A)
p.cfg['keys']=37
p.settings()
def toggle():
    p.centralWidget().findChild(QCheckBox,'qwerty88').click()
toggle()
assert p.cfg['qwerty88'] and p.cfg['keys']==37
p.stage.grab()
p.test=False
p.save()
p.test=True
assert read_config(FILE)['qwerty88']
assert all(w['qwerty88'] and w['keyguide'] for w in words)
p.resume()
p.stage.grab()
assert len(p.stage.keys)==88
glyphs='1234567890qwert1!2@34$5%6^78*9(0qQwWeErtTyYuiIoOpPasSdDfgGhHjJklLzZxcCvVbBnmyuiopasdfghj'
assert len(glyphs)==len(LABELS)==88
for n,g in enumerate(glyphs,21):
    ctrl=n<36 or n>96
    assert LABELS[n]==(g,ctrl)
    key=ord(dict(zip('!@$%^*(','1245689')).get(g,g.upper()))
    mods=Qt.ControlModifier if ctrl else Qt.ShiftModifier if black(n) else Qt.NoModifier
    QTest.keyPress(p,key,mods)
    assert list(p.held.values())==[n],(n,g,p.held)
    QTest.keyRelease(p,key)
    assert not p.held
for key in 'tyu':QTest.keyPress(p,ord(key.upper()))
assert sorted(p.held.values())==[60,62,64]
for key in 'tyu':QTest.keyRelease(p,ord(key.upper()))
QTest.keyPress(p,Qt.Key_Exclam,Qt.ShiftModifier)
assert list(p.held.values())==[37]
QTest.keyRelease(p,Qt.Key_1)
assert not p.held
p.transpose=1
QTest.keyPress(p,Qt.Key_T)
assert list(p.held.values())==[61]
QTest.keyRelease(p,Qt.Key_T)
p.settings();toggle();p.resume();p.stage.grab()
assert len(p.stage.keys)==37 and not p.cfg['qwerty88']
p.close()
work.cleanup()
print('PASS: 88 labels, modifiers, releases, chords, transpose, persistence and legacy layout')
