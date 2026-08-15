import pygame

class Button:
    def __init__(self, x, y, width, height, text, font, color, hover_color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.color = color
        self.hover_color = hover_color
        self.is_hovered = False
        
    def draw(self, surface):
        color = self.hover_color if self.is_hovered else self.color
        
        # Draw with glowing effect if hovered
        if self.is_hovered:
            pygame.draw.rect(surface, color, self.rect.inflate(10, 10), border_radius=10)
            pygame.draw.rect(surface, (0, 0, 0), self.rect.inflate(4, 4), border_radius=10)
            
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        
        text_surf = self.font.render(self.text, True, (255, 255, 255) if not self.is_hovered else (0,0,0))
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.is_hovered:
                return True
        return False

class MainMenu:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        try:
            self.title_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 36)
            self.btn_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 16)
        except:
            self.title_font = pygame.font.Font(None, 80)
            self.btn_font = pygame.font.Font(None, 40)
            
        btn_w, btn_h = 250, 60
        start_y = height // 2 - 50
        gap = 80
        
        self.btn_play = Button(width//2 - btn_w//2, start_y, btn_w, btn_h, "JOGAR", self.btn_font, (50, 200, 50), (100, 255, 100))
        self.btn_shop = Button(width//2 - btn_w//2, start_y + gap, btn_w, btn_h, "LOJA DE SKINS", self.btn_font, (50, 100, 200), (100, 150, 255))
        self.btn_quit = Button(width//2 - btn_w//2, start_y + gap*2, btn_w, btn_h, "SAIR", self.btn_font, (200, 50, 50), (255, 100, 100))

    def update(self, events):
        for e in events:
            if self.btn_play.handle_event(e): return "play"
            if self.btn_shop.handle_event(e): return "shop"
            if self.btn_quit.handle_event(e): return "quit"
        return None

    def draw(self, surface, dt):
        surface.fill((10, 10, 15))
        
        # Animated Title
        import math, time
        offset_y = math.sin(time.time() * 3) * 10
        title = self.title_font.render("SNAKE EVOLUTION", True, (0, 255, 150))
        surface.blit(title, (self.width//2 - title.get_width()//2, 100 + offset_y))
        
        self.btn_play.draw(surface)
        self.btn_shop.draw(surface)
        self.btn_quit.draw(surface)
