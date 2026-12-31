from PyQt5.QtCore import Qt
from PyQt5.QtGui import QGuiApplication
from engine import black

ROW='1234567890qwertyuiopasdfghjklzxcvbnm'
SYMBOLS='!@#$%^&*()'
WHITE=dict(zip(ROW,(n for n in range(36,97) if not black(n))))
SHIFT={key:n+1 for key,n in WHITE.items() if n<96 and black(n+1)}
CTRL=dict(zip(ROW,(*range(21,36),*range(97,109))))
LABELS={n:(key,False) for key,n in WHITE.items()}
LABELS.update({n:(SYMBOLS[ROW.index(key)] if key.isdigit() else key.upper(),False) for key,n in SHIFT.items()})
LABELS.update({n:(key,True) for key,n in CTRL.items()})

LAYOUT_NAMES=('Default','Phrygian Dominant','Minor','%WOHW')
BINDINGS=(
    (ROW,ROW[:27]),
    ('1!345%^8*0' 'qwWEtTuioO' 'PsSfghHJl' 'LxcvVBm','1224557890qwwrr' 'yyiopasddgg' 'jkkzxcvbnn'),
    ('12@45%^89(' 'qwWEtyYioO' 'PsdDghHJl' 'zZcvVBm','1224567790qwwrr' 'yuiipasddgg' 'jklzzcvbnn'),
    ('1234%67890' 'qWertyuiOp' 'asdfgHjkl' 'zxcVbnm','1234567890wwert' 'yuiopaddfgh' 'jklzxcvnnm'),
)
def build_layout(normal,control):
    notes={g:n for n,(g,under) in LABELS.items() if not under}
    extended=dict(CTRL)
    extended.update(zip(ROW[27:],range(97,106)))
    plain={key:notes[g] for key,g in zip(ROW,normal)}
    ctrl={key:extended[g] for key,g in zip(ROW,control)}
    labels={}
    for mapping,under in ((plain,False),(ctrl,True)):
        for key,n in mapping.items():
            labels[n]=(labels.get(n,('',under))[0]+key,under)
    shifted={key:n for key,n in SHIFT.items() if n not in labels}
    occupied=set(labels)|set(shifted.values())
    for key,n in WHITE.items():
        if key not in shifted and n not in occupied:
            shifted[key]=n
            occupied.add(n)
    missing=[n for n in range(21,109) if n not in occupied]
    available=[key for key in ROW if key not in shifted]
    available.sort(key=lambda key:key in SHIFT)
    for n,key in zip(missing,available):
        shifted[key]=n
    for key,n in shifted.items():
        labels[n]=(SYMBOLS[ROW.index(key)] if key.isdigit() else key.upper(),False)
    for key in ROW:
        shifted.setdefault(key,SHIFT.get(key,plain[key]))
    return plain,shifted,ctrl,labels
LAYOUTS=[(WHITE,SHIFT,CTRL,LABELS)]+[build_layout(*binding) for binding in BINDINGS[1:]]

def piano_key(event,layout=0):
    code=event.key()
    key='i' if code in (304,305) else chr(code).lower() if 0<code<128 else None
    scan=event.nativeScanCode()
    mods=event.modifiers()
    shifted=bool(mods & Qt.ShiftModifier)
    if scan and key not in ROW_SET:
        start=2 if QGuiApplication.platformName()=='windows' else 10
        if start<=scan<start+10:key=ROW[scan-start]
    if key and key in SYMBOLS:
        key=ROW[SYMBOLS.index(key)]
        shifted=True
    identity=-scan if scan else ord(key.upper()) if key in ROW_SET else code
    if mods & (Qt.AltModifier|Qt.MetaModifier|Qt.KeypadModifier):return identity,None
    mapping=LAYOUTS[layout][2 if mods & Qt.ControlModifier else 1 if shifted else 0]
    return identity,mapping.get(key)

ROW_SET=frozenset(ROW)

def detectable_repeat():
    if QGuiApplication.platformName()!='xcb':return False
    try:
        import ctypes as c
        from PyQt5.QtX11Extras import QX11Info
        from PyQt5 import sip
        display=QX11Info.display()
        if display is None:return False
        try:pointer=int(display)
        except TypeError:pointer=sip.unwrapinstance(display)
        if not pointer:return False
        request=c.CDLL('libX11.so.6').XkbSetDetectableAutoRepeat
        request.argtypes=[c.c_void_p,c.c_int,c.POINTER(c.c_int)]
        request.restype=c.c_int
        supported=c.c_int()
        return bool(request(pointer,1,c.byref(supported)) and supported.value)
    except (ImportError,AttributeError,OSError,TypeError,ValueError,RuntimeError):
        return False
