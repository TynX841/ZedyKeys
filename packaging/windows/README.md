# Windows build notes

The shared application is in ../../src/zedykeys. The Windows MIDI backend passes short events into the Qt event queue and discards stale callbacks after disconnect. Linux continues to use ALSA raw MIDI.

- sound/TimGM6mb.sf2 is the unmodified Debian timgm6mb-soundfont bank by Tim Brechbill and David Bolton. See sound/NOTICE.txt and sound/GPL-2.txt.
- fonts/ contains unmodified Noto Sans and DejaVu files. The corresponding terms are included beside them.
- A build requires Python 3.11 x64, Visual Studio C++ Build Tools, network access and a writable checkout. The output is an unsigned PyInstaller directory. No personal settings, MIDI recordings or GitHub credentials are required.
- ZedyKeys original code is GPL-3.0-or-later. See ../../LICENSE and ../../docs/licensing.md for the project and dependency notices. Check corresponding source and redistribution obligations for bundled dependencies before publishing binaries.

For a hardware check, select the MIDI keyboard under Settings → Sound. Play a note with CC64 down, release the key, then lift the pedal. Verify the trail ends on key release, the audio continues until pedal release and the recording plays back the same way. Also test device reconnect and a custom SF2 path containing non-ASCII characters.
