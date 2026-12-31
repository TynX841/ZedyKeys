import base64,hashlib,json,re,secrets,sys
from PyQt5.QtCore import QObject,pyqtSignal,QTimer,QUrl
from engine import ROOT

class Channel(QObject):
    readyRead=pyqtSignal()
    disconnected=pyqtSignal()
    errorOccurred=pyqtSignal(int)
    def __init__(self,rtc,key):
        super().__init__(rtc)
        self.rtc=rtc
        self.key=key
        self.data=bytearray()
    def setReadBufferSize(self,size):self.limit=size
    def bytesAvailable(self):return len(self.data)
    def peek(self,n):return self.data[:n]
    def read(self,n):
        data=self.data[:n]
        del self.data[:n]
        return data
    def bytesToWrite(self):return 0
    def write(self,data):
        if self.key not in self.rtc.channels:return -1
        self.rtc.call('zkSend',self.key,base64.b64encode(data).decode())
        return len(data)
    def flush(self):return True
    def abort(self):
        if self.rtc.channels.pop(self.key,None):self.rtc.call('zkClose',self.key)
    disconnectFromHost=abort

class Online(QObject):
    def __init__(self,lobby,hosting):
        super().__init__(lobby)
        self.lobby=lobby
        self.hosting=hosting
        self.channels={}
        self.page=None
        self.tries=0
        self.backoff=0
        self.heartbeat=QTimer(self)
        self.heartbeat.timeout.connect(lambda:self.call('zkHeartbeat'))
        self.deadline=QTimer(self)
        self.deadline.setSingleShot(True)
        self.deadline.timeout.connect(lambda:self.call('zkTimeout'))
        self.retry=QTimer(self)
        self.retry.setSingleShot(True)
        self.retry.timeout.connect(self.register)
    def launch(self):
        from PyQt5.QtWebEngineWidgets import QWebEnginePage,QWebEngineProfile
        class Page(QWebEnginePage):
            packet=pyqtSignal(str)
            def javaScriptConsoleMessage(self,level,message,line,source):
                if message.startswith('ZK19:') and len(message)<13000:self.packet.emit(message[5:])
        self.profile=QWebEngineProfile(self)
        self.page=Page(self.profile,self)
        self.page.packet.connect(self.receive)
        self.page.renderProcessTerminated.connect(lambda *_:self.receive('["fail","RENDERER"]'))
        self.page.loadFinished.connect(self.loaded)
        self.page.setHtml('<!doctype html><meta charset="utf-8"><title>ZedyKeys</title>',QUrl('https://zedykeys.invalid/'))
    def loaded(self,ok):
        if not self.page:return
        if not ok:self.receive('["fail","PAGE"]');return
        self.page.runJavaScript((ROOT/'rtc.js').read_text(encoding='utf-8'))
        self.register()
    def call(self,fn,*args):
        if self.page:self.page.runJavaScript(fn+'(...'+json.dumps(args)+')')
    def register(self):
        if self.lobby.rtc is not self:return
        self.retry.stop()
        self.deadline.start(15000)
        self.heartbeat.start(4500)
        self.tries+=1
        key=hashlib.sha256(('zk19:'+self.lobby.code).encode()).hexdigest()[:32]
        self.call('zkStart',self.hosting,'zk19h'+key)
    def receive(self,line):
        r=self.lobby
        if r.rtc is not self:return
        try:op,*args=json.loads(line)
        except (ValueError,TypeError):return
        if op in ('lost','fail','collision'):
            self.deadline.stop();self.heartbeat.stop()
            reason=args[0] if args and isinstance(args[0],str) and re.fullmatch('[A-Z0-9_-]{1,28}',args[0]) else op.upper()
            r.detail=reason
            if sys.stderr:print('ZedyKeys WebRTC', 'host' if self.hosting else 'guest',reason,file=sys.stderr,flush=True)
            if op=='collision' and self.hosting and r.me is None and self.tries<5:
                r.code=f'{secrets.randbelow(1000000):06d}'
                self.register();return
            if sys.stderr and len(args)>2 and isinstance(args[2],str) and args[2]:
                text=''.join(c for c in args[2][:123] if c.isprintable())
                text=re.sub(r'(?:[a-zA-Z0-9_-]{20,}|[0-9]{6,}|https?://\S+|wss?://\S+)','[…] ',text)
                print('WebSocket close reason:',text, file=sys.stderr,flush=True)
            if self.hosting and r.me==0 and op in ('lost','collision'):
                can_retry=op=='collision' or len(args)<2 or args[1] is True
                if can_retry and self.backoff<6:
                    self.retry.start(1000*min(30,2**self.backoff))
                    self.backoff+=1
                    r.message='reconnecting'
                else:r.message='offlinehost'
                r.changed.emit();return
            r.leave('webfail');return
        if op=='ready':
            self.deadline.stop();self.retry.stop()
            self.backoff=0;self.tries=0;r.detail=''
            if self.hosting:
                if r.me is None:r.me=0;r.listen_local()
                r.players.add(0);r.profiles[0]=r.local_profile()
                r.message='';r.timer.start(2000);r.changed.emit()
            return
        if op=='stage':
            if args and args[0] in ('OFFER_SENT','OFFER_RECEIVED','ANSWER_SENT','ANSWER_RECEIVED','ICE_CONNECTED'):
                if sys.stderr:print('ZedyKeys WebRTC','host' if self.hosting else 'guest',args[0],file=sys.stderr,flush=True)
            return
        if not args or not isinstance(args[0],str) or not re.fullmatch('dc_[a-f0-9]{32}',args[0]):return
        key=args[0]
        if op=='peer':
            if key in self.channels or len(self.channels)>=6 or (not self.hosting and r.client):
                self.call('zkClose',key);return
            s=self.channels[key]=Channel(self,key)
            r.track(s)
            if self.hosting:r.challenge(s)
            else:r.client=s
            return
        s=self.channels.get(key)
        if not s:return
        if op=='closed':
            self.channels.pop(key,None)
            s.disconnected.emit()
        elif op=='bytes' and len(args)==2:
            try:chunk=base64.b64decode(args[1],validate=True)
            except (TypeError,ValueError):r.drop(s);return
            if len(s.data)+len(chunk)>s.limit:r.drop(s);return
            s.data.extend(chunk);s.readyRead.emit()
    def close(self):
        self.heartbeat.stop();self.retry.stop();self.deadline.stop()
        if self.page:
            self.page.deleteLater()
            self.page=None
        self.channels.clear()
        self.deleteLater()

