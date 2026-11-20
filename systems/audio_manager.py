"""Áudio: efeitos e músicas gerados pelo sintetizador procedural (systems/synth.py).

As músicas são compostas numa thread em segundo plano para o jogo abrir na hora;
assim que ficam prontas, começam a tocar com fade-in.
"""
import threading
import pygame

try:
    import numpy  # noqa: F401
    from systems import synth
    HAS_SYNTH = True
except Exception as e:  # numpy ausente
    print(f"[áudio] sintetizador indisponível ({e}); jogo ficará sem som.")
    HAS_SYNTH = False


class AudioManager:
    MUSIC_CHANNELS = (0, 1)

    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.sounds = {}
        self.music_volume = 0.5
        self.sfx_volume = 0.6
        self.duck = 1.0
        self._raw_tracks = {}
        self._tracks = {}
        self._lock = threading.Lock()
        self.current = None
        self.wanted = None
        self._active_ch = 0
        if not self.ok or not HAS_SYNTH:
            self.ok = False
            return
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(2)
        self.channels = [pygame.mixer.Channel(i) for i in self.MUSIC_CHANNELS]
        for name, arr in synth.make_sfx().items():
            self.sounds[name] = self._make_sound(arr)
        threading.Thread(target=self._compose_all, daemon=True).start()

    def _make_sound(self, arr):
        freq, size, chans = pygame.mixer.get_init()
        if chans == 1:
            arr = arr[:, 0].copy()
        return pygame.sndarray.make_sound(arr)

    def _compose_all(self):
        for name in ("menu", "game"):
            try:
                data = synth.MUSIC[name]()
                with self._lock:
                    self._raw_tracks[name] = data
            except Exception as e:
                print(f"[áudio] falha ao compor '{name}': {e}")

    # ------------------------------------------------------------------ sfx
    def play_sound(self, name, volume=1.0):
        if not self.ok:
            return
        snd = self.sounds.get(name)
        if snd:
            ch = snd.play()
            if ch:
                ch.set_volume(self.sfx_volume * volume)

    def play_eat(self, combo):
        idx = max(0, min(9, combo - 1))
        self.play_sound(f"eat{idx}")

    # ---------------------------------------------------------------- música
    def set_volumes(self, sfx_vol, music_vol):
        self.sfx_volume = sfx_vol
        self.music_volume = music_vol
        self._apply_music_volume()

    def _apply_music_volume(self):
        if self.ok and self.current:
            self.channels[self._active_ch].set_volume(self.music_volume * self.duck)

    def set_duck(self, ducked):
        self.duck = 0.35 if ducked else 1.0
        self._apply_music_volume()

    def play_music(self, name):
        """Pede uma música ('menu' ou 'game'). Também aceita caminhos antigos."""
        if isinstance(name, str) and name.endswith(".wav"):
            name = "game"
        self.wanted = name

    def stop_music(self, fade_ms=600):
        self.wanted = None
        if self.ok and self.current:
            self.channels[self._active_ch].fadeout(fade_ms)
            self.current = None

    def update(self):
        if not self.ok:
            return
        with self._lock:
            for name, arr in list(self._raw_tracks.items()):
                self._tracks[name] = self._make_sound(arr)
            self._raw_tracks.clear()
        if self.wanted and self.wanted != self.current and self.wanted in self._tracks:
            old = self.channels[self._active_ch]
            if self.current:
                old.fadeout(500)
            self._active_ch = 1 - self._active_ch
            ch = self.channels[self._active_ch]
            ch.set_volume(self.music_volume * self.duck)
            ch.play(self._tracks[self.wanted], loops=-1, fade_ms=900)
            self.current = self.wanted
