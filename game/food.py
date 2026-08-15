import pygame
import random

class Food:
    def __init__(self, grid_width, grid_height, tile_size):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.tile_size = tile_size
        self.position = (0, 0)
        self.type = "apple"
        self.color = (255, 0, 0)
        self.points = 1
        self.spawn(grid_width, grid_height, [])

    def spawn(self, grid_width, grid_height, snake_body):
        self.grid_width = grid_width
        self.grid_height = grid_height
        
        while True:
            x = random.randint(0, self.grid_width - 1)
            y = random.randint(0, self.grid_height - 1)
            if (x, y) not in snake_body:
                self.position = (x, y)
                break
                
        # Randomize type (10% chance for special)
        r = random.random()
        if r < 0.05:
            self.type = "golden"
            self.color = (255, 215, 0)
            self.points = 5
        elif r < 0.10:
            self.type = "coin"
            self.color = (200, 200, 200) # Silver/Coin color
            self.points = 2
        else:
            self.type = "apple"
            self.color = (255, 0, 0)
            self.points = 1

    def draw(self, surface):
        x = self.position[0] * self.tile_size
        y = self.position[1] * self.tile_size
        center = (x + self.tile_size//2, y + self.tile_size//2)
        
        if self.type == "apple":
            # Glow
            glow_surf = pygame.Surface((self.tile_size+8, self.tile_size+8), pygame.SRCALPHA)
            pygame.draw.rect(glow_surf, (*self.color, 40), glow_surf.get_rect(), border_radius=10)
            surface.blit(glow_surf, (x-4, y-4))
            
            # Apple body
            pygame.draw.rect(surface, self.color, (x, y, self.tile_size, self.tile_size), border_radius=8)
            # Leaf
            pygame.draw.rect(surface, (50, 200, 50), (x + self.tile_size//2, y - 2, 4, 6), border_radius=2)
            
        elif self.type == "golden":
            # Golden aura
            pygame.draw.circle(surface, (*self.color, 60), center, self.tile_size//2 + 4)
            pygame.draw.circle(surface, self.color, center, self.tile_size//2)
            pygame.draw.circle(surface, (255, 255, 255), (center[0] - 3, center[1] - 3), 3) # Sparkle
            
        elif self.type == "coin":
            pygame.draw.circle(surface, self.color, center, self.tile_size//2 - 1)
            pygame.draw.circle(surface, (255, 215, 0), center, self.tile_size//2 - 3)
            # Dollar sign / inner detail
            pygame.draw.rect(surface, (200, 150, 0), (center[0] - 1, center[1] - 4, 2, 8))
