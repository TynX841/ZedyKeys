from PyQt5.QtCore import Qt,QEvent,QRect
from PyQt5.QtGui import QColor,QTextCursor,QTextCharFormat
from PyQt5.QtWidgets import QFrame,QLabel,QLineEdit,QTextEdit,QToolButton,QHBoxLayout,QVBoxLayout
from lobby import COLORS

class Chat(QFrame):
    def __init__(self,window):
        super().__init__(window.stage)
        self.w=window
        self.drag=None
        self.mini=False
        self.unread=0
        self.hide()
        self.setObjectName('chatBox')
        self.setStyleSheet('''
        QFrame#chatBox {background:rgba(17,19,24,235);border:1px solid #52545d;border-radius:12px}
        QLabel {font-weight:bold;font-size:13px}
        QToolButton {background:#32353c;border-radius:6px;color:white;font-size:16px;padding:2px 6px}
        QToolButton:hover {background:#535763}
        QTextEdit {background:transparent;border:0;font-size:13px}
        QLineEdit {padding:5px 8px;font-size:13px}
        ''')
        box=QVBoxLayout(self);box.setContentsMargins(10,6,8,7);box.setSpacing(4)
        head=QHBoxLayout();box.addLayout(head)
        self.title=QLabel();self.title.setCursor(Qt.SizeAllCursor)
        self.toggle=QToolButton();self.toggle.clicked.connect(self.collapse)
        head.addWidget(self.title,1);head.addWidget(self.toggle)
        self.history=QTextEdit();self.history.setReadOnly(True)
        self.history.document().setMaximumBlockCount(100)
        self.history.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        box.addWidget(self.history,1)
        bottom=QHBoxLayout();box.addLayout(bottom)
        self.entry=QLineEdit();self.entry.setPlaceholderText(window.trm('typechat'))
        self.entry.setMaxLength(240)
        self.entry.returnPressed.connect(self.send)
        self.post=QToolButton();self.post.setText('➤');self.post.clicked.connect(self.send)
        self.grip=QLabel('◢');self.grip.setCursor(Qt.SizeFDiagCursor)
        bottom.addWidget(self.entry,1);bottom.addWidget(self.post);bottom.addWidget(self.grip)
        self.parts=(self.entry,self.history,self.post,self.grip)
        self.title.installEventFilter(self);self.grip.installEventFilter(self)
        self.entry.installEventFilter(self);self.parent().installEventFilter(self)
        window.room.chat.connect(self.append)
        self.refresh()
    def refresh(self):
        self.title.setText('⠿  '+self.w.trm('chat')+(f'  ·  {self.unread}' if self.unread else ''))
        self.toggle.setText('+' if self.mini else '−')
    def collapse(self):
        self.mini=not self.mini
        self.unread=0
        for widget in self.parts:widget.setVisible(not self.mini)
        self.refresh();self.fit()
        self.w.setFocus()
    def sync(self):
        if self.w.room.me is None:
            self.hide();self.history.clear();self.entry.clear();self.unread=0;self.refresh()
        elif self.isHidden():
            self.fit();self.show();self.raise_()
    def fit(self):
        x,y,w,h=self.w.cfg.get('chat_rect',[14,14,310,196])
        self.place(x,y,w,h)
    def place(self,x,y,w,h):
        panel=self.parent()
        w=min(panel.width(),max(225,w))
        h=40 if self.mini else min(panel.height(),max(148,h))
        self.setGeometry(max(0,min(panel.width()-w,x)),max(0,min(panel.height()-h,y)),w,h)
    def eventFilter(self,obj,e):
        if obj is self.parent() and e.type()==QEvent.Resize and not self.isHidden():self.fit()
        if obj is self.entry and e.type()==QEvent.KeyPress and e.key()==Qt.Key_Escape:
            self.w.setFocus();return True
        if obj is self.title or obj is self.grip:
            if e.type()==QEvent.MouseButtonPress and e.button()==Qt.LeftButton:
                self.drag=(e.globalPos(),self.geometry());return True
            if e.type()==QEvent.MouseMove and self.drag:
                start,rect=self.drag;delta=e.globalPos()-start
                r=QRect(rect)
                if obj is self.title:r.translate(delta)
                else:
                    r.setWidth(min(self.parent().width()-r.x(),r.width()+delta.x()))
                    r.setHeight(min(self.parent().height()-r.y(),r.height()+delta.y()))
                self.place(*r.getRect());return True
            if e.type()==QEvent.MouseButtonRelease and self.drag:
                self.drag=None
                rect=list(self.geometry().getRect())
                if self.mini:rect[3]=self.w.cfg.get('chat_rect',[0,0,310,196])[3]
                self.w.cfg['chat_rect']=rect;self.w.saver.start(300)
                return True
        return super().eventFilter(obj,e)
    def mousePressEvent(self,e):e.accept()
    def mouseReleaseEvent(self,e):e.accept()
    def send(self):
        if self.w.room.say(self.entry.text()):
            self.entry.clear();self.w.setFocus()
    def append(self,pid,message):
        profile=self.w.room.profiles.get(pid)
        if not profile:return
        name,color=profile
        c=self.history.textCursor();c.movePosition(QTextCursor.End)
        if not self.history.document().isEmpty():c.insertBlock()
        fmt=QTextCharFormat();fmt.setForeground(QColor(COLORS[color]));fmt.setFontWeight(75)
        c.insertText(name+'  ',fmt)
        fmt.setForeground(QColor('#faf4e9'));fmt.setFontWeight(50)
        c.insertText(message,fmt)
        self.history.setTextCursor(c);self.history.ensureCursorVisible()
        if self.mini:self.unread+=1;self.refresh()
