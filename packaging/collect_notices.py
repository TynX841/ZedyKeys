from importlib.metadata import distributions
from pathlib import Path
import shutil
import sys
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
packages=[]
for dist in distributions():
    name=dist.metadata.get('Name','unknown')
    if not name.lower().startswith(('pyqt','pyinstaller','python-rtmidi','numpy','altgraph','packaging','pefile','pywin32-ctypes')):
        continue
    packages.append(f'{name}=={dist.version}')
    folder=out/name
    folder.mkdir(exist_ok=True)
    for entry in dist.files or []:
        if not any(x.lower().endswith('.dist-info') for x in entry.parts):
            continue
        if not any(x.lower().startswith(('license','copying','notice','copyright')) for x in entry.parts):
            continue
        source=Path(dist.locate_file(entry))
        if source.is_file():
            target=folder.joinpath(*entry.parts[1:])
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)
    (folder/'METADATA.txt').write_text(dist.read_text('METADATA') or dist.read_text('PKG-INFO') or '',encoding='utf-8')
(out/'versions.txt').write_text('\n'.join(sorted(packages))+'\n',encoding='utf-8')
