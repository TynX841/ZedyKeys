import os,tempfile,struct
tmp=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=tmp.name
from main import *
app=QApplication([]);p=Piano(True);p.show()
def load(parts):
    filename=Path(tmp.name)/'labels.mid'
    data=b'MThd'+struct.pack('>IHHH',6,1,len(parts),96)
    for i,(tag,n) in enumerate(parts):
        b=tag.encode()
        body=bytes([0,255,3,len(b)])+b+bytes([0,144+i,n,90,96,128+i,n,0,0,255,47,0])
        data+=b'MTrk'+struct.pack('>I',len(body))+body
    filename.write_bytes(data);p.open_file(filename);app.processEvents()
load([('Piano',42),('Piano',81)])
assert isinstance(p.hand_control,QLabel) and p.hand_control.text().endswith('Unknown')
assert all(ev[4]==UNKNOWN for ev in p.rows)
p.toggle();p.prev-=1.1;p.tick();assert p.key_hand(42)==p.key_hand(81)==UNKNOWN
load([('Right Hand',42),('LH',81),('Piano',66)])
assert [ev[-1] for ev in p.rows]==[RIGHT,LEFT,UNKNOWN]
assert p.hand_ids==[0,1,2,3]
p.hand_control.activated[int].emit(2)
assert [n[2] for n in p.targets]==[42]
p.studio('practice');p.toggle();p.prev-=1.1;p.tick()
assert p.wait=={42} and p.key_hand(42)==RIGHT and p.key_hand(81)==LEFT and p.key_hand(66)==UNKNOWN
p.grab();p.press('a',42);assert p.key_hand(42)==RIGHT
p.release('a');p.start_accuracy(p.song);p.toggle();p.prev-=1.02;p.tick();p.press('x',42)
assert len(p.judge.used)==1
load([('Sol El',82),('Sağ El',40)])
assert p.hand_ids==[0,1,2]
load([('LH / RH',54),('Piano 2',60)])
assert isinstance(p.hand_control,QLabel)
load([('R.H.',35)]);assert p.hand_ids==[0,2]
load([('LH',63),('RH',63)])
p.hand_control.activated[int].emit(1);assert len(p.targets)==1
v=DEFAULT.copy();del v['unknown'];f=Path(tmp.name)/'old.json';f.write_text(json.dumps(v));assert read_config(f)['unknown']=='#80caff'
p.close();print('PASS: crossed hands, same pitch, missing, mixed, single, conflicting labels and config migration')
