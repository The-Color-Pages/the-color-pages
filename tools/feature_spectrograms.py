#!/usr/bin/env python3
"""Spectrograms and clips for the Weekend Feature on Inkspring's announcer.

The sounds come from Inkspring's own source of truth, tools/ink_sfx.py in the
inkspring repository, so the pictures show exactly what the cartridge plays.

  python3 tools/feature_spectrograms.py PATH/TO/inkspring

Writes assets/features/announcer/*.png (spectrograms, printed in ink on paper)
and *.mp3 (the clips, which needs ffmpeg). Needs numpy, scipy and matplotlib.
"""
import importlib.util
import pathlib
import subprocess
import sys
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy import signal

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "features" / "announcer"
PAPER, INK, MAGENTA, HAIR = "#faf6ec", "#161616", "#ec008c", "#cfc7b4"
NEWSPRINT = LinearSegmentedColormap.from_list("newsprint", [PAPER, "#b9b2a2", "#5b574f", INK])
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 9, "axes.edgecolor": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.facecolor": PAPER})

# The lines in the feature, as ink_sfx.py writes them: (syllable, start note, frames, end note, volume).
LINES = {
    "boom": ("BOOM SHAKALAKA!", [("b-o", 62, 11, 60, 14), ("sh-a", 69, 6), ("k-a", 69, 5), ("a", 74, 9, 73, 14), ("k-a", 67, 11, 61)], None,
             ["BOOM", "SHA", "KA", "LA", "KA"]),
    "heating": ("He's heating up!", [("h-e", 62, 6), ("h-i", 67, 8), ("i", 65, 5), ("u", 70, 13, 74)], "p",
                ["HE'S", "HEAT", "ING", "UP"]),
    "on_fire": ("He's on fire!", [("h-e", 64, 6), ("o", 66, 6), ("f-a", 74, 12, 72), ("e", 69, 14, 62, 10)], None,
                ["HE'S", "ON", "FI", "RE"]),
    "fatality": ("FATALITY!", [("f-a", 50, 10, 49, 14), ("t-a", 53, 11, 52, 15), ("i", 50, 7, None, 13), ("t-i", 46, 26, 42, 15)], None,
                 ["FA", "TAL", "I", "TY"]),
    "downtown": ("From downtown!", [("f-o", 60, 6), ("d-a", 67, 10, 66), ("t-a", 72, 19, 65, 14)], None,
                 ["FROM", "DOWN", "TOWN"]),
    "out_of_mind": ("OUT OF HIS MIND!", [("a", 70, 7, 71, 13), ("o", 65, 4), ("h-i", 65, 5), ("a", 73, 22, 59, 14)], None,
                    ["OUT", "OF", "HIS", "MIND"]),
    "pen": ("Is it the pen?", [("i", 62, 5), ("i", 62, 5), ("th-e", 64, 4), ("p-e", 66, 15, 73, 13)], None,
            ["IS", "IT", "THE", "PEN?"]),
}
NOTE = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"]


def load_sfx(repo):
    path = pathlib.Path(repo) / "tools" / "ink_sfx.py"
    spec = importlib.util.spec_from_file_location("ink_sfx", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def render_line(sfx, key):
    _, syls, tail, _ = LINES[key]
    steps = sfx.say(*syls, tail=tail)
    # Check the copy here matches the cartridge's: same steps as the sound of that name.
    name = {"downtown": None, "pen": None}.get(key, key.upper())
    if name:
        cart = next(s for s in sfx.SOUNDS if s[0] == name)[3]
        assert cart == steps, f"{key} differs from ink_sfx.py"
    else:
        caption = LINES[key][0]
        cart = next(s for s in sfx.SOUNDS if s[1] == caption)[3]
        assert cart == steps, f"{key} differs from ink_sfx.py"
    return sfx.render(steps), syls, tail


def spec_axes(ax, sfx, key, label_top=True, fmax=6000):
    audio, syls, tail = render_line(sfx, key)
    rate = sfx.RATE
    f, t, S = signal.spectrogram(audio, rate, window="hann", nperseg=1024, noverlap=1024 - 96)
    db = 10 * np.log10(S + 1e-12)
    db = np.clip(db, db.max() - 48, db.max())
    keep = f <= fmax
    ax.pcolormesh(t, f[keep] / 1000, db[keep], cmap=NEWSPRINT, shading="auto", rasterized=True)
    # Syllable boundaries and words.
    at = 0.0
    words = LINES[key][3]
    for (syl, *rest), word in zip(syls, words):
        frames = rest[1]
        start, end = at, at + frames / sfx.FPS
        ax.axvline(start, color=MAGENTA, lw=.8, alpha=.8)
        if label_top:
            ax.text((start + end) / 2, fmax / 1000 * 0.97, word, ha="center", va="top", color=MAGENTA,
                    fontsize=7.5, fontweight="bold", family="DejaVu Sans")
        at = end
    total = len(audio) / rate
    ax.set_xlim(0, min(total, at + 0.18))
    ax.set_ylim(0, fmax / 1000)
    ax.set_xlabel("seconds")
    for s in ax.spines.values():
        s.set_linewidth(1.2)
    return at


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)
    print("wrote", OUT / name)


