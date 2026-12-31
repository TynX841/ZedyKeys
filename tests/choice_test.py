import os,tempfile
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
from controls import contrast_ink
from PyQt5.QtTest import QTest
app=QApplication([])
app.setStyle('Fusion')
p=Piano(True)
p.show();p.cfg['qwerty88']=True
p.tab='style'
for bg,accent in [(preset(i)['bg'],preset(i)['accent']) for i in range(4)]+[('#ffffff','#101010'),('#000000','#ffffff'),('#777777','#777777'),('#00ff00','#ff0000')]:
    p.apply(dict(bg=bg,accent=accent));app.processEvents();app.sendPostedEvents(None,QEvent.DeferredDelete);app.processEvents()
    picker=p.centralWidget().findChild(QComboBox,'keymap')
    assert picker and picker.count()==4
    picker.showPopup();QTest.qWait(15)
    view=picker.view()
    assert view.isVisible()
    image=view.viewport().grab().toImage()
    colors={image.pixelColor(x,y).name() for x in range(image.width()) for y in range(image.height())}
    assert bg in colors and accent in colors,(bg,accent)
    pal=view.palette()
    assert pal.color(QPalette.Base).name()==bg
    assert pal.color(QPalette.Text).name()==contrast_ink(bg)
    assert pal.color(QPalette.HighlightedText).name()==contrast_ink(accent)
    assert pal.color(QPalette.Highlight).name()==accent
    assert picker.palette().color(QPalette.ButtonText).name()==contrast_ink(bg)
    picker.hidePopup()
    picker.setCurrentIndex(1);picker.activated[int].emit(1)
    assert p.cfg['keymap']==1
assert contrast_ink('#ffffff')=='#000000' and contrast_ink('#000000')=='#ffffff'
p.close();work.cleanup()
print('PASS: 4 built-in and 4 custom themes, popup pixels, text, selection, keybind change')
