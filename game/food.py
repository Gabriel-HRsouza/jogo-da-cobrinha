import math
import random
import pygame

FOOD_TYPES = {
    "apple":  {"color": (255, 60, 80),   "points": 1, "xp": 50,  "coins": 5},
    "golden": {"color": (255, 215, 0),   "points": 5, "xp": 150, "coins": 15},
    "coin":   {"color": (230, 230, 240), "points": 2, "xp": 50,  "coins": 30},
    "slow":   {"color": (90, 180, 255),  "points": 1, "xp": 60,  "coins": 5},
}


class Food:
    def __init__(self, grid_width, grid_height, tile_size, ttl=None):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.tile_size = tile_size
        self.position = (0, 0)
        self.ttl = ttl          # tempo de vida (itens bônus somem)
        self.age = 0.0
        self.set_type("apple")
        self.spawn(grid_width, grid_height, [])

    def set_type(self, kind):
        if kind not in FOOD_TYPES:
            kind = "apple"
        self.type = kind
        info = FOOD_TYPES[kind]
        self.color = info["color"]
        self.points = info["points"]
        self.xp = info["xp"]
        self.coins = info["coins"]

    def spawn(self, grid_width, grid_height, snake_body, blocked=(), kind=None):
        self.grid_width = grid_width
        self.grid_height = grid_height
        taken = set(snake_body) | set(blocked)
        free_count = grid_width * grid_height - len(taken)
        if free_count <= 0:
            return False
        for _ in range(2000):
            x = random.randint(0, grid_width - 1)
            y = random.randint(0, grid_height - 1)
            if (x, y) not in taken:
                break
        else:
            free = [(x, y) for x in range(grid_width) for y in range(grid_height) if (x, y) not in taken]
            x, y = random.choice(free)
        self.position = (x, y)
        self.age = 0.0
        if kind is None:
            r = random.random()
            kind = "golden" if r < 0.05 else "coin" if r < 0.10 else "slow" if r < 0.13 else "apple"
        self.set_type(kind)
        return True

    def update(self, dt):
        self.age += dt
        return self.ttl is None or self.age < self.ttl

    def draw(self, surface):
        ts = self.tile_size
        t = pygame.time.get_ticks() / 1000.0
        x = self.position[0] * ts
        y = self.position[1] * ts
        # Itens bônus piscam quando estão para sumir
        if self.ttl is not None and self.ttl - self.age < 2.0 and int(t * 10) % 2 == 0:
            return
        bob = math.sin(t * 4 + self.position[0]) * 2
        spawn_scale = min(1.0, self.age * 6)
        cx, cy = x + ts / 2, y + ts / 2 + bob
        r = (ts / 2) * spawn_scale

        # Brilho pulsante
        glow_r = int(r + 6 + 2 * math.sin(t * 6))
        if glow_r > 0:
            g = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
            pygame.draw.circle(g, (*self.color, 50), (glow_r, glow_r), glow_r)
            surface.blit(g, (cx - glow_r, cy - glow_r))
        if r < 2:
            return

        if self.type == "apple":
            pygame.draw.circle(surface, (150, 20, 35), (cx + 1, cy + 2), r)
            pygame.draw.circle(surface, self.color, (cx, cy), r - 1)
            pygame.draw.circle(surface, (255, 170, 180), (cx - r / 3, cy - r / 3), max(1, r / 4))
            pygame.draw.line(surface, (110, 70, 30), (cx, cy - r + 2), (cx + 1, cy - r - 3), 2)
            pygame.draw.ellipse(surface, (60, 210, 80), (cx + 1, cy - r - 4, 7, 4))
        elif self.type == "golden":
            pts = []
            for i in range(10):
                ang = -math.pi / 2 + i * math.pi / 5 + t
                rr = r + 1 if i % 2 == 0 else r * 0.45
                pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
            pygame.draw.polygon(surface, (200, 140, 0), [(px + 1, py + 1) for px, py in pts])
            pygame.draw.polygon(surface, self.color, pts)
            pygame.draw.circle(surface, (255, 255, 220), (cx - 2, cy - 2), 2)
        elif self.type == "coin":
            squash = abs(math.cos(t * 3))
            w = max(3, int(2 * r * squash))
            rect = pygame.Rect(0, 0, w, int(2 * r))
            rect.center = (cx, cy)
            pygame.draw.ellipse(surface, (170, 120, 0), rect.move(1, 1))
            pygame.draw.ellipse(surface, (255, 210, 60), rect)
            if w > 8:
                pygame.draw.ellipse(surface, (255, 240, 160), rect.inflate(-6, -6), 2)
        elif self.type == "slow":
            pygame.draw.circle(surface, (30, 60, 120), (cx + 1, cy + 1), r)
            pygame.draw.circle(surface, self.color, (cx, cy), r - 1)
            pygame.draw.circle(surface, (230, 245, 255), (cx, cy), r - 4)
            ang = t * 2
            pygame.draw.line(surface, (20, 40, 90), (cx, cy), (cx + math.cos(ang) * (r - 6), cy + math.sin(ang) * (r - 6)), 2)
            pygame.draw.line(surface, (20, 40, 90), (cx, cy), (cx, cy - (r - 7)), 2)
