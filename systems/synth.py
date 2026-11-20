"""Sintetizador chiptune procedural (numpy).

Gera toda a trilha sonora e efeitos do jogo em tempo de execução, sem arquivos
de áudio externos. Cada música é composta em loop perfeito (ecos e caudas que
passam do fim voltam para o começo).
"""
import numpy as np

SR = 44100
_rng_noise = np.random.default_rng(1234)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


def _env(n, a, d, s, r_samples_start, total):
    """Envelope ADSR: ataque a, decaimento d (segundos), sustain s, release a partir de r_samples_start."""
    a_n = max(1, int(a * SR))
    d_n = max(1, int(d * SR))
    env = np.full(total, s, dtype=np.float32)
    ia = min(a_n, total)
    env[:ia] = np.linspace(0, 1, a_n, dtype=np.float32)[:ia]
    if a_n < total:
        id_end = min(a_n + d_n, total)
        env[a_n:id_end] = np.linspace(1, s, d_n, dtype=np.float32)[: id_end - a_n]
    if r_samples_start < total:
        rel = total - r_samples_start
        start_level = env[r_samples_start]
        env[r_samples_start:] = np.linspace(start_level, 0, rel, dtype=np.float32)
    return env


def _smooth(x, k):
    if k <= 1:
        return x
    return np.convolve(x, np.ones(k, dtype=np.float32) / k, mode="same").astype(np.float32)


def tone(kind, freq, dur, vol=0.3, a=0.004, d=0.08, s=0.6, r=0.06, duty=0.5,
         vib=0.0, slide=0.0, soft=2):
    """Uma nota: kind = square|tri|saw|sine|noise. slide = semitons de glissando."""
    gate = int(dur * SR)
    total = gate + int(r * SR)
    t = np.arange(total, dtype=np.float32) / SR
    f = np.full(total, freq, dtype=np.float32)
    if slide:
        f *= 2 ** (np.linspace(0, slide, total, dtype=np.float32) / 12.0)
    if vib:
        f *= 1 + vib * np.sin(2 * np.pi * 5.5 * t) * np.clip(t * 4, 0, 1)
    ph = np.cumsum(f) / SR
    frac = ph % 1.0
    if kind == "square":
        x = np.where(frac < duty, 1.0, -1.0).astype(np.float32)
    elif kind == "tri":
        x = (2 * np.abs(2 * frac - 1) - 1).astype(np.float32)
    elif kind == "saw":
        x = (2 * frac - 1).astype(np.float32)
    elif kind == "noise":
        x = _rng_noise.uniform(-1, 1, total).astype(np.float32)
    else:
        x = np.sin(2 * np.pi * ph).astype(np.float32)
    x = _smooth(x, soft)
    return x * _env(total, a, d, s, gate, total) * vol


def layer(*xs):
    """Soma sinais de comprimentos diferentes."""
    n = max(len(x) for x in xs)
    out = np.zeros(n, dtype=np.float32)
    for x in xs:
        out[: len(x)] += x
    return out


def kick(vol=0.9):
    t = np.arange(int(0.32 * SR), dtype=np.float32) / SR
    f = 42 + 120 * np.exp(-t * 28)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8.5)
    x[:60] += _rng_noise.uniform(-0.4, 0.4, 60)
    return (x * vol).astype(np.float32)


def snare(vol=0.5):
    t = np.arange(int(0.22 * SR), dtype=np.float32) / SR
    n = _smooth(_rng_noise.uniform(-1, 1, len(t)).astype(np.float32), 2)
    body = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 35)
    return ((n * np.exp(-t * 18) * 0.7 + body * 0.5) * vol).astype(np.float32)


def hat(vol=0.18, open_=False):
    n_s = int((0.25 if open_ else 0.05) * SR)
    t = np.arange(n_s, dtype=np.float32) / SR
    n = _rng_noise.uniform(-1, 1, n_s).astype(np.float32)
    hp = n - _smooth(n, 5)
    return (hp * np.exp(-t * (14 if open_ else 75)) * vol).astype(np.float32)


