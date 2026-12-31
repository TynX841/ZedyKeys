from functools import lru_cache
from features import chord
from keylayout import LAYOUTS
from engine import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
GOLD='#dab477';MILK='#f5ecd9';INK='#0c0d0f';RED='#b32739'
def alpha(c,a):
    c=QColor(c);c.setAlpha(int(a));return c
def ink(c):return '#101014' if QColor(c).lightness()>145 else '#fff8ec'
def pen(c,w=1):return QPen(QColor(c),w)
def text(p,box,s,size,c,serif=False):
    f=QFont('DejaVu Serif' if serif else 'DejaVu Sans');f.setPixelSize(int(size));p.setFont(f)
    p.setPen(QColor(c));p.drawText(box,Qt.AlignCenter,s)
@lru_cache(maxsize=8)
def spark_shape(r):
    return QPolygonF([QPointF(dx*r,dy*r) for dx,dy in [(0,-1.4),(.18,-.2),(1,0),(.18,.2),(0,1.4),(-.18,.2),(-1,0),(-.18,-.2)]])
def spark(p,x,y,r,col):
    p.setPen(Qt.NoPen);p.setBrush(col)
    p.drawPolygon(spark_shape(r).translated(x,y))
def stars(p,w,h):
    r=random.Random(44)
    for i in range(160):
        x=r.random()*w;y=r.random()*h
        if i%27==0:spark(p,x,y,3+i%5,QColor(GOLD))
        else:p.fillRect(QRectF(x,y,1.5,1.5),alpha(MILK,r.randint(35,145)))
class Harp(QWidget):
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(p.Antialiasing);w=self.width();h=self.height()
        stars(p,w,h)
        p.translate(w/2,h/2);k=min(w/505,h/575);p.scale(k,k);p.rotate(10);p.translate(-210,-260)
        rim=QPainterPath();rim.moveTo(20,471);rim.lineTo(20,121);rim.cubicTo(20,-25,234,-24,255,140);rim.cubicTo(273,293,405,201,405,360);rim.lineTo(405,471);rim.closeSubpath()
        p.setBrush(QColor('#161617'));p.setPen(pen('#030405',28));p.drawPath(rim)
        p.setPen(pen(GOLD,2));p.drawPath(rim);p.save();p.setClipPath(rim)
        for i in range(97):
            x=29+i*3.84;p.setPen(pen(alpha(GOLD,80+i%3*35),.9));p.drawLine(QPointF(x,-5),QPointF(x,465))
        p.setBrush(Qt.NoBrush)
        for dx in (0,10,20):
            p.translate(0,6);p.setPen(pen('#110f0d',5));p.drawPath(rim);p.setPen(pen(GOLD,1));p.drawPath(rim)
        p.restore()
        for x,y,z in [(36,86,99),(147,35,194),(243,177,279),(363,288,387)]:
            p.setPen(pen('#211c14',11));p.drawLine(x,y,z,450);p.setPen(pen(GOLD,1.5));p.drawLine(x,y,z,450)
        p.save();p.setClipPath(rim)
        for i in range(32):
            x=40+11*i;y=214+4.4*i
            p.setPen(pen('#0e0e0f',6));p.drawLine(QPointF(26,y-52),QPointF(x,y))
            p.setPen(pen('#be955c',1));p.drawLine(QPointF(26,y-52),QPointF(x,y))
            p.setBrush(QColor(GOLD));p.drawEllipse(QPointF(x,y),2.6,2.6)
        p.restore()
        p.fillRect(20,414,385,40,QColor(INK));p.fillRect(20,452,385,6,QColor(RED))
        text(p,QRectF(20,414,385,38),'Z   E   D   Y      K   E   Y   S',14,GOLD,True)
        for i in range(35):p.fillRect(20+i*11,459,10,55,QColor(MILK))
        for i in range(35):
            if i%7 in (1,2,4,5,6):p.fillRect(16+i*11,459,7,33,QColor(INK))
        p.end()

