## 1.0.0 — ZedyKeys

First major release, incorporating the development updates since 0.9.6.

- Native C++ SF2 audio engine with optimized polyphony, sustain and configurable buffer profiles.
- Live MIDI and QWERTY piano, four keybind presets, Space sustain modes, transposition, saved keyboard sheets and keyboard rollover diagnostics.
- Online multiplayer with room codes, player colors and chat; local themes and SoundFonts remain independent.
- MIDI pedal playback and portable MIDI recording, MP4 visualization export, key conversion, Academy and usage statistics.
- Theme-aware menus and note labels, 14 interface languages.

The lightweight TimGM6mb default remains. Salamander Grand Piano V3 is optional; see the README for its SF2 download and attribution. MP4 export requires FFmpeg on PATH. The application cannot bypass physical keyboard rollover limits. Online connectivity depends on the network and signaling service. Audio latency depends on the device and system.

## Choose one download

| Platform | File | How to start |
| --- | --- | --- |
| Windows 10/11 x64 | **Setup.exe** | Run the installer. No separate Python installation required. |
| Linux Mint, Ubuntu and Debian | **.deb** | Open in your package manager to resolve system dependencies. |
| Fedora and compatible RPM desktops | **.rpm** | Install with your package manager. |
| Other modern x86-64 Linux desktops | **.AppImage** | Grant execute permission and run. |

The AppImage and RPM target glibc 2.35 or newer and an X11 or XWayland desktop. Audio uses the Zedy Audio Engine with SDL2 output on Linux and native Windows audio output. The Debian package requires Python, Qt and SDL2. AppImage users may need the system SDL2 package. Hardware and drivers vary by system.

On Linux, use `chmod +x ZedyKeys-*.AppImage` inside the download directory to enable execution. Windows binaries are unsigned. For systems without FUSE, run the AppImage with the `--appimage-extract-and-run` option.

For a source installation, choose the source archive below and follow the README inside it.

See [third-party licenses](https://github.com/TynX841/ZedyKeys/blob/v1.0.0/docs/licensing.md). Windows and Linux packages are unsigned. The GitHub-generated source archives are not installers.
