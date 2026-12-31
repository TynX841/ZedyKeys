import os,tempfile
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from PyQt5.QtTest import QTest
app=QApplication([])
p=Piano(True)
p.show();p.cfg['qwerty88']=True
p.open_sheets();app.processEvents()
book=p.notebook
text=' [tyu]   !Q  \n  ^  Yz  \n'*45
assert not book.titles.count()
def save():
    d=app.activeModalWidget()
    body=d.findChild(QPlainTextEdit)
    app.clipboard().setText(text)
    QTest.keyClick(body,Qt.Key_V,Qt.ControlModifier)
    assert not p.held
    d.findChild(QLineEdit).setText('Çalışma / 01')
    d.findChild(QPushButton,'main').click()
QTimer.singleShot(30,save);book.editor()
assert book.reader.toPlainText()==text
for i in range(24):book.query('INSERT INTO sheets(title,body) VALUES(?,?)',(str(i),'[aq]'))
p.home();p.open_sheets();app.processEvents()
book=p.notebook
assert book.titles.count()==25 and book.titles.verticalScrollBar().maximum()>0
book.titles.setCurrentRow(24)
assert book.reader.toPlainText()==text and book.reader.verticalScrollBar().maximum()>0
assert book.titles.currentItem().text()=='Çalışma / 01'
def rename():
    d=app.activeModalWidget()
    d.findChild(QLineEdit).setText('Edited')
    d.findChild(QPushButton,'main').click()
QTimer.singleShot(30,rename);book.editor(True)
assert book.titles.currentItem().text()=='Edited' and book.titles.count()==25
p.sheet_button.click();assert book.isHidden()
p.sheet_button.click();assert book.isVisible()
QTest.keyPress(p,Qt.Key_T);assert 60 in p.held.values()
QTest.keyRelease(p,Qt.Key_T);assert not p.held
p.close()
work.cleanup()
print('PASS: notebook paste, save, reopen, scroll, edit, play')
