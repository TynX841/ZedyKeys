#!/usr/bin/python3
from art import *
from keylayout import piano_key,detectable_repeat,LAYOUT_NAMES,BINDINGS
import lobby as net
from chat import Chat
from sheets import Notebook
from video import export_mp4,render_movie
from controls import Action,Choice,KeyButton,playback_icon,contrast_ink
from features import *
from keychange import detect,convert
LEGACY_KEYS={ord(key):i for i,key in enumerate('AWSEDFTGYHUJK')}
LANG='English Español Français Türkçe Azərbaycanca Deutsch Português Italiano Русский العربية हिन्दी 中文 日本語 한국어'.split()
def table(name):return [line.split('|') for line in (ROOT/name).read_text(encoding='utf-8').splitlines()]
REPO='https://github.com/TynX841/ZedyKeys'
CONTACT='zedytynx@gmail.com'
FONT_WARNING=table('fontwarning.txt')
tokens,*strings=table('locale.txt')
words=[dict(zip(tokens,line)) for line in strings];scalenames=table('scales.txt')
help_keys,*help_rows=table('help.txt')
for w,v in zip(words,help_rows):w.update(zip(help_keys,v))
extra,*more=table('more.txt')
for w,v in zip(words,more):w.update(zip(extra,v))
extra,*more=table('keylocale.txt')
for w,v in zip(words,more):w.update(zip(extra,v))
audio_keys,*audio_rows=table('audiolocale.txt')
for w,v in zip(words,audio_rows):w.update(zip(audio_keys,v))
lobby_keys,*lobby_rows=table('lobby.txt')
for w,v in zip(words,lobby_rows):w.update(zip(lobby_keys,v))
COLORS='bg white black left right accent unknown'.split()
PRESETS=[
'101115 f1eadb 161518 dc766f e2b666 dcb66f 80caff',
'0b1021 f2f4ff 17182a 53efde ba9bff 53efde ffb660',
'0b1c1c f0eddb 112522 7fd0ac eda274 93d1b3 9fbcff',
'20131b f9eadf 221a22 ff986e f3b1db f3c38e 74e0eb']
def preset(i):
    return dict(zip(COLORS,('#'+v for v in PRESETS[i].split())),glow=77 if i==1 else 0,particles=1 if i==1 else 0,stars=True,height=24,speed=125,shape=1,image='',labels=True,hints=False)
DEFAULT=dict(preset(0),language=0,volume=53,keys=88,device='',tempo=100)
FILE=Path(os.environ.get('XDG_CONFIG_HOME') or (os.environ.get('APPDATA') if WINDOWS else None) or Path.home()/'.config')/'zedykeys/settings.json'
def read_config(path,theme=False):
    if path.stat().st_size>12000000:raise ValueError()
    v=json.loads(path.read_text(encoding='utf-8'))
    if isinstance(v,dict):v.setdefault('unknown',preset(0)['unknown'])
    if not isinstance(v,dict) or not set(preset(0))<=v.keys():raise ValueError()
    out=preset(0) if theme else DEFAULT.copy()
    for k in out:
        if k not in v or type(v[k])!=type(out[k]):raise ValueError()
        if k in COLORS and not re.fullmatch('#[0-9a-fA-F]{6}',v[k]):raise ValueError()
        out[k]=v[k]
    for k,l,h in [('glow',0,100),('particles',0,2),('speed',55,310),('shape',0,2),('height',15,42),('language',0,13),('volume',0,100),('tempo',25,200)]:
        if k in out and not l<=out[k]<=h:raise ValueError()
    if out.get('keys',88) not in [37,88]:raise ValueError()
    if not theme and type(v.get('auto_midi'))==bool:out['auto_midi']=v['auto_midi']
    if not theme:
        layout=v.get('keymap')
        out['keymap']=layout if type(layout)==int and 0<=layout<len(LAYOUT_NAMES) else 0
        out['toggle_space']=v.get('toggle_space') is True
        out['qwerty88']=v.get('qwerty88') is True
        rect=v.get('chat_rect')
        if isinstance(rect,list) and len(rect)==4 and all(type(n)==int and 0<=n<=65535 for n in rect):
            out['chat_rect']=rect
        out['hide_font_warning']=v.get('hide_font_warning') is True
        out.update(audio_config(v))
        for key,default in [('bpm',90),('meter',4),('click',65),('font','')]:
            out[key]=v[key] if type(v.get(key))==type(default) else default
        for key,lo,hi in [('bpm',30,240),('meter',2,7),('click',1,100)]:
            out[key]=max(lo,min(hi,out[key]))
    if out.get('device'):
        pattern=r'winmidi:[0-9]+:[^\r\n]{1,512}' if WINDOWS else r'/dev/snd/midiC[0-9]+D[0-9]+'
        if not re.fullmatch(pattern,out['device']):
            if WINDOWS:out['device']=''
            else:raise ValueError()
    if out['image']:decode(out['image'])
    return out
def decode(s):
    if not s:return QImage()
    b=QBuffer();b.setData(base64.b64decode(s,validate=True));b.open(QIODevice.ReadOnly)
    r=QImageReader(b,b'jpg');sz=r.size()
    if not sz.isValid() or sz.width()*sz.height()>8500000:raise ValueError()
    im=r.read()
    if im.isNull():raise ValueError()
    return im
def encode(path):
    r=QImageReader(str(path));sz=r.size();r.setAutoTransform(True)
    if bytes(r.format()).lower() not in (b'png',b'jpeg',b'jpg',b'webp') or not sz.isValid() or sz.width()*sz.height()>50000000:raise ValueError()
    if max(sz.width(),sz.height())>2400:r.setScaledSize(sz.scaled(2400,2400,Qt.KeepAspectRatio))
    im=r.read();b=QBuffer();b.open(QIODevice.WriteOnly)
    if im.isNull() or not im.save(b,'JPG',88) or b.size()>8000000:raise ValueError()
    return bytes(b.data().toBase64()).decode()
def box(vertical=False,space=9):
    w=QWidget();l=(QVBoxLayout if vertical else QHBoxLayout)(w);l.setContentsMargins(0,0,0,0);l.setSpacing(space)
    return w
def add(w,*items):
    for x in items:
        if x is None:w.layout().addStretch()
        elif isinstance(x,int):w.layout().addSpacing(x)
        else:w.layout().addWidget(x)
    return w
def row(*items):return add(box(),*items)
def label(s,role=''):
    w=QLabel(s);w.setTextFormat(Qt.PlainText);w.setObjectName(role);return w
def btn(s,fn,role=''):
    b=Action(s);b.setObjectName(role);b.setCursor(Qt.PointingHandCursor);b.clicked.connect(lambda _:fn());b.setFocusPolicy(Qt.TabFocus);return b
def navtile(index,icon,title,fn):
    b=Action("");b.setObjectName('navtile');b.setCursor(Qt.PointingHandCursor);b.setMinimumHeight(62);b.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding);b.setAccessibleName(title);b.clicked.connect(lambda _:fn())
    l=QHBoxLayout(b);l.setContentsMargins(15,9,15,9);l.setSpacing(14)
    for value,role in [(index,'tileindex'),(icon,'tileicon'),(title,'tiletitle'),('›','tilearrow')]:
        q=label(value,role);q.setAttribute(Qt.WA_TransparentForMouseEvents);l.addWidget(q,1 if role=='tiletitle' else 0)
    return b

def combo(items,i,fn):
    c=Choice();c.addItems(items);c.setCurrentIndex(i);c.activated[int].connect(fn);c.setMaxVisibleItems(16);return c
def slider(l,h,v,fn):
    s=QSlider(Qt.Horizontal);s.setRange(l,h);s.setValue(v);s.valueChanged.connect(fn);s.setFocusPolicy(Qt.NoFocus);s.setLayoutDirection(Qt.LeftToRight);return s
