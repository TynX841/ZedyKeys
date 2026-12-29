import struct,tempfile
from pathlib import Path
from engine import midi,RIGHT
from features import export_key
from keychange import convert

def track(raw):return b'MTrk'+struct.pack('>I',len(raw))+raw
header=b'MThd'+struct.pack('>IHHH',6,1,3,480)
meta=bytes.fromhex('00 ff 51 03 07 a1 20 00 ff 59 02 00 00 83 60 ff 51 03 06 1a 80 00 ff 2f 00')
notes=bytes.fromhex('00 ff 03 02 52 48 00 c2 05 00 b2 40 7f 00 92 3c 64 00 40 55 00 43 50 00 45 45 00 47 40 83 60 82 3c 11 00 40 12 00 43 13 00 45 14 00 47 15 00 b2 40 00 00 ff 2f 00')
drums=bytes.fromhex('00 99 24 64 60 89 24 00 00 ff 2f 00')
data=header+track(meta)+track(notes)+track(drums)
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'a.mid';p.write_bytes(data);original=midi(p)
    for target,expected in [(12,[60,63,67,68,70]),(2,[62,66,69,71,73])]:
        result=export_key(data,0,target);q=Path(d)/'b.mid';q.write_bytes(result);rows=midi(q)
        assert list(rows)==convert(original,0,target)
        assert [r[2] for r in rows]==expected and all(r[4]==RIGHT for r in rows)
        assert rows.key_signature==target and result.endswith(track(drums))
        assert bytes.fromhex('00 c2 05 00 b2 40 7f') in result
        assert bytes.fromhex('83 60 ff 51 03 06 1a 80') in result
        assert bytes.fromhex('83 60 82') in result
        assert p.read_bytes()==data
    assert export_key(data,0,0)==data
print('MIDI export tests passed')
