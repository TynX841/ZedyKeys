import hmac,hashlib,os,sys
from pathlib import Path
from PyQt5.QtCore import QSaveFile,QIODevice
import ipaddress
import secrets
import time
from PyQt5.QtCore import QObject,QTimer,pyqtSignal
from PyQt5.QtNetwork import QTcpServer,QTcpSocket,QUdpSocket,QHostAddress,QNetworkProxy,QNetworkInterface

PORT=47861
MAGIC=b'ZK19'
COLORS=('#48ecd1','#ff7779','#74b5ff','#fac956','#ba93ff','#ff89cb','#a1e568','#ff995c')
TAKEN=10
CHAT=11
SIZE=65

def identity(name,color):
    name=name.strip()
    if not name or len(name)>16 or not name.isprintable() or color not in range(len(COLORS)):
        raise ValueError()
    return bytes([color])+name.encode('utf8').ljust(SIZE-1,b'\0')

def unpack(data):
    color=data[0];name=data[1:].rstrip(b'\0').decode('utf8')
    if identity(name,color)!=data:raise ValueError()
    return name,color

LIMIT=4
ON,OFF,PEDAL,CLEAR,JOIN,LEFT,PING,WELCOME,KICK=range(1,10)

def private(addr):
    try:
        ip=ipaddress.IPv4Address(addr)
        return any(ip in n for n in NETWORKS)
    except ValueError:return False

