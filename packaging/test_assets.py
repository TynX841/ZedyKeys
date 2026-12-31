
from pathlib import Path
import tempfile
from check_assets import check

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    prefix = 'ZedyKeys-1.0.0-'
    for suffix, header in [('Linux-amd64.deb', bytes.fromhex('213c617263683e0a')),
                           ('Linux-x86_64.rpm', bytes.fromhex('edabeedb')),
                           ('Linux-x86_64.AppImage', bytes.fromhex('7f454c46')),
                           ('Windows-x64-Setup.exe', b'MZ')]:
        (root / (prefix + suffix)).write_bytes(header)
    for suffix in ('Windows-x64-Portable.zip','Linux-x86_64.tar.gz'):
        extra = root / (prefix + suffix)
        extra.touch()
        try:
            check(root, '1.0.0')
        except ValueError:
            extra.unlink()
        else:
            raise AssertionError('Unexpected archive accepted')
    check(root, '1.0.0')
    target = root / (prefix + 'Linux-x86_64.rpm')
    for change in (lambda: target.write_bytes(b'broken'), target.unlink):
        change()
        try:
            check(root, '1.0.0')
        except ValueError:
            continue
        raise AssertionError('Bad package set accepted')
print('PASS: complete, corrupt and missing package checks')
