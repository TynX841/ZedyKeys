from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
version=(root/'src/zedykeys/version.txt').read_text().strip()
assert re.fullmatch(r'\d+\.\d+\.\d+',version)
assert re.search(r'^Version: '+re.escape(version)+r'$',(root/'packaging/deb/DEBIAN/control').read_text(),re.M)
for file in ('README.md','docs/README.tr.md','docs/release-notes.md','docs/releases.md'):
    assert version in (root/file).read_text(encoding='utf-8'),file
assert 'GNU GENERAL PUBLIC LICENSE' in (root/'LICENSE').read_text()
assert 'GPL-3.0-or-later' in (root/'README.md').read_text()
print('PASS: release version and license',version)