def geometry(width,height,wide,pct):
    unit=width/(52 if wide else 22);keys={};i=0
    base=height-int(height*pct/100)
    for n in (range(21,109) if wide else range(48,85)):
        b=black(n);keys[n]=QRectF((i-(.32 if b else 0))*unit,base,unit*(.64 if b else 1),(height-base)*(.62 if b else 1))
        if not b:i+=1
    return base,keys

def bar_bounds(keys):
    
    cols=sorted((r.center().x(),n) for n,r in keys.items())
    bounds={}
    for i,(x,n) in enumerate(cols):
        dx=min(x-cols[i-1][0] if i else 1e5,cols[i+1][0]-x if i+1<len(cols) else 1e5)
        bounds[n]=(x,max(1,min(keys[n].width(),dx)-1.4))
    return bounds

def bars(rows,keys,base,pos,pps,labels=True,bounds=None):
    if bounds is None:bounds=bar_bounds(keys)
    lanes={}
    for ev in rows:
        if len(ev)>4 and isinstance(ev[4],str):lanes.setdefault(ev[2],set()).add(ev[4])
    last={}
    for event in reversed(rows):
        a,b,n,v=event[:4]
        if n not in bounds:continue
        y=base-(a-pos)*pps
        
        tag=event[4] if len(event)>4 else UNKNOWN
        lane=(n,tag) if n in lanes else n
        ceiling=last.get(lane,-100)
        gap=min(2.2,max(0,(y-ceiling)*.19))
        start=max(0,min(base-(b-pos)*pps,y-(13 if labels else 1)),ceiling+gap)
        last[lane]=y
        y=min(base,y)
        if y-start<.65:continue
        x,w=bounds[n]
        if n in lanes and isinstance(tag,str) and len(lanes[n])>1:
            w/=len(lanes[n])
            x+=w*(sorted(lanes[n]).index(tag)-(len(lanes[n])-1)/2)
        yield n,tag,QRectF(x-w/2,start,w,y-start)

@lru_cache(maxsize=12)
def glyph(n):
    font=QFont('DejaVu Sans');font.setBold(True);font.setPixelSize(36)
    path=QPainterPath();path.addText(0,0,font,NAMES[n]);return path,path.boundingRect()

def caption(p,n,r,color):
    path,b=glyph(n%12)
    width=min(r.width()*.88,16 if black(n) else 9)
    height=min(10,r.height()*.82)
    p.save();p.setClipRect(r);p.translate(r.center().x(),r.bottom()-min(r.height()/2,7))
    p.scale(min(width/b.width(),height/b.height()),height/b.height())
    p.translate(-b.center());p.fillPath(path,QColor(ink(color)));p.restore()