class Mix:
    """Buffer estéreo em loop."""

    def __init__(self, seconds):
        self.n = int(seconds * SR)
        self.buf = np.zeros((self.n, 2), dtype=np.float32)

    def add(self, x, at, pan=0.0, bus=None):
        target = self.buf if bus is None else bus
        start = int(at * SR) % self.n
        l_gain = np.cos((pan + 1) * np.pi / 4)
        r_gain = np.sin((pan + 1) * np.pi / 4)
        remaining = x
        pos = start
        while len(remaining):
            chunk = remaining[: self.n - pos]
            target[pos:pos + len(chunk), 0] += chunk * l_gain
            target[pos:pos + len(chunk), 1] += chunk * r_gain
            remaining = remaining[len(chunk):]
            pos = 0

    def bus(self):
        return np.zeros((self.n, 2), dtype=np.float32)

    def echo_into(self, bus, delay, feedback=0.35, taps=4, cross=True):
        d = int(delay * SR)
        out = bus.copy()
        for i in range(1, taps + 1):
            shifted = np.roll(bus, d * i, axis=0) * (feedback ** i)
            if cross and i % 2 == 1:
                shifted = shifted[:, ::-1]
            out += shifted
        self.buf += out

    def render(self, peak=0.85):
        m = np.max(np.abs(self.buf)) or 1.0
        return self.buf * (peak / m)


def to_int16(stereo):
    return np.ascontiguousarray(np.clip(stereo, -1, 1) * 32767).astype(np.int16)


def mono_to_stereo(x, peak=0.8):
    m = np.max(np.abs(x)) or 1.0
    x = x / m * peak
    return np.stack([x, x], axis=1)


# ---------------------------------------------------------------- composição
A_MINOR = [57, 59, 60, 62, 64, 65, 67]  # A B C D E F G
SCALE = sorted({n + 12 * o for n in A_MINOR for o in range(-2, 4)})

CHORDS = {
    "Am": (45, [57, 60, 64]), "F": (41, [57, 60, 65]), "C": (48, [55, 60, 64]),
    "G": (43, [55, 59, 62]), "Em": (40, [55, 59, 64]), "E": (40, [56, 59, 64]),
    "Dm": (38, [57, 62, 65]),
}


def _melody_bar(chord, rhythm, lo, hi, seed, prev, end_on_root=False):
    rng = np.random.default_rng(seed)
    _, tones = CHORDS[chord]
    chord_pcs = {t % 12 for t in tones}
    scale = [n for n in SCALE if lo <= n <= hi]
    chord_notes = [n for n in scale if n % 12 in chord_pcs]
    notes = []
    p = prev
    for idx, (step, length) in enumerate(rhythm):
        strong = step in (0, 8) or (end_on_root and idx == len(rhythm) - 1)
        if strong:
            cands = sorted(chord_notes, key=lambda n: abs(n - p))[:3]
            p = int(rng.choice(cands))
            if end_on_root and idx == len(rhythm) - 1:
                roots = [n for n in chord_notes if n % 12 == CHORDS[chord][0] % 12] or chord_notes
                p = min(roots, key=lambda n: abs(n - p))
        else:
            i = scale.index(min(scale, key=lambda n: abs(n - p)))
            i = int(np.clip(i + rng.choice([-2, -1, -1, 1, 1, 2]), 0, len(scale) - 1))
            p = scale[i]
        notes.append((step, length, p))
    return notes, p


