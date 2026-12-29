## Choose one download

| Platform | File | How to start |
| --- | --- | --- |
| Windows 10/11 x64 | **Setup.exe** | Run the installer. No separate Python installation required. |
| Linux Mint, Ubuntu and Debian | **.deb** | Open in your package manager to resolve system dependencies. |
| Fedora and compatible RPM desktops | **.rpm** | Install with your package manager. |
| Other modern x86-64 Linux desktops | **.AppImage** | Grant execute permission and run. |

The AppImage and RPM target glibc 2.35 or newer and an X11 or XWayland desktop. Audio uses PulseAudio compatibility or ALSA. The Debian package depends on the distribution's Python, Qt and FluidSynth packages. Hardware and drivers vary by system.

On Linux, use `chmod +x ZedyKeys-*.AppImage` inside the download directory to enable execution. Windows binaries are unsigned. For systems without FUSE, run the AppImage with the `--appimage-extract-and-run` option.

For a source installation, choose the source archive below and follow the README inside it.
