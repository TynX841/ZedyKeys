import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
app=QApplication([])
app.setStyle('Fusion')
p=Piano(True)
p.show()
assert len(help_rows)==len(LANG)==14
assert all(len(r)==3 and all(r) for r in help_rows)
seen=[]
def inspect():
    d=app.activeModalWidget()
    links=[w for w in d.findChildren(QLabel) if w.textFormat()==Qt.RichText]
    for w in links:w.linkActivated.emit('test')
    seen.append((d.isRightToLeft(),len(links)))
    d.reject()
with patch.object(QDesktopServices,'openUrl',return_value=True) as launch:
    for i in range(14):
        p.language(i)
        QTimer.singleShot(10,inspect)
        p.font_warning()
        QTimer.singleShot(10,inspect)
        next(b for b in p.centralWidget().findChildren(QPushButton) if b.text()=='?  '+p.trm('help')).click()
        assert seen[-2:]==[(i==9,1),(i==9,2)],(i,seen)
        assert [c.args[0].toString() for c in launch.call_args_list[-3:]]==[REPO,'mailto:'+CONTACT,REPO]
    p.cfg['hide_font_warning']=True
    p.font_warning()
p.close()
print('PASS: 14 languages, warning, help, email and GitHub URLs')
