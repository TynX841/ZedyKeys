
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
API = 'https://api.github.com/repos/FluidSynth/fluidsynth/releases/latest'

def select_asset(release):
    if not release['tag_name'].startswith('v2.'):
        raise RuntimeError('Expected FluidSynth 2.x')
    choices = []
    for asset in release['assets']:
        name = asset['name'].lower()
        if ('win' in name and ('x64' in name or 'x86_64' in name)
                and name.endswith('.zip') and 'debug' not in name):
            choices.append(asset)
    if not choices:
        raise RuntimeError('No Windows x64 release found at '+API)
    return min(choices, key=lambda a:'msvc' not in a['name'].lower())

def download(url):
    request = urllib.request.Request(url, headers={'User-Agent':'ZedyKeys-Windows-Setup'})
    with urllib.request.urlopen(request, timeout=90) as response:
        return response.read()

def install(asset, blob, target):
    if asset.get('digest') != 'sha256:'+hashlib.sha256(blob).hexdigest():
        raise ValueError('Missing or invalid FluidSynth SHA-256 digest')
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        stage=Path(temp)/'runtime'
        stage.mkdir()
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            for item in archive.infolist():
                name=Path(item.filename).name
                if not item.is_dir() and (name.lower().endswith('.dll') or name.lower().startswith(('license','copying','authors'))):
                    with archive.open(item) as src, (stage/name).open('wb') as dst:
                        shutil.copyfileobj(src,dst)
        if not any(f.name.lower().startswith(('libfluidsynth','fluidsynth')) for f in stage.glob('*.dll')):
            raise RuntimeError('FluidSynth DLL missing')
        (stage/'origin.json').write_text(json.dumps(asset,indent=2),encoding='utf-8')
        stage.rename(target)

if __name__=='__main__':
    target=HERE/'runtime'
    if sys.platform!='win32' or sys.maxsize<2**32:
        raise SystemExit('Use Windows x64 and 64-bit Python.')
    if not target.exists():
        asset=select_asset(json.loads(download(API)))
        print('Downloading',asset['name'])
        install(asset, download(asset['browser_download_url']), target)
