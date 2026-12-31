import os,tempfile
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
app=QApplication([])
p=Piano(True)
p.studio('free')
stage=p.stage
def pixels():
    image=stage.grab().toImage()
    return image.bits().asstring(image.sizeInBytes())
for w,h,count in [(1173,516,37),(832,358,88),(221,160,88),(1280,640,88)]:
    stage.resize(w,h)
    p.cfg.update(keys=count,labels=True,hints=True)
    for j in range(24):
        p.held={k:48+(k+j)%36 for k in range(5)}
        if j==8:p.cfg['white']='#acbdef'
        if j==12:p.base=48
        if j==15:p.cfg['labels']=False
        if j==20:p.cfg['hints']=False
        if j==23:p.held.clear()
        actual=pixels()
        stage.key_signature=None
        assert actual==pixels(),(w,h,j)
p.close()
work.cleanup()
print('PASS: cached keyboard matches full redraw')
