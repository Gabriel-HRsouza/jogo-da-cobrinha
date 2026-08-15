import pygame

class HUD:
    def __init__(self, save_mgr, progression):
        self.save_mgr = save_mgr
        self.progression = progression
        try:
            self.font_large = pygame.font.Font("assets/fonts/PressStart2P.ttf", 24)
            self.font_medium = pygame.font.Font("assets/fonts/PressStart2P.ttf", 16)
            self.font_small = pygame.font.Font("assets/fonts/PressStart2P.ttf", 10)
        except:
            self.font_large = pygame.font.Font(None, 48)
            self.font_medium = pygame.font.Font(None, 32)
            self.font_small = pygame.font.Font(None, 24)

    def draw(self, surface, score):
        width, height = surface.get_size()
        
        # Top Bar Background
        pygame.draw.rect(surface, (20, 20, 20), (0, 0, width, 50))
        pygame.draw.line(surface, (100, 100, 100), (0, 50), (width, 50), 2)
        
        # Score & High Score
        score_text = self.font_large.render(f"{score}", True, (255, 255, 255))
        surface.blit(score_text, (20, 10))
        
        hs = self.save_mgr.data["high_score"]
        hs_text = self.font_small.render(f"HIGH: {max(score, hs)}", True, (150, 150, 150))
        surface.blit(hs_text, (20 + score_text.get_width() + 10, 20))
        
        # Coins
        coins_text = self.font_medium.render(f"🪙 {self.save_mgr.data['coins']}", True, (255, 215, 0))
        surface.blit(coins_text, (width - coins_text.get_width() - 20, 15))
        
        # Level and XP Bar
        level_text = self.font_medium.render(f"LVL {self.save_mgr.data['level']}", True, (200, 200, 255))
        level_x = width // 2 - 100
        surface.blit(level_text, (level_x, 15))
        
        xp, req = self.progression.get_xp_progress()
        bar_w = 120
        bar_h = 10
        pygame.draw.rect(surface, (50, 50, 50), (level_x + level_text.get_width() + 10, 22, bar_w, bar_h))
        pygame.draw.rect(surface, (100, 200, 255), (level_x + level_text.get_width() + 10, 22, int(bar_w * (xp/req)), bar_h))
        
        # Combo
        if self.progression.combo > 1:
            combo_text = self.font_large.render(f"x{self.progression.combo}", True, (255, 100, 0))
            # Pulse effect
            import math, time
            scale = 1.0 + 0.1 * math.sin(time.time() * 10)
            scaled = pygame.transform.scale(combo_text, (int(combo_text.get_width() * scale), int(combo_text.get_height() * scale)))
            surface.blit(scaled, (width - scaled.get_width() - 20, 70))
            
            # Combo bar
            c_bar_w = 60
            c_ratio = self.progression.combo_timer / self.progression.max_combo_timer
            pygame.draw.rect(surface, (255, 100, 0), (width - c_bar_w - 20, 110, int(c_bar_w * c_ratio), 5))
