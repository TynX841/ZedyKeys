from html import escape
import sqlite3
from contextlib import closing
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QFrame,QHBoxLayout,QVBoxLayout,QListWidget,QListWidgetItem,
    QPlainTextEdit,QDialog,QLineEdit,QPushButton,QMessageBox)

class Notebook(QFrame):
    def __init__(self,parent,path):
        super().__init__(parent)
        self.owner=parent
        self.path=path
        self.t=parent.trm
        self.setObjectName('notebook')
        self.setFixedHeight(max(146,min(230,parent.height()//4)))
        self.setStyleSheet('''
        QFrame#notebook {background:#151619;border-bottom:1px solid #43444a}
        QListWidget,QPlainTextEdit {background:#101114;border:1px solid #35373d;border-radius:7px;padding:5px}
        QListWidget::item {padding:5px 8px;border-radius:4px}
        QListWidget::item:selected {color:ACC;background:#303035}
        QPlainTextEdit {font:17px "DejaVu Sans Mono";padding:10px}
        QPushButton {padding:4px 10px}
        '''.replace('ACC',parent.cfg['accent']))
        line=QHBoxLayout(self)
        self.titles=QListWidget();self.titles.setFocusPolicy(Qt.NoFocus)
        self.titles.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.titles.setTextElideMode(Qt.ElideRight)
        self.titles.currentItemChanged.connect(self.read)
        self.reader=self.textbox()
        self.reader.setReadOnly(True);self.reader.setFocusPolicy(Qt.NoFocus)
        line.addWidget(self.titles,2);line.addWidget(self.reader,6)
        tools=QVBoxLayout();line.addLayout(tools)
        for key,fn in [('addsheet',lambda:self.editor()),('editsheet',lambda:self.editor(True)),('remove',self.remove)]:
            button=QPushButton(self.t(key))
            button.clicked.connect(fn);button.setFocusPolicy(Qt.NoFocus);tools.addWidget(button)
            if key=='addsheet':button.setObjectName('main')
            if key=='editsheet':self.edit=button
            if key=='remove':self.delete=button
        tools.addStretch()
        self.refresh()

    def textbox(self):
        box=QPlainTextEdit()
        box.setLayoutDirection(Qt.LeftToRight)
        box.setPlaceholderText(self.t('pastekeys'))
        return box

    def query(self,sql,args=()):
        with closing(sqlite3.connect(self.path,timeout=.5)) as db,db:
            db.execute('CREATE TABLE IF NOT EXISTS sheets(id INTEGER PRIMARY KEY,title TEXT NOT NULL,body TEXT NOT NULL)')
            result=db.execute(sql,args)
            return result.fetchall() if result.description else result.lastrowid

    def refresh(self,selected=None):
        self.titles.clear();self.reader.clear()
        self.delete.setEnabled(False);self.edit.setEnabled(False)
        try:rows=self.query('SELECT id,title FROM sheets ORDER BY id DESC')
        except sqlite3.Error:
            self.reader.setPlaceholderText(self.t('sheeterror'));return
        target=0
        for i,(ident,title) in enumerate(rows):
            item=QListWidgetItem(title)
            item.setData(Qt.UserRole,ident);item.setToolTip('<qt>'+escape(title)+'</qt>')
            self.titles.addItem(item)
            if ident==selected:target=i
        if rows:self.titles.setCurrentRow(target)

    def read(self,item):
        if not item:return
        try:
            body=self.query('SELECT body FROM sheets WHERE id=?',(item.data(Qt.UserRole),))[0][0]
        except (sqlite3.Error,IndexError):
            self.reader.clear();self.reader.setPlaceholderText(self.t('sheeterror'))
            self.delete.setEnabled(False);self.edit.setEnabled(False);return
        self.reader.setPlainText(body)
        self.edit.setEnabled(True);self.delete.setEnabled(True)

    def editor(self,editing=False):
        item=self.titles.currentItem() if editing else None
        d=QDialog(self);d.setWindowTitle(self.t('sheets'));d.resize(660,420)
        layout=QVBoxLayout(d)
        title=QLineEdit();title.setPlaceholderText(self.t('sheetname'))
        body=self.textbox()
        if item:
            title.setText(item.text());body.setPlainText(self.reader.toPlainText())
        layout.addWidget(title);layout.addWidget(body)
        buttons=QHBoxLayout();layout.addLayout(buttons)
        cancel=QPushButton(self.t('cancel'));cancel.clicked.connect(d.reject)
        save=QPushButton(self.t('save'));save.setObjectName('main')
        buttons.addStretch();buttons.addWidget(cancel);buttons.addWidget(save)
        def validate():
            save.setEnabled(bool(title.text().strip() and body.document().characterCount()>1))
        def commit():
            name,text=title.text().strip(),body.toPlainText()
            if not name or not text.strip():return
            try:
                if item:
                    ident=item.data(Qt.UserRole)
                    self.query('UPDATE sheets SET title=?,body=? WHERE id=?',(name,text,ident))
                else:ident=self.query('INSERT INTO sheets(title,body) VALUES(?,?)',(name,text))
            except sqlite3.Error:
                QMessageBox.warning(d,self.t('sheets'),self.t('failed'));return
            self.refresh(ident);d.accept()
        title.textChanged.connect(validate);body.textChanged.connect(validate);validate()
        save.clicked.connect(commit);save.setDefault(True)
        body.setFocus();d.exec_();d.deleteLater();self.owner.setFocus()

    def remove(self):
        item=self.titles.currentItem()
        if item is None:return
        d=QDialog(self);d.setWindowTitle(self.t('remove'))
        layout=QHBoxLayout(d)
        cancel=QPushButton(self.t('cancel'));cancel.clicked.connect(d.reject)
        yes=QPushButton(self.t('remove'));yes.clicked.connect(d.accept)
        layout.addWidget(cancel);layout.addWidget(yes);cancel.setDefault(True)
        if d.exec_():
            try:self.query('DELETE FROM sheets WHERE id=?',(item.data(Qt.UserRole),))
            except sqlite3.Error:self.owner.alert('failed')
            self.refresh()
        d.deleteLater();self.owner.setFocus()
