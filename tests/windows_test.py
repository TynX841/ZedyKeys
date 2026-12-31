import os, tempfile, threading
from pathlib import Path
work=tempfile.TemporaryDirectory()
os.environ['XDG_CONFIG_HOME']=work.name
from main import Piano, QApplication, WINDOWS, midi, DEFAULT_FONT, switch_font
from winmidi import WindowsMidi
from unittest.mock import patch
class Port:
    def get_ports(self):return ['Piano: USB','Piano: USB']
    def set_callback(self,fn):self.send=fn
    def open_port(self,i):self.index=i
    def cancel_callback(self):self.send=None
    def ignore_types(self,**kwargs):pass
    def close_port(self):self.index=None

app=QApplication([])
p=Piano(True)
try:
    assert p.audio and DEFAULT_FONT.exists()
    switch_font(p.audio, str(DEFAULT_FONT))
    if WINDOWS:
        assert p.win_input is not None
        p.win_input.devices()
    p.win_input=WindowsMidi(p,p.midi_bytes,Port)
    p.show()
    p.studio('free')
    p.choose_input(p.devices()[1])
    assert p.win_input.port.index==1
    send=p.win_input.port.send
    
    with patch('time.monotonic',return_value=10.0) as clock:
        p.toggle_take()
        worker=threading.Thread(target=lambda:send(([144,60,101],0)))
        worker.start();worker.join()
        assert not p.held
        app.processEvents()
        assert p.held[(0,60)]==60
        clock.return_value=10.1
        send(([176,64,127],0));send(([128,60,0],0))
        app.processEvents()
        assert p.sustained and not p.held
        clock.return_value=10.2
        send(([176,64,0],0))
        app.processEvents()
        assert not p.sustained
        p.toggle_take()
    record=midi(next(p.recdir.glob('*.mid')))
    assert round(record[0][1]-record[0][0],3)==0.1
    assert round(record.sound_ends[0]-record[0][0],3)==0.2
    send(([144,65,90],0))
    p.choose_input('')
    app.processEvents()
    assert not p.held
finally:
    p.close()
    work.cleanup()
print('PASS: Windows adapter, queued input, sustain, stale packets, native audio')