def melody(ax, sfx, key):
    """The line as a singer would read it: each syllable a note, bending as the word does."""
    _, syls, _, words = LINES[key]
    at = 0.0
    lo, hi = 200, 0
    for (syl, midi, frames, *more), word in zip(syls, words):
        to = more[0] if more and more[0] is not None else midi
        cons = syl.rpartition("-")[0]
        before = sfx.CONSONANTS[cons][0] if cons else 0
        t0, t1, tv = at, at + frames / sfx.FPS, at + before / sfx.FPS
        if before:
            ax.fill_between([t0, tv], midi - .35, midi + .35, color=HAIR, hatch="////", edgecolor="#8a8475", lw=0)
        ax.plot([tv, t1], [midi, to], color=INK, lw=5, solid_capstyle="butt")
        ax.text((t0 + t1) / 2, max(midi, to) + 1.1, word, ha="center", fontsize=8.5, fontweight="bold",
                color=MAGENTA, family="DejaVu Sans")
        lo, hi = min(lo, midi, to), max(hi, midi, to)
        at = t1
    ticks = list(range(lo - 1, hi + 3))
    ax.set_yticks([m for m in ticks if NOTE[m % 12] in ("C", "E", "G", "A")])
    ax.set_yticklabels([f"{NOTE[m % 12]}{m // 12 - 1}" for m in ax.get_yticks()])
    ax.set_ylim(lo - 1.5, hi + 2.8)
    ax.set_xlim(0, at + 0.05)
    ax.grid(axis="y", color=HAIR, lw=.6)
    ax.set_axisbelow(True)
    ax.set_ylabel("pitch")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def main(repo):
    sfx = load_sfx(repo)
    # 1. The lead: BOOM SHAKALAKA as melody over spectrogram.
    fig, (a, b) = plt.subplots(2, 1, figsize=(6.4, 4.6), sharex=True, gridspec_kw={"height_ratios": [1, 1.6]})
    melody(a, sfx, "boom")
    end = spec_axes(b, sfx, "boom", label_top=False)
    b.set_ylabel("kHz")
    a.set_xlim(0, end + .12)
    a.set_title("BOOM SHAKALAKA!  ·  the melody (top) and what the speaker plays (bottom)", loc="left",
                fontsize=9.5, color=INK)
    fig.tight_layout()
    save(fig, "boom-shakalaka.png")

    # 2. One frame split in two: heating up, then on fire.
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.8), sharey=True)
    for ax, key in zip(axes, ("heating", "on_fire")):
        spec_axes(ax, sfx, key)
        ax.set_title(LINES[key][0], loc="left", fontsize=9.5)
    axes[0].set_ylabel("kHz")
    fig.tight_layout()
    save(fig, "heating-up-on-fire.png")

    # 3. Four more lines, four panes.
    fig, axes = plt.subplots(2, 2, figsize=(6.4, 4.4), sharey=True)
    for ax, key in zip(axes.flat, ("downtown", "pen", "out_of_mind", "fatality")):
        spec_axes(ax, sfx, key)
        ax.set_title(LINES[key][0], loc="left", fontsize=9.5)
    axes[0][0].set_ylabel("kHz"); axes[1][0].set_ylabel("kHz")
    fig.tight_layout()
    save(fig, "four-calls.png")

    # 4. Vowels by pulse width: the spectrum of each duty the announcer uses.
    fig, axes = plt.subplots(1, 3, figsize=(6.4, 2.3), sharey=True)
    f0, rate = 330.0, 44100
    t = np.arange(rate // 2) / rate
    for ax, (duty, vowel) in zip(axes, ((0.125, "12.5% · “ee”"), (0.25, "25% · “eh” and “ah”"), (0.5, "50% · “oh” and “oo”"))):
        wave = np.where((t * f0) % 1 < duty, 1.0, -1.0)
        spec = np.abs(np.fft.rfft(wave * np.hanning(len(wave))))
        freqs = np.fft.rfftfreq(len(wave), 1 / rate)
        db = 20 * np.log10(spec / spec.max() + 1e-9)
        harmonics = np.arange(1, 13)
        level = [db[np.argmin(abs(freqs - h * f0))] for h in harmonics]
        ax.vlines(harmonics, -60, level, color=INK, lw=3)
        ax.set_ylim(-60, 3)
        ax.set_xticks([1, 4, 8, 12])
        ax.set_xlabel("harmonic")
        ax.set_title(vowel, fontsize=9.5, loc="left")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("dB")
    fig.tight_layout()
    save(fig, "vowels-by-pulse-width.png")

    # The clips.
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("boom", "heating", "on_fire", "fatality", "downtown", "pen", "out_of_mind"):
            audio, *_ = render_line(sfx, name)
            wav = pathlib.Path(tmp) / f"{name}.wav"
            sfx.write_wav(wav, audio)
            mp3 = OUT / f"{name.replace('_', '-')}.mp3"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-ar", "44100",
                            "-b:a", "96k", str(mp3)], check=True)
            print("wrote", mp3)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
