import pygame
from ui.menu import Button
from systems.shop import Shop

class GameOverScreen:
    def __init__(self, width, height, save_mgr):
        self.width = width
        self.height = height
        self.save_mgr = save_mgr
        try:
            self.title_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 40)
            self.text_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 16)
            self.btn_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 16)
        except:
            self.title_font = pygame.font.Font(None, 80)
            self.text_font = pygame.font.Font(None, 36)
            self.btn_font = pygame.font.Font(None, 40)
            
        btn_w, btn_h = 250, 60
        self.btn_restart = Button(width//2 - btn_w - 20, height - 120, btn_w, btn_h, "JOGAR NOVAMENTE", self.btn_font, (50, 200, 50), (100, 255, 100))
        self.btn_menu = Button(width//2 + 20, height - 120, btn_w, btn_h, "MENU PRINCIPAL", self.btn_font, (200, 50, 50), (255, 100, 100))

        self.stats = {}

    def set_stats(self, score, xp, coins, max_combo, is_highscore):
        self.stats = {
            "score": score,
            "xp": xp,
            "coins": coins,
            "max_combo": max_combo,
            "is_highscore": is_highscore
        }

    def update(self, events):
        for e in events:
            if self.btn_restart.handle_event(e): return "restart"
            if self.btn_menu.handle_event(e): return "menu"
        return None

    def draw(self, surface):
        surface.fill((20, 0, 0)) # Dark red background
        
        title = self.title_font.render("GAME OVER", True, (255, 50, 50))
        surface.blit(title, (self.width//2 - title.get_width()//2, 80))
        
        y = 200
        gap = 40
        def draw_stat(label, value, color=(255, 255, 255)):
            nonlocal y
            text = self.text_font.render(f"{label}: {value}", True, color)
            surface.blit(text, (self.width//2 - text.get_width()//2, y))
            y += gap
            
        draw_stat("Score", self.stats.get("score", 0), (255, 255, 255))
        if self.stats.get("is_highscore"):
            draw_stat("NOVO RECORDE!", "", (255, 215, 0))
        draw_stat("High Score", self.save_mgr.data["high_score"], (150, 150, 150))
        draw_stat("XP Ganho", f"+{self.stats.get('xp', 0)}", (100, 200, 255))
        draw_stat("Moedas Ganhas", f"+{self.stats.get('coins', 0)}", (255, 215, 0))
        draw_stat("Maior Combo", f"x{self.stats.get('max_combo', 0)}", (255, 100, 0))
        
        self.btn_restart.draw(surface)
        self.btn_menu.draw(surface)

class ShopScreen:
    def __init__(self, width, height, save_mgr):
        self.width = width
        self.height = height
        self.save_mgr = save_mgr
        self.scroll_y = 0
        
        try:
            self.title_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 28)
            self.text_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 14)
            self.btn_font = pygame.font.Font("assets/fonts/PressStart2P.ttf", 12)
        except:
            self.title_font = pygame.font.Font(None, 60)
            self.text_font = pygame.font.Font(None, 30)
            self.btn_font = pygame.font.Font(None, 30)
            
        self.btn_back = Button(20, 20, 100, 50, "VOLTAR", self.btn_font, (100, 100, 100), (150, 150, 150))
        self.buttons = {}
        
        self._create_buttons()

    def _create_buttons(self):
        self.buttons.clear()
        y = 100
        for name, data in Shop.SKINS.items():
            btn = Button(self.width - 200, y, 150, 40, "", self.btn_font, (50, 50, 150), (100, 100, 200))
            self.buttons[name] = btn
            y += 70

    def update(self, events):
        max_scroll = min(0, self.height - (100 + len(Shop.SKINS) * 70 + 20))
        
        for e in events:
            if e.type == pygame.MOUSEWHEEL:
                self.scroll_y += e.y * 40
                self.scroll_y = max(max_scroll, min(0, self.scroll_y))
                
            if self.btn_back.handle_event(e):
                return "menu"
            
            # Atualiza a posição do botão baseada no scroll antes do evento
            y_pos = 100 + self.scroll_y
            for name, btn in self.buttons.items():
                btn.rect.y = y_pos
                if btn.handle_event(e):
                    if name in self.save_mgr.data["unlocked_skins"]:
                        Shop.equip_skin(name, self.save_mgr)
                    else:
                        Shop.buy_skin(name, self.save_mgr)
                y_pos += 70
        return None

    def draw(self, surface):
        surface.fill((10, 10, 20))
        
        y = 100 + self.scroll_y
        for name, data in Shop.SKINS.items():
            # Draw skin info
            color = data["color"]
            pygame.draw.rect(surface, color, (50, y, 40, 40))
            
            name_text = self.text_font.render(name, True, (255, 255, 255))
            surface.blit(name_text, (110, y + 5))
            
            rarity_color = Shop.RARITY_COLORS[data["rarity"]]
            rarity_text = self.text_font.render(data["rarity"], True, rarity_color)
            surface.blit(rarity_text, (300, y + 5))
            
            # Button Logic
            btn = self.buttons[name]
            btn.rect.y = y
            if name == self.save_mgr.data["equipped_skin"]:
                btn.text = "EQUIPADO"
                btn.color = (50, 200, 50)
            elif name in self.save_mgr.data["unlocked_skins"]:
                btn.text = "EQUIPAR"
                btn.color = (100, 100, 100)
            else:
                btn.text = f"🪙 {data['price']}"
                btn.color = (200, 150, 50) if self.save_mgr.data["coins"] >= data["price"] else (100, 50, 50)
                
            btn.draw(surface)
            y += 70
            
        # UI Fixa no topo (renderizada por último para sobrepor os itens rolando)
        pygame.draw.rect(surface, (10, 10, 20), (0, 0, self.width, 80))
        
        title = self.title_font.render("LOJA DE SKINS", True, (200, 200, 255))
        surface.blit(title, (self.width//2 - title.get_width()//2, 20))
        
        coins_text = self.text_font.render(f"🪙 {self.save_mgr.data['coins']}", True, (255, 215, 0))
        surface.blit(coins_text, (self.width - 150, 30))
        
        self.btn_back.draw(surface)
