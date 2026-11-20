import math
import pygame

from config import font, draw_text, draw_coin_icon, HUD_H, MODES, GOLD, DIM, TEXT


class HUD:
    def __init__(self, save_mgr, progression):
        self.save_mgr = save_mgr
        self.progression = progression
        self.mode = "classic"
        self.slow_time = 0.0
        self.slow_max = 1.0
        self.shown_score = 0.0

    def draw(self, surface, score):
        width = surface.get_width()
        t = pygame.time.get_ticks() / 1000

        # Barra superior
        bar = pygame.Surface((width, HUD_H), pygame.SRCALPHA)
        bar.fill((14, 15, 26, 245))
        surface.blit(bar, (0, 0))
        mode_col = MODES.get(self.mode, MODES["classic"])["color"]
        pygame.draw.line(surface, mode_col, (0, HUD_H - 1), (width, HUD_H - 1), 2)

        # Placar com contagem animada
        self.shown_score += (score - self.shown_score) * 0.25
        if abs(score - self.shown_score) < 0.5:
            self.shown_score = score
        draw_text(surface, f"{int(round(self.shown_score))}", 22, TEXT, (16, 13))
        hs = max(score, self.save_mgr.mode_high(self.mode))
        draw_text(surface, f"RECORDE {hs}", 8, DIM, (16, 39), shadow=False)

        # Nível + XP
        lvl_x = width // 2 - 120
        draw_text(surface, f"NV {self.save_mgr.data['level']}", 12, (170, 190, 255), (lvl_x, 12))
        xp, req = self.progression.get_xp_progress()
        bx, by, bw, bh = lvl_x, 31, 150, 8
        pygame.draw.rect(surface, (40, 44, 70), (bx, by, bw, bh), border_radius=4)
        fill = int(bw * max(0.0, min(1.0, xp / req)))
        if fill > 0:
            pygame.draw.rect(surface, (90, 170, 255), (bx, by, fill, bh), border_radius=4)
            pygame.draw.rect(surface, (180, 220, 255), (bx, by, fill, 3), border_radius=2)
        draw_text(surface, MODES.get(self.mode, MODES["classic"])["name"], 8, mode_col,
                  (bx + bw + 14, 14), shadow=False)

        # Moedas
        coins = str(self.save_mgr.data["coins"])
        cw = font(14).size(coins)[0]
        draw_text(surface, coins, 14, GOLD, (width - 16 - cw, 17))
        draw_coin_icon(surface, (width - 30 - cw, 24), 9)

        # Combo (abaixo da barra)
        p = self.progression
        if p.combo > 1:
            scale = 1.0 + 0.08 * math.sin(t * 10)
            hue = min(1.0, p.combo / 20)
            col = (255, int(200 - 140 * hue), int(60 - 60 * hue))
            img = font(18).render(f"COMBO x{p.combo}", True, col)
            img = pygame.transform.rotozoom(img, 0, scale)
            r = img.get_rect(topright=(width - 16, HUD_H + 10))
            sh = font(18).render(f"COMBO x{p.combo}", True, (0, 0, 0))
            sh = pygame.transform.rotozoom(sh, 0, scale)
            surface.blit(sh, r.move(2, 2))
            surface.blit(img, r)
            ratio = max(0.0, p.combo_timer / p.max_combo_timer)
            pygame.draw.rect(surface, (50, 30, 20), (r.right - 120, r.bottom + 6, 120, 5), border_radius=2)
            pygame.draw.rect(surface, col, (r.right - 120, r.bottom + 6, int(120 * ratio), 5), border_radius=2)
            draw_text(surface, f"x{p.combo_multiplier:.1f} pts/xp", 8, DIM, (r.right, r.bottom + 16), "topright",
                      shadow=False)

        # Câmera lenta
        if self.slow_time > 0:
            ratio = self.slow_time / self.slow_max
            draw_text(surface, "CAMERA LENTA", 10, (120, 200, 255), (16, HUD_H + 12))
            pygame.draw.rect(surface, (20, 40, 70), (16, HUD_H + 28, 120, 5), border_radius=2)
            pygame.draw.rect(surface, (120, 200, 255), (16, HUD_H + 28, int(120 * ratio), 5), border_radius=2)