def clock(x):return '%d:%02d'%(x//60,x%60)
class Piano(QMainWindow):
    def __init__(self,test=False):
        super().__init__();self.setWindowTitle('ZedyKeys');self.setWindowIcon(QIcon(str(ROOT.parent/'pixmaps/zedykeys.svg')));self.resize(1170,730);self.setMinimumSize(820,550)
        self.setAcceptDrops(True);self.cfg=DEFAULT.copy();self.test=test;self.session=None;self.key_choices={}
        try:self.cfg=read_config(FILE)
        except Exception:pass
        self.cfg={'keymap':0,'toggle_space':False,'qwerty88':False,**AUDIO_DEFAULTS,'bpm':90,'meter':4,'click':65,'font':'',**self.cfg}
        self.usage=Usage(FILE.parent/'statistics.sqlite3')
        self.pulse=QTimer(self);self.pulse.timeout.connect(lambda:self.refresh_stats() if self.page=='stats' else self.usage.flush());self.pulse.start(5000)
        self.recdir=FILE.parent/'recordings' if test else Path.home()/'ZedyKeys'/'Recordings'
        self.visual=False;self.metronome=False;self.beat=0;self.nextclick=0;self.font_error=False
        self.image=decode(self.cfg['image'])
        self.trails=[];self.strikes={};self.recording=False;self.take=[];self.capture={};self.controls=[];self.sounding={};self.auto=self.cfg.get('auto_midi',True);self.connected=None
        self.playback=None;self.pedal_button=None;self.pedal_latch=False
        self.audio=None;self.fd=None;self.raw=Raw();self.pedal=set();self.sustained=set()
        self.win_input=None
        if WINDOWS:
            from winmidi import WindowsMidi
            self.win_input=WindowsMidi(self,self.midi_bytes)
        try:self.audio=Sound(test,self.cfg);self.volume()
        except Exception as error:
            if sys.stderr:print("ZedyKeys audio unavailable",error,file=sys.stderr)
        if self.audio and self.cfg['font']:
            try:switch_font(self.audio,self.cfg['font'])
            except Exception as error:
                if sys.stderr:print("ZedyKeys selected SF2 failed",error,file=sys.stderr)
                self.cfg['font']='';self.font_error=True
        self.transpose=0
        self.room=net.Lobby(self)
        self.room.changed.connect(self.room_update)
        self.room.received.connect(self.remote_note)
        self.room_button=None
        self.latest_take=None
        self.library=[('first',drill('scale',60,0,1,80)),('duet',[(*ev,LEFT if j%2==0 else RIGHT) for j,ev in enumerate(drill('oct',48,0,1,75))])]
        for file in sorted(self.recdir.glob('ZK-*.mid')):
            try:self.library.append((file.stem,midi(file)))
            except Exception:continue
        self.pos=0;self.base=60;self.pending_keys={};self.held={};self.active={};self.wait=set();self.wait_hands={};self.rows=[];self.times=[];self.ends=[]
        self.ear=False;self.answer=None;self.playing=False;self.loop=False;self.mode='scale';self.page='';self.stage=None
        self.timer=QTimer(self);self.timer.timeout.connect(self.tick);self.timer.setTimerType(Qt.PreciseTimer)
        self.saver=QTimer(self);self.saver.setSingleShot(True);self.saver.timeout.connect(self.save)
        self.space_active=False;self.keys_down=set()
        self.detect_repeat=detectable_repeat()
        self.trace_keys=os.environ.get('ZEDY_KEYS_TEST')=='1'
        if self.trace_keys:print('ZK '+VERSION,QApplication.platformName(),'XKB',self.detect_repeat,flush=True)
        QApplication.instance().installEventFilter(self)
        self.tab='style';self.return_to='home';self.hand=0;self.song=0;self.prev=time.monotonic();self.rest=False
        self.configure();self.home()
        self.probe=QTimer(self);self.probe.timeout.connect(self.scan_live);self.probe.start(1150)
        if self.cfg['device']:self.connect_midi(self.cfg['device'])
        if not test:QTimer.singleShot(0,self.font_warning)
    def resource_link(self,url):
        value=url[7:] if url.startswith('mailto:') else url
        link=QLabel(f'<a style="color:{self.cfg["accent"]}" href="{url}">{value}</a>')
        link.setTextFormat(Qt.RichText)
        link.setLayoutDirection(Qt.LeftToRight)
        link.setTextInteractionFlags(Qt.TextBrowserInteraction)
        link.setFocusPolicy(Qt.StrongFocus)
        link.setAccessibleName(value)
        link.setToolTip(value)
        link.linkActivated.connect(lambda _:QDesktopServices.openUrl(QUrl(url)))
        return link

    def sf2_hint(self):
        hint=label(self.trm('findsf'),'muted')
        hint.setWordWrap(True)
        return add(box(True,5),hint,self.resource_link(REPO))

    def show_help(self):
        t=self.trm
        d=QDialog(self);d.setLayoutDirection(self.layoutDirection())
        d.setWindowTitle('ZedyKeys · '+t('help'))
        d.setMinimumWidth(440)
        layout=QVBoxLayout(d)
        layout.setContentsMargins(26,24,26,24)
        layout.setSpacing(14)
        layout.addWidget(label('ZEDYKEYS   /   '+t('help'),'sub'))
        title=label(t('ask'),'title')
        title.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(self.resource_link('mailto:'+CONTACT))
        layout.addSpacing(8)
        layout.addWidget(self.sf2_hint())
        layout.addWidget(row(None,btn('✓  '+t('back'),d.accept,'main')))
        d.exec_()

    def font_warning(self):
        if self.cfg.get('hide_font_warning') or (self.cfg.get('font') and Path(self.cfg['font']).is_file() and not self.font_error):return
        title,body,load,skip,never=FONT_WARNING[self.cfg['language']]
        d=QDialog(self);d.setLayoutDirection(self.layoutDirection());d.setWindowTitle('ZedyKeys · '+title);d.setMinimumWidth(420)
        l=QVBoxLayout(d);l.setContentsMargins(26,24,26,24);l.setSpacing(16)
        l.addWidget(label('♫  '+title,'title'))
        message=label(body);message.setWordWrap(True);l.addWidget(message)
        l.addWidget(self.sf2_hint())
        check=QCheckBox(never);l.addWidget(check)
        def dismiss():
            if check.isChecked():self.cfg['hide_font_warning']=True;self.save()
            d.reject()
        l.addWidget(row(btn(skip,dismiss,'quiet'),btn(load,d.accept,'main')))
        if d.exec_():
            self.pick('font')
            if self.cfg.get('font') and not self.font_error:self.save()
    def trm(self,k):return 'SoundFont' if k=='font' else words[self.cfg['language']][k]
    def configure(self):
        self.setLayoutDirection(Qt.RightToLeft if self.cfg['language']==9 else Qt.LeftToRight)
        col=self.cfg['accent']
        self.setStyleSheet('''
        QMainWindow,QDialog{background:#0d0e10} QWidget{color:#f3ecdf;font-size:14px;font-family:"Noto Sans";} 
        QPushButton,QComboBox,QLineEdit{background:#22242a;border:1px solid #464951;border-bottom:3px solid #08090b;padding:9px 14px;border-radius:9px;}
        QPushButton#navtile{background:#191b20;border:1px solid #353840;border-left:3px solid ACC;border-radius:12px;padding:0;}
        QPushButton#navtile:hover{background:#292c34;border-color:ACC;} QPushButton#navtile:pressed{background:#111216;}
        QLabel#tileindex{color:#999ba3;font-size:11px;font-weight:600} QLabel#tileicon{color:ACC;font-size:26px;min-width:34px} QLabel#tiletitle{font-size:17px;font-weight:600} QLabel#tilearrow{color:ACC;font-size:26px}
        QWidget#transport{background:#191b20;} QWidget#hero{background:#141519;border:1px solid #34353a;border-radius:18px} QWidget#hero QLabel{background:transparent}
        QPushButton#quiet{background:transparent;border:1px solid #383a40;color:#e5dfd4}
        QComboBox{padding:8px 26px;background:CHOICEBG;color:CHOICEFG;border:1px solid #444853;border-radius:10px}
        QComboBox::drop-down{border:none;width:24px} QComboBox::down-arrow{image:none}
        QComboBox QListView{border:1px solid #494b55;background:CHOICEBG;color:CHOICEFG;outline:0;selection-color:CHOICESEL;selection-background-color:ACC}
        QComboBox QListView::item{padding:7px 12px;border-radius:6px}
        QFrame#keys{background:#16181e;border:1px solid #51535b}
        QLabel#keyName{font-size:18px;font-weight:bold}
        QPushButton#tone{min-width:37px;padding:8px 6px;border-radius:7px;background:#242730;border:1px solid #343841;font-weight:bold}
        QPushButton#tone:hover,QPushButton#tone:focus{border-color:ACC;color:ACC}
        QPushButton#tone:checked{background:ACC;color:CON}
        QPushButton#fromkey,QPushButton#tokey{padding:0;background:#20232b;border:1px solid #434650;border-radius:11px}
        QPushButton#tokey{border-color:ACC;background:#2c2927}
        QPushButton#fromkey:hover,QPushButton#tokey:hover,QPushButton#fromkey:focus,QPushButton#tokey:focus{border-color:#fff1d9}
        QLabel#tonic{font-size:24px;font-weight:bold;color:ACC}
        QLabel#caption{font-size:11px;color:#c5c6ce}
        QLabel#mode{font-size:14px;font-weight:bold}
        QLabel#caret{font-size:17px;color:ACC}
        QPushButton:checked{border-color:ACC;color:ACC;background:#302d29}
        QPushButton#record:checked{background:#922437;color:white;border-color:#ef6777}
        QPushButton#main:disabled{background:#303139;color:#a6a7af;border-color:#393c45}
        QCheckBox::indicator{width:20px;height:20px;border:1px solid #666973;border-radius:5px;background:#191b20} QCheckBox::indicator:checked{background:ACC;border:3px solid #34363c}
        QListWidget::item:hover{background:#292c34}
        QComboBox:hover,QComboBox:focus{border-color:ACC;color:CHOICEFG}
        QPushButton:hover,QLineEdit:focus{border-color:ACC;color:ACC}
        QPushButton:pressed{background:#353032;border-color:ACC} QPushButton:focus{border-color:ACC} QPushButton:disabled{color:#787578}
        QPushButton#main{background:ACC;color:CON;border:1px solid ACC;font-weight:bold}
        QPushButton#main:hover{border-color:white} QPushButton#link{background:transparent;border:none;text-align:left;color:ACC}
        QPushButton#entry{font-size:18px;font-weight:600;text-align:left;border:0;border-bottom:1px solid #383538;border-radius:0;background:transparent;padding:14px 0}
        QPushButton#entry:hover{color:ACC;background:#242329}
        QLabel#brand{font-family:"DejaVu Serif";font-size:54px;color:#f6eddb;letter-spacing:-2px}
        QLabel#title{font-family:"DejaVu Serif";font-size:29px;color:#f6eddb}
        QLabel#sub{font-size:13px;color:ACC;font-weight:600}
        QLabel#muted{color:#bcb6af;font-size:13px}
        QListWidget,QAbstractItemView{background:#17181b;border:none;selection-background-color:#393336;padding:5px}
        QListWidget::item{padding:9px} QScrollArea{background:transparent;border:none}
        QSlider::groove:horizontal{height:3px;background:#464548} QSlider::sub-page:horizontal{background:ACC}
        QSlider::handle:horizontal{background:ACC;width:12px;margin:-5px 0;border-radius:6px}
        QScrollBar:vertical{background:#151517;width:9px} QScrollBar::handle:vertical{background:#534d49;min-height:20px}
        '''.replace('CHOICEBG',self.cfg['bg']).replace('CHOICEFG',contrast_ink(self.cfg['bg'])).replace('CHOICESEL',contrast_ink(col)).replace('ACC',col).replace('CON',ink(col)).replace('text-align:left','text-align:right' if self.cfg['language']==9 else 'text-align:left'))
    def save(self):
        if self.test:return
        try:
            FILE.parent.mkdir(parents=True,exist_ok=True)
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w',dir=FILE.parent,delete=False) as f:json.dump(self.cfg,f)
            os.replace(f.name,FILE)
        except Exception:self.alert('failed')
    def alert(self,key):
        d=QDialog(self);d.setWindowTitle('ZedyKeys');l=QVBoxLayout(d);l.addWidget(label(self.trm(key)));l.addWidget(btn('✓',d.accept));d.exec_()
    def pagebox(self,key):
        self.room_button=None
        if self.room.code or self.room.message:self.room.leave()
        if self.visual:self.show_visual()
        self.audio_meter=None;self.audio_status=None
        self.metronome=False
        if self.recording:self.toggle_take()
        if self.page=='studio' and key!='studio':
            self.saved_hands=self.wait_hands.copy();self.lastjudge=getattr(self,'judge',None);self.last_judge_hands=getattr(self,'judge_hands',[])
            self.session=(self.kind,self.song,self.hand,self.pos,self.pts,self.total,self.wait.copy(),self.idx if self.timed else 0,getattr(self,'target',None),self.answer)
        self.stop();self.timer.stop();self.stage=None;self.page=key;self.ear=False;self.wait.clear();self.wait_hands.clear();self.rest=False
        self.playback=None;self.pedal_button=None
        w=box(True,12);w.layout().setContentsMargins(34,24,34,25)
        self.setCentralWidget(w)
        if key in ('lesson','stats'):
            eff=QGraphicsOpacityEffect(w);w.setGraphicsEffect(eff);an=QPropertyAnimation(eff,b'opacity',w);an.setStartValue(.3);an.setEndValue(1.);an.setDuration(150);an.setEasingCurve(QEasingCurve.OutCubic);an.finished.connect(lambda:w.setGraphicsEffect(None));an.start();w.anim=an
        return w
    def top(self,key,back):
        t=self.trm
        return row(btn(('→ ' if self.isRightToLeft() else '← ')+t('back'),back,'link'),None,label(t(key),'title'),None,label('Z  /  K','sub'))
    def home(self):
        w=self.pagebox('home');t=self.trm
        header=row(label('✦  ZEDYKEYS / '+VERSION,'sub'),None,btn('?  '+t('help'),self.show_help,'quiet'),btn('⚙  '+t('settings'),self.settings,'quiet'),btn('⛶',self.full,'quiet'))
        add(w,header)
        left=box(True,12);left.setMinimumWidth(310)
        add(left,None,label('ZedyKeys','brand'),label('A0  —  C8     /     88','sub'),8,
            btn('＋   '+t('open'),lambda:self.pick('open'),'main'),
            navtile('01','♫',t('library'),self.listing),
            navtile('02','↗',t('academy'),self.academy),
            navtile('03','▥',t('live'),lambda:self.studio('free')),None)
        if self.session:add(left,btn('▶   '+t('play'),self.resume,'main'))
        hero=box(True,4);hero.setObjectName('hero');hero.layout().setContentsMargins(18,12,18,12)
        add(hero,row(label('Z / K','sub'),None,label('✦','sub')),Harp(),row(label('88  /  12  /  24','sub'),None,label('440 Hz','muted')))
        hero.layout().setStretch(1,1)
        r=row(left,24,hero);r.layout().setStretch(2,1);w.layout().addWidget(r,1)
        add(w,row(combo(LANG,self.cfg['language'],self.language),None,btn('♫  '+t('sheets'),self.open_sheets,'quiet'),btn('▤  '+t('stats'),self.stats,'quiet'),label(t('ready' if self.audio else 'audio'),'sub')))
    def open_sheets(self):
        self.studio('free')
        self.sheet_button.click()
    def show_sheets(self):
        if self.notebook is None:
            self.notebook=Notebook(self,FILE.parent/'sheets.sqlite3')
            self.centralWidget().layout().insertWidget(1,self.notebook)
        self.notebook.setVisible(self.sheet_button.isChecked())
        self.setFocus()
    def resume(self):
        kind,self.song,self.hand,pos,pts,total,waiting,idx,target,answer=self.session
        self.studio(kind,True);self.pts=pts;self.total=total
        if self.timed:
            self.seek(pos);self.judge=self.lastjudge;self.judge_hands=self.last_judge_hands;self.wait=waiting;self.wait_hands=self.saved_hands.copy();self.pts=pts;self.idx=idx;self.sync()
            if waiting:self.info.setText(self.prompt())
        elif self.ear:
            self.answer=answer;self.target=target;self.info.setText(self.trm('guess'));self.replay();self.score.setText(f'{pts} / {total}')
            if answer is not None:self.info.setText(note(answer)+'   →   ✓ '+note(target))
    def full(self):self.showNormal() if self.isFullScreen() else self.showFullScreen()
    def language(self,i):
        self.cfg['language']=i;self.configure();self.saver.start(100)
        (self.home if self.page=='home' else self.settings)()
    def listing(self):
        w=self.pagebox('library');t=self.trm
        add(w,self.top('library',self.home),row(label(t('recordings'),'sub'),label(str(self.recdir),'muted'),None,btn('↗',self.open_records)))
        q=QListWidget();q.addItems([self.title(i) for i in range(len(self.library))]);q.setCurrentRow(self.song);q.itemDoubleClicked.connect(lambda _:self.select(q.currentRow()))
        add(w,q,row(btn(t('open'),lambda:self.pick('open')),None,btn(t('accuracy'),lambda:self.start_accuracy(q.currentRow())),btn(t('listen'),lambda:self.select(q.currentRow())),btn(t('practice'),lambda:self.select(q.currentRow(),True),'main')))
    def title(self,i):
        k=self.library[i][0]
        if isinstance(k,str):return self.trm(k) if i<2 else k
        mode,r,pat=k;return self.trm(mode)+'   ·   '+note(r)+'   '+self.patterns(mode)[pat]
    def select(self,i,practice=False):
        self.song=i;self.hand=0;self.studio('practice' if practice else 'listen')
    def patterns(self,m):return scalenames[self.cfg['language']] if m in ('scale','oct') else SYMBOLS
    def academy(self):
        w=self.pagebox('academy');t=self.trm;add(w,self.top('academy',self.home))
        grid=QGridLayout();grid.setSpacing(12)
        for i,(k,icon) in enumerate(zip(['scale','arp','jump','oct','ear'],['↗','♬','⇡','↔','◉'])):
            tile=navtile('0'+str(i+1),icon,t(k),lambda k=k:self.lesson(k))
            tile.setMinimumHeight(92)
            if i==4:grid.addWidget(tile,2,0,1,2)
            else:grid.addWidget(tile,i//2,i%2)
        w.layout().addLayout(grid,1)
    def lesson(self,k):
        self.mode=k
        if k=='ear':self.studio('ear');return
        w=self.pagebox('lesson');t=self.trm;add(w,self.top(k,self.academy),None)
        form=QFormLayout();form.setVerticalSpacing(16);form.setHorizontalSpacing(30)
        choices=[]
        def update(*_):
            if len(choices)!=5:return
            r,i,o,count,bpm=[q.currentIndex() for q in choices];root=r+12*(3+o)
            try:
                self.lessondata=drill(k,root,i,count+1,60+15*bpm)
                preview.setText('   '.join(note(a[2]) for a in self.lessondata[:10]));go.setEnabled(True)
            except ValueError:preview.setText('> C8');go.setEnabled(False)
        for key,vals,index in [('root',NAMES,0),('pattern',self.patterns(k),0),('oct',['2','3','4'],1),('oct',['× 1','× 2','× 3'],0),('tempo',[str(i) for i in range(60,181,15)],2)]:
            q=combo(vals,index,update);choices.append(q);form.addRow(t(key),q)
        def launch():
            r,i,o=[q.currentIndex() for q in choices[:3]]
            self.library.append(((k,r+12*(3+o),i),self.lessondata));self.select(len(self.library)-1,True)
        preview=label('','sub');preview.setLayoutDirection(Qt.LeftToRight);go=btn(t('start'),launch,'main')
        col=box(True,22);col.layout().addLayout(form);add(col,preview,go);add(w,row(None,col,None),None);update()
    def test_keyboard(self):
        from keytest import KeyTest
        dialog=KeyTest(self,self.cfg['keymap'])
        dialog.exec_();dialog.deleteLater()
    def settings(self):
        if self.page!='settings':self.return_to=self.page
        w=self.pagebox('settings');t=self.trm
        def back():
            self.save()
            if self.return_to=='studio':self.resume()
            else:self.home()
        add(w,row(btn('‹  '+t('back'),back,'link'),label(t('settings'),'title'),None,label(t('language'),'muted'),combo(LANG,self.cfg['language'],self.language)))
        side=box(True,12);side.setFixedWidth(max(340,min(435,int(self.width()*.4))))
        def tab(k):self.tab=k;self.settings()
        add(side,row(*(btn(t(k),lambda k=k:tab(k),'main' if k==self.tab else '') for k in ['style','theme','sound'])))
        sc=QScrollArea();sc.setWidgetResizable(True);sc.viewport().setStyleSheet('background:transparent')
        form=box(True,10);form.layout().setContentsMargins(2,5,12,10);sc.setWidget(form);side.layout().addWidget(sc,1)
        def field(k,widget):
            special={'meter':'♩ / |','bpm':'BPM','click':'♩  '+t('volume'),'font':'SoundFont'}
            add(form,row(label(special[k] if k in special else t(k)),None,widget))
        def switch(k):
            q=QCheckBox();q.setChecked(self.cfg[k]);q.toggled.connect(lambda x:self.change(k,x));field(k,q);return q
        def slide(k,lo,hi):
            v=label(str(self.cfg[k]),'sub');v.setMinimumWidth(32)
            def change(x):v.setText(str(x));self.change(k,x)
            sl=slider(lo,hi,self.cfg[k],change);sl.setFixedWidth(106);field(k,row(sl,v))
        if self.tab=='theme':
            for key in COLORS:
                b=btn(self.cfg[key],lambda k=key:self.color(k))
                b.setStyleSheet('background:'+self.cfg[key]+';color:'+ink(self.cfg[key])+';min-width:100px')
                field(key,b)
            add(form,row(btn(t('image')+'  ＋',lambda:self.pick('image')),btn(t('remove'),lambda:self.change('image',''))))
        elif self.tab=='style':
            pc=switch('qwerty88')
            pc.setObjectName('qwerty88')
            def select_map(index):
                if self.cfg['keymap']!=index:self.change('keymap',index)
                normal,control=BINDINGS[index]
                rows=[normal[:10],normal[10:20],normal[20:29],normal[29:]]
                guide_map.setText('   '.join(rows[:2])+'\n'+'   '.join(rows[2:])+'\nCtrl   '+control[:15]+'\n       '+control[15:])
            maps=combo(LAYOUT_NAMES,self.cfg['keymap'],select_map)
            maps.setObjectName('keymap');maps.setLayoutDirection(Qt.LeftToRight)
            maps.setMinimumContentsLength(17)
            add(form,maps)
            guide_map=label('','muted');guide_map.setLayoutDirection(Qt.LeftToRight)
            guide_map.setStyleSheet('font: 14px "DejaVu Sans Mono";padding:6px;color:'+self.cfg['accent'])
            add(form,guide_map)
            select_map(self.cfg['keymap'])
            test_keys=btn(t('testkeys'),self.test_keyboard,'quiet');add(form,test_keys)
            guide=label(t('keyguide'),'muted');guide.setWordWrap(True);add(form,guide)
            mode=combo([t('holdspace'),t('togglespace')],int(self.cfg['toggle_space']),lambda i:self.change('toggle_space',bool(i)))
            mode.setObjectName('spaceMode');field('spacepedal',mode)
            field('shape',combo(['▬','▰','●'],self.cfg['shape'],lambda i:self.change('shape',i)))
            field('particles',combo([t('none'),'✦  ✧','╎ ┊ ╎'],self.cfg['particles'],lambda i:self.change('particles',i)))
            slide('glow',0,100);slide('speed',55,310);slide('height',15,42)
            count=combo(['37','88'],int(self.cfg['keys']==88),lambda i:self.change('keys',[37,88][i]))
            field('keys',count)
            switch('stars');switch('labels');hints=switch('hints')
            def layout_mode(enabled):
                test_keys.setEnabled(enabled);maps.setEnabled(enabled);guide_map.setVisible(enabled)
                count.setDisabled(enabled);hints.setDisabled(enabled)
                count.blockSignals(True)
                count.setCurrentIndex(int(enabled or self.cfg['keys']==88))
                count.blockSignals(False)
            pc.toggled.connect(layout_mode);layout_mode(pc.isChecked())
        else:
            add(form,label('Zedy Audio Engine','sub'))
            slide('volume',0,100)
            slide('velocity_ceiling',80,127)
            meter=QProgressBar();meter.setRange(0,100);meter.setTextVisible(False);meter.setFixedHeight(8)
            meter.setStyleSheet('QProgressBar{border:0;background:#343238;border-radius:4px}QProgressBar::chunk{background:'+self.cfg['accent']+';border-radius:4px}')
            self.audio_meter=meter;self.audio_status=label('','sub')
            add(form,row(label(t('level'),'muted'),None,self.audio_status),meter)
            add(form,row(btn(t('testtone'),self.test_audio),btn(t('audioreset'),self.reset_audio)))
            field('audio_buffer',combo([t(k) for k in ('lowlatency','balanced','stable')],self.cfg['audio_buffer'],self.set_buffer))
            for k in ('limiter','normalize'):switch(k)
            for k in ('bass','mid','treble','brightness'):slide(k,-12,12)
            slide('chorus',0,100)
            slide('tempo',25,200)
            add(form,label(t('metro'),'sub'))
            slide('bpm',30,240);slide('meter',2,7);slide('click',1,100)
            field('font',row(btn('＋ .sf2',lambda:self.pick('font')),btn('↺',lambda:self.set_font(''))))
            add(form,label(Path(self.cfg['font']).name or ('⚠ '+t('error') if self.font_error else 'TimGM6mb.sf2'),'muted'))
            dev=['']+self.devices()
            field('device',combo([t('none')]+[v.split(':',2)[2] if WINDOWS else Path(v).name for v in dev[1:]],dev.index(self.cfg['device']) if self.cfg['device'] in dev else 0,lambda i:self.choose_input(dev[i])))
            add(form,btn('↻  MIDI',self.settings),label(t('ready' if self.audio else 'audio'),'sub'),label(t('hints'),'sub'))
            if self.cfg['qwerty88']:
                guide=label(t('keyguide'),'muted');guide.setWordWrap(True);add(form,guide)
            else:
                for v,k in [('A S D F G H J K','white'),('W E T Y U','black'),('←  →','oct')]:field(k,label(v,'muted'))
            field('spacepedal',label(t('togglespace' if self.cfg['toggle_space'] else 'holdspace'),'muted'))
            for v,k in [('F11','full'),('␣','play')]:field(k,label(v,'muted'))
        add(form,None)
        live=box(True);add(live,row(label('✦  '+t('preview'),'sub'),None,btn(t('reset'),lambda:self.apply(preset(0)),'link')))
        self.stage=Stage(self,True);live.layout().addWidget(self.stage,1)
        r=row()
        for i,cols in enumerate(PRESETS):
            b=btn('  ●   ●  ',lambda i=i:self.apply(preset(i)))
            b.setStyleSheet('background:#'+cols[:6]+';color:#'+cols.split()[4]+';border-bottom:3px solid #'+cols.split()[3]);add(r,b)
        add(live,r,row(btn('↑  '+t('export'),lambda:self.pick('export')),btn('↓  '+t('import'),lambda:self.pick('import')),None))
        layout=row(side,18,live);layout.layout().setStretch(2,1);w.layout().addWidget(layout,1);self.timer.start(33)
    def apply(self,data):
        self.cfg.update(data);self.image=decode(self.cfg['image']);self.configure();self.saver.start(150);self.settings()
    def change(self,k,v):
        self.cfg[k]=v
        if k=='image':self.image=decode(v)
        if k=='volume' or k in AUDIO_DEFAULTS:self.volume()
        self.saver.start(300)
        if self.stage:self.stage.update()
    def volume(self):
        if self.audio:self.audio.configure(self.cfg)
    def set_buffer(self,index):
        if not self.audio:return
        self.silence()
        if self.audio.change_buffer(index):
            self.cfg['audio_buffer']=index;self.saver.start(100)
        else:
            if not self.audio.test and not self.audio.driver:self.audio.close();self.audio=None
            self.alert('bufferfail');self.settings()
    def reset_audio(self):
        self.set_buffer(AUDIO_DEFAULTS['audio_buffer'])
        self.cfg.update({k:v for k,v in AUDIO_DEFAULTS.items() if k!='audio_buffer'})
        self.cfg['volume']=DEFAULT['volume'];self.volume();self.saver.start(100);self.settings()
    def test_audio(self):
        if not self.audio:return
        self.audio.quiet(self.audio.s,2)
        for n in (48,60,64,67,72):self.audio.on(self.audio.s,2,n,127)
        if not hasattr(self,'audio_test_timer'):
            self.audio_test_timer=QTimer(self);self.audio_test_timer.setSingleShot(True)
            self.audio_test_timer.timeout.connect(self.end_audio_test)
        self.audio_test_timer.start(650)
    def end_audio_test(self):
        if self.audio:
            for n in (48,60,64,67,72):self.audio.off(self.audio.s,2,n)
    def refresh_audio_meter(self):
        if not self.audio or not getattr(self,'audio_status',None):return
        if not self.audio.processed:
            self.audio_status.setText(self.trm('dsp_unavailable') if self.page=='settings' else '');return
        status=self.audio.fx.status()
        text=self.trm(status) if status!='clean' or self.page=='settings' else ''
        if self.audio_status.text()!=text:
            self.audio_status.setText(text)
            self.audio_status.setStyleSheet('color:'+('#ef7771' if status=='clip' else '#e4b46a' if status=='limiting' else self.cfg['accent']))
        if getattr(self,'audio_meter',None):
            value=round(self.audio.fx.peak*100)
            if value!=self.audio_meter.value():self.audio_meter.setValue(value)
    def color(self,k):
        d=QDialog(self);d.setWindowTitle(self.trm(k));d.resize(320,210);l=QVBoxLayout(d)
        old=self.cfg[k];c=QColor(old);sw=label(old);sw.setAlignment(Qt.AlignCenter);sw.setFixedHeight(58);l.addWidget(sw)
        def update(*_):
            v=QColor(*[q.value() for q in sl]).name();self.cfg[k]=v;sw.setText(v);sw.setStyleSheet('color:'+ink(v)+';background:'+v)
        sl=[slider(0,255,x,update) for x in c.getRgb()[:3]]
        for x,q in zip('RGB',sl):l.addWidget(row(label(x),q))
        update();l.addWidget(row(btn(self.trm('cancel'),d.reject),btn(self.trm('save'),d.accept,'main')))
        if not d.exec_():self.cfg[k]=old
        self.apply({})
    def pick(self,k):
        if WINDOWS:
            filters={'font':'SoundFont (*.sf2)','open':'MIDI (*.mid *.midi)','image':'PNG, JPEG, WebP (*.png *.jpg *.jpeg *.webp)'}
            chooser=QFileDialog.getSaveFileName if k=='export' else QFileDialog.getOpenFileName
            selected,_=chooser(self,self.trm(k),str(Path.home()),filters.get(k,'JSON (*.json)'))
            if selected:self.use_file(k,Path(selected))
            return
        t=self.trm;d=QDialog(self);d.resize(610,450);d.setWindowTitle(t(k))
        l=QVBoxLayout(d);path=QLineEdit(str(Path.home()));path.setLayoutDirection(Qt.LeftToRight)
        files=QListWidget();files.setLayoutDirection(Qt.LeftToRight);name=QLineEdit('ZedyKeys.json' if k=='export' else '');name.setLayoutDirection(Qt.LeftToRight)
        suffix={'font':('.sf2',),'open':('.mid','.midi'),'image':('.png','.jpg','.jpeg','.webp')}.get(k,('.json',))
        def scan(p):
            try:entries=sorted(Path(p).expanduser().iterdir(),key=lambda x:(not x.is_dir(),x.name.lower()))
            except Exception:self.alert('error');return
            path.setText(str(Path(p).expanduser().absolute()));files.clear()
            for f in entries:
                if f.name.startswith('.'):continue
                if f.is_dir() or f.suffix.lower() in suffix:
                    it=QListWidgetItem(('▸   ' if f.is_dir() else '     ')+f.name);it.setData(Qt.UserRole,str(f));files.addItem(it)
        def choose(it):
            f=Path(it.data(Qt.UserRole))
            if f.is_dir():scan(f)
            elif k!='export':name.setText(f.name);d.accept()
        def accept():
            f=Path(path.text()).expanduser()
            if f.is_file():path.setText(str(f.parent));name.setText(f.name);d.accept()
            elif files.currentItem() and Path(files.currentItem().data(Qt.UserRole)).is_dir():choose(files.currentItem())
            elif name.text():d.accept()
        path.returnPressed.connect(lambda:scan(path.text()) if Path(path.text()).expanduser().is_dir() else accept())
        files.itemDoubleClicked.connect(choose)
        files.currentItemChanged.connect(lambda it,_:name.setText(Path(it.data(Qt.UserRole)).name) if it and Path(it.data(Qt.UserRole)).is_file() else None)
        l.addWidget(row(btn('⌂',lambda:scan(Path.home())),btn('↑',lambda:scan(Path(path.text()).parent)),path));l.addWidget(files);l.addWidget(name)
        l.addWidget(row(btn(t('cancel'),d.reject),None,btn(t(k),accept,'main')))
        for b in d.findChildren(QPushButton):b.setAutoDefault(False)
        scan(Path.home())
        if not d.exec_():return
        self.use_file(k,Path(path.text()).expanduser()/name.text())
    def use_file(self,k,f):
        try:
            if k=='open':self.open_file(f)
            elif k=='font':self.set_font(str(f))
            elif k=='image':self.change('image',encode(f))
            elif k=='import':self.apply(read_config(f,True))
            else:
                if f.suffix.lower()!='.json':f=f.with_name(f.name+'.json')
                orig=f;i=1
                while f.exists():f=orig.with_name(orig.stem+'-'+str(i)+'.json');i+=1
                with f.open('x') as out:json.dump({k:self.cfg[k] for k in preset(0)},out)
                self.alert('saved')
        except Exception:self.alert('failed' if k=='export' else 'error')
    def open_file(self,f):
        try:track=midi(f)
        except Exception:self.alert('error');return
        self.library.append((Path(f).name,track));self.select(len(self.library)-1)
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls():e.acceptProposedAction()
    def dropEvent(self,e):
        for u in e.mimeData().urls():
            if u.isLocalFile():self.open_file(u.toLocalFile())
    def devices(self):
        if self.win_input:return self.win_input.devices()
        return sorted(glob.glob('/dev/snd/midiC*D*'))
    def choose_input(self,dev):
        self.auto=bool(dev);self.cfg['auto_midi']=self.auto;self.saver.start(300);self.connect_midi(dev)
        if self.page=='studio' and self.kind=='free':self.scan_live(True)
        elif dev and not self.connected:self.alert('busy')
    def connect_midi(self,dev):
        if self.win_input:self.win_input.close()
        if self.fd is not None:
            self.notifier.setEnabled(False);self.notifier.deleteLater();os.close(self.fd);self.fd=None
        changed=self.cfg['device']!=dev
        if changed or self.connected:
            self.silence()
            if self.playing and self.playback:self.playback.resume(self.audio,self.pos)
        self.cfg['device']=dev;self.raw=Raw();self.connected=None
        if dev and self.win_input:
            if self.win_input.open(dev):self.connected=dev
        elif dev:
            try:
                self.fd=os.open(dev,os.O_RDONLY|os.O_NONBLOCK)
                self.notifier=QSocketNotifier(self.fd,QSocketNotifier.Read,self)
                self.notifier.activated.connect(self.read_midi);self.connected=dev
            except OSError:pass
        if changed:self.saver.start(300)
    def scan_live(self,force=False):
        if self.page!='studio' or (self.kind!='free' and not self.timed):return
        ports=self.devices();wanted=self.cfg['device']
        if self.connected and self.connected not in ports:self.connect_midi(wanted)
        if self.auto and not self.connected:
            if wanted in ports:self.connect_midi(wanted)
            elif len(ports)==1:self.connect_midi(ports[0])
        if self.kind!='free' or self.ports.view().isVisible():return
        state=(tuple(ports),self.connected,self.auto)
        if not force and state==self.port_state:return
        self.port_state=state;self.choices=['']+ports
        self.ports.clear();self.ports.addItem(self.trm('none'))
        for dev in ports:
            if self.win_input:
                self.ports.addItem(dev.split(':',2)[2]);continue
            card=Path(dev).name[5:].split('D')[0]
            try:name=Path('/proc/asound/card'+card+'/id').read_text(encoding='utf-8').strip()+' · '
            except OSError:name=''
            self.ports.addItem(name+Path(dev).name)
        self.ports.setCurrentIndex(self.choices.index(self.connected) if self.connected in ports else 0)
        msg=('● '+self.trm('ready') if self.connected else self.trm('none' if not self.auto else 'waiting' if not ports else 'busy' if self.cfg['device'] in ports else 'device'))
        self.indicator.setText(msg)
    def finish_key(self,key):
        now=time.monotonic()
        if key in self.strikes:
            start,n,v,color=self.strikes.pop(key);self.trails.append((start,now,n,v,color))
        if key in self.capture:
            start,n,v=self.capture.pop(key);self.take.append((start,now,n,v,key[0] if isinstance(key,tuple) else -1))
    def toggle_take(self):
        if self.recording:
            now=time.monotonic()
            for key,(start,n,v) in self.capture.items():
                self.take.append((start,now,n,v,key[0] if isinstance(key,tuple) else -1))
            self.controls.extend((now,ch,0) for ch in self.pedal)
            if self.space_active:self.controls.append((now,-1,0))
            self.capture.clear()
            if self.take:
                offset=min(x[0] for x in self.take)-1
                used={row[4] for row in self.take}
                keyboard=next((i for i in range(16) if i!=9 and i not in used),0)
                rows=sorted((a-offset,b-offset,n,v,keyboard if ch==-1 else ch) for a,b,n,v,ch in self.take)
                data=encode_take(rows,[(a-offset,keyboard if ch==-1 else ch,v) for a,ch,v in self.controls if ch!=-1 or -1 in used])
                name=datetime.datetime.now().strftime('ZK-%Y%m%d-%H%M%S-%f')
                try:
                    self.recdir.mkdir(parents=True,exist_ok=True)
                    path=self.recdir/(name+'.mid')
                    with path.open('xb') as f:f.write(data)
                    self.library.append((name,midi(path)))
                    self.latest_take=len(self.library)-1
                    self.info.setText('✓  '+name+'.mid')
                except (OSError,ValueError):
                    self.latest_take=None
                    self.library.append((name,[r[:4] for r in rows]))
                    self.info.setText(self.trm('failed'))
            self.take=[];self.rec.setText('●  '+self.trm('record'))
        else:
            self.controls=[(time.monotonic(),ch,127) for ch in self.pedal]
            if self.space_active:self.controls.append((time.monotonic(),-1,127))
            self.rec.setText('■  '+self.trm('finish'));self.info.setText('●')
        self.recording=not self.recording
        self.rec.setChecked(self.recording)
        if not self.recording:self.controls.clear()
        self.take_video.setVisible(not self.recording and self.latest_take is not None)
    def read_midi(self,*args):
        try:
            data=os.read(self.fd,1024)
            if not data:raise OSError()
        except BlockingIOError:return
        except OSError:
            self.connect_midi('');self.port_state=None;return
        self.midi_bytes(data)
    def midi_bytes(self,data):
        if self.page!='studio' or QApplication.activeModalWidget():return
        self._batch_chords=True
        try:self._dispatch_midi(data)
        finally:
            self._batch_chords=False
            if getattr(self,'_chord_pending',False):
                self._chord_pending=False
                self.show_chord()
    def _dispatch_midi(self,data):
        for st,n,v in self.raw.feed(data):
            channel=st&15;id=(channel,n)
            if st>>4==9 and v:self.press(id,n,v)
            elif st>>4 in (8,9):
                self.release(id,channel in self.pedal)
            elif n in (120,123):
                if self.recording:self.controls.append((time.monotonic(),channel,0))
                for key in set(self.held) | self.sustained:
                    if isinstance(key,tuple) and key[0]==channel:self.release(key)
                self.pedal.discard(channel);self.sync_pedal()
                self.room.send(net.PEDAL,0,127 if self.pedal or self.space_active else 0)
                if self.audio:self.audio.cc(self.audio.s,16+channel,64,0);self.audio.quiet(self.audio.s,16+channel)
            elif n==64:
                if self.recording:self.controls.append((time.monotonic(),channel,v))
                if self.audio:self.audio.cc(self.audio.s,16+channel,64,v)
                if v>=64:self.pedal.add(channel)
                else:
                    self.pedal.discard(channel)
                    for key in list(self.sustained):
                        if key[0]==channel:self.release(key)
                self.sync_pedal()
                self.room.send(net.PEDAL,0,127 if self.pedal or self.space_active else 0)
    def set_shift(self,value):
        self.transpose=max(-12,min(12,value))
        self.shift_reset.setText(f'{self.transpose:+d}' if self.transpose else '±0')
        self.down_shift.setEnabled(self.transpose>-12)
        self.up_shift.setEnabled(self.transpose<12)
        self.setFocus()
    def live_color(self,key):
        pid=key[1] if isinstance(key,tuple) and key[0]=='peer' else self.room.me
        profile=self.room.profiles.get(pid)
        return net.COLORS[profile[1]] if profile else UNKNOWN
    def room_update(self):
        if self.room_button is None:return
        r=self.room
        self.chatbox.sync()
        title=self.trm('multi')
        if r.me is not None:
            title=('↻  ' if r.message=='reconnecting' else '⚠  ' if r.message=='offlinehost' else '●  ')+(r.code if r.server else self.trm('player')+' '+str(r.me+1))+'   ·   '+str(len(r.players))+'/4'
        elif r.message:title+='  !'
        self.room_button.setText(title)
        self.room_button.setToolTip(self.trm(r.message or 'multi')+' '+r.detail)
    def room_dialog(self):
        r=self.room;t=self.trm
        d=QDialog(self);d.setWindowTitle(t('multi'));d.setMinimumWidth(420)
        layout=QVBoxLayout(d);layout.setContentsMargins(22,20,22,20);layout.setSpacing(12)
        layout.addWidget(label(t('multi'),'keyName'))
        code=QLineEdit();code.setMaxLength(6);code.setPlaceholderText(t('roomcode'))
        code.setValidator(QRegularExpressionValidator(QRegularExpression('[0-9]{0,6}'),code))
        ip=QLineEdit();ip.setMaxLength(15);ip.setPlaceholderText(t('manualip'))
        for field in (code,ip):field.setLayoutDirection(Qt.LeftToRight)
        username=QLineEdit();username.setMaxLength(16);username.setPlaceholderText(t('username'))
        username.setText(getattr(self,'nickname',''))
        palette=QButtonGroup(d);swatches=box()
        swatches.setLayoutDirection(Qt.LeftToRight)
        for i,col in enumerate(net.COLORS):
            chip=QPushButton();chip.setFixedSize(38,38);chip.setCheckable(True)
            chip.setCursor(Qt.PointingHandCursor);chip.setAccessibleName(t('notecolor')+' '+str(i+1))
            chip.setStyleSheet('QPushButton{background:'+col+';color:#141519;font-weight:bold;border:3px solid #22242a;border-radius:19px;padding:0} QPushButton:checked{border-color:white} QPushButton:disabled{background:#292c34;color:#999}')
            chip.toggled.connect(lambda checked,b=chip:b.setText('✓' if checked else ''))
            palette.addButton(chip,i);add(swatches,chip)
        internet=QCheckBox('WebRTC  ·  '+t('internet'))
        internet.setChecked(getattr(self,'online_mode',True))
        def enter(host):
            self.nickname=username.text().strip()
            color=palette.checkedId()
            self.online_mode=internet.isChecked()
            if self.online_mode:r.internet(self.nickname,color,None if host else code.text())
            elif host:r.host(self.nickname,color)
            else:r.join(code.text(),ip.text().strip(),name=self.nickname,color=color)
        create=btn(t('create'),lambda:enter(True),'main')
        join=btn(t('join'),lambda:enter(False))
        def reset_taken():
            if r.taken:
                r.taken=0;r.message='';refresh()
        code.textEdited.connect(reset_taken);ip.textEdited.connect(reset_taken)
        join.setDefault(True)
        details=label(t('localnet'),'muted');details.setWordWrap(True);details.setMinimumHeight(details.heightForWidth(362)+6)
        def network(online):
            ip.setVisible(not online)
            details.setText(t('webhint' if online else 'localnet'))
            details.setMinimumHeight(details.heightForWidth(362)+6)
            reset_taken()
        internet.toggled.connect(network)
        form=add(box(True),internet,username,label(t('notecolor'),'sub'),swatches,create,row(code,join),ip,details)
        layout.addWidget(form)
        network(internet.isChecked())
        status=label('','sub');status.setWordWrap(True);layout.addWidget(status)
        head=label('','keyName');head.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(head)
        people=[]
        for pid in range(net.LIMIT):
            who=label('');kick=btn(t('kick'),lambda i=pid:r.kick(i),'record')
            line=row(who,None,kick);layout.addWidget(line);people.append((line,who,kick))
        leave=btn(t('leave'),r.leave,'quiet')
        layout.addWidget(row(leave,None,btn(t('back'),d.accept)))
        def refresh():
            form.setVisible(not r.code)
            for i,b in enumerate(palette.buttons()):
                busy=bool(r.taken & (1<<i))
                if busy and b.isChecked():
                    palette.setExclusive(False);b.setChecked(False);palette.setExclusive(True)
                b.setEnabled(not busy);b.setText('×' if busy else '✓' if b.isChecked() else '')
            status.setVisible(bool(r.message));status.setText((t(r.message)+' '+r.detail).strip() if r.message else '')
            status.setMinimumHeight(max(0,status.heightForWidth(362)+4))
            head.setVisible(r.me==0)
            if r.me==0:head.setText(t('roomcode')+'    '+r.code+('' if r.rtc else '    '+', '.join(net.addresses())))
            for i,(line,who,kick) in enumerate(people):
                line.setVisible(i in r.players)
                if i in r.profiles:
                    name,color=r.profiles[i]
                    who.setStyleSheet('font-weight:bold;color:'+net.COLORS[color])
                    who.setText(('♛   ' if not i else '●   ')+name+('   ·   '+t('you') if i==r.me else ''))
                kick.setVisible(bool(i and r.server))
            leave.setVisible(bool(r.code));leave.setText(t('cancel' if r.me is None else 'leave'))
            QTimer.singleShot(0,d.adjustSize)
        r.changed.connect(refresh)
        refresh();d.exec_();r.changed.disconnect(refresh);d.deleteLater();self.setFocus()
    def remote_note(self,pid,action,n,v):
        if self.page!='studio' or self.kind!='free':return
        channel=3+pid
        key=('peer',pid,n)
        if action==net.CLEAR:
            for k in list(self.held):
                if isinstance(k,tuple) and k[:2]==('peer',pid):self.release(k)
            if self.audio:
                self.audio.cc(self.audio.s,channel,64,0)
                self.audio.quiet(self.audio.s,channel)
        elif action==net.PEDAL:
            if self.audio:self.audio.cc(self.audio.s,channel,64,v)
        elif action==net.OFF:self.release(key)
        elif action==net.ON:self.press(key,n,v,True)
    def toggle_pedal(self):
        self.pedal_latch=not self.pedal_latch
        self.sync_pedal()
    def sync_pedal(self):
        if self.playback is None:return
        down=self.pedal_latch or bool(self.pedal)
        self.playback.manual_pedal(self.audio,down)
        if self.pedal_button is not None:self.pedal_button.setChecked(down)
    def studio(self,kind,resume=False):
        oldpos=self.pos;w=self.pagebox('studio');w.layout().setContentsMargins(0,0,0,0);w.layout().setSpacing(0)
        t=self.trm;self.kind=kind;self.ear=kind=='ear';self.timed=kind in ('listen','practice','accuracy')
        back=self.academy if self.ear else self.home
        heading=self.title(self.song) if self.timed else t('live' if kind=='free' else kind)
        title=label(heading,'sub');title.setToolTip(heading);title.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        self.topbar=row(10,btn('☰  '+t('academy' if self.ear else 'home'),back,'link'),title,btn('✦  '+t('visual'),self.show_visual),btn(t('settings'),self.settings),btn('⛶',self.full),10)
        self.topbar.setObjectName("transport");self.topbar.layout().setStretch(2,1);self.topbar.setFixedHeight(58)
        add(w,self.topbar)
        self.stage=Stage(self);w.layout().addWidget(self.stage,1)
        self.info=label('','sub');self.info.setMinimumWidth(120);self.info.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred);self.score=label('','muted');self.octave=label(t('oct')+'   '+str(self.base//12-1),'muted')
        self.chordname=label('','sub')
        self.clickbtn=btn('♩ '+str(self.cfg['bpm']),self.toggle_click)
        self.clickbtn.setToolTip(t('metro'))
        if self.ear:self.clickbtn.hide()
        self.audio_status=label('','sub')
        if self.cfg['qwerty88']:self.octave.hide()
        self.status=row(12,self.info,self.chordname,8,self.octave,12,self.audio_status,self.score,self.clickbtn,12)
        self.status.setFixedHeight(45);add(w,self.status)
        self.bottom=box(True);self.bottom.setObjectName("transport");self.bottom.layout().setContentsMargins(12,2,12,10);add(w,self.bottom)
        self.rows=[];self.ends=[];self.times=[];self.pos=0;self.pts=0;self.total=0;self.lastmove=time.monotonic()
        if self.timed:
            original=self.library[self.song][1]
            self.playback=SongPlayback(original)
            if not self.playback.automatic:
                self.pedal_button=btn(t('pedal'),self.toggle_pedal,'tone')
                self.pedal_button.setCheckable(True)
                self.status.layout().insertWidget(self.status.layout().count()-2,self.pedal_button)
            if self.song not in self.key_choices:
                source=getattr(original,"key_signature",None)
                if source is None:source=detect(original)
                self.key_choices[self.song]=(source,source)
            source,target=self.key_choices[self.song]
            self.rows=[ev if len(ev)==5 else (*ev,UNKNOWN) for ev in convert(original,source,target)]
            present={ev[4] for ev in self.rows}
            self.hand_ids=[0]+sorted(present)
            if self.hand not in self.hand_ids or present=={UNKNOWN}:self.hand=0
            self.targets=[a for a in self.rows if self.mine(a[4])]
            if any(not 48<=a[2]<=84 for a in self.rows):self.stage.force_wide=True
            end=0.
            for a,b,n,v,h in self.rows:self.times.append(a);end=max(end,b);self.ends.append(end)
            self.sound_ends=getattr(original,"sound_ends",None)
            if self.sound_ends:end=max(end,max(self.sound_ends,default=0))
            self.end=end+.36;self.seekbar=slider(0,10000,0,lambda x:self.seek(x*self.end/10000));self.time=label('','muted')
            timeline=row(self.time,self.seekbar,label(clock(self.end)));timeline.setLayoutDirection(Qt.LeftToRight)
            self.playbtn=btn(t('play'),self.toggle,'main')
            self.playbtn.setIcon(playback_icon(False,self.cfg['accent']))
            self.playbtn.setEnabled(bool(self.targets))
            self.loopbtn=btn('↻  '+t('repeat'),self.repeat);self.loopbtn.setCheckable(True);self.loopbtn.setChecked(self.loop)
            def hand(i):self.hand=self.hand_ids[i];self.studio(kind)
            def hand_name(h):
                if not h:return t('allnotes' if UNKNOWN in present or len(present)<2 else 'both')
                return t(HAND_KEYS[h])+(' + ♫' if kind!='listen' and len(present)>1 else '')
            if present & {LEFT,RIGHT}:
                self.hand_control=combo([hand_name(h) for h in self.hand_ids],self.hand_ids.index(self.hand),hand)
            else:
                self.hand_control=label('●  '+t('unknown'))
                self.hand_control.setStyleSheet('color:'+self.cfg['unknown'])
            self.hand_control.setToolTip('   ·   '.join(t(HAND_KEYS[h]) for h in sorted(present)))
            def tempo(i):self.change('tempo',rates[i])
            rates=sorted(set([25,50,75,100,125,150,200,self.cfg['tempo']]))
            bar=row(btn('↺',lambda:self.seek(0)),self.playbtn,self.loopbtn,None,self.hand_control,combo([str(r)+'%' for r in rates],rates.index(self.cfg['tempo']),tempo),combo([t(k) for k in ('listen','practice','accuracy')],('listen','practice','accuracy').index(kind),lambda i:self.studio(('listen','practice','accuracy')[i])))
            self.fromkey=KeyButton(self,'fromkey',source,lambda i:self.change_key(i,self.tokey.currentIndex()))
            self.tokey=KeyButton(self,'tokey',target,lambda i:self.change_key(self.fromkey.currentIndex(),i))
            direction=label('←' if self.isRightToLeft() else '→','tonic')
            reset=btn('↺  '+t('reset'),self.reset_key,'quiet')
            add(self.bottom,row(label(t("keychange"),"sub"),self.fromkey,direction,self.tokey,reset,None,self.export_button(original)),timeline,bar);self.seek(min(oldpos,self.end) if resume else 0)
        elif self.ear:
            add(self.bottom,row(None,btn(t('again'),self.replay),btn(t('next')+'  →',self.new_question,'main'),None))
            if not resume:self.new_question()
        else:
            self.info.setText((LAYOUT_NAMES[self.cfg['keymap']] if self.cfg['keymap'] else '1 … m  ·  Shift  ·  Ctrl') if self.cfg['qwerty88'] else 'A S D F G H J K      /      W E T Y U      /      ← →')
            self.space_button=btn('␣  '+t('pedal'),lambda:self.space_pedal(not self.space_active),'tone')
            self.space_button.setCheckable(True);self.space_button.setFocusPolicy(Qt.NoFocus)
            self.space_button.setToolTip(t('spacepedal')+' · '+t('togglespace' if self.cfg['toggle_space'] else 'holdspace'))
            self.status.layout().insertWidget(self.status.layout().count()-2,self.space_button)
            self.notebook=None
            self.sheet_button=btn('♫  '+t('sheets'),self.show_sheets,'quiet')
            self.sheet_button.setCheckable(True)
            self.topbar.layout().insertWidget(3,self.sheet_button)
            self.chatbox=Chat(self)
            self.room_button=btn(t('multi'),self.room_dialog,'main')
            self.topbar.layout().insertWidget(3,self.room_button)
            self.down_shift=btn('−',lambda:self.set_shift(self.transpose-1),'tone')
            self.up_shift=btn('+',lambda:self.set_shift(self.transpose+1),'tone')
            self.shift_reset=btn('±0',lambda:self.set_shift(0),'tone')
            self.shift_reset.setToolTip(t('reset'))
            shift=row(self.down_shift,self.shift_reset,self.up_shift)
            shift.setLayoutDirection(Qt.LeftToRight)
            shift.layout().setSpacing(3)
            self.status.layout().insertWidget(4,row(label(t('shift'),'muted'),shift))
            self.set_shift(self.transpose)
            self.indicator=label('','sub');self.ports=combo([],0,lambda i:self.choose_input(self.choices[i]));self.ports.setMaximumWidth(205)
            self.port_state=None;self.rec=btn('●  '+t('record'),self.toggle_take,'record');self.rec.setCheckable(True)
            self.take_video=btn('↓  MP4',lambda:export_mp4(self,self.latest_take,True),'main')
            self.take_video.setToolTip(t('mp4'))
            self.take_video.setVisible(self.latest_take is not None)
            add(self.bottom,row(label(t('device'),'muted'),self.ports,self.indicator,None,self.rec,self.take_video,btn(t('library'),self.listing)))
            self.scan_live(True)
        if self.timed:self.scan_live(True)
        if not self.audio:self.info.setText(t('audio'))
        self.timer.start(16);self.setFocus()
    def change_key(self,source,target):
        pos=self.pos;was=self.playing;self.stop();self.key_choices[self.song]=(source,target)
        self.studio(self.kind);self.seek(min(pos,self.end));self.session=None
        if was and self.pos<self.end:self.toggle()
    def reset_key(self):
        original=self.library[self.song][1];source=getattr(original,"key_signature",None)
        if source is None:source=detect(original)
        self.change_key(source,source)
    def export_button(self,original):
        b=btn('↓  '+self.trm('exportmidi'),self.export_midi,'main')
        if not hasattr(original,'original_bytes'):
            b.setEnabled(False)
            return b
        video=btn('↓  MP4',lambda:export_mp4(self,self.song))
        video.setToolTip(self.trm('mp4'))
        return row(b,video)
    def export_midi(self):
        original=self.library[self.song][1]
        if not hasattr(original,'original_bytes'):return
        source,target=self.key_choices[self.song]
        path,_=QFileDialog.getSaveFileName(self,self.trm('exportmidi'),str(Path.home()/ (Path(self.title(self.song)).stem+'-key.mid')),'MIDI (*.mid)')
        if not path:return
        if not path.lower().endswith('.mid'):path+='.mid'
        try:
            name=self.library[self.song][0]
            raw=recording_export(original) if isinstance(name,str) and re.fullmatch(r'ZK-\d{8}-\d{6}-\d{6}(?:\.mid)?',name) else original.original_bytes
            data=export_key(raw,source,target)
            
            with open(path,'xb') as f:f.write(data)
        except Exception:self.alert('failed');return
        self.info.setText(self.trm('exported'))
    def open_records(self):
        try:
            self.recdir.mkdir(parents=True,exist_ok=True)
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.recdir))):self.alert('error')
        except OSError:self.alert('error')
    def start_accuracy(self,index):
        self.song=index;self.hand=0;self.studio('accuracy')
    def mine(self,h):return not self.hand or self.hand==h
    def key_hand(self,n):
        return self.wait_hands.get(n,self.held_hands.get(n,self.play_hands.get(n,UNKNOWN)))
    def show_chord(self):
        if getattr(self,'_batch_chords',False):
            self._chord_pending=True
            return
        notes=tuple(sorted(set(self.held.values())|set(self.active)))
        if getattr(self,'_chord_state',None)==(self.chordname,notes):return
        self._chord_state=(self.chordname,notes)
        symbol=chord(notes)
        self.chordname.setText((self.trm('chord')+'   '+symbol) if symbol else '')
    def toggle_click(self):
        self.metronome=not self.metronome;self.beat=0;self.nextclick=time.monotonic()
        self.clickbtn.setText('♩ '+str(self.cfg['bpm']))
        self.clickbtn.setStyleSheet('color:'+self.cfg['accent'] if self.metronome else '')
    def show_visual(self):
        self.visual=not self.visual
        if self.visual:
            self.prevstate=self.windowState();self.showFullScreen()
            self.topbar.hide();self.bottom.hide();self.status.hide();self.rest=False
        else:
            self.setWindowState(self.prevstate);self.topbar.show();self.bottom.show();self.status.show();self.reveal()
        self.stage.update()
    def set_font(self,path):
        if not self.audio:self.alert('audio');return
        try:
            if path and (Path(path).suffix.lower()!='.sf2' or not Path(path).is_file()):raise ValueError()
            self.silence();switch_font(self.audio,path or DEFAULT_FONT)
            self.change('font',path);self.font_error=False
            if self.page=='settings':self.settings()
        except Exception:self.alert('error')
    def stats(self):
        w=self.pagebox('stats');t=self.trm
        add(w,self.top('stats',self.home))
        self.statclock=label('','sub');self.statsline=label('','muted')
        add(w,row(self.statclock,None,self.statsline))
        self.statgrid=QTableWidget();self.statgrid.setColumnCount(8)
        self.statgrid.setHorizontalHeaderLabels(['',*[t(k) for k in ('uptime','active','sessions','presses','completed','accuracy','ear')]])
        self.statgrid.verticalHeader().hide();self.statgrid.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.statgrid.setStyleSheet('QTableWidget{background:#121315;gridline-color:#292724} QHeaderView::section{background:#272526;color:#e3c894;padding:8px;border:none}')
        self.statgrid.verticalHeader().setDefaultSectionSize(44)
        w.layout().addWidget(self.statgrid,1)
        self.refresh_stats()
    def refresh_stats(self):
        rows=self.usage.report();t=self.trm
        self.statclock.setText(t('session')+'   '+duration(self.usage.session))
        if not rows:self.statsline.setText(t('failed'));return
        total=Counter()
        for d,c in rows:total.update(c)
        self.statsline.setText(t('presses')+'   →   '+t('active')+'   +5 s')
        table=self.statgrid;table.setRowCount(len(rows)+1)
        for i,(day,c) in enumerate([(t('total'),total)]+rows):
            values=[t('today') if day==self.usage.day else day,duration(c['uptime']),duration(c['active']),*[str(int(c[k])) for k in ['sessions','presses','completed']],percent(c['hits'],c['attempts']),percent(c['earhits'],c['ears'])]
            for j,v in enumerate(values):
                item=QTableWidgetItem(v);item.setTextAlignment(Qt.AlignCenter)
                if i==0:item.setForeground(QColor(self.cfg['accent']))
                table.setItem(i,j,item)
        table.resizeColumnsToContents()
        for j in range(8):table.setColumnWidth(j,max(table.columnWidth(j),112))
        table.horizontalHeader().setStretchLastSection(True)
    def repeat(self):
        self.loop=not self.loop;self.loopbtn.setChecked(self.loop)
    def new_question(self):
        self.target=random.choice([n for n in range(48,85) if n!=getattr(self,'target',None)])
        self.answer=None;self.info.setText(self.trm('guess'));self.replay()
    def replay(self):
        self.stop()
        if self.audio:
            self.audio.on(self.audio.s,2,self.target,94);self.ring=time.monotonic()+1.2
        else:self.info.setText(self.trm('audio'))
        self.stage.update()
    def seek(self,t):
        self.stop();self.wait.clear();self.wait_hands.clear();self.pos=t;self.idx=bisect.bisect_left(self.times,t-.00001);self.prev=time.monotonic()
        self.judge=Accuracy(self.targets,t)
        self.judge_hands=[a[4] for a in self.targets if a[0]>=t-.00001]
        if t==0:self.pts=0
        self.sync();self.info.setText(self.trm('ready') if self.targets else '∅');self.stage.update()
    def sync(self):
        stamp=clock(self.pos)
        if self.time.text()!=stamp:self.time.setText(stamp)
        value=int(10000*self.pos/self.end)
        if self.seekbar.value()!=value:
            self.seekbar.blockSignals(True);self.seekbar.setValue(value);self.seekbar.blockSignals(False)
        if self.kind=='accuracy':
            self.score.setText(self.judge.summary());return
        self.score.setText(self.trm('score')+'  '+str(self.pts) if self.kind=='practice' else '')
    def toggle(self):
        if not self.timed or not self.targets:return
        if not self.playing and self.pos>=self.end:self.seek(0)
        self.playing=not self.playing;self.prev=time.monotonic();self.reveal()
        if not self.playing:self.silence()
        else:self.playback.resume(self.audio,self.pos)
        self.playbtn.setIcon(playback_icon(self.playing,self.cfg['accent']))
        self.playbtn.setText(self.trm('pause' if self.playing else 'play'))
        self.info.setText(self.prompt() if self.wait else self.trm(self.kind if self.playing else 'pause'))
    def prompt(self):return '   +   '.join(note(n) for n in sorted(self.wait))
    def reveal(self):
        self.lastmove=time.monotonic()
        if self.rest and not self.visual:self.topbar.show();self.bottom.show();self.rest=False
    def space_pedal(self,down):
        if self.space_active==down:return
        self.space_active=down
        self.space_button.setChecked(down)
        value=127 if down else 0
        if self.audio:self.audio.cc(self.audio.s,1,64,value)
        if self.recording:self.controls.append((time.monotonic(),-1,value))
        self.room.send(net.PEDAL,0,127 if down or self.pedal else 0)
    def silence(self):
        self.pending_keys.clear();self.keys_down.clear()
        if self.space_active:self.space_pedal(False)
        if self.room.me is not None:
            self.room.send(net.CLEAR)
            if self.recording:self.controls.extend((time.monotonic(),ch,0) for ch in self.pedal)
            for key in list(self.held):
                if self.live_channel(key) not in (3,4,5,6):
                    self.finish_key(key)
                    self.held.pop(key)
            self.pedal.clear();self.sustained.clear()
            self.held_hands={n:UNKNOWN for n in self.held.values()}
            if self.audio:
                for ch in (1,*range(16,32)):
                    self.audio.cc(self.audio.s,ch,64,0)
                    self.audio.quiet(self.audio.s,ch)
            self.show_chord();self.stage.update()
            return
        self.pedal_latch=False
        if self.playback:self.playback.reset()
        if self.pedal_button is not None:self.pedal_button.setChecked(False)
        if self.recording:self.controls.extend((time.monotonic(),ch,0) for ch in self.pedal)
        for key in set(self.strikes) | set(self.capture):self.finish_key(key)
        self.trails.clear()
        if self.page=='studio' and hasattr(self,'chordname'):self.chordname.clear()
        self.held_hands={};self.play_hands={};self.held.clear();self.active.clear();self.sounding.clear();self.pedal.clear();self.sustained.clear();self.ring=0
        if hasattr(self,'audio_test_timer'):self.audio_test_timer.stop()
        if self.audio:
            for ch in range(16,32):self.audio.cc(self.audio.s,ch,64,0)
            self.audio.quiet(self.audio.s,-1)
        if self.stage:self.stage.update()
    def stop(self):
        self.playing=False
        if self.page=='studio' and self.timed and hasattr(self,'playbtn'):
            self.playbtn.setIcon(playback_icon(False,self.cfg['accent']));self.playbtn.setText(self.trm('play'));self.reveal()
        self.silence()
    def press(self,id,n,v=93,remote=False):
        if self.page=='studio' and self.kind=='free' and not remote:
            n+=self.transpose
            if not 21<=n<=108:
                self.release(id)
                return
        if self.page!='studio' or not 21<=n<=108:return
        if not remote:self.usage.key()
        self.release(id);self.sustained.discard(id);self.held[id]=n;self.held_hands[n]=self.wait_hands.get(n,UNKNOWN);self.show_chord()
        if self.kind=='free':
            self.strikes[id]=(time.monotonic(),n,v,self.live_color(id))
            if not remote:
                if self.recording:self.capture[id]=self.strikes[id][:3]
                self.room.send(net.ON,n,v)
            if not 48<=n<=84:self.stage.force_wide=True
        if self.audio:
            if self.ring:self.audio.off(self.audio.s,2,self.target);self.ring=0
            self.audio.on(self.audio.s,self.live_channel(id),n,v)
        if self.ear and self.answer is None and self.audio:
            self.usage.pending['ears']+=1;self.usage.pending['earhits']+=int(n==self.target)
            self.answer=n;self.total+=1;self.pts+=int(n==self.target)
            self.info.setText(('✓  '+self.trm('correct')+'  '+note(n)) if n==self.target else '✗  '+note(n)+'    →    ✓  '+note(self.target))
            self.score.setText(f'{self.pts} / {self.total}')
        elif self.playing and self.kind=='accuracy':
            rate=self.cfg['tempo']/100
            delta=self.judge.key(n,self.pos+(time.monotonic()-self.prev)*rate,rate)
            if delta is not None:self.held_hands[n]=self.judge_hands[self.judge.last_hit]
            self.usage.pending['attempts']+=1;self.usage.pending['hits']+=int(delta is not None)
            self.info.setText('✗  '+note(n) if delta is None else f'✓  {note(n)}   {delta:+d} ms')
            self.sync()
        elif self.wait and self.playing:
            good=n in self.wait;self.usage.pending['attempts']+=1;self.usage.pending['hits']+=int(good)
            self.wait.discard(n);self.wait_hands.pop(n,None);self.pts=max(0,self.pts+(10 if good else -5))
            self.info.setText(('' if good else self.trm('wrong')+'   ')+(self.prompt() or '✓'))
            self.prev=time.monotonic();self.sync()
        elif not self.ear and not self.playing:self.info.setText('  +  '.join(note(k) for k in sorted(set(self.held.values()))))
        if self.cfg['particles'] or self.visual:
            if len(self.stage.fx)<140:self.stage.fx.append((time.monotonic(),n,self.live_color(id) if self.kind=='free' else self.key_hand(n)))
        self.stage.update()
    def live_channel(self,id):
        if isinstance(id,tuple) and id[0]=='peer':return 3+id[1]
        return 16+id[0] if isinstance(id,tuple) and len(id)==2 and isinstance(id[0],int) and 0<=id[0]<16 else (16 if self.playback else 1)
    def release(self,id,pedal_down=False):
        
        n=self.held.pop(id,None)
        if n is not None:
            self.finish_key(id)
            if pedal_down:self.sustained.add(id)
            self.show_chord()
            if n not in self.held.values():self.held_hands.pop(n,None)
            if self.stage:self.stage.update()
        elif id in self.sustained and not pedal_down:
            self.sustained.remove(id)
            self.finish_key(id)
            return
        else:return
        channel=self.live_channel(id)
        if self.room.me is not None and channel not in (3,4,5,6):
            if not any(p==n and self.live_channel(k) not in (3,4,5,6) for k,p in self.held.items()):
                self.room.send(net.OFF,n)
        if self.audio and not any(pitch==n and self.live_channel(key)==channel for key,pitch in self.held.items()):
            self.audio.off(self.audio.s,channel,n)
    def tick(self):
        if not self.stage:return
        if self.page=='settings':self.refresh_audio_meter();self.stage.update();return
        if getattr(self,'audio_status',None) and time.monotonic()-getattr(self,'last_audio_meter',0)>.12:
            self.last_audio_meter=time.monotonic();self.refresh_audio_meter()
        now=time.monotonic()
        if self.metronome and now>=self.nextclick:
            beat=self.beat%self.cfg['meter'];v=self.cfg['click']
            if self.audio:self.audio.on(self.audio.s,9,76 if not beat else 77,min(127,v+25) if not beat else v)
            self.clickbtn.setText(f'● {beat+1} / {self.cfg["meter"]}')
            self.beat+=1;step=60/self.cfg['bpm'];self.nextclick+=step
            if self.nextclick<=now:self.nextclick=now+step
        if self.ring and now>=self.ring:
            if self.audio:self.audio.off(self.audio.s,2,self.target)
            self.ring=0
        if self.trails or self.strikes:
            self.trails=[r for r in self.trails if now-r[1]<400/self.cfg['speed']+.25]
            self.stage.update()
        if self.stage.fx:self.stage.update()
        if not self.playing:return
        if not self.visual and not self.rest and now-self.lastmove>2.3 and not self.topbar.underMouse() and not self.bottom.underMouse() and not QApplication.activePopupWidget():
            self.rest=True;self.topbar.hide();self.bottom.hide()
        if self.wait:return
        self.pos+=max(0,now-self.prev)*self.cfg['tempo']/100;self.prev=now
        for n,b in list(self.sounding.items()):
            if b<=self.pos:
                del self.sounding[n]
        for n,b in list(self.active.items()):
            if b<=self.pos:
                del self.active[n];self.play_hands.pop(n,None)
        while self.idx<len(self.rows) and self.times[self.idx]<=self.pos:
            a,b,n,v,h=self.rows[self.idx];self.idx+=1
            if self.kind=='listen' and not self.mine(h):continue
            if self.kind!='listen' and self.mine(h):
                if self.kind=='practice':
                    self.pos=a;self.wait.add(n);self.wait_hands[n]=h
                    while self.idx<len(self.rows) and self.times[self.idx]-a<.001:
                        _,end,key,vel,part=self.rows[self.idx];self.idx+=1
                        if self.mine(part):self.wait.add(key);self.wait_hands[key]=part
                        else:
                            self.playback.strike(self.audio,self.idx-1,self.rows[self.idx-1])
                            self.sounding[key]=self.sound_ends[self.idx-1] if self.sound_ends else end
                            self.active[key]=end;self.play_hands[key]=part
                    self.info.setText(self.prompt());break
                continue
            if b>self.pos:
                self.playback.strike(self.audio,self.idx-1,self.rows[self.idx-1])
                self.sounding[n]=self.sound_ends[self.idx-1] if self.sound_ends else b
                self.active[n]=b;self.play_hands[n]=h
                if self.cfg['particles'] and len(self.stage.fx)<140:self.stage.fx.append((now,n,h))
        self.playback.advance(self.audio,self.pos)
        if self.kind=='accuracy':
            self.usage.pending['attempts']+=self.judge.advance(self.pos,self.cfg['tempo']/100)
        if self.pos>=self.end:
            if self.kind!='listen':self.usage.pending['completed']+=1
            if self.loop:self.seek(0);self.toggle()
            else:self.stop();self.pos=self.end;self.info.setText(self.trm('done'))
        self.show_chord();self.sync();self.stage.update()
    def eventFilter(self,obj,e):
        if e.type() not in (QEvent.KeyPress,QEvent.KeyRelease,QEvent.ShortcutOverride) or self.page!='studio' or (obj is self and e.type()!=QEvent.ShortcutOverride):
            return False
        if not isinstance(obj,QWidget) or obj.window() is not self or QApplication.activeModalWidget() or QApplication.activePopupWidget():
            return False
        if isinstance(obj,(QLineEdit,QTextEdit,QPlainTextEdit)) and not obj.isReadOnly():return False
        code=e.key()
        if code==Qt.Key_Space or (self.cfg['qwerty88'] and piano_key(e,self.cfg['keymap'])[1] is not None) or code in LEGACY_KEYS or -e.nativeScanCode() in self.keys_down:
            if e.type()==QEvent.ShortcutOverride:e.accept();return True
            if e.type()==QEvent.KeyPress:self.keyPressEvent(e)
            else:self.keyReleaseEvent(e)
            return True
        return False
    def keyPressEvent(self,e):
        if self.room_button is not None and self.chatbox.entry.hasFocus():return
        if self.room.me is not None and e.key() in (Qt.Key_Return,Qt.Key_Enter):
            if self.chatbox.mini:self.chatbox.collapse()
            self.chatbox.entry.setFocus();return
        if self.page=='studio':
            identity,n=piano_key(e,self.cfg['keymap'])
            if not self.cfg['qwerty88']:
                n=self.base+LEGACY_KEYS[e.key()] if e.key() in LEGACY_KEYS else None
            if e.key()==Qt.Key_Space and self.kind=='free':identity=Qt.Key_Space
            pending=self.pending_keys.pop(identity,None)
            if pending is not None:
                if e.isAutoRepeat() or pending[0]==e.timestamp():return
                self.finish_keyboard(identity)
            if e.isAutoRepeat() or identity in self.keys_down:return
            if identity==Qt.Key_Space and self.kind=='free':
                self.keys_down.add(identity)
                self.space_pedal(not self.space_active if self.cfg['toggle_space'] else True)
                return
            if n is not None:
                self.keys_down.add(identity)
                self.press(identity,n)
                if self.trace_keys:print('ZK DOWN',n,'held',len(self.keys_down-{Qt.Key_Space}),flush=True)
                return
        if e.isAutoRepeat():return
        if e.key()==Qt.Key_F11:
            if self.visual:self.show_visual()
            else:self.full()
            return
        if self.page!='studio':return super().keyPressEvent(e)
        if e.key()==Qt.Key_Escape:
            if self.visual:self.show_visual()
            elif self.rest:self.reveal()
            else:self.home()
        elif e.key()==Qt.Key_Space:
            if self.ear:self.replay()
            else:self.toggle()
        elif not self.cfg['qwerty88'] and e.key() in (Qt.Key_Left,Qt.Key_Right):
            self.base=max(12,min(108,self.base+(12 if e.key()==Qt.Key_Right else -12)))
            self.octave.setText(self.trm('oct')+'  '+str(self.base//12-1))
            if self.base<48 or self.base>72:self.stage.force_wide=True
            self.stage.update()
    def finish_keyboard(self,identity):
        self.keys_down.discard(identity)
        if identity==Qt.Key_Space:
            if not self.cfg['toggle_space']:self.space_pedal(False)
        else:
            if self.trace_keys:print('ZK UP',self.held.get(identity),'held',len(self.keys_down-{Qt.Key_Space}),flush=True)
            self.release(identity)
    def keyReleaseEvent(self,e):
        if e.isAutoRepeat():return
        identity=Qt.Key_Space if e.key()==Qt.Key_Space else piano_key(e,self.cfg['keymap'])[0]
        if identity not in self.keys_down:return
        if self.detect_repeat or not (sys.platform.startswith('linux') and e.nativeScanCode() and e.timestamp()):
            self.finish_keyboard(identity)
            return
        token=(e.timestamp(),identity)
        self.pending_keys[identity]=token
        def finish():
            if self.pending_keys.get(identity) is token:
                del self.pending_keys[identity]
                self.finish_keyboard(identity)
        QTimer.singleShot(5,Qt.PreciseTimer,finish)
    def changeEvent(self,e):
        if e.type()==QEvent.ActivationChange and not self.isActiveWindow() and getattr(self,'page','')=='studio':self.stop()
        super().changeEvent(e)
    def closeEvent(self,e):
        self.room.leave()
        if self.recording:self.toggle_take()
        self.pulse.stop();self.usage.flush()
        if self.usage.db:self.usage.db.close()
        self.timer.stop();self.stop();self.save()
        if self.win_input:self.win_input.close()
        if self.fd is not None:self.notifier.setEnabled(False);os.close(self.fd)
        if self.audio:self.audio.close();self.audio=None
        e.accept()

if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--version']:
        print('ZedyKeys '+VERSION)
        sys.exit(0)
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app=QApplication(sys.argv);app.setApplicationName('ZedyKeys');app.setApplicationVersion(VERSION);app.setStyle('Fusion')
    if WINDOWS or BUNDLED:
        for path in (WIN_DIR/'fonts').glob('*.ttf'):
            QFontDatabase.addApplicationFont(str(path))
    if len(sys.argv)==3 and sys.argv[1]=='--render-mp4':
        render_movie(Path(sys.argv[2]),decode)
        sys.exit(0)
    if sys.argv[1:]==['--check-online']:
        from online import check_connection
        sys.exit(check_connection(app))
    if sys.argv[1:]==['--self-test']:
        import tempfile
        from PyQt5.QtWebEngineWidgets import QWebEngineView
        assert (ROOT/'rtc.js').is_file()
        with tempfile.TemporaryDirectory() as work:
            FILE=Path(work)/'settings.json'
            piano=Piano(True)
            piano.show()
            piano.select(0)
            app.processEvents()
            ok=bool(piano.audio and piano.rows and not piano.grab().isNull())
            piano.close()
            sys.exit(0 if ok else 1)
    piano=Piano();piano.show()
    if len(sys.argv)>1 and Path(sys.argv[1]).is_file():piano.open_file(sys.argv[1])
    sys.exit(app.exec_())
