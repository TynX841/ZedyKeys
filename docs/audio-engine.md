# Native audio 0.9.11

## Reproduction on Linux

Run `make test` and `bash tools/check_audio.sh /path/to/piano.sf2`. The latter builds standalone probes with GCC, runs sanitizers and generates test WAVs in build/audio. It defaults to TimGM6mb. The program writes stereo 16-bit WAV at 48 kHz. Measurements are taken before file quantization. For your own timed events use `build/audio/render bank.sf2 notes.txt take.wav`. Each whitespace-separated row gives a nonnegative frame, channel 0–31, MIDI key and velocity. Velocity zero releases the key. Key -1 sets CC64. Rows are sorted by frame. The final row gets at least three seconds of tail. Dense mode omits the WAV unless an output path is supplied.

## Integration

One Qt producer, one native consumer. The 4096-slot queue accepts monotonically ordered absolute sample frames through zk_event_at (0 on, 1 off, 2 CC, 3 quiet) and zk_config_at. zk_frame reports the next unclaimed block. Immediate calls use that frontier. Late events start at the next available frame. Out-of-order submissions return -2. Overflow returns -1 and requests all sounds off. Do not mix future submissions with earlier immediate events. The existing Qt sequencer still dispatches on its own timer, so original MIDI timestamps can have GUI jitter. Offline zk_render/zk_process require a stopped driver. Bank loading happens on the control thread, with device restart at the swap. Avoid switching banks during performance.

The internal clock is 48 kHz. The default 256-frame block is 5.33 ms. The look-ahead delay adds 2 ms. Linux uses SDL2 stereo float and Windows uses waveOut PCM16. No Python or locks in the audio callback. FTZ and DAZ are enabled for x86 SSE rendering. The bank retains preloaded PCM16 and optional low bytes. Cubic interpolation respects sample and loop bounds. The sin-based metronome stays below Nyquist. Extreme sample transpositions are not band-limited resampling.

Fixed per-region headroom replaces gain dependent on voice count. There are 256 primary slots plus 256 short retirement slots. Released samples retire first, then sustained, then held. Retiring samples continue for 192 frames. Pathological bursts beyond the reserve can replace a retirement slot. Neighboring velocity layers blend across up to eight velocity values. Existing velocity caps are retained. The protective output ceiling remains active when the optional limiter is off. The indicator then reports overload before the safety stage.

No UI change. With the app closed set room_mix in ~/.config/zedykeys/settings.json to an integer 0–100, default 5. Zero is dry. The native API exposes zk_wet. Release times denote -60 dB from note-off, before reverb. MIDI 24, 60 and 89 target 950, 320 and 112 ms. Voice retirement at -80 dB took 1269, 432 and 149 ms in the looped fixture. Keys 90 and above decay without dampers. Short unlooped recordings can finish earlier.

## Measurements

Linux x86-64, GCC -O3, TimGM6mb, offline 256-frame blocks. 128-note median/p99 in ms, 88-key peak, overload peak / maximum adjacent stereo-channel sample change, staccato last sample above 1e-5 after key-up in ms. Runs vary with host scheduling. Overload uses 16 identical C4 samples on separate channels at velocity 127 and boosted EQ with the optional limiter disabled.

|Stage|128 median/p99|88 peak|Overload peak / jump|Tail|
|---|---|---|---|---|
|0.9.10|0.228 / 0.420|0.296|1 / 0.2614|14|
|Queue and 48 kHz|0.220 / 0.441|0.296|1 / 0.2421|13.9|
|Gain and layers|0.218 / 0.317|0.238|0.89125 / 0.0719|46.8|
|Cubic and retirement|0.362 / 0.917|0.242|0.89125 / 0.0718|46.9|
|Damping and room|0.426 / 0.746|0.216|0.89118 / 0.0716|409.9|
|Interior sample fast path|0.366 / 0.703|0.217|0.89118 / 0.0716|406.1|

Baseline had an 8–12 ms forced release, single-layer selection and a hard clamp when the limiter was disabled (32726 full-scale channel samples). The old shared lock could stall rendering for 9.18 ms when held deliberately for 9 ms. Unforced baseline did not reproduce a hardware dropout. No physical device or Salamander file was available. The final overload has zero full-scale samples. Global steal-case jump rose from 0.0250 to 0.0320 with the changed mix. In a separate same-state A/B test the first stolen output sample and preceding lookahead differed by at most 4.66e-10. This does not certify inaudibility.

The first dense pass had 21 wall deadline misses, the optimized pass had 7. These are offline timing overruns, not measured device underruns. The 128-voice final probe used 13.2% of its budget at p99. One earlier run had a 6.02 ms outlier. The stress workload sends 96 strikes per second with pedal changes for ten simulated minutes, followed by a drain. RSS is in KiB. No NaNs, no hard clips, no stuck voices after drain. ASan (detect_leaks=0), UBSan and TSan passed concurrent checks. LeakSanitizer could not inspect processes in this sandbox. Nine application suites passed. No new sample library. The amd64 package grew from 70188 to 73076 bytes. No Windows hardware run.

Final standalone measurements

```
128 peak 0.33426 jump 0.0214624 full 0 p50/p99/max_us 365.966 702.738 2135.92 cpuMax_us 2136.68 cpuOver 0 late 0 voices 128 end 128 last_ms 2999.98 rssKiB 7868 7896
88 peak 0.217191 jump 0.0188623 full 0 p50/p99/max_us 245.876 470.571 1044.72 cpuMax_us 1045.36 cpuOver 0 late 0 voices 88 end 88 last_ms 2999.98 rssKiB 7872 7900
short peak 0.0199652 jump 0.00142016 full 0 p50/p99/max_us 4.116 10.536 50.495 cpuMax_us 50.876 cpuOver 0 late 0 voices 1 end 0 last_ms 506.083 rssKiB 7876 7904
hot peak 0.891177 jump 0.071554 full 0 p50/p99/max_us 47.741 76.995 108.882 cpuMax_us 111.056 cpuOver 0 late 0 voices 16 end 16 last_ms 2999.98 rssKiB 7872 7900
steal peak 0.410956 jump 0.0319581 full 0 p50/p99/max_us 726.974 1037.02 1096.16 cpuMax_us 1096.58 cpuOver 0 late 0 voices 262 end 256 last_ms 2999.98 rssKiB 7872 7900
dense peak 0.163363 jump 0.0105827 full 0 p50/p99/max_us 579.895 1060.04 17182.8 cpuMax_us 14974.9 cpuOver 24 late 25 voices 259 end 0 last_ms 600000 rssKiB 10568 10596
```
