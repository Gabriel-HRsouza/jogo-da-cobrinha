import pygame

class Snake:
    def __init__(self, x, y, tile_size):
        self.tile_size = tile_size
        self.body = [(x, y), (x-1, y), (x-2, y)]
        self.direction = (1, 0)
        self.new_direction = (1, 0)
        self.grow_pending = 0
        self.alive = True
        self.move_timer = 0
        self.move_delay = 0.1 # seconds per move (speed)
        
    def handle_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w) and self.direction != (0, 1):
                self.new_direction = (0, -1)
            elif event.key in (pygame.K_DOWN, pygame.K_s) and self.direction != (0, -1):
                self.new_direction = (0, 1)
            elif event.key in (pygame.K_LEFT, pygame.K_a) and self.direction != (1, 0):
                self.new_direction = (-1, 0)
            elif event.key in (pygame.K_RIGHT, pygame.K_d) and self.direction != (-1, 0):
                self.new_direction = (1, 0)

    def update(self, dt, grid_width, grid_height):
        if not self.alive:
            return False

        self.move_timer += dt
        if self.move_timer >= self.move_delay:
            self.move_timer -= self.move_delay
            
            self.direction = self.new_direction
            
            head_x, head_y = self.body[0]
            new_head = (head_x + self.direction[0], head_y + self.direction[1])
            
            # Check collisions
            if (new_head[0] < 0 or new_head[0] >= grid_width or
                new_head[1] < 0 or new_head[1] >= grid_height or
                new_head in self.body[:-1]): # allow moving to the tail's old position
                self.alive = False
                return True # Indicates a move happened (and died)
                
            self.body.insert(0, new_head)
            
            if self.grow_pending > 0:
                self.grow_pending -= 1
            else:
                self.body.pop()
            
            return True # Move happened
        return False

    def grow(self, amount=1):
        self.grow_pending += amount

    def draw(self, surface, skin_data):
        base_color = skin_data["color"]
        head_color = skin_data["head_color"]
        glow = skin_data.get("glow", False)
        style = skin_data.get("style", "normal")
        
        t = pygame.time.get_ticks()
        
        for i, segment in enumerate(reversed(self.body)):
            is_head = (i == len(self.body) - 1)
            c = head_color if is_head else base_color
            
            x = segment[0] * self.tile_size
            y = segment[1] * self.tile_size
            rect = pygame.Rect(x, y, self.tile_size, self.tile_size)
            
            # --- Style Overrides ---
            if style == "rainbow":
                # Shifting colors
                hue = (t // 5 + i * 20) % 360
                c = pygame.Color(0)
                c.hsva = (hue, 100, 100, 100)
            elif style == "striped":
                if not is_head and i % 2 == 0:
                    c = (max(0, c[0]-150), max(0, c[1]-150), max(0, c[2]-150))
            
            # --- Drawing logic ---
            draw_surface = surface
            draw_rect = rect
            
            if style == "ghost":
                s = pygame.Surface((self.tile_size, self.tile_size), pygame.SRCALPHA)
                draw_surface = s
                draw_rect = s.get_rect()
                c = (*c[:3], 120) # 50% transparent
            
            # Glow
            if glow and not is_head and style != "ghost":
                glow_rect = rect.inflate(8, 8)
                gs = pygame.Surface((glow_rect.width, glow_rect.height), pygame.SRCALPHA)
                pygame.draw.rect(gs, (*c[:3], 40), gs.get_rect(), border_radius=8)
                surface.blit(gs, glow_rect.topleft)
                
            # Main segment
            pygame.draw.rect(draw_surface, c, draw_rect, border_radius=6)
            
            # Details
            if style == "spiky" and not is_head:
                pygame.draw.polygon(draw_surface, (255, 255, 255), [
                    (draw_rect.centerx, draw_rect.top - 4),
                    (draw_rect.left + 2, draw_rect.top + 4),
                    (draw_rect.right - 2, draw_rect.top + 4)
                ])
            elif style == "robot":
                # Inner metallic core
                pygame.draw.rect(draw_surface, (50, 50, 50), draw_rect.inflate(-8, -8))
                pygame.draw.rect(draw_surface, (0, 255, 255), draw_rect.inflate(-12, -12))
            elif style == "matrix" and not is_head:
                # Random binary
                char = "1" if (i + t//200) % 2 == 0 else "0"
                font = pygame.font.SysFont("Courier", 12, bold=True)
                txt = font.render(char, True, (0, 50, 0))
                draw_surface.blit(txt, (draw_rect.centerx - txt.get_width()//2, draw_rect.centery - txt.get_height()//2))
            elif style not in ["ghost", "rainbow", "striped"]:
                # Default inner shading
                pygame.draw.rect(draw_surface, (max(0, c[0]-60), max(0, c[1]-60), max(0, c[2]-60)), draw_rect.inflate(-6, -6), border_radius=4)
            
            # Particles
            if skin_data.get("particles") == "fire":
                pygame.draw.circle(draw_surface, (255, 200, 0), draw_rect.center, 3)
            elif skin_data.get("particles") == "ice":
                pygame.draw.circle(draw_surface, (255, 255, 255), draw_rect.center, 2)
            elif skin_data.get("particles") == "sparkle":
                pygame.draw.line(draw_surface, (255, 255, 255), (draw_rect.x+2, draw_rect.y+2), (draw_rect.x+6, draw_rect.y+6), 2)
            
            if style == "ghost":
                surface.blit(s, rect.topleft)
            
            # Head Eyes
            if is_head:
                eye_c = (255, 255, 255)
                pupil_c = (0, 0, 0)
                if style == "robot": eye_c = (255, 0, 0); pupil_c = (255, 255, 0)
                
                eye_size = max(3, self.tile_size // 4)
                def draw_eye(ex, ey):
                    pygame.draw.circle(surface, eye_c, (ex, ey), eye_size)
                    pygame.draw.circle(surface, pupil_c, (ex + self.direction[0], ey + self.direction[1]), eye_size - 1)
                    
                if self.direction == (1, 0): # Right
                    draw_eye(x + self.tile_size - eye_size, y + eye_size + 2)
                    draw_eye(x + self.tile_size - eye_size, y + self.tile_size - eye_size - 2)
                elif self.direction == (-1, 0): # Left
                    draw_eye(x + eye_size, y + eye_size + 2)
                    draw_eye(x + eye_size, y + self.tile_size - eye_size - 2)
                elif self.direction == (0, 1): # Down
                    draw_eye(x + eye_size + 2, y + self.tile_size - eye_size)
                    draw_eye(x + self.tile_size - eye_size - 2, y + self.tile_size - eye_size)
                elif self.direction == (0, -1): # Up
                    draw_eye(x + eye_size + 2, y + eye_size)
                    draw_eye(x + self.tile_size - eye_size - 2, y + eye_size)
