import ctypes as C
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from PyQt5.QtCore import Qt, QProcess, QProcessEnvironment, QFile
from PyQt5.QtGui import QImage
from PyQt5.QtWidgets import QProgressDialog, QFileDialog, QMessageBox
from art import Stage
from engine import Sound, SongPlayback, midi, switch_font, BUNDLED
from keychange import convert

WIDTH,HEIGHT,FPS,RATE=1280,720,30,48000

def export_mp4(window,index,live=False):
    tr=window.trm
    if not shutil.which('ffmpeg'):
        window.alert('needffmpeg')
        return
    original=window.library[index][1]
    if not hasattr(original,'original_bytes'):return
    if window.playing:window.toggle()
    name=Path(window.title(index)).stem+'.mp4'
    selected,_=QFileDialog.getSaveFileName(window,tr('mp4'),str(window.recdir/name),'MP4 (*.mp4)')
    if not selected:return
    target=Path(selected if selected.lower().endswith('.mp4') else selected+'.mp4')
    if target.exists():
        window.alert('exists')
        return
    job=None
    try:
        job=tempfile.TemporaryDirectory(prefix='.zk-video-',dir=str(target.parent))
        folder=Path(job.name)
        (folder/'input.mid').write_bytes(original.original_bytes)
        cfg=dict(window.cfg)
        if live:cfg['tempo']=100
        keys=(0,0) if live else window.key_choices.get(index,(0,0))
        (folder/'settings.json').write_text(json.dumps([cfg,keys]),encoding='utf-8')
        progress=QProgressDialog(tr('rendering'),tr('cancel'),0,100,window)
        progress.setWindowTitle(tr('mp4'))
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.setValue(0)
        worker=QProcess(window)
        env=QProcessEnvironment.systemEnvironment()
        env.insert('QT_QPA_PLATFORM','offscreen')
        env.insert('QT_SCALE_FACTOR','1')
        env.insert('QT_AUTO_SCREEN_SCALE_FACTOR','0')
        worker.setProcessEnvironment(env)
        worker.setProcessChannelMode(QProcess.ForwardedErrorChannel)
        def update():
            while worker.canReadLine():
                line=bytes(worker.readLine()).strip()
                if line.isdigit():progress.setValue(min(99,int(line)))
        worker.readyReadStandardOutput.connect(update)
        def finish():
            if worker.state()!=QProcess.NotRunning:progress.done(0)
            else:progress.done(1)
        worker.finished.connect(finish)
        worker.errorOccurred.connect(lambda _:progress.done(0))
        args=[] if BUNDLED else ['-EsB',str(Path(__file__).with_name('main.py'))]
        worker.start(sys.executable,args+['--render-mp4',str(folder)])
        if not worker.waitForStarted(5000):
            worker.kill();worker.deleteLater();progress.close();progress.deleteLater()
            raise OSError('Video worker')
        if worker.state()!=QProcess.NotRunning:progress.exec_()
        canceled=progress.wasCanceled()
        if worker.state()!=QProcess.NotRunning:
            (folder/'cancel').touch()
            if not worker.waitForFinished(2000):
                worker.kill();worker.waitForFinished(3000)
            canceled=True
        ok=worker.exitStatus()==QProcess.NormalExit and worker.exitCode()==0
        worker.deleteLater();progress.deleteLater()
        if canceled:return
        if not ok or not QFile.rename(str(folder/'movie.mp4'),str(target)):raise OSError('MP4')
        QMessageBox.information(window,tr('mp4'),tr('saved')+'\n'+str(target))
    except (OSError,ValueError):
        window.alert('failed')
    finally:
        if job:job.cleanup()

def encode(args,blocks):
    env=os.environ.copy()
    if BUNDLED and sys.platform.startswith('linux'):
        if 'LD_LIBRARY_PATH_ORIG' in env:env['LD_LIBRARY_PATH']=env['LD_LIBRARY_PATH_ORIG']
        else:env.pop('LD_LIBRARY_PATH',None)
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-n','-filter_threads','1']+args
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,env=env,creationflags=flags) as proc:
        try:
            for block in blocks:proc.stdin.write(block)
            proc.stdin.close()
            if proc.wait():raise OSError('ffmpeg')
        finally:
            if proc.poll() is None:proc.kill()

