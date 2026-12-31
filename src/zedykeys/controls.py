
from PyQt5.QtCore import Qt, QPoint, QRectF, QVariantAnimation, QEasingCurve
from PyQt5.QtWidgets import (QApplication,QFrame,QGridLayout,QLabel,QPushButton,
                             QWidget,QComboBox,QListView)
from PyQt5.QtGui import QPainter,QColor,QPen,QPixmap,QIcon,QPalette
from engine import NAMES,black
from art import ink

class Action(QPushButton):
    def __init__(self,title):
        super().__init__(title)
        self.setFocusPolicy(Qt.TabFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.fade=QVariantAnimation(self)
        self.fade.setDuration(155)
        self.fade.setEasingCurve(QEasingCurve.OutCubic)
        self.fade.valueChanged.connect(lambda _:self.update())

    def animate(self,end):
        self.fade.stop()
        self.fade.setStartValue(self.fade.currentValue() or 0.)
        self.fade.setEndValue(end)
        self.fade.start()

    def enterEvent(self,e):
        super().enterEvent(e)
        if self.isEnabled():self.animate(1.)

    def leaveEvent(self,e):
        super().leaveEvent(e)
        self.animate(0.)

    def paintEvent(self,e):
        super().paintEvent(e)
        level=self.fade.currentValue() or 0
        if not level and not self.isDown():return
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0,0,0,48) if self.isDown() else QColor(255,255,255,int(22*level)))
        p.drawRoundedRect(self.rect(),9,9)

def contrast_ink(color):
    rgb=QColor(color).getRgbF()[:3]
    linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    lum=sum(v*w for v,w in zip(linear,(.2126,.7152,.0722)))
    return '#000000' if lum>=.179 else '#ffffff'

class Choice(QComboBox):
    def __init__(self):
        super().__init__()
        self.setCursor(Qt.PointingHandCursor)
        self.setView(QListView())
        self.view().setUniformItemSizes(True)
        self.setFocusPolicy(Qt.TabFocus)

    def colors(self):
        owner=self.parentWidget()
        while owner is not None and not hasattr(owner,'cfg'):
            owner=owner.parentWidget()
        cfg=owner.cfg if owner is not None else {}
        return cfg.get('bg','#171920'),cfg.get('accent','#dcb66f')

    def showPopup(self):
        bg,accent=self.colors()
        fg,selected=contrast_ink(bg),contrast_ink(accent)
        edge=QColor(bg)
        edge=edge.lighter(160) if fg=='#ffffff' else edge.darker(150)
        border=edge.name()
        view=self.view()
        palette=view.palette()
        for role,color in ((QPalette.Base,bg),(QPalette.Window,bg),(QPalette.Text,fg),
                           (QPalette.WindowText,fg),(QPalette.Highlight,accent),(QPalette.HighlightedText,selected)):
            palette.setColor(role,QColor(color))
        view.setPalette(palette)
        view.setStyleSheet(f"""
            QListView {{background-color:{bg};color:{fg};border:1px solid {border};outline:0;padding:4px;
                        selection-background-color:{accent};selection-color:{selected};}}
            QListView::item {{background-color:{bg};color:{fg};padding:7px 12px;border-radius:6px;}}
            QListView::item:selected,QListView::item:hover {{background-color:{accent};color:{selected};}}
        """)
        popup=view.window()
        if popup is not self.window():
            popup.setObjectName('zedyChoicePopup')
            popup.setPalette(palette)
            popup.setAutoFillBackground(True)
            popup.setStyleSheet(f'QFrame#zedyChoicePopup {{background-color:{bg};border:1px solid {border};}}')
        super().showPopup()

    def paintEvent(self,e):
        super().paintEvent(e)
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(contrast_ink(self.colors()[0])),1.7,Qt.SolidLine,Qt.RoundCap))
        x=15 if self.isRightToLeft() else self.width()-15
        y=self.height()//2
        d=-1 if self.view().isVisible() else 1
        for sign in (-1,1):p.drawLine(x+sign*4,y-2*d,x,y+2*d)

class ChordStrip(QWidget):
    def __init__(self,color):
        super().__init__()
        self.color=color
        self.setFixedHeight(52)
        self.setLayoutDirection(Qt.LeftToRight)

    def paintEvent(self,e):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        w=self.width()/14
        for dark in (False,True):
            x=0
            for n in range(24):
                if black(n)==dark:
                    on=n in self.notes
                    p.setBrush(QColor(self.color if on else '#111216' if dark else '#ede6d9'))
                    p.drawRoundedRect(QRectF(x-w*.32 if dark else x+1,0,w*.64 if dark else w-2,32 if dark else 50),3,3)
                    if on:
                        p.setBrush(QColor(ink(self.color)))
                        p.drawEllipse(QPoint(round(x if dark else x+w/2),24 if dark else 42),2,2)
                if not black(n):x+=w

