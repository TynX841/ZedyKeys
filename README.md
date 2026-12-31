# ZedyKeys

**Piano practice and MIDI visualization for Windows and Linux** · 1.0.0 · [Türkçe kullanım kılavuzu](docs/README.tr.md)

Connect a MIDI keyboard or play with your computer keyboard. Follow the falling notes, slow a piece down, or let Practice mode wait for your next note.

## [Download ZedyKeys from GitHub Releases](https://github.com/TynX841/ZedyKeys/releases/latest)

Choose **Setup.exe** for Windows x64. On Linux, choose **.deb** for Mint, Ubuntu or Debian, **.rpm** for Fedora, or **AppImage** for other modern x86-64 desktops. Without FUSE, use the AppImage option `--appimage-extract-and-run`. See the [package guide](docs/release-notes.md) for requirements. Source builds remain available below.

## Features

- Zedy Audio Engine: native C++ sample mixing, stereo SF2 piano regions, per-channel sustain, native look-ahead limiter and native audio output.

- Tune your piano in Settings → Sound: anti-clipping limiter, automatic gain balance, bass/mid/treble/brightness, chorus, and three audio-buffer profiles.
- Live output meter and peak warnings; start with Balanced, switch to Stable if audio breaks up, and reduce volume if the limiter is working frequently.
- Play and record live MIDI with separate key release and sustain pedal events, live transposition and MP4 video export (FFmpeg required).
- Optional QWERTY Default, Phrygian Dominant, Minor and %WOHW layouts; Space sustain (hold or toggle), keyboard rollover test and locally saved sheets.
- Online peer-to-peer multiplayer with six-digit room codes, player colors, chat and locally selected piano sounds. Connections depend on the signaling service and network/NAT.
- Local usage statistics and customizable themes, including theme-aware dropdowns.
- Switch between Listen, Practice and Accuracy modes. Practice each hand separately when the MIDI file labels the parts.
- Change a piece to any of 24 major and minor keys and export a new MIDI file.
- Train scales, arpeggios, jumps, octaves and pitch recognition in the Academy.
- Customize colors, note shapes, backgrounds and piano sounds. Choose from 14 interface languages.

## Run from source on Windows 10/11 x64

Extract the entire source ZIP. Install **64-bit Python 3.11** with the Windows Python launcher and Visual Studio Build Tools with the C++ desktop workload. Double-click [Start-Windows.cmd](Start-Windows.cmd). Setup builds the native audio engine and installs Python dependencies locally.

For a portable build, run `packaging\windows\build.cmd` from the extracted project or use **Actions → Windows portable → Run workflow** on GitHub. Download the **ZedyKeys-Windows-x64** artifact after a successful run. Extract the whole folder and start `ZedyKeys.exe`. Keep the adjacent `_internal` directory. The portable build does not require Python on the target machine.

Windows uses Qt, RtMidi and Zedy Audio Engine with the native Windows audio API. Settings and statistics use `%APPDATA%\zedykeys`. The two platforms share the same application, translations, key mapping and MIDI engine.

See [Windows assets](packaging/windows/README.md) for third-party notices and build details.

## Run from source on Linux Mint

Install the tools and runtime dependencies from the system repositories.

```sh
sudo apt install git make dpkg python3 python3-pyqt5 python3-pyqt5.qtwebengine python3-pyqt5.qtx11extras python3-numpy ffmpeg libqt5svg5 g++ libsdl2-2.0-0 timgm6mb-soundfont qt5-image-formats-plugins
git clone https://github.com/TynX841/ZedyKeys.git
cd ZedyKeys
make run
```

The default piano uses TimGM6mb. To use your own SF2 file, open **Settings → Sound → SoundFont**. Windows, AppImage and RPM include TimGM6mb. The DEB uses the distribution package. For a larger, expressive piano, try [Salamander Grand Piano V3](https://freepats.zenvoid.org/Piano/acoustic-grand-piano.html) (SF2, CC BY 3.0; approximately 296 MiB compressed and 1.27 GB extracted). It is optional and is not included in the installers. Extract the SF2, keep it in a permanent location, then select it in Settings. See [licenses and attribution](docs/licensing.md).

For MP4 export, FFmpeg must be available on PATH (installed automatically with the DEB; install separately for Windows, AppImage and RPM). Laptop keyboards may have hardware rollover limits that the application cannot remove.

## Build and install on Linux

```sh
make test
make deb
sudo apt install ./dist/ZedyKeys-1.0.0.deb
```

Start ZedyKeys from the applications menu or run `zedykeys`. Recordings are saved in `~/ZedyKeys/Recordings`.

## Development

| Directory | Contents |
| --- | --- |
| [src/zedykeys](src/zedykeys) | Python application, translations and exercise patterns |
| [src/pixmaps](src/pixmaps) | Application icon |
| [tests](tests) | Offscreen Qt, MIDI and audio tests |
| [packaging/deb](packaging/deb) | Debian metadata, desktop entry and launcher |

For bug reports, [open an issue](https://github.com/TynX841/ZedyKeys/issues) with your Linux distribution, ZedyKeys version and steps to reproduce the problem.

## License

ZedyKeys original source code is free and open source under [GPL-3.0-or-later](LICENSE). Use, modify and share it under the GPL. Third-party assets and dependencies retain their respective licenses; see [third-party notices](docs/licensing.md).

[Maintainer release instructions](docs/releases.md)
