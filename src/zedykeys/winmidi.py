
from PyQt5.QtCore import QObject, Qt, pyqtSignal

class WindowsMidi(QObject):
    packet = pyqtSignal(int, bytes)

    def __init__(self, parent, receive, factory=None):
        super().__init__(parent)
        if factory is None:
            import rtmidi
            factory = rtmidi.MidiIn
        self.factory = factory
        self.receive = receive
        self.port = None
        self.generation = 0
        self.packet.connect(self._deliver, Qt.QueuedConnection)

    def _deliver(self, generation, data):
        if self.port is not None and generation == self.generation:
            self.receive(data)

    def devices(self):
        try:
            midi = self.port if self.port is not None else self.factory()
            names = midi.get_ports()
        except (RuntimeError, OSError):
            return []
        return ['winmidi:%d:%s' % (i, name) for i, name in enumerate(names)]

    def open(self, device):
        self.close()
        if device not in self.devices():
            return False
        generation = self.generation
        try:
            self.port = self.factory()
            self.port.ignore_types(sysex=True, timing=True, active_sense=True)
            def callback(event, user_data=None):
                message, _ = event
                if len(message)==3 and message[0] >> 4 in (8,9,11):
                    self.packet.emit(generation, bytes(message))
            self.port.set_callback(callback)
            self.port.open_port(int(device.split(':',2)[1]))
            return True
        except (RuntimeError, OSError, ValueError):
            self.close()
            return False

    def close(self):
        self.generation += 1
        port, self.port = self.port, None
        if port is not None:
            for fn in (port.cancel_callback, port.close_port):
                try:fn()
                except (RuntimeError, OSError):pass