class Tone(Action):
    def __init__(self,panel,i):
        super().__init__(NAMES[i%12])
        self.panel=panel
        self.i=i
        self.setObjectName('tone')
        self.setCheckable(True)
        self.setChecked(panel.owner.index==i)
        self.setAccessibleName(panel.owner.names[i])
        self.clicked.connect(lambda:panel.choose(i))

    def enterEvent(self,e):
        super().enterEvent(e)
        self.panel.preview(self.i)

    def focusInEvent(self,e):
        super().focusInEvent(e)
        self.panel.preview(self.i)

    def keyPressEvent(self,e):
        delta={Qt.Key_Right:1,Qt.Key_Left:-1,Qt.Key_Up:-6,Qt.Key_Down:6}.get(e.key())
        if delta:
            if abs(delta)==1 and self.isRightToLeft():delta=-delta
            self.panel.cells[(self.i+delta)%24].setFocus()
        elif e.key() in (Qt.Key_Return,Qt.Key_Enter):self.click()
        else:super().keyPressEvent(e)

class KeyPanel(QFrame):
    def __init__(self,owner):
        super().__init__(owner,Qt.Popup)
        self.owner=owner
        self.setObjectName('keys')
        grid=QGridLayout(self)
        grid.setContentsMargins(17,15,17,17)
        grid.setSpacing(6)
        self.name=QLabel()
        self.name.setObjectName('keyName')
        self.chord=QLabel()
        self.chord.setLayoutDirection(Qt.LeftToRight)
        self.chord.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        grid.addWidget(self.name,0,0,1,3)
        grid.addWidget(self.chord,0,3,1,3)
        self.keys=ChordStrip(owner.color)
        grid.addWidget(self.keys,1,0,1,6)
        self.cells=[]
        for mode,title in enumerate(owner.modes):
            caption=QLabel(title)
            caption.setObjectName('sub')
            grid.addWidget(caption,2+mode*3,0,1,6)
            for i in range(12):
                cell=Tone(self,mode*12+i)
                self.cells.append(cell)
                grid.addWidget(cell,3+mode*3+i//6,i%6)
        self.preview(owner.index)

    def preview(self,i):
        root=i%12
        self.keys.notes=[root,root+(3 if i>=12 else 4),root+7]
        self.keys.update()
        self.name.setText(self.owner.names[i])
        self.chord.setText('   ·   '.join(NAMES[n%12] for n in self.keys.notes))

    def choose(self,i):
        self.hide()
        if i!=self.owner.index:self.owner.callback(i)

    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:self.hide()
        else:super().keyPressEvent(e)

class KeyButton(Action):
    def __init__(self,app,role,index,callback):
        super().__init__('')
        self.index=index
        self.callback=callback
        self.color=app.cfg['accent']
        self.modes=[app.trm(k) for k in ('major','minor')]
        self.names=[n+' '+m for m in self.modes for n in NAMES]
        self.setObjectName(role)
        self.setAccessibleName(app.trm(role)+' '+self.names[index])
        self.setToolTip(self.accessibleName())
        self.setFixedHeight(54)
        layout=QGridLayout(self)
        layout.setContentsMargins(10,4,10,4)
        layout.setHorizontalSpacing(10)
        layout.setVerticalSpacing(0)
        for text,style,r,c,h in [(NAMES[index%12],'tonic',0,0,2),(app.trm(role),'caption',0,1,1),
                (self.modes[index//12],'mode',1,1,1),('⌄','caret',0,2,2)]:
            label=QLabel(text)
            label.setObjectName(style)
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
            layout.addWidget(label,r,c,h,1)
        layout.setColumnStretch(1,1)
        self.setFixedWidth(max(148,layout.sizeHint().width()+6))
        self.panel=None
        self.clicked.connect(self.openPanel)

    def currentIndex(self):return self.index

    def openPanel(self):
        if self.panel is None:self.panel=KeyPanel(self)
        p=self.panel
        p.adjustSize()
        anchor=self.mapToGlobal(QPoint(0,0))
        screen=QApplication.screenAt(anchor) or QApplication.primaryScreen()
        area=screen.availableGeometry()
        x=anchor.x()+(self.width()-p.width())//2
        y=anchor.y()-p.height()-6
        if y<area.top():y=anchor.y()+self.height()+6
        p.move(max(area.left(),min(x,area.right()-p.width())),max(area.top(),min(y,area.bottom()-p.height())))
        p.show()
        p.cells[self.index].setFocus()
        p.preview(self.index)

def playback_icon(playing,accent):
    canvas=QPixmap(36,36)
    canvas.fill(Qt.transparent)
    p=QPainter(canvas)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(ink(accent)))
    if playing:
        for x in (7,21):p.drawRoundedRect(x,5,8,26,2,2)
    else:p.drawPolygon(QPoint(9,4),QPoint(32,18),QPoint(9,32))
    p.end()
    return QIcon(canvas)
