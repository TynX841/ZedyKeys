AUDIO_DEFAULTS = dict(room_mix=5, velocity_ceiling=127, audio_buffer=1, limiter=True, normalize=True, bass=0, mid=0, treble=0, brightness=0, chorus=0)
AUDIO_RANGES = dict(room_mix=(0, 100), velocity_ceiling=(80, 127), audio_buffer=(0, 2), bass=(-12, 12), mid=(-12, 12), treble=(-12, 12), brightness=(-12, 12), chorus=(0, 100))
BUFFER_PROFILES = ((128, 2), (256, 3), (512, 3))

def audio_config(values):
    out = AUDIO_DEFAULTS.copy()
    for k, default in out.items():
        v = values.get(k, default)
        if type(v) is type(default):
            out[k] = max(AUDIO_RANGES[k][0], min(AUDIO_RANGES[k][1], v)) if k in AUDIO_RANGES else v
    return out
