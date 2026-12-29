import os,tempfile
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from PyQt5.QtTest import QTest
from unittest.mock import patch
app=QApplication([])
app.setStyle('Fusion')
p=Piano(True)
p.show()
p.studio('free')
reader,writer=os.pipe()
os.set_blocking(reader,False)
p.fd=reader
def send(*events):
    os.write(writer,bytes(events))
    p.read_midi()
with patch('time.monotonic',return_value=10.) as clock:
    send(178,64,127)
    p.toggle_take()
    send(146,60,90,144,64,71)
    clock.return_value=10.1
    send(130,60,0,128,64,0)
    clock.return_value=10.25
    send(146,60,99)
    clock.return_value=10.35
    send(146,60,0)
    clock.return_value=11.
    p.toggle_take()
    send(178,64,0)
os.close(reader);os.close(writer);p.fd=None
f=next(p.recdir.glob('*.mid'))
rows=midi(f)
assert len(rows)==3
assert all(abs(b-a-.1)<.001 for a,b,*_ in rows)
assert all(round(x,3)==(2. if r[2]==60 else 1.1) for r,x in zip(rows,rows.sound_ends))
assert rows==p.library[-1][1]
p.select(len(p.library)-1)
p.toggle()
p.prev-=1.01;p.tick()
p.prev-=.125;p.tick()
assert not p.active and set(p.sounding)=={60}
p.stop()
assert not p.sounding
p.change_key(0,0)
p.tokey.click()
panel=p.tokey.panel
QTest.keyClick(panel.cells[0],Qt.Key_Down)
QTest.keyClick(panel.cells[6],Qt.Key_Down)
QTest.keyClick(panel.cells[12],Qt.Key_Return)
assert p.tokey.currentIndex()==12 and any(r[2]==63 for r in p.rows)
p.reset_key()
assert list(rows)==p.rows
for lang in range(14):
    p.language(lang);p.select(0)
    p.resize(820,550)
    app.processEvents()
    p.fromkey.click()
    panel=p.fromkey.panel
    assert len(panel.cells)==24 and not panel.keys.isRightToLeft()
    QTest.keyClick(panel.cells[0],Qt.Key_Escape)
    assert not panel.isVisible()
p.close()
print('PASS: pedal, repeated key, independent channels, stop, playback, keyboard selection, reset, 14 locales')
