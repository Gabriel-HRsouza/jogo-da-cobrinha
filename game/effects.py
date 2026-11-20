import math
import random
import pygame

from config import font

MAX_PARTICLES = 700


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "color", "gravity", "life", "max_life", "size", "square")

    def __init__(self, x, y, color, speed, life, angle=None, gravity=0.0):
        self.x, self.y = x, y
        self.color = color
        if angle is None:
            angle = random.uniform(0, math.pi * 2)
        v = random.uniform(speed * 0.4, speed * 1.4)
        self.vx = math.cos(angle) * v
        self.vy = math.sin(angle) * v
        self.gravity = gravity
        self.life = self.max_life = life * random.uniform(0.7, 1.2)
        self.size = random.uniform(2, 6)
        self.square = random.random() < 0.5

    def update(self, dt):
        self.vy += self.gravity * dt * 60
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        f = 0.94 ** (dt * 60)
        self.vx *= f
        self.vy *= f
        self.life -= dt

    def draw(self, surface):
        k = self.life / self.max_life
        if k <= 0:
            return
        s = max(1, int(self.size * k))
        c = (int(self.color[0] * (0.4 + 0.6 * k)), int(self.color[1] * (0.4 + 0.6 * k)),
             int(self.color[2] * (0.4 + 0.6 * k)))
        if self.square:
            pygame.draw.rect(surface, c, (int(self.x) - s, int(self.y) - s, s * 2, s * 2))
        else:
            pygame.draw.circle(surface, c, (int(self.x), int(self.y)), s)


class FloatingText:
    def __init__(self, x, y, text, color, size=12):
        self.x, self.y = x, y
        self.text, self.color, self.size = text, color, size
        self.life = self.max_life = 1.0

    def update(self, dt):
        self.y -= 45 * dt
        self.life -= dt

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha = max(0, int(255 * min(1, self.life / self.max_life * 1.5)))
        img = font(self.size).render(self.text, True, self.color)
        sh = font(self.size).render(self.text, True, (0, 0, 0))
        img.set_alpha(alpha)
        sh.set_alpha(alpha)
        r = img.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(sh, r.move(2, 2))
        surface.blit(img, r)


class Banner:
    """Texto grande no centro da tela (LEVEL UP!, COMBO x10...)."""

    def __init__(self, text, color, size=28, life=1.4, sub=None):
        self.text, self.color, self.size, self.sub = text, color, size, sub
        self.life = self.max_life = life

    def update(self, dt):
        self.life -= dt

    def draw(self, surface):
        if self.life <= 0:
            return
        age = self.max_life - self.life
        scale = min(1.0, 0.4 + age * 5) if age < 0.15 else 1.0 + 0.04 * math.sin(age * 12)
        alpha = int(255 * min(1.0, self.life / 0.4))
        img = font(self.size).render(self.text, True, self.color)
        img = pygame.transform.rotozoom(img, 0, scale)
        sh = font(self.size).render(self.text, True, (0, 0, 0))
        sh = pygame.transform.rotozoom(sh, 0, scale)
        img.set_alpha(alpha)
        sh.set_alpha(alpha)
        w, h = surface.get_size()
        r = img.get_rect(center=(w // 2, h // 2 - 40))
        surface.blit(sh, r.move(3, 3))
        surface.blit(img, r)
        if self.sub:
            s = font(12).render(self.sub, True, (230, 230, 230))
            s.set_alpha(alpha)
            surface.blit(s, s.get_rect(center=(w // 2, r.bottom + 18)))


class EffectsManager:
    def __init__(self):
        self.particles = []
        self.floating_texts = []
        self.banners = []
        self.shake_time = 0.0
        self.shake_intensity = 0
        self.flash = 0.0
        self.flash_color = (255, 255, 255)
        self.particles_enabled = True
        self.shake_enabled = True

    def clear(self):
        self.particles.clear()
        self.floating_texts.clear()
        self.banners.clear()
        self.shake_time = 0
        self.flash = 0

    def _add(self, p):
        if self.particles_enabled and len(self.particles) < MAX_PARTICLES:
            self.particles.append(p)

    def add_explosion(self, x, y, color, count=20):
        for _ in range(count):
            self._add(Particle(x, y, color, speed=4, life=0.6, gravity=0.15))

    def add_ring(self, x, y, color, count=24, speed=5):
        for i in range(count):
            self._add(Particle(x, y, color, speed=speed, life=0.5, angle=i * 2 * math.pi / count))

    def add_death_explosion(self, snake_body, tile_size, color, y_offset=0):
        for segment in snake_body:
            x = segment[0] * tile_size + tile_size // 2
            y = segment[1] * tile_size + tile_size // 2 + y_offset
            for _ in range(4):
                self._add(Particle(x, y, color, speed=6, life=1.4, gravity=0.3))

    def add_floating_text(self, x, y, text, color=(255, 255, 255), size=12):
        self.floating_texts.append(FloatingText(x, y, text, color, size))

    def add_banner(self, text, color, size=28, life=1.4, sub=None):
        self.banners = []  # o novo substitui o anterior
        self.banners.append(Banner(text, color, size, life, sub))

    def screen_shake(self, duration, intensity):
        if self.shake_enabled:
            self.shake_time = max(self.shake_time, duration)
            self.shake_intensity = max(intensity, self.shake_intensity if self.shake_time > 0 else 0)

    def screen_flash(self, color=(255, 255, 255), amount=0.6):
        self.flash = amount
        self.flash_color = color

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for t in self.floating_texts:
            t.update(dt)
        self.floating_texts = [t for t in self.floating_texts if t.life > 0]
        for b in self.banners:
            b.update(dt)
        self.banners = [b for b in self.banners if b.life > 0]
        if self.shake_time > 0:
            self.shake_time -= dt
            if self.shake_time <= 0:
                self.shake_intensity = 0
        self.flash = max(0.0, self.flash - dt * 2.5)

    def get_shake_offset(self):
        if self.shake_time > 0 and self.shake_intensity > 0:
            k = min(1.0, self.shake_time * 3)
            i = max(1, int(self.shake_intensity * k))
            return random.randint(-i, i), random.randint(-i, i)
        return 0, 0

    def draw(self, surface):
        for p in self.particles:
            p.draw(surface)
        for t in self.floating_texts:
            t.draw(surface)

    def draw_overlay(self, surface):
        for b in self.banners:
            b.draw(surface)
        if self.flash > 0:
            s = pygame.Surface(surface.get_size())
            s.fill(self.flash_color)
            s.set_alpha(int(150 * self.flash))
            surface.blit(s, (0, 0))
