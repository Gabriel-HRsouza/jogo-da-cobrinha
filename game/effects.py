import pygame
import random
import math

class Particle:
    def __init__(self, x, y, color, speed, life, angle=None, gravity=0.0):
        self.x = x
        self.y = y
        self.color = color
        
        if angle is None:
            angle = random.uniform(0, math.pi * 2)
            
        velocity = random.uniform(speed * 0.5, speed * 1.5)
        self.vx = math.cos(angle) * velocity
        self.vy = math.sin(angle) * velocity
        
        self.gravity = gravity
        self.life = life
        self.max_life = life
        self.size = random.uniform(3, 8)
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-180, 180)
        self.shape = random.choice(["circle", "rect"])

    def update(self, dt):
        self.vy += self.gravity * dt
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        
        # Friction
        self.vx *= 0.95
        self.vy *= 0.95
        
        self.rotation += self.rot_speed * dt
        self.life -= dt
        
    def draw(self, surface):
        if self.life > 0:
            alpha = max(0, int(255 * (self.life / self.max_life)))
            current_size = max(0, self.size * (self.life / self.max_life))
            
            s = pygame.Surface((int(self.size*2), int(self.size*2)), pygame.SRCALPHA)
            color_with_alpha = (*self.color[:3], alpha)
            
            if self.shape == "circle":
                pygame.draw.circle(s, color_with_alpha, (int(self.size), int(self.size)), int(current_size))
            else:
                rect = pygame.Rect(0, 0, int(current_size*2), int(current_size*2))
                rect.center = (int(self.size), int(self.size))
                pygame.draw.rect(s, color_with_alpha, rect)
                
            # Rotate surface
            rotated = pygame.transform.rotate(s, self.rotation)
            surface.blit(rotated, (int(self.x) - rotated.get_width()//2, int(self.y) - rotated.get_height()//2))

class FloatingText:
    def __init__(self, x, y, text, color, font):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.font = font
        self.life = 1.0
        self.max_life = 1.0
        
    def update(self, dt):
        self.y -= 50 * dt
        self.life -= dt
        
    def draw(self, surface):
        if self.life > 0:
            alpha = max(0, int(255 * (self.life / self.max_life)))
            rendered = self.font.render(self.text, True, self.color)
            rendered.set_alpha(alpha)
            surface.blit(rendered, (int(self.x), int(self.y)))

class EffectsManager:
    def __init__(self):
        self.particles = []
        self.floating_texts = []
        self.shake_time = 0
        self.shake_intensity = 0
        
        try:
            self.font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 16)
        except:
            self.font = pygame.font.Font(None, 24)

    def add_explosion(self, x, y, color, count=20):
        # Fruit eat explosion
        for _ in range(count):
            self.particles.append(Particle(x, y, color, speed=5, life=0.6, gravity=0.2))
            
    def add_death_explosion(self, snake_body, tile_size, color):
        # Massive explosion for each snake segment when dying
        for segment in snake_body:
            x = segment[0] * tile_size + tile_size//2
            y = segment[1] * tile_size + tile_size//2
            # 5 particles per segment
            for _ in range(5):
                self.particles.append(Particle(x, y, color, speed=8, life=1.5, gravity=0.4))

    def add_floating_text(self, x, y, text, color=(255, 255, 255)):
        self.floating_texts.append(FloatingText(x, y, text, color, self.font))

    def screen_shake(self, duration, intensity):
        self.shake_time = duration
        self.shake_intensity = intensity

    def update(self, dt):
        for p in self.particles[:]:
            p.update(dt)
            if p.life <= 0:
                self.particles.remove(p)
                
        for t in self.floating_texts[:]:
            t.update(dt)
            if t.life <= 0:
                self.floating_texts.remove(t)
                
        if self.shake_time > 0:
            self.shake_time -= dt

    def get_shake_offset(self):
        if self.shake_time > 0:
            dx = random.randint(-self.shake_intensity, self.shake_intensity)
            dy = random.randint(-self.shake_intensity, self.shake_intensity)
            return dx, dy
        return 0, 0

    def draw(self, surface):
        for p in self.particles:
            p.draw(surface)
        for t in self.floating_texts:
            t.draw(surface)
