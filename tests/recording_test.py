import os,tempfile
from unittest.mock import patch
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import *
app=QApplication([])
p=Piano(True)
old=bytes.fromhex('4d546864000000060000000101f44d54726b0000002600ff510307a12000903c6532b0407f817a803c00822c903e6b822c803e0064b0400000ff2f00')
name='ZK-20261230-123456-111111'
src=Path(work.name)/(name+'.mid')
src.write_bytes(old)
p.library.append((name,midi(src)))
p.select(len(p.library)-1)
out=Path(work.name)/'converted.mid'
with patch.object(QFileDialog,'getSaveFileName',return_value=(str(out),'')):
    p.export_midi()
assert src.read_bytes()==old
new=encode_take([(1,1.3,60,101,0),(1.6,1.9,62,107,0)],[(1.05,0,127),(2.,0,0)])
assert out.read_bytes()==new
assert new[:14]==bytes.fromhex('4d546864000000060001000201e0')
assert new.count(b'MTrk')==2 and new.count(bytes.fromhex('00ff2f00'))==2
assert b'Piano\x00\xc0\x00' in new
for f in (src,out):
    song=midi(f)
    assert [row[2:4] for row in song]==[(60,101),(62,107)]
    assert [v for _,_,_,v in song.pedals]==[127,0]
    assert abs(song[0][1]-1.3)<.001 and abs(song.sound_ends[0]-2)<.001
assert recording_export(midi(out))==new
out.write_bytes(encode_take([(1,1.00001,50,1,2),(4,5,80,127,7)]))
assert list(midi(out).channels)==[2,7] and 0<midi(out)[0][1]-1<.002
p.close();work.cleanup()
print('PASS: SMF 1, 480 PPQ, channels, pedal, old recording conversion, original preserved')
