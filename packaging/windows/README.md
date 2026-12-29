# Windows build notes

The shared application is in ../../src/zedykeys. The Windows MIDI backend passes short events into the Qt event queue and discards stale callbacks after disconnect. Linux continues to use ALSA raw MIDI.

- sound/TimGM6mb.sf2 is the unmodified Debian timgm6mb-soundfont bank by Tim Brechbill and David Bolton. See sound/NOTICE.txt and sound/GPL-2.txt.
- fonts/ contains unmodified Noto Sans and DejaVu files. The corresponding terms are included beside them.
- runtime_setup.py selects the Windows x64 archive from the latest official FluidSynth release, requires a 2.x tag and a matching SHA-256 digest, and keeps the release metadata and license notices in runtime/. To refresh the runtime, move that folder aside before rerunning setup.
- A build requires Python 3.11 x64, network access and a writable checkout. The output is an unsigned PyInstaller directory. No personal settings, MIDI recordings or GitHub credentials are required.
- Before public binary distribution, review all dependency licenses including PyQt5 and FluidSynth and choose a compatible project license. This repository does not assign a license to the author's original code.

For a hardware check, select the MIDI keyboard under Settings → Sound. Play a note with CC64 down, release the key, then lift the pedal. Verify the trail ends on key release, the audio continues until pedal release and the recording plays back the same way. Also test device reconnect and a custom SF2 path containing non-ASCII characters.