def compose_game():
    bpm = 148
    beat = 60 / bpm
    st = beat / 4
    bar = beat * 4
    sections = [
        ("intro", ["Am", "F", "C", "G"]),
        ("A", ["Am", "F", "C", "G", "Am", "F", "G", "E"]),
        ("B", ["F", "G", "Em", "Am", "F", "G", "E", "E"]),
        ("A2", ["Am", "F", "C", "G", "Am", "F", "G", "E"]),
        ("B2", ["F", "G", "Em", "Am", "Dm", "G", "E", "E"]),
    ]
    n_bars = sum(len(c) for _, c in sections)
    mix = Mix(n_bars * bar)
    lead_bus = mix.bus()

    rhy_a = [(0, 2), (2, 2), (4, 3), (7, 1), (8, 2), (10, 2), (12, 4)]
    rhy_a2 = [(0, 2), (2, 1), (3, 1), (4, 2), (6, 2), (8, 3), (11, 1), (12, 2), (14, 2)]
    rhy_b = [(0, 3), (3, 3), (6, 2), (8, 2), (10, 1), (11, 1), (12, 4)]
    rhy_b2 = [(0, 4), (4, 2), (6, 2), (8, 6), (14, 2)]

    bar_i = 0
    prev = 69
    for name, chords in sections:
        for k, ch in enumerate(chords):
            t0 = bar_i * bar
            root, tones = CHORDS[ch]
            last_of_section = k == len(chords) - 1

            # Baixo pulsante
            pattern = [0, 0, 12, 0, 0, 12, 0, 7]
            for i, off in enumerate(pattern):
                n = root + off
                b = layer(tone("tri", midi(n), st * 1.6, 0.42, d=0.05, s=0.7, r=0.03, soft=1),
                          tone("square", midi(n), st * 1.4, 0.07, duty=0.5, d=0.04, s=0.4, r=0.02, soft=6))
                mix.add(b, t0 + i * 2 * st, 0)

            # Arpejo em semicolcheias
            arp_notes = tones + [tones[0] + 12]
            seq = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 2, 1, 3, 2]
            arp_vol = 0.05 if name == "intro" else 0.065
            for i, s_idx in enumerate(seq):
                n = arp_notes[s_idx] + 12
                a = tone("square", midi(n), st * 0.7, arp_vol, duty=0.125, d=0.06, s=0.3, r=0.02, soft=3)
                mix.add(a, t0 + i * st, 0.45 if i % 2 else 0.25)

            # Bateria
            kicks = [0, 8] if name == "intro" else [0, 6, 8] if k % 2 else [0, 8, 10]
            for s in kicks:
                mix.add(kick(), t0 + s * st, 0)
            if name != "intro" or k >= 2:
                for s in (4, 12):
                    mix.add(snare(), t0 + s * st, 0.05)
            for s in range(0, 16, 2):
                mix.add(hat(0.14 if s % 4 else 0.09), t0 + s * st, -0.3)
            if not last_of_section:
                mix.add(hat(0.08, open_=True), t0 + 14 * st, 0.3)
            else:
                for s in (13, 14, 15):
                    mix.add(snare(0.35), t0 + s * st, 0.1 * (s - 14))

            # Melodia
            if name != "intro":
                if name in ("A", "A2"):
                    rhythm = rhy_a if k % 2 == 0 else rhy_a2
                    lo, hi, seed_base = 64, 81, 11
                else:
                    rhythm = rhy_b if k % 2 == 0 else rhy_b2
                    lo, hi, seed_base = 69, 86, 77
                phrase_pos = k % 4
                seed = seed_base * 100 + phrase_pos * 10 + sum(map(ord, ch))
                notes, prev = _melody_bar(ch, rhythm, lo, hi, seed, prev, end_on_root=(phrase_pos == 3))
                for step, length, n in notes:
                    dur = length * st * 0.92
                    lead = tone("square", midi(n), dur, 0.16, duty=0.25, a=0.006, d=0.12, s=0.55,
                                r=0.08, vib=0.006, soft=3)
                    mix.add(lead, t0 + step * st, -0.15, bus=lead_bus)
                    if name.endswith("2"):
                        harm = tone("tri", midi(n - 12), dur, 0.12, a=0.01, d=0.1, s=0.7, r=0.08, soft=1)
                        mix.add(harm, t0 + step * st, 0.3)
            bar_i += 1

    mix.buf += lead_bus
    mix.echo_into(lead_bus * 0.6, st * 3, feedback=0.35, taps=3)
    return to_int16(mix.render(0.8))


def compose_menu():
    bpm = 96
    beat = 60 / bpm
    st = beat / 4
    bar = beat * 4
    prog = ["Am", "F", "C", "G", "Am", "F", "Dm", "E"] * 2
    mix = Mix(len(prog) * bar)
    pluck_bus = mix.bus()
    penta = [n for n in SCALE if n % 12 in (9, 0, 2, 4, 7) and 69 <= n <= 88]
    p = 76
    for b_i, ch in enumerate(prog):
        t0 = b_i * bar
        root, tones = CHORDS[ch]
        # Pad suave
        for j, n in enumerate(tones + [tones[0] + 12]):
            pad = layer(tone("tri", midi(n), bar * 0.98, 0.075, a=0.35, d=0.4, s=0.8, r=0.5, vib=0.003, soft=1),
                        tone("saw", midi(n) * 1.004, bar * 0.98, 0.018, a=0.5, d=0.4, s=0.8, r=0.5, soft=12))
            mix.add(pad, t0, -0.5 + j * 0.33)
        # Baixo
        for i, (off, ln) in enumerate([(0, 6), (12, 2), (7, 4), (0, 4)]):
            start = [0, 6, 8, 12][i]
            mix.add(tone("tri", midi(root + off), ln * st * 0.95, 0.34, d=0.2, s=0.6, r=0.1, soft=1),
                    t0 + start * st, 0)
        # Pluck melódico (repete a cada 4 compassos com variação)
        local = np.random.default_rng(100 + b_i % 4 + (8 if b_i >= 8 and b_i % 4 == 3 else 0))
        steps = [0, 3, 6, 8, 10, 12, 14] if b_i % 2 == 0 else [0, 2, 4, 7, 10, 12]
        for s in steps:
            if local.random() < 0.18:
                continue
            chord_pcs = {t % 12 for t in tones}
            if s in (0, 8):
                cands = [n for n in penta if n % 12 in chord_pcs] or penta
            else:
                cands = [n for n in penta if abs(n - p) <= 5] or penta
            p = int(local.choice(cands))
            pl = layer(tone("sine", midi(p), st * 1.5, 0.22, a=0.002, d=0.25, s=0.0, r=0.1, soft=1),
                       tone("tri", midi(p + 12), st * 0.6, 0.05, a=0.002, d=0.1, s=0.0, r=0.05, soft=1))
            mix.add(pl, t0 + s * st, 0.2, bus=pluck_bus)
        # Groove leve
        mix.add(kick(0.55), t0, 0)
        mix.add(kick(0.4), t0 + 10 * st, 0)
        mix.add(snare(0.22), t0 + 8 * st, 0.1)
        for s in range(0, 16, 2):
            mix.add(hat(0.07 if s % 4 else 0.04), t0 + s * st, 0.35)
    mix.buf += pluck_bus
    mix.echo_into(pluck_bus * 0.8, st * 3, feedback=0.45, taps=5)
    return to_int16(mix.render(0.7))