def check_connection(app):
    from lobby import Lobby,ON,OFF
    a,b=Lobby(),Lobby()
    a.allow_local=b.allow_local=False
    app.setQuitOnLastWindowClosed(False)
    sent=joining=False
    def status():
        nonlocal sent,joining
        if a.message=='offlinehost':
            print('FAIL: signaling closed by server',a.detail,flush=True)
            app.exit(1)
        elif a.message in ('webfail','netfail') or b.message in ('webfail','netfail'):
            print('FAIL: WebRTC connection',a.detail,b.detail,flush=True)
            app.exit(1)
        elif a.me==0 and not joining:
            joining=True
            print('PeerJS Cloud: host ready',flush=True)
            b.internet('TestGuest',1,a.code)
        elif b.me==1 and 0 in b.players and not sent:
            sent=True
            print('WebRTC: both peers connected',flush=True)
            b.send(ON,60,90);b.send(OFF,60)
    def note(pid,action,n,v):
        if (pid,action,n,v)==(1,OFF,60,0):a.say('zk19-check')
    def chat(pid,message):
        if pid==0 and message=='zk19-check':
            print('PASS: WebRTC MIDI + chat',flush=True)
            app.exit(0)
    a.changed.connect(status);b.changed.connect(status)
    a.received.connect(note);b.chat.connect(chat)
    def timeout():
        print('FAIL: WebRTC timeout',flush=True)
        app.exit(1)
    QTimer.singleShot(50000,timeout)
    QTimer.singleShot(0,lambda:a.internet('TestHost',0))
    code=app.exec_()
    a.changed.disconnect(status);b.changed.disconnect(status)
    b.leave();a.leave()
    from PyQt5.QtCore import QEvent
    app.sendPostedEvents(None,QEvent.DeferredDelete)
    return code