NETWORKS=tuple(ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','100.64.0.0/10','127.0.0.0/8','169.254.0.0/16'))

def addresses():
    return [a.toString() for a in QNetworkInterface.allAddresses() if private(a.toString()) and not a.isLoopback()]

def direct(sock):
    sock.setProxy(QNetworkProxy(QNetworkProxy.NoProxy))
    return sock

def proof(code,nonce):
    return hmac.digest(code.encode('ascii'),MAGIC+nonce,'sha256')

def valid(action,n,v):
    return ((action==ON and 21<=n<=108 and 1<=v<=127) or
            (action==OFF and 21<=n<=108 and v==0) or
            (action==PEDAL and n==0 and v in (0,127)) or
            (action in (CLEAR,PING) and n==v==0))

class Lobby(QObject):
    changed=pyqtSignal()
    chat=pyqtSignal(int,str)
    received=pyqtSignal(int,int,int,int)
    def __init__(self,parent=None,port=PORT):
        super().__init__(parent)
        self.port=port
        self.rtc=None
        self.local=None
        self.allow_local=True
        self.server=self.udp=self.client=None
        self.peers={}
        self.players=set()
        self.me=None
        self.detail=self.code=self.message=''
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.pulse)
        self.probes=0
        self.attempts={}
        self.notes={}
        self.profiles={}
        self.taken=0
    def prepare(self,name,color):
        self.leave()
        try:self.profile=identity(name,color)
        except ValueError:
            self.leave('badprofile');return False
        return True
    def local_profile(self):return unpack(self.profile)
    def local_path(self):
        if not self.allow_local or sys.platform!='linux':return None
        folder=Path(os.environ.get('XDG_RUNTIME_DIR') or Path.home()/'.cache')/'zedykeys'
        try:
            folder.mkdir(mode=0o700,parents=True,exist_ok=True)
            st=folder.stat()
            if folder.is_symlink() or st.st_uid!=os.getuid() or st.st_mode&0o077:return None
            return str(folder/('room-'+hashlib.sha256(('local:'+self.code).encode()).hexdigest()[:24]))
        except OSError:return None
    def close_local(self):
        if not self.local:return
        try:
            if self.marker.read_text()==self.endpoint:self.marker.unlink()
        except (OSError,ValueError):pass
        self.local.close();self.local.deleteLater();self.local=None
    def listen_local(self):
        self.close_local()
        path=self.local_path()
        if not path:return
        listener=direct(QTcpServer(self))
        if not listener.listen(QHostAddress.LocalHost,0):
            listener.deleteLater();return
        self.local=listener
        self.marker=Path(path)
        self.endpoint=str(listener.serverPort())+' '+secrets.token_hex(16)
        f=QSaveFile(path)
        if not f.open(QIODevice.WriteOnly) or f.write(self.endpoint.encode())!=len(self.endpoint) or not f.commit():
            self.close_local();return
        listener.newConnection.connect(self.accept_local)
    def accept_local(self):
        while self.local and self.local.hasPendingConnections():
            s=self.local.nextPendingConnection()
            if not s.peerAddress().isLoopback() or self.me!=0 or len(self.peers)>=12 or self.attempts.get('local',0)>=8:
                s.abort();s.deleteLater();continue
            s.setParent(self)
            self.track(s);s.local_endpoint=self.endpoint
            s.setSocketOption(QTcpSocket.LowDelayOption,1)
            self.challenge(s)
    def same_device(self):
        path=self.local_path()
        if not path:return False
        try:
            endpoint=Path(path).read_text()
            port,token=endpoint.split()
            port=int(port)
            if not 1024<=port<=65535 or len(bytes.fromhex(token))!=16:return False
        except (OSError,ValueError):return False
        s=direct(QTcpSocket(self))
        s.connectToHost(QHostAddress(QHostAddress.LocalHost),port)
        if not s.waitForConnected(100):
            s.abort();s.deleteLater();return False
        s.local_endpoint=endpoint
        self.client=s;self.track(s)
        if sys.stdout:print('ZedyKeys: local guest on this device (127.0.0.1)',flush=True)
        return True
    def internet(self,name,color,code=None):
        from online import Online
        if not self.prepare(name,color):return
        hosting=code is None
        if not hosting and (len(code)!=6 or not code.isascii() or not code.isdigit()):
            self.leave('netfail');return
        self.code=f'{secrets.randbelow(1000000):06d}' if hosting else code
        self.message='searching'
        if not hosting and self.same_device():
            self.started=time.monotonic();self.timer.start(1000);self.changed.emit();return
        self.rtc=Online(self,hosting)
        if hosting:self.server=self.rtc
        self.started=time.monotonic();self.timer.start(1000)
        self.changed.emit()
        try:self.rtc.launch()
        except (ImportError,RuntimeError,OSError):
            self.detail='WEBENGINE'
            self.leave('webfail')
    def host(self,name,color):
        if not self.prepare(name,color):return
        self.server=direct(QTcpServer(self))
        self.server.setMaxPendingConnections(12)
        if not self.server.listen(QHostAddress.AnyIPv4,self.port):
            self.leave('netfail');return
        self.port=self.server.serverPort()
        self.server.newConnection.connect(self.accept)
        self.me=0;self.players={0};self.profiles[0]=unpack(self.profile)
        self.code=f'{secrets.randbelow(1000000):06d}'
        self.udp=direct(QUdpSocket(self))
        if self.udp.bind(QHostAddress.AnyIPv4,self.port):
            self.udp.readyRead.connect(self.discovery)
        else:self.message='manualip'
        self.timer.start(2000);self.changed.emit()
    def join(self,code,address='',*,name,color):
        if not self.prepare(name,color):return
        if len(code)!=6 or not code.isascii() or not code.isdigit() or (address and not private(address)):
            self.leave('netfail');return
        self.code=code;self.message='searching'
        self.started=time.monotonic();self.timer.start(1000)
        if address:self.connect_to(address)
        else:
            self.udp=direct(QUdpSocket(self))
            if not self.udp.bind(QHostAddress.AnyIPv4,0):
                self.leave('netfail');return
            self.nonce=secrets.token_bytes(16)
            self.udp.readyRead.connect(self.discovery)
            self.query()
        self.changed.emit()
    def query(self):
        for addr in (QHostAddress.Broadcast,QHostAddress.LocalHost):
            self.udp.writeDatagram(MAGIC+self.nonce,QHostAddress(addr),self.port)
    def discovery(self):
        sock=self.udp
        if not sock or self.sender()!=sock:return
        while sock.hasPendingDatagrams():
            data,addr,port=sock.readDatagram(64)
            if not private(addr.toString()):continue
            if self.server:
                if self.probes<64 and len(data)==20 and data.startswith(MAGIC):
                    self.probes+=1
                    sock.writeDatagram(proof(self.code,data[4:]),addr,port)
            elif not self.client and port==self.port and hmac.compare_digest(data,proof(self.code,self.nonce)):
                self.connect_to(addr.toString());return
    def track(self,s):
        s.setReadBufferSize(8192)
        s.last=time.monotonic();s.count=0;s.pid=None
        s.chat_times=[]
        self.peers[s]=None
        s.readyRead.connect(self.read)
        s.disconnected.connect(self.disconnected)
        s.errorOccurred.connect(self.disconnected)
    def connect_to(self,address):
        self.client=direct(QTcpSocket(self))
        self.track(self.client)
        self.client.connectToHost(QHostAddress(address),self.port)
    def accept(self):
        while self.server and self.server.hasPendingConnections():
            s=self.server.nextPendingConnection()
            addr=s.peerAddress().toString()
            if not private(addr) or len(self.peers)>=12 or self.attempts.get(addr,0)>=8:
                s.abort();s.deleteLater();continue
            self.track(s)
            s.setSocketOption(QTcpSocket.LowDelayOption,1)
            self.challenge(s)
    def challenge(self,s):
        s.nonce=secrets.token_bytes(16)
        s.write(MAGIC+s.nonce)
    def read(self):
        s=self.sender()
        if s not in self.peers:return
        if s.pid is None:
            if self.server:
                if s.bytesAvailable()<32+SIZE:return
                if not hmac.compare_digest(bytes(s.read(32)),proof(self.code+getattr(s,'local_endpoint',''),s.nonce)) or len(self.players)>=LIMIT:
                    addr='local' if hasattr(s,'local_endpoint') else 'internet' if self.rtc else s.peerAddress().toString()
                    self.attempts[addr]=self.attempts.get(addr,0)+1
                    self.drop(s);return
                try:profile=unpack(bytes(s.read(SIZE)))
                except ValueError:self.drop(s);return
                mask=sum(1<<c for _,c in self.profiles.values())
                if mask & (1<<profile[1]):
                    del self.peers[s]
                    s.write(bytes([0,TAKEN,mask,0]));s.flush()
                    s.disconnected.connect(s.deleteLater)
                    s.disconnectFromHost();return
                s.pid=min(set(range(LIMIT))-self.players)
                self.players.add(s.pid);self.profiles[s.pid]=profile
                s.write(bytes([s.pid,WELCOME,0,0]))
                for pid in sorted(self.players):
                    if pid!=s.pid:s.write(bytes([pid,JOIN,0,0])+identity(*self.profiles[pid]))
                for pid,(keys,pedal) in self.notes.items():
                    if pedal:s.write(bytes([pid,PEDAL,0,127]))
                    for key,v in keys.items():s.write(bytes([pid,ON,key,v]))
                self.broadcast(bytes([s.pid,JOIN,0,0])+identity(*profile),s)
                self.changed.emit()
            else:
                if s.bytesAvailable()<20:return
                data=bytes(s.read(20))
                if not data.startswith(MAGIC):self.leave('netfail');return
                s.pid=-1
                if isinstance(s,QTcpSocket):s.setSocketOption(QTcpSocket.LowDelayOption,1)
                s.write(proof(self.code+getattr(s,'local_endpoint',''),data[4:])+self.profile)
        while s in self.peers and s.bytesAvailable()>=4:
            _,kind,hi,lo=bytes(s.peek(4))
            length=hi*256+lo
            if kind==CHAT:
                if not 0<length<=960:self.drop(s);return
                if s.bytesAvailable()<4+length:return
            if not self.server and kind==JOIN and s.bytesAvailable()<4+SIZE:return
            pid,action,n,v=bytes(s.read(4))
            s.count+=1
            if s.count>4000 or pid>=LIMIT:self.drop(s);return
            s.last=time.monotonic()
            if action==CHAT:
                if pid not in self.profiles or pid==self.me or (self.server and pid!=s.pid):
                    self.drop(s);return
                body=bytes(s.read(length))
                try:text=body.decode('utf8')
                except ValueError:self.drop(s);return
                if not self.valid_text(text):continue
                if self.server:
                    s.chat_times=[x for x in s.chat_times if s.last-x<3]
                    if len(s.chat_times)>=8:continue
                    s.chat_times.append(s.last)
                    self.broadcast(bytes([pid,CHAT,n,v])+body,s)
                self.chat.emit(pid,text)
                continue
            if self.server:
                if pid!=s.pid or not valid(action,n,v):self.drop(s);return
                if action==PING:continue
                self.remember(pid,action,n,v)
                self.broadcast(bytes([pid,action,n,v]),s)
            elif action==TAKEN and self.me is None:
                self.leave('colortaken',n);return
            elif action==WELCOME and self.me is None and pid:
                self.me=pid;self.players={pid};self.profiles[pid]=unpack(self.profile);self.message=''
                self.timer.start(2000);self.changed.emit();continue
            elif action==KICK:
                self.leave('kicked');return
            elif action in (JOIN,LEFT) and pid!=self.me:
                if action==JOIN:
                    try:profile=unpack(bytes(s.read(SIZE)))
                    except ValueError:self.leave('netfail');return
                    if pid in self.players or any(c==profile[1] for _,c in self.profiles.values()):
                        self.leave('netfail');return
                    self.profiles[pid]=profile;self.players.add(pid)
                else:
                    self.players.discard(pid);self.profiles.pop(pid,None)
                    self.received.emit(pid,CLEAR,0,0)
                self.changed.emit();continue
            elif not valid(action,n,v) or pid not in self.players or pid==self.me:
                self.leave('netfail');return
            if action!=PING:self.received.emit(pid,action,n,v)
    def remember(self,pid,action,n,v):
        keys,_=self.notes.setdefault(pid,({},False))
        if action==ON:keys[n]=v
        elif action==OFF:keys.pop(n,None)
        elif action==PEDAL:self.notes[pid]=(keys,bool(v))
        elif action==CLEAR:self.notes.pop(pid,None)
    @staticmethod
    def valid_text(text):
        return 0<len(text)<=240 and bool(text.strip()) and all(c.isprintable() or c in '\u200d\u200c' for c in text)
    def say(self,text):
        text=text.strip()
        if self.me is None or not self.valid_text(text):return False
        body=text.encode('utf8')
        self.broadcast(bytes([self.me,CHAT])+len(body).to_bytes(2,'big')+body)
        if self.me is None:return False
        self.chat.emit(self.me,text)
        return True
    def send(self,action,n=0,v=0):
        if self.me is None:return
        if self.server:self.remember(self.me,action,n,v)
        self.broadcast(bytes([self.me,action,n,v]))
    def broadcast(self,data,exclude=None):
        for s in list(self.peers):
            if s is exclude or s.pid is None:continue
            if s.bytesToWrite()>8192 or s.write(data)<0:self.drop(s)
    def pulse(self):
        now=time.monotonic()
        if self.me is None:
            if now-self.started>(30 if self.rtc else 5):
                if self.rtc:self.detail='JOIN_TIMEOUT'
                self.leave('webfail' if self.rtc else 'netfail')
            elif self.udp and not self.client:self.query()
            return
        self.probes=0;self.attempts.clear()
        for s in list(self.peers):
            if now-s.last>(8 if s.pid is not None else 3):self.drop(s)
            else:s.count=0
        self.send(PING)
    def disconnected(self,*args):
        self.drop(self.sender())
    def drop(self,s,kick=False):
        if s not in self.peers:return
        if self.client is s:
            self.leave('netfail');return
        del self.peers[s]
        if kick:
            s.write(bytes([s.pid,KICK,0,0]));s.flush()
            s.disconnectFromHost()
        else:s.abort()
        s.deleteLater()
        if s.pid is not None:
            self.players.discard(s.pid);self.profiles.pop(s.pid,None);self.notes.pop(s.pid,None)
            self.received.emit(s.pid,CLEAR,0,0)
            self.broadcast(bytes([s.pid,LEFT,0,0]))
            self.changed.emit()
    def kick(self,pid):
        if not self.server or not pid:return
        for s in list(self.peers):
            if s.pid==pid:
                old=self.code
                while self.code==old:self.code=f'{secrets.randbelow(1000000):06d}'
                if self.rtc:
                    self.listen_local()
                    self.rtc.tries=0
                    self.rtc.register()
                self.drop(s,True);return
    def leave(self,message='',taken=0):
        self.timer.stop()
        rtc,self.rtc=self.rtc,None
        self.close_local()
        for obj in (None if rtc else self.server,self.udp):
            if obj:obj.close();obj.deleteLater()
        self.local=self.server=self.udp=self.client=None
        for s in list(self.peers):
            del self.peers[s];s.abort();s.deleteLater()
        if rtc:rtc.close()
        for pid in self.players:
            if pid!=self.me:self.received.emit(pid,CLEAR,0,0)
        self.profiles.clear();self.taken=taken;self.notes.clear();self.players.clear();self.attempts.clear()
        self.me=None;self.code='';self.message=message
        if message!='webfail':self.detail=''
        self.changed.emit()