class Stage(QWidget):
    def __init__(self,app,preview=False):
        super().__init__();self.a=app;self.preview=preview;self.setLayoutDirection(Qt.LeftToRight)
        self.setAttribute(Qt.WA_OpaquePaintEvent);self.setMouseTracking(True);self.cache=None;self.keys={};self.fx=[]
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.setMinimumSize(220,160)
    def mouseMoveEvent(self,e):
        if not self.preview:self.a.reveal()
    def mousePressEvent(self,e):
        if self.preview:return
        self.a.reveal()
        for n,r in sorted(self.keys.items(),key=lambda x:not black(x[0])):
            if r.contains(e.pos()):self.a.press('mouse',n);break
    def mouseReleaseEvent(self,e):
        if not self.preview:self.a.release('mouse')
    def paintEvent(self,e):
        a=self.a;t=a.cfg
        if getattr(a,"video_clock",False) and t.get("qwerty88"):t=dict(t,qwerty88=False)
        if a.visual:t=dict(t,particles=t['particles'] or 1,glow=max(t['glow'],38),stars=True)
        w=self.width();h=self.height()
        wide=not self.preview and (t.get('qwerty88') or t['keys']==88 or getattr(self,'force_wide',False))
        layout=(w,h,wide,t['height'])
        if getattr(self,'layout_token',None)!=layout:
            self.layout_token=layout;self.layout_geometry=geometry(*layout)
            self.bounds=bar_bounds(self.layout_geometry[1])
            self.ordered=sorted(self.layout_geometry[1].items(),key=lambda x:black(x[0]))
            self.key_boxes={n:r.toAlignedRect().adjusted(-3,0,3,0) for n,r in self.ordered}
        base,keys=self.layout_geometry;self.keys=keys
        p=QPainter(self);p.setRenderHint(p.Antialiasing)
        token=(w,h,wide,base,t['stars'],t['bg'],a.image.cacheKey())
        if self.cache!=token:
            self.cache=token;self.sky=QPixmap(w,base);self.sky.fill(QColor(t['bg']))
            q=QPainter(self.sky);q.setRenderHint(q.Antialiasing)
            if not a.image.isNull():
                pic=a.image.scaled(w,base,Qt.KeepAspectRatioByExpanding,Qt.SmoothTransformation)
                q.setOpacity(.67);q.drawImage((w-pic.width())//2,(base-pic.height())//2,pic);q.setOpacity(1)
            if t['stars']:stars(q,w,base)
            for n,r in keys.items():
                if not black(n):q.fillRect(QRectF(r.x(),0,1,base),alpha(MILK,28 if n%12==0 else 8))
            q.end()
        p.drawPixmap(0,0,self.sky)
        pos=a.pos;pps=t['speed']*base/400
        if self.preview:
            pos=time.monotonic()%4
            rows=[(i*.36,.54+i*.36,[55,64,58,67,62,70,53][i%7],90,1+i%3) for i in range(40)]
        elif a.kind=='free':
            now=time.monotonic();pos=0
            rows=sorted([(max(0,now-end),now-start,n,v,c) for start,end,n,v,c in a.trails]+[(0,now-start,n,v,c) for start,n,v,c in a.strikes.values()],key=lambda row:row[0])
        else:
            lo=bisect.bisect_right(a.ends,pos);hi=bisect.bisect_right(a.times,pos+base/pps)
            rows=a.rows[lo:hi]
            if a.hand and a.kind=="listen":rows=[ev for ev in rows if a.mine(ev[4])]
        for n,hand,r in bars(rows,keys,base,pos,pps,t['labels'],self.bounds):
            if not self.preview and a.timed and not a.mine(hand):
                if a.kind=='listen':continue
                p.setOpacity(.38)
            else:p.setOpacity(1)
            col=hand if isinstance(hand,str) else t[HAND_KEYS[hand]];p.setPen(Qt.NoPen)
            rad=min((0,3,20)[t['shape']],r.width()/2,r.height()/2)
            if t['glow']:
                for d in (3,7):
                    p.setBrush(alpha(col,t['glow']*(.34 if d==3 else .13)))
                    p.drawRoundedRect(r.adjusted(-d,-d,d,d),rad+d,rad+d)
            p.setBrush(QColor(col));p.drawRoundedRect(r,rad,rad)
            if t['labels']:caption(p,n,r,col)
        p.setOpacity(1)
        now=a.pos if getattr(a,"video_clock",False) else time.monotonic()
        if self.preview and t['particles'] and int(now*3)!=getattr(self,'last',0):
            self.last=int(now*3);self.fx.append((now,55 if self.last%2 else 67,1+self.last%3))
        self.fx=[(s,n,hnd) for s,n,hnd in self.fx if now-s<.48]
        if t['particles']:
            for s,n,hnd in self.fx:
                if n not in keys:continue
                f=(now-s)/.48;c=alpha(hnd if isinstance(hnd,str) else t[HAND_KEYS[hnd]],205*(1-f))
                center=keys[n].center().x()
                p.setPen(Qt.NoPen);p.setBrush(c)
                for i in range(-3,4):
                    x=center+i*f*9;y=base-4-f*(48+17*(i%3))
                    if t['particles']==1:p.drawPolygon(spark_shape(3).translated(x,y))
                    else:p.fillRect(QRectF(x,y,2,5),c)
        p.fillRect(0,base-5,w,5,QColor(RED));p.fillRect(0,base-6,w,1,QColor(t['accent']))
        lit=set(a.held.values())|set(a.active)|a.wait
        if a.ear and a.answer is not None:lit.add(a.target)
        colors={n:t[HAND_KEYS[a.key_hand(n)]] for n in lit if n in keys}
        if not self.preview and a.kind=='free' and a.room.me is not None:
            groups={}
            for key,n in a.held.items():
                c=a.live_color(key)
                if n in keys and isinstance(c,str):groups.setdefault(n,set()).add(c)
            for n,cols in groups.items():colors[n]=tuple(sorted(cols))
        dpr=self.devicePixelRatioF()
        signature=(layout,dpr,a.base,t['black'],t['white'],t['labels'],t['hints'],t.get('qwerty88'),t.get('keymap',0))
        if not dpr.is_integer():
            self.paint_keys(p,a,t,w,h,base,colors)
        else:
            rebuild=signature!=getattr(self,'key_signature',None)
            if rebuild or colors!=self.key_colors:
                dirty=None
                if rebuild:
                    self.keyboard=QPixmap(int(w*dpr),int((h-base)*dpr))
                    self.keyboard.setDevicePixelRatio(dpr)
                    self.key_work=QPixmap(self.keyboard.size());self.key_work.setDevicePixelRatio(dpr)
                else:
                    dirty=QRegion()
                    for n in self.key_colors.keys() | colors.keys():
                        if self.key_colors.get(n)!=colors.get(n):dirty+=self.key_boxes[n]
                q=QPainter(self.keyboard if rebuild else self.key_work);q.setRenderHint(q.Antialiasing);q.translate(0,-base)
                self.paint_keys(q,a,t,w,h,base,colors,dirty)
                q.end()
                if not rebuild:
                    q=QPainter(self.keyboard)
                    q.setClipRegion(dirty.translated(0,-base));q.drawPixmap(0,0,self.key_work);q.end()
                self.key_signature=signature;self.key_colors=colors
            p.drawPixmap(0,base,self.keyboard)
        if a.visual:
            text(p,QRectF(8,10,110,28),'ZedyKeys',17,t['accent'],True)
            text(p,QRectF(w-95,10,85,28),'Esc',13,MILK)
            text(p,QRectF(w/2-110,12,220,38),chord(a.held.values()),25,MILK,True)
        p.end()

    def paint_keys(self,p,a,t,w,h,base,colors,dirty=None):
        p.fillRect(0,base,w,h-base,QColor('#09090a'))
        for n,r in self.ordered:
            if dirty is not None and not dirty.intersects(self.key_boxes[n]):continue
            b=black(n);col=t['black' if b else 'white']
            if n in colors:col=colors[n]
            stripes=col if isinstance(col,tuple) else ()
            if stripes:col=stripes[0]
            box=r.adjusted(.5,0,-.5,-2);p.fillRect(box,QColor(col));p.fillRect(box.adjusted(0,box.height()-4,0,0),alpha('#ffffff' if b else '#000000',44))
            if len(stripes)>1:
                width=box.width()/len(stripes)
                for j,color in enumerate(stripes):
                    p.fillRect(QRectF(box.x()+j*width,box.y(),width,box.height()),QColor(color))
            if t.get('qwerty88'):
                glyph,ctrl=LAYOUTS[t.get('keymap',0)][3].get(n,('',False))
                font=QFont('DejaVu Sans');font.setBold(True);font.setUnderline(ctrl)
                font.setPixelSize(max(9,min(14,int(w/87))))
                p.save();p.setFont(font);p.setPen(QColor(ink(col)))
                p.translate(r.center().x(),r.bottom()-15)
                p.scale(max(.1,min(1,(r.width()-2)/max(1,QFontMetricsF(font).horizontalAdvance(glyph)))),1)
                p.drawText(QRectF(-16,-11,32,22),Qt.AlignCenter,glyph);p.restore()
                continue
            if t['labels']:
                s=NAMES[n%12]+(str(n//12-1) if n%12==0 else '')
                p.save();p.translate(r.center().x(),r.bottom()-14)
                p.scale(min(1,(r.width()-2)/(15 if len(s)>1 else 9)),1)
                text(p,QRectF(-20,-8,40,16),s,12,ink(col));p.restore()
            if t['hints'] and 0<=n-a.base<13 and r.height()>65:
                text(p,QRectF(r.x(),r.bottom()-36,r.width(),12),'AWSEDFTGYHUJK'[n-a.base],min(10,r.width()*.8),ink(col))