# ---------------------------------------------------------------- efeitos
def _seq(notes, kind="square", vol=0.3, duty=0.5, gap=0.0):
    parts = []
    for n, dur in notes:
        x = tone(kind, midi(n), dur, vol, duty=duty, d=0.05, s=0.6, r=0.03, soft=2)
        parts.append(x[: int((dur + gap) * SR)] if gap >= 0 else x)
    return np.concatenate(parts)


def make_sfx():
    sfx = {}
    penta = [72, 74, 76, 79, 81, 84, 86, 88, 91, 93]
    for i, n in enumerate(penta):
        x = tone("square", midi(n), 0.045, 0.35, duty=0.25, d=0.03, s=0.5, r=0.02)
        y = tone("square", midi(n + 7), 0.07, 0.3, duty=0.25, d=0.05, s=0.3, r=0.04)
        sfx[f"eat{i}"] = np.concatenate([x, y])
    sfx["coin"] = np.concatenate([tone("square", midi(83), 0.06, 0.3, duty=0.5, s=0.8, r=0.0),
                                  tone("square", midi(88), 0.28, 0.3, duty=0.5, d=0.25, s=0.0, r=0.05)])
    sfx["golden"] = _seq([(84, 0.05), (88, 0.05), (91, 0.05), (96, 0.05), (100, 0.2)], vol=0.25, duty=0.125)
    sfx["slow"] = tone("tri", midi(84), 0.5, 0.5, slide=-24, vib=0.02, d=0.4, s=0.3, r=0.1)
    sfx["level_up"] = np.concatenate([
        _seq([(72, 0.08), (76, 0.08), (79, 0.08), (84, 0.08)], vol=0.25, duty=0.25),
        tone("square", midi(88), 0.35, 0.25, duty=0.25, vib=0.015, d=0.2, s=0.6, r=0.2),
    ])
    sfx["die"] = layer(tone("square", midi(55), 0.55, 0.35, slide=-24, duty=0.5, d=0.4, s=0.4, r=0.1, soft=4),
                       tone("noise", 1, 0.55, 0.35, d=0.3, s=0.1, r=0.1, soft=3))
    sfx["gameover"] = np.concatenate([
        _seq([(76, 0.16), (74, 0.16), (72, 0.16), (71, 0.16)], kind="square", vol=0.22, duty=0.5),
        tone("tri", midi(57), 0.9, 0.5, vib=0.02, d=0.6, s=0.5, r=0.4),
    ])
    sfx["click"] = tone("square", midi(84), 0.03, 0.2, duty=0.25, d=0.02, s=0.3, r=0.01)
    sfx["select"] = tone("square", midi(79), 0.025, 0.14, duty=0.125, d=0.02, s=0.3, r=0.01)
    sfx["confirm"] = _seq([(79, 0.05), (86, 0.09)], vol=0.22, duty=0.25)
    sfx["error"] = tone("square", midi(40), 0.18, 0.3, duty=0.5, d=0.1, s=0.6, r=0.05, soft=6)
    sfx["beep"] = tone("square", midi(81), 0.12, 0.3, duty=0.5, d=0.1, s=0.5, r=0.04)
    sfx["go"] = tone("square", midi(93), 0.35, 0.3, duty=0.5, d=0.2, s=0.6, r=0.1)
    sfx["pause"] = _seq([(84, 0.06), (79, 0.1)], vol=0.2, duty=0.25)
    sfx["buy"] = _seq([(84, 0.05), (88, 0.05), (91, 0.05), (96, 0.25)], vol=0.22, duty=0.5)
    sfx["combo"] = _seq([(91, 0.04), (96, 0.04), (103, 0.12)], vol=0.16, duty=0.125)
    return {k: to_int16(mono_to_stereo(v.astype(np.float32), 0.8)) for k, v in sfx.items()}


MUSIC = {"game": compose_game, "menu": compose_menu}
