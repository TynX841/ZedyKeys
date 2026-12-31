import os,sys,shutil,tempfile,subprocess,json
from array import array
from pathlib import Path
from unittest.mock import patch

if not all(shutil.which(x) for x in ('ffmpeg','ffprobe')) or 'libx264' not in subprocess.check_output(['ffmpeg','-hide_banner','-encoders'],text=True):
    print('Skipping MP4 test without FFmpeg, libx264 or ffprobe')
    sys.exit(0)

with tempfile.TemporaryDirectory() as work:
    os.environ['XDG_CONFIG_HOME']=work
    from main import Piano,export_mp4
    from PyQt5.QtCore import QTimer
    from PyQt5.QtWidgets import QApplication,QFileDialog,QMessageBox,QProgressDialog
    app=QApplication([])
    p=Piano(True)
    p.show();p.studio('free')
    p.toggle_take()
    p.take=[(1,1.3,60,112,0),(1.6,1.9,67,110,0)]
    p.toggle_take()
    app.processEvents()
    assert p.take_video.isVisible()
    mid=next(p.recdir.glob('ZK-*.mid'))
    original=mid.read_bytes()
    path=Path(work)/'Deneme çalım.mp4'
    alerts=[]
    p.alert=alerts.append
    def verify():
        streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))['streams']
        v,a=streams
        assert (v['codec_name'],v['width'],v['height'],v['r_frame_rate'])==('h264',1280,720,'30/1')
        assert (a['codec_name'],a['sample_rate'],a['channels'])==('aac','48000',2)
        assert abs(float(a['duration'])-float(v['duration']))<.04
        def decode(*params):
            return subprocess.check_output(['ffmpeg','-v','error','-i',str(path),*params,'pipe:1'])
        audio=array('h',decode('-vn','-f','s16le','-ac','1'))
        assert max(map(abs,audio[:38000]))<10 and max(map(abs,audio[50400:62400]))>100
        pixels=decode('-an','-vf','fps=1,scale=160:90','-pix_fmt','gray','-f','rawvideo')
        assert pixels[:14400]!=pixels[14400:28800]
        return float(v['duration'])
    with patch.object(QFileDialog,'getSaveFileName',return_value=(str(path.with_suffix('')),'')),patch.object(QMessageBox,'information') as msg:
        p.take_video.click()
        assert not alerts and msg.call_count==1
        length=verify()
        p.take_video.click()
        assert alerts==['exists']
        path.unlink()
        p.select(p.latest_take)
        p.cfg['tempo']=150
        p.change_key(0,2)
        export_mp4(p,p.latest_take)
        assert verify()<length
        path.unlink()
        def cancel():
            for obj in app.topLevelWidgets():
                if isinstance(obj,QProgressDialog) and obj.isVisible():obj.cancel()
        QTimer.singleShot(200,cancel)
        export_mp4(p,p.latest_take)
        assert not path.exists() and not list(Path(work).glob('.zk-video-*'))
        assert alerts==['exists'] and msg.call_count==2 and mid.read_bytes()==original
    p.close()
    print('PASS: recording, MP4 streams, playback export, file protection and cancellation')
