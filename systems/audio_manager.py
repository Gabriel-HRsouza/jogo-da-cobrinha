import pygame
import os

class AudioManager:
    def __init__(self):
        pygame.mixer.init()
        self.sounds = {}
        self.music_loaded = False
        self.music_volume = 0.5
        self.sfx_volume = 0.5
        
        # Load sounds if they exist
        self.load_sound('eat', 'assets/sounds/eat.wav')
        self.load_sound('die', 'assets/sounds/die.wav')
        self.load_sound('coin', 'assets/sounds/coin.wav')
        self.load_sound('level_up', 'assets/sounds/level_up.wav')
        self.load_sound('powerup', 'assets/sounds/powerup.wav')
        self.load_sound('click', 'assets/sounds/click.wav')
        
    def load_sound(self, name, path):
        if os.path.exists(path):
            try:
                self.sounds[name] = pygame.mixer.Sound(path)
            except:
                print(f"Failed to load sound {path}")
        else:
            self.sounds[name] = None # Placeholder so it doesn't crash

    def play_sound(self, name):
        if name in self.sounds and self.sounds[name]:
            self.sounds[name].set_volume(self.sfx_volume)
            self.sounds[name].play()

    def set_volumes(self, sfx_vol, music_vol):
        self.sfx_volume = sfx_vol
        self.music_volume = music_vol
        pygame.mixer.music.set_volume(music_vol)

    def play_music(self, path):
        if os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(self.music_volume)
                pygame.mixer.music.play(-1)
                self.music_loaded = True
            except:
                print(f"Failed to load music {path}")
                
    def stop_music(self):
        if self.music_loaded:
            pygame.mixer.music.stop()
