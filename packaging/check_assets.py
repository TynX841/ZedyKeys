
import sys
from pathlib import Path

def check(folder, version):
    prefix = 'ZedyKeys-' + version + '-'
    formats = {
        'Linux-amd64.deb': b'!<arch>\n',
        'Linux-x86_64.rpm': bytes.fromhex('edabeedb'),
        'Linux-x86_64.AppImage': b'\x7fELF',
        'Windows-x64-Setup.exe': b'MZ',
    }
    names = {p.name for p in folder.iterdir()}
    difference = names ^ {prefix + name for name in formats}
    if difference:
        raise ValueError(f'Unexpected or missing files: {sorted(difference)}')
    for name, magic in formats.items():
        path = folder / (prefix + name)
        with path.open('rb') as f:
            if f.read(len(magic)) != magic:
                raise ValueError(f'Incorrect file header: {name}')

if __name__ == '__main__':
    check(Path.cwd(), sys.argv[1])
