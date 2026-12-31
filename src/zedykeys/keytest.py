from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QDialog,QLabel,QVBoxLayout,QPushButton
from keylayout import piano_key,LAYOUT_NAMES,ROW

class KeyTest(QDialog):
    def __init__(self,parent,layout):
        super().__init__(parent)
        self.t=parent.trm
        self.setWindowTitle(self.t('testkeys'))
        self.layout_index=layout
        self.pressed={}
        self.peak=0
        box=QVBoxLayout(self)
        box.setContentsMargins(25,20,25,20)
        box.setSpacing(16)
        box.addWidget(QLabel(LAYOUT_NAMES[layout]))
        self.counts=QLabel()
        box.addWidget(self.counts)
        self.keys=QLabel()
        self.keys.setMinimumSize(415,76)
        self.keys.setAlignment(Qt.AlignCenter)
        self.keys.setLayoutDirection(Qt.LeftToRight)
        self.keys.setStyleSheet('font: bold 19px "DejaVu Sans Mono";color:'+parent.cfg['accent'])
        box.addWidget(self.keys)
        close=QPushButton(self.t('back'));close.setFocusPolicy(Qt.NoFocus)
        close.setAutoDefault(False);close.clicked.connect(self.accept)
        box.addWidget(close)
        self.refresh()
    def refresh(self):
        self.peak=max(self.peak,len(self.pressed))
        notes={n for key,n in self.pressed.values() if n is not None}
        self.counts.setText('    ·    '.join(self.t(k)+'  '+str(v) for k,v in (
            ('receivedkeys',len(self.pressed)),('mappedkeys',len(notes)),('peakkeys',self.peak))))
        keys=[key for key,n in self.pressed.values()]
        self.keys.setText('\n'.join('  '.join(keys[i:i+10]) for i in range(0,len(keys),10)) or '—')
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:return self.reject()
        if e.isAutoRepeat():return
        identity,n=piano_key(e,self.layout_index)
        ch=chr(e.key()).lower() if 0<e.key()<128 else ''
        if identity not in self.pressed and (n is not None or ch in set(ROW)):
            self.pressed[identity]=(ch or 'i',n)
            self.refresh()
    def keyReleaseEvent(self,e):
        if not e.isAutoRepeat():
            self.pressed.pop(piano_key(e,self.layout_index)[0],None)
            self.refresh()
    def changeEvent(self,e):
        if e.type()==e.ActivationChange and not self.isActiveWindow() and hasattr(self,'pressed'):
            self.pressed.clear();self.refresh()
        super().changeEvent(e)
