"""Locomotive sounds for ForgedInAshes (TrainSound.cs plays them on the locomotive model).

Two recorded sources, both PUBLIC DOMAIN on Wikimedia Commons (no attribution required; credited in
Art/feSounds/CREDITS.md anyway):
  * "Steam engine.ogg" by aradlaw   https://commons.wikimedia.org/wiki/File:Steam_engine.ogg
    -> fe_train_chuff_1..6 (single exhaust beats cut from its steady 0.27 s run, 14..30 s)
  * "Parovoz sound.ogg" by Alex Alex Lep   https://commons.wikimedia.org/wiki/File:Parovoz_sound.ogg
    -> fe_train_whistle (the whole 3.4 s blast) and fe_train_toot (a short one)
Synthesized here (original): fe_train_roll_lp (wheels on jointed rail), fe_train_brake_lp (brake squeal),
fe_train_idle_lp (a standing engine: boiler simmer and the air pump).

The .ogg files are not in the repository. Download them to a folder and run, with Blender (its `aud` module decodes
Ogg Vorbis; numpy comes with it):
    blender -b --factory-startup --python Art/feSounds/make_train_sounds.py -- <folder with the two .ogg files>
Output: Art/feSounds/<name>.wav (mono, 44.1 kHz, 16 bit). FeBuild puts every wav of this folder in the bundle.
"""
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_sounds import SR, band, burst, decay, events, lfo, save  # noqa: E402

CHUFF_SRC = "Steam_engine.ogg"
WHISTLE_SRC = "Parovoz_sound.ogg"
# exhaust beats picked from the onset list of Steam_engine.ogg (strong, clean, not overlapping a stray noise)
CHUFF_AT = (14.870, 17.090, 19.275, 22.450, 26.980, 28.435)
CHUFF_LEN = 0.30


def load(path):
    """Mono float samples at SR from a .wav, or from an .ogg through Blender's aud."""
    if path.lower().endswith(".ogg"):
        import aud
        tmp = os.path.join(os.path.dirname(path), os.path.basename(path)[:-4] + "_dec.wav")
        aud.Sound(path).resample(SR, False).rechannel(1).write(
            tmp, rate=SR, channels=aud.CHANNELS_MONO, format=aud.FORMAT_S16, container=aud.CONTAINER_WAV,
            codec=aud.CODEC_PCM)
        path = tmp
    with wave.open(path) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1, path
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768


def highpass(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1.0 / np.sqrt(1.0 + (fc / np.maximum(f, 1.0)) ** 4)
    return np.fft.irfft(X, len(x))


def fade(x, fin, fout):
    x = x.copy()
    a, b = int(fin * SR), int(fout * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a) ** 2
    if b:
        x[-b:] *= np.linspace(1, 0, b) ** 2
    return x


def chuffs(src):
    x = highpass(load(src), 60.0)
    for k, t in enumerate(CHUFF_AT, 1):
        i0 = int((t - 0.012) * SR)
        c = x[i0:i0 + int(CHUFF_LEN * SR)]
        c = c * np.exp(-np.arange(len(c)) / (0.16 * SR))            # tail falls off before the next beat would start
        save("fe_train_chuff_%d" % k, fade(c, 0.004, 0.06), peak=0.85)


def whistle(src):
    x = highpass(load(src), 180.0)
    env = np.abs(x)
    on = int(np.argmax(env > 0.05 * env.max()))
    x = x[max(0, on - int(0.01 * SR)):]
    save("fe_train_whistle", fade(x, 0.01, 0.25), peak=0.9)
    n = int(0.85 * SR)                                                  # a short toot: the attack and 0.5 s of tone
    save("fe_train_toot", fade(x[:n], 0.01, 0.30), peak=0.9)


def roll():
    """Wheels on jointed rail, 4 s loop: rumble, a flat wheel tick and the clack-clack of each axle pair over a joint
    (every 1 s at the reference speed; TrainSound raises the pitch with speed)."""
    T = 4.0
    rng = np.random.default_rng(301)
    n = int(T * SR)
    x = band(T, 30, 160, rng, tilt=-6) * 0.55 * lfo(T, 0.5, 0.15)
    x += band(T, 300, 1800, rng, tilt=-4) * 0.12 * lfo(T, 1.0, 0.3)
    hit = lambda k: (burst(rng, 6000, 0.035, 80, 900) * 0.9 + burst(rng, 6000, 0.012, 1500, 5000) * 0.35)
    times = []
    for j in range(4):
        times += [j * 1.0, j * 1.0 + 0.16, j * 1.0 + 0.52, j * 1.0 + 0.68]          # two bogies, two axles each
    x += events(T, times, hit, 6000) * 1.6
    x += events(T, [0.33 + 0.5 * j for j in range(8)], lambda k: burst(rng, 1500, 0.01, 200, 2500), 1500) * 0.25
    save("fe_train_roll_lp", x[:n], peak=0.7)


def brake():
    """Brake squeal, 3 s loop: two drifting tones over grinding noise."""
    T = 3.0
    rng = np.random.default_rng(302)
    t = np.arange(int(T * SR)) / SR
    x = np.zeros_like(t)
    for f, a, m in ((2650.0, 1.0, 1.0), (3920.0, 0.45, 2.0)):
        fq = round(f * T) / T
        wob = 6.0 * np.sin(2 * np.pi * (m / T) * t)                     # whole cycles: the loop stays seamless
        x += a * np.sin(2 * np.pi * fq * t + wob) * lfo(T, 2.0 / T * 3, 0.35)
    x += band(T, 400, 6000, rng, tilt=-3) * 0.35
    save("fe_train_brake_lp", x, peak=0.5)


def idle():
    """A standing engine, 3.2 s loop: boiler simmer (soft hiss), a low firebox roar and the air pump's double beat."""
    T = 3.2
    rng = np.random.default_rng(303)
    x = band(T, 1500, 9000, rng, tilt=-2) * 0.10 * lfo(T, 0.3, 0.2)
    x += band(T, 25, 120, rng, tilt=-6) * 0.30 * lfo(T, 0.6, 0.25)
    pump = lambda k: burst(rng, 9000, 0.06, 60, 700) * (1.0 if k % 2 == 0 else 0.7) + burst(rng, 9000, 0.03, 2000, 6000) * 0.3
    x += events(T, [0.10, 0.48, 1.70, 2.08], pump, 9000) * 0.9
    save("fe_train_idle_lp", x, peak=0.6)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if not argv:
        raise SystemExit("pass the folder that holds %s and %s" % (CHUFF_SRC, WHISTLE_SRC))
    src = argv[0]
    chuffs(os.path.join(src, CHUFF_SRC))
    whistle(os.path.join(src, WHISTLE_SRC))
    roll()
    brake()
    idle()
