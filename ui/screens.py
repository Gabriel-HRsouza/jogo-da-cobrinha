import pygame

from config import font, draw_text, draw_coin_icon, MODES, TEXT, DIM, GOLD
from game.snake import Snake
from systems.shop import Shop
from ui.menu import Button, MenuList, draw_background, CONFIRM_KEYS


class GameOverScreen:
    def __init__(self, width, height, save_mgr, audio=None):
        self.width = width
        self.height = height
        self.save_mgr = save_mgr
        self.audio = audio
        self.timer = 0.0
        self.stats = {}
        self.list = MenuList([
            ("restart", "JOGAR DE NOVO", (40, 170, 70), (110, 255, 140), False),
            ("menu", "MENU PRINCIPAL", (150, 50, 60), (255, 110, 120), False),
        ], width // 2, height - 170, audio=audio)
        # compatibilidade com código antigo/trainer
        self.btn_restart = self.list.buttons[0]
        self.btn_menu = self.list.buttons[1]

    def set_stats(self, score, xp, coins, max_combo, is_highscore, mode="classic", length=0, apples=0,
                  time_alive=0.0, level_ups=0):
        self.stats = dict(score=score, xp=xp, coins=coins, max_combo=max_combo, is_highscore=is_highscore,
                          mode=mode, length=length, apples=apples, time=time_alive, level_ups=level_ups)
        self.timer = 0.0
        self.list.selected = 0

    def update(self, events, dt=1 / 60):
        self.timer += dt
        if self.timer < 0.8:  # evita pular a tela sem querer
            return None
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return "menu"
                if e.key == pygame.K_r:
                    return "restart"
        return self.list.update(events)

    def draw(self, surface):
        t = pygame.time.get_ticks() / 1000
        fade = min(1.0, self.timer / 0.5)
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((25, 0, 8, int(215 * fade)))
        surface.blit(overlay, (0, 0))

        y_title = 70 + (1 - fade) * -60
        draw_text(surface, "GAME OVER", 40, (255, 70, 80), (self.width // 2, y_title), "midtop")
        mode = self.stats.get("mode", "classic")
        draw_text(surface, f"MODO {MODES[mode]['name']}", 10, MODES[mode]["color"],
                  (self.width // 2, y_title + 56), "midtop")

        # Painel
        panel = pygame.Rect(0, 0, 460, 250)
        panel.midtop = (self.width // 2, 165)
        ps = pygame.Surface(panel.size, pygame.SRCALPHA)
        pygame.draw.rect(ps, (10, 10, 20, 220), ps.get_rect(), border_radius=14)
        pygame.draw.rect(ps, (255, 70, 80, 160), ps.get_rect(), 2, border_radius=14)
        surface.blit(ps, panel)

        score = self.stats.get("score", 0)
        shown = int(score * min(1.0, max(0.0, (self.timer - 0.3) / 0.8)))
        draw_text(surface, f"{shown}", 34, TEXT, (self.width // 2, panel.y + 18), "midtop")
        if self.stats.get("is_highscore") and self.timer > 1.1:
            col = (255, 215, 0) if int(t * 4) % 2 else (255, 255, 255)
            draw_text(surface, "★ NOVO RECORDE! ★", 12, col, (self.width // 2, panel.y + 62), "midtop")
        else:
            draw_text(surface, f"recorde: {self.save_mgr.mode_high(mode)}", 10, DIM,
                      (self.width // 2, panel.y + 64), "midtop")

        rows = [
            ("Maçãs", self.stats.get("apples", 0), (255, 120, 130)),
            ("Tamanho", self.stats.get("length", 0), (120, 255, 160)),
            ("Maior combo", f"x{self.stats.get('max_combo', 0)}", (255, 150, 60)),
            ("Tempo", f"{int(self.stats.get('time', 0)) // 60}:{int(self.stats.get('time', 0)) % 60:02d}", DIM),
            ("XP ganho", f"+{self.stats.get('xp', 0)}", (120, 190, 255)),
            ("Moedas", f"+{self.stats.get('coins', 0)}", GOLD),
        ]
        for i, (lab, val, col) in enumerate(rows):
            if self.timer < 0.5 + i * 0.12:
                continue
            cx = panel.x + 30 + (i % 2) * 220
            cy = panel.y + 100 + (i // 2) * 44
            draw_text(surface, lab, 9, DIM, (cx, cy), shadow=False)
            draw_text(surface, str(val), 13, col, (cx, cy + 15))

        if self.timer > 0.8:
            self.list.draw(surface)
            draw_text(surface, "ENTER jogar de novo · ESC menu", 8, DIM,
                      (self.width // 2, self.height - 22), "center", shadow=False)


class PauseScreen:
    def __init__(self, width, height, audio=None):
        self.width, self.height = width, height
        self.list = MenuList([
            ("resume", "CONTINUAR", (40, 170, 70), (110, 255, 140), False),
            ("restart", "REINICIAR", (40, 110, 190), (110, 190, 255), False),
            ("menu", "MENU PRINCIPAL", (150, 50, 60), (255, 110, 120), False),
        ], width // 2, height // 2 - 40, audio=audio)

    def update(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_p):
                return "resume"
        return self.list.update(events)

    def draw(self, surface):
        s = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        s.fill((0, 0, 10, 170))
        surface.blit(s, (0, 0))
        draw_text(surface, "PAUSADO", 36, TEXT, (self.width // 2, self.height // 2 - 120), "center")
        self.list.draw(surface)


class SettingsScreen:
    def __init__(self, width, height, save_mgr, audio, on_change=None):
        self.width, self.height = width, height
        self.save_mgr = save_mgr
        self.audio = audio
        self.on_change = on_change
        st = save_mgr.data["settings"]

        def vol(key):
            return lambda: f"{'MÚSICA' if key == 'music_volume' else 'EFEITOS'}: {self._bar(st[key])}"

        def onoff(key, label):
            return lambda: f"{label}: {'SIM' if st[key] else 'NÃO'}"

        grey = ((60, 70, 100), (150, 170, 230))
        self.list = MenuList([
            ("music_volume", vol("music_volume"), *grey, True),
            ("sfx_volume", vol("sfx_volume"), *grey, True),
            ("particles", onoff("particles", "PARTÍCULAS"), *grey, True),
            ("screen_shake", onoff("screen_shake", "TREMOR DE TELA"), *grey, True),
            ("fullscreen", onoff("fullscreen", "TELA CHEIA"), *grey, True),
            ("back", "VOLTAR", (150, 50, 60), (255, 110, 120), False),
        ], width // 2, 150, w=440, h=50, gap=64, audio=audio)

    @staticmethod
    def _bar(v):
        n = int(round(v * 10))
        return "|" * n + "." * (10 - n)

    def update(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return "menu"
        res = self.list.update(events)
        if res == "back":
            return "menu"
        if isinstance(res, tuple):
            key, d = res
            st = self.save_mgr.data["settings"]
            if key.endswith("volume"):
                st[key] = round(max(0.0, min(1.0, st[key] + d * 0.1)), 2)
            else:
                st[key] = not st[key]
            self.save_mgr.save()
            if self.on_change:
                self.on_change(key)
        return None

    def draw(self, surface):
        t = pygame.time.get_ticks() / 1000
        draw_background(surface, t, (120, 150, 255))
        draw_text(surface, "AJUSTES", 28, (190, 200, 255), (self.width // 2, 70), "center")
        self.list.draw(surface)
        draw_text(surface, "< > ajustar · ESC voltar", 8, DIM, (self.width // 2, self.height - 22), "center",
                  shadow=False)


class ShopScreen:
    ROW_H = 74
    TOP = 110

    def __init__(self, width, height, save_mgr, audio=None):
        self.width = width
        self.height = height
        self.save_mgr = save_mgr
        self.audio = audio
        self.scroll_y = 0.0
        self.target_scroll = 0.0
        self.selected = 0
        self.names = list(Shop.SKINS.keys())
        self.msg = ""
        self.msg_time = 0.0
        self.btn_back = Button(20, 22, 130, 44, "VOLTAR", font(11), (90, 90, 110), (180, 180, 210))

    def _sfx(self, n):
        if self.audio:
            self.audio.play_sound(n)

    def _row_rect(self, i):
        return pygame.Rect(40, self.TOP + i * self.ROW_H + self.scroll_y, self.width - 80, self.ROW_H - 10)

    def _activate(self, name):
        d = self.save_mgr.data
        if name in d["unlocked_skins"]:
            if d["equipped_skin"] != name:
                Shop.equip_skin(name, self.save_mgr)
                self._sfx("confirm")
                self._toast(f"{name} equipada!")
        elif Shop.buy_skin(name, self.save_mgr):
            Shop.equip_skin(name, self.save_mgr)
            self._sfx("buy")
            self._toast(f"Você comprou {name}!")
        else:
            self._sfx("error")
            falta = Shop.get_skin(name)["price"] - d["coins"]
            self._toast(f"Faltam {falta} moedas")

    def _toast(self, text):
        self.msg, self.msg_time = text, 2.0

    def _ensure_visible(self):
        r = self.TOP + self.selected * self.ROW_H
        view_top, view_bot = self.TOP, self.height - 40
        if r + self.target_scroll < view_top:
            self.target_scroll = view_top - r
        elif r + self.ROW_H + self.target_scroll > view_bot:
            self.target_scroll = view_bot - r - self.ROW_H
        self._clamp()

    def _clamp(self):
        content = len(self.names) * self.ROW_H
        min_scroll = min(0, (self.height - 40 - self.TOP) - content)
        self.target_scroll = max(min_scroll, min(0, self.target_scroll))

    def update(self, events, dt=1 / 60):
        self.msg_time = max(0.0, self.msg_time - dt)
        for e in events:
            if self.btn_back.handle_event(e):
                self._sfx("click")
                return "menu"
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return "menu"
                if e.key in (pygame.K_UP, pygame.K_w):
                    self.selected = (self.selected - 1) % len(self.names)
                    self._sfx("select")
                    self._ensure_visible()
                elif e.key in (pygame.K_DOWN, pygame.K_s):
                    self.selected = (self.selected + 1) % len(self.names)
                    self._sfx("select")
                    self._ensure_visible()
                elif e.key in CONFIRM_KEYS:
                    self._activate(self.names[self.selected])
            elif e.type == pygame.MOUSEWHEEL:
                self.target_scroll += e.y * 50
                self._clamp()
            elif e.type == pygame.MOUSEMOTION:
                for i in range(len(self.names)):
                    if self._row_rect(i).collidepoint(e.pos) and e.pos[1] > self.TOP - 10:
                        if self.selected != i:
                            self.selected = i
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for i, name in enumerate(self.names):
                    if self._row_rect(i).collidepoint(e.pos) and e.pos[1] > self.TOP - 10:
                        self.selected = i
                        self._activate(name)
        self.scroll_y += (self.target_scroll - self.scroll_y) * min(1.0, dt * 14)
        return None

    def draw(self, surface):
        surface.fill((9, 10, 20))
        d = self.save_mgr.data
        clip = pygame.Rect(0, self.TOP - 10, self.width, self.height - self.TOP - 30)
        surface.set_clip(clip)
        for i, name in enumerate(self.names):
            data = Shop.SKINS[name]
            r = self._row_rect(i)
            if r.bottom < clip.top or r.top > clip.bottom:
                continue
            sel = i == self.selected
            rarity_col = Shop.RARITY_COLORS[data["rarity"]]
            bg = (26, 28, 48) if sel else (16, 17, 30)
            pygame.draw.rect(surface, bg, r, border_radius=12)
            pygame.draw.rect(surface, rarity_col if sel else (45, 48, 75), r, 2, border_radius=12)
            pygame.draw.rect(surface, rarity_col, (r.x, r.y + 10, 5, r.h - 20), border_radius=2)

            # Prévia
            Snake.draw_preview(surface, data, pygame.Rect(r.x + 20, r.centery - 8, 128, 16), tile=16)

            draw_text(surface, name, 13, TEXT, (r.x + 180, r.y + 14))
            draw_text(surface, data["rarity"].upper(), 9, rarity_col, (r.x + 180, r.y + 38), shadow=False)

            # Estado / preço
            br = pygame.Rect(0, 0, 150, 38)
            br.midright = (r.right - 16, r.centery)
            if name == d["equipped_skin"]:
                label, col = "EQUIPADA", (40, 170, 70)
            elif name in d["unlocked_skins"]:
                label, col = "EQUIPAR", (70, 75, 110)
            else:
                label = str(data["price"])
                col = (190, 140, 30) if d["coins"] >= data["price"] else (90, 40, 45)
            pygame.draw.rect(surface, col, br, border_radius=9)
            if sel:
                pygame.draw.rect(surface, (255, 255, 255), br, 2, border_radius=9)
            if label.isdigit():
                tw = font(12).size(label)[0]
                draw_coin_icon(surface, (br.centerx - tw // 2 - 8, br.centery), 8)
                draw_text(surface, label, 12, TEXT, (br.centerx + 6, br.centery), "center")
            else:
                draw_text(surface, label, 11, TEXT, br.center, "center")
        surface.set_clip(None)

        # Cabeçalho fixo
        pygame.draw.rect(surface, (9, 10, 20), (0, 0, self.width, self.TOP - 12))
        pygame.draw.line(surface, (60, 60, 100), (0, self.TOP - 12), (self.width, self.TOP - 12), 2)
        draw_text(surface, "LOJA DE SKINS", 24, (200, 170, 255), (self.width // 2, 44), "center")
        coins = str(d["coins"])
        draw_text(surface, coins, 14, GOLD, (self.width - 24, 44), "midright")
        draw_coin_icon(surface, (self.width - 40 - font(14).size(coins)[0], 44), 10)
        self.btn_back.draw(surface)

        if self.msg_time > 0:
            a = int(255 * min(1.0, self.msg_time * 2))
            box = pygame.Surface((420, 40), pygame.SRCALPHA)
            pygame.draw.rect(box, (0, 0, 0, int(a * 0.8)), box.get_rect(), border_radius=10)
            surface.blit(box, (self.width // 2 - 210, self.height - 70))
            draw_text(surface, self.msg, 11, (255, 255, 255), (self.width // 2, self.height - 50), "center",
                      alpha=a)
        else:
            draw_text(surface, "▲▼ escolher · ENTER comprar/equipar · ESC voltar", 8, DIM,
                      (self.width // 2, self.height - 18), "center", shadow=False)
