# Licenses and third-party notices

ZedyKeys original source code is Copyright 2026 ZedyKeys contributors and distributed under the GNU General Public License, version 3 or (at your option) any later version (GPL-3.0-or-later). See [LICENSE](../LICENSE). You may use, modify and redistribute the code under those terms. The combined application with GPLv3 PyQt5 and PyQtWebEngine is distributed under GPLv3. Third-party components retain their own licenses.

The release includes unmodified third-party assets and retains their independent license terms:

- TimGM6mb by Tim Brechbill and David Bolton, GPL-2 terms described in [NOTICE.txt](../packaging/windows/sound/NOTICE.txt) and [GPL-2.txt](../packaging/windows/sound/GPL-2.txt). The bank is an independent data file, not relicensed with ZedyKeys. Debian source and notices: https://packages.debian.org/source/stable/timgm6mb-soundfont
- Noto Sans and DejaVu fonts, with license files alongside the fonts in packaging/windows/fonts.
- PyQt5 and PyQtWebEngine: https://www.riverbankcomputing.com/software/pyqt/license
- Qt and Qt WebEngine, including Chromium third-party components: https://www.qt.io/licensing/ and https://doc.qt.io/qt-5/qtwebengine-licensing.html
- Python (PSF): https://docs.python.org/3/license.html
- SDL2 (zlib): https://github.com/libsdl-org/SDL
- python-rtmidi / RtMidi (MIT): https://github.com/SpotlightKid/python-rtmidi
- PyInstaller (GPL with bootloader exception): https://pyinstaller.org/en/stable/license.html
- NumPy (BSD): https://numpy.org/doc/stable/license.html
- AppImage runtime: https://github.com/AppImage/type2-runtime
- PeerJS: https://github.com/peers/peerjs (online service availability is not guaranteed).

Frozen packages include available wheel license metadata under licenses/. Maintainers must preserve applicable notices and make corresponding source and build materials available as required by the actual dependency licenses; the notice collection alone is not a license compliance audit.

## Optional SoundFont

Salamander Grand Piano V3, Alexander Holm, Yamaha C5, is listed by FreePats under Creative Commons Attribution 3.0: https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html and https://creativecommons.org/licenses/by/3.0/. Credit Alexander Holm and the identified SF2 conversion contributors in any redistribution; retain the supplied notices and identify any changes. The large SF2 is not bundled in this release. Users can download the archive independently and select the extracted SF2 in Settings. Do not assume every alternative conversion has the same terms.