def audio_blocks(source,rows,cfg,frames,notify):
    sound=Sound(True,cfg)
    try:
        if cfg.get('font'):switch_font(sound,cfg['font'])
        player=SongPlayback(source)
        size=512
        left=(C.c_float*size)();right=(C.c_float*size)()
        stereo=memoryview(bytearray(8*size)).cast('f')
        l=memoryview(left).cast('B').cast('f');r=memoryview(right).cast('B').cast('f')
        total=frames*(RATE//FPS)
        cursor=idx=0
        release=max(max(source.sound_ends),max(row[1] for row in rows))
        lifted=False
        while cursor<total:
            t=(cursor+.499999)/RATE
            while idx<len(rows) and rows[idx][0]<=t:
                player.strike(sound,idx,rows[idx]);idx+=1
            player.advance(sound,t)
            if not lifted and t>=release:
                for ch in player.used:sound.cc(sound.s,ch,64,0)
                lifted=True
            next_time=math.inf
            if idx<len(rows):next_time=rows[idx][0]
            if player.off_queue:next_time=min(next_time,player.off_queue[0][0])
            if player.automatic and player.index<len(player.pedals):
                next_time=min(next_time,player.pedals[player.index][0])
            if not lifted:next_time=min(next_time,release)
            n=min(total-cursor,size)
            if next_time!=math.inf:n=min(n,max(1,round(next_time*RATE)-cursor))
            if sound.render_block(n,left,right):raise RuntimeError('Audio render')
            stereo[:2*n:2]=l[:n];stereo[1:2*n:2]=r[:n]
            yield stereo[:2*n].cast('B')
            cursor+=n
            notify(15*cursor//total)
    finally:sound.close()

class Scene:
    video_clock=True
    visual=False
    kind='listen'
    timed=True
    hand=0
    ear=False
    base=60
    def __init__(self,rows,cfg,image):
        self.rows=rows
        self.cfg=cfg
        self.image=image
        self.active={};self.hands={};self.wait=set();self.held={}
        self.times=[];self.ends=[]
        end=0.
        for a,b,*_ in rows:
            self.times.append(a);end=max(b,end);self.ends.append(end)
        self.pos=0.
    def key_hand(self,n):return self.hands[n]
    def mine(self,h):return True

def video_blocks(rows,cfg,image,frames,notify):
    scene=Scene(rows,cfg,image)
    stage=Stage(scene)
    stage.force_wide=any(not 48<=row[2]<=84 for row in rows)
    stage.resize(WIDTH,HEIGHT)
    frame=QImage(WIDTH,HEIGHT,QImage.Format_RGB32)
    idx=0
    for i in range(frames):
        scene.pos=i/FPS
        for key,end in list(scene.active.items()):
            if end<=scene.pos:del scene.active[key]
        while idx<len(rows) and rows[idx][0]<=scene.pos:
            start,end,key,_,hand=rows[idx];idx+=1
            scene.active[key]=max(end,scene.active.get(key,0))
            scene.hands[key]=hand
            if cfg['particles'] and len(stage.fx)<140:stage.fx.append((start,key,hand))
        stage.render(frame)
        yield frame.constBits().asstring(frame.sizeInBytes())
        notify(15+84*(i+1)//frames)

def render_movie(folder,decode):
    cfg,keys=json.loads((folder/'settings.json').read_text(encoding='utf-8'))
    source=midi(folder/'input.mid')
    rows=convert(source,*keys)
    speed=cfg['tempo']/100
    def stamp(t):return 1+(t-1)/speed
    rows=[(stamp(a),stamp(b),n,v,h) for a,b,n,v,h in rows]
    source.pedals=[(stamp(t),order,ch,v) for t,order,ch,v in source.pedals]
    source.sound_ends=[stamp(t) for t in source.sound_ends]
    frames=math.ceil((max(source.sound_ends)+2)*FPS)
    last=-1
    def notify(percent):
        nonlocal last
        if (folder/'cancel').exists():raise SystemExit(0)
        if percent!=last:
            last=percent
            if sys.stdout:print(percent,flush=True)
    audio=str(folder/'audio.m4a')
    encode(['-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0','-c:a','aac','-b:a','192k',audio],
           audio_blocks(source,rows,cfg,frames,notify))
    encode(['-f','rawvideo','-pix_fmt','bgra','-s',f'{WIDTH}x{HEIGHT}','-framerate',str(FPS),
            '-i','pipe:0','-i',audio,'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','2',
            '-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',
            str(folder/'movie.mp4')],video_blocks(rows,cfg,decode(cfg['image']),frames,notify))
