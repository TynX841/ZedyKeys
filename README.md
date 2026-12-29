# ZedyKeys

**Piano practice and MIDI visualization for Windows and Linux** · 0.9.6 · [Türkçe kullanım kılavuzu](docs/README.tr.md)

Connect a MIDI keyboard or play with your computer keyboard. Follow the falling notes, slow a piece down, or let Practice mode wait for your next note.

## [Download ZedyKeys from GitHub Releases](https://github.com/TynX841/ZedyKeys/releases/latest)

Choose **Setup.exe** for Windows x64. On Linux, choose **.deb** for Mint, Ubuntu or Debian, **.rpm** for Fedora, or **AppImage** for other modern x86-64 desktops. Without FUSE, use the AppImage option `--appimage-extract-and-run`. See the [package guide](docs/release-notes.md) for requirements. Source builds remain available below.

## Features

- Play and record live MIDI with separate key release and sustain pedal events.
- Switch between Listen, Practice and Accuracy modes. Practice each hand separately when the MIDI file labels the parts.
- Change a piece to any of 24 major and minor keys and export a new MIDI file.
- Train scales, arpeggios, jumps, octaves and pitch recognition in the Academy.
- Customize colors, note shapes, backgrounds and piano sounds. Choose from 14 interface languages.

## Run from source on Windows 10/11 x64

Extract the entire source ZIP. Install **64-bit Python 3.11** with the Windows Python launcher and double-click [Start-Windows.cmd](Start-Windows.cmd). The first launch needs internet access to install the Python packages in a local virtual environment and fetch the Windows FluidSynth 2.x runtime from the official GitHub release. The setup checks the archive against the published SHA-256 digest. Later launches reuse those files.

For a portable build, run `packaging\windows\build.cmd` from the extracted project or use **Actions → Windows portable → Run workflow** on GitHub. Download the **ZedyKeys-Windows-x64** artifact after a successful run. Extract the whole folder and start `ZedyKeys.exe`. Keep the adjacent `_internal` directory. The portable build does not require Python on the target machine.

Windows uses Qt, RtMidi and FluidSynth with WASAPI and fallback audio drivers. Settings and statistics use `%APPDATA%\zedykeys`. The two platforms share the same application, translations, key mapping and MIDI engine.

See [Windows assets](packaging/windows/README.md) for third-party notices and build details.

## Run from source on Linux Mint

Install the tools and runtime dependencies from the system repositories.

```sh
sudo apt install git make dpkg python3 python3-pyqt5 libqt5svg5 libfluidsynth3 timgm6mb-soundfont qt5-image-formats-plugins
git clone https://github.com/TynX841/ZedyKeys.git
cd ZedyKeys
make run
```

The default piano uses TimGM6mb. To use your own SF2 file, open **Settings → Sound → SoundFont**. Windows uses the included TimGM6mb bank. Linux uses the distribution package.

## Build and install on Linux

```sh
make test
make deb
sudo apt install ./dist/ZedyKeys-0.9.6.deb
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

[Maintainer release instructions](docs/releases.md)
