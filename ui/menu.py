import math
import pygame

from config import font, draw_text, draw_coin_icon, MODES, MODE_ORDER, TEXT, DIM, GOLD

CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


class Button:
    def __init__(self, x, y, width, height, text, font_obj, color, hover_color):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font_obj
        self.color = color
        self.hover_color = hover_color
        self.is_hovered = False

    def draw(self, surface, selected=None):
        hov = self.is_hovered if selected is None else selected
        color = self.hover_color if hov else self.color
        r = self.rect
        if hov:
            glow = pygame.Surface((r.w + 24, r.h + 24), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*color, 60), glow.get_rect(), border_radius=16)
            surface.blit(glow, (r.x - 12, r.y - 12))
        pygame.draw.rect(surface, tuple(max(0, c - 90) for c in color), r.move(0, 4), border_radius=10)
        pygame.draw.rect(surface, color, r, border_radius=10)
        pygame.draw.rect(surface, tuple(min(255, c + 50) for c in color), r, 2, border_radius=10)
        txt_color = (15, 15, 25) if hov else TEXT
        img = self.font.render(self.text, True, txt_color)
        surface.blit(img, img.get_rect(center=r.center))

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False


class MenuList:
    """Lista vertical de botões navegável por teclado e mouse.

    items: lista de (chave, rótulo|callable, cor_base, cor_hover, é_opção)
    Retorna a chave confirmada, ou (chave, -1/+1) para itens de opção com ←/→.
    """

    def __init__(self, items, cx, top, w=320, h=52, gap=66, audio=None):
        self.items = items
        self.buttons = []
        self.selected = 0
        self.audio = audio
        for i, (key, label, col, hov, _) in enumerate(items):
            self.buttons.append(Button(cx - w // 2, top + i * gap, w, h, "", font(14), col, hov))

    def _label(self, i):
        lab = self.items[i][1]
        return lab() if callable(lab) else lab

    def _sfx(self, name):
        if self.audio:
            self.audio.play_sound(name)

    def update(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP, pygame.K_w):
                    self.selected = (self.selected - 1) % len(self.items)
                    self._sfx("select")
                elif e.key in (pygame.K_DOWN, pygame.K_s):
                    self.selected = (self.selected + 1) % len(self.items)
                    self._sfx("select")
                elif e.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                    key, _, _, _, is_opt = self.items[self.selected]
                    if is_opt:
                        self._sfx("select")
                        return (key, -1 if e.key in (pygame.K_LEFT, pygame.K_a) else 1)
                elif e.key in CONFIRM_KEYS:
                    key, _, _, _, is_opt = self.items[self.selected]
                    self._sfx("confirm")
                    return (key, 1) if is_opt else key
            elif e.type == pygame.MOUSEMOTION:
                for i, b in enumerate(self.buttons):
                    if b.rect.collidepoint(e.pos) and self.selected != i:
                        self.selected = i
                        self._sfx("select")
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 3):
                for i, b in enumerate(self.buttons):
                    if b.rect.collidepoint(e.pos):
                        self.selected = i
                        key, _, _, _, is_opt = self.items[i]
                        self._sfx("confirm")
                        if is_opt:
                            return (key, 1 if e.button == 1 else -1)
                        return key
        return None

    def draw(self, surface):
        t = pygame.time.get_ticks() / 1000
        for i, b in enumerate(self.buttons):
            b.text = self._label(i)
            sel = i == self.selected
            if sel:
                off = int(math.sin(t * 8) * 2)
                b.rect.y += off
                b.draw(surface, True)
                b.rect.y -= off
                if self.items[i][4]:
                    draw_text(surface, "<", 14, TEXT, (b.rect.x - 26, b.rect.centery), "center")
                    draw_text(surface, ">", 14, TEXT, (b.rect.right + 26, b.rect.centery), "center")
            else:
                b.draw(surface, False)


def draw_background(surface, t, tint=(0, 255, 150)):
    """Fundo animado: grade em perspectiva + estrelas."""
    w, h = surface.get_size()
    surface.fill((7, 8, 15))
    horizon = int(h * 0.55)
    # Grade
    gc = tuple(int(v * 0.35) for v in tint)
    for i in range(-12, 13):
        x_far = w // 2 + i * 30
        x_near = w // 2 + i * 160
        pygame.draw.line(surface, gc, (x_far, horizon), (x_near, h), 1)
    off = (t * 0.6) % 1.0
    for j in range(12):
        k = ((j + off) / 12) ** 2
        y = horizon + int(k * (h - horizon))
        pygame.draw.line(surface, gc, (0, y), (w, y), 1)
    pygame.draw.line(surface, tuple(int(v * 0.7) for v in tint), (0, horizon), (w, horizon), 2)
    # Estrelas
    for i in range(70):
        sx = (i * 137) % w
        sy = (i * 71) % horizon
        tw = (math.sin(t * 2 + i) + 1) / 2
        c = int(80 + 150 * tw)
        surface.set_at((sx, sy), (c, c, c))


def draw_menu_snake(surface, t, n=28):
    """Cobra decorativa serpenteando pelo menu."""
    w, h = surface.get_size()
    pts = []
    for i in range(n):
        tt = t * 0.8 - i * 0.07
        x = w / 2 + math.sin(tt * 1.3) * (w * 0.42)
        y = h * 0.905 + math.sin(tt * 2.6) * 26
        pts.append((x, y))
    for i in range(n - 1, -1, -1):
        col = pygame.Color(0)
        col.hsva = ((140 + i * 2) % 360, 90, 100 - i, 100)
        r = 11 - i * 0.22
        pygame.draw.circle(surface, col, pts[i], max(3, r))
    hx, hy = pts[0]
    pygame.draw.circle(surface, (255, 255, 255), (hx - 3, hy - 3), 3)
    pygame.draw.circle(surface, (255, 255, 255), (hx + 3, hy - 3), 3)
    pygame.draw.circle(surface, (0, 0, 0), (hx - 3, hy - 3), 1)
    pygame.draw.circle(surface, (0, 0, 0), (hx + 3, hy - 3), 1)


class MainMenu:
    def __init__(self, width, height, save_mgr=None, audio=None):
        self.width = width
        self.height = height
        self.save_mgr = save_mgr
        self.audio = audio
        self.mode = save_mgr.data.get("last_mode", "classic") if save_mgr else "classic"
        if self.mode not in MODES:
            self.mode = "classic"
        self.list = MenuList([
            ("play", "JOGAR", (40, 170, 70), (110, 255, 140), False),
            ("mode", lambda: f"MODO: {MODES[self.mode]['name']}", (40, 110, 190), (110, 190, 255), True),
            ("shop", "LOJA DE SKINS", (150, 70, 190), (220, 140, 255), False),
            ("settings", "AJUSTES", (90, 90, 110), (180, 180, 210), False),
            ("quit", "SAIR", (180, 50, 60), (255, 110, 120), False),
        ], width // 2, 228, audio=audio)

    def update(self, events):
        res = self.list.update(events)
        if isinstance(res, tuple) and res[0] == "mode":
            i = MODE_ORDER.index(self.mode)
            self.mode = MODE_ORDER[(i + res[1]) % len(MODE_ORDER)]
            return None
        for e in events:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return "quit"
        return res

    def draw(self, surface, dt=0):
        t = pygame.time.get_ticks() / 1000
        draw_background(surface, t, MODES[self.mode]["color"])
        draw_menu_snake(surface, t)

        # Título com efeito de onda e cor
        title = "SNAKE EVOLUTION"
        f = font(38)
        total_w = f.size(title)[0]
        x = self.width // 2 - total_w // 2
        for i, ch in enumerate(title):
            col = pygame.Color(0)
            col.hsva = ((150 + i * 6 + t * 40) % 360, 80, 100, 100)
            y = 90 + math.sin(t * 3 + i * 0.4) * 8
            sh = f.render(ch, True, (0, 0, 0))
            surface.blit(sh, (x + 4, y + 4))
            surface.blit(f.render(ch, True, col), (x, y))
            x += f.size(ch)[0]

        draw_text(surface, MODES[self.mode]["desc"], 10, DIM, (self.width // 2, 168), "center")
        if self.save_mgr:
            d = self.save_mgr.data
            rec = d["high_scores"].get(self.mode, 0)
            draw_text(surface, f"RECORDE: {rec}", 10, GOLD, (self.width // 2 - 110, 192), "center")
            draw_text(surface, f"NÍVEL {d['level']}", 10, (170, 190, 255), (self.width // 2 + 30, 192), "center")
            draw_coin_icon(surface, (self.width // 2 + 100, 196), 7)
            draw_text(surface, str(d["coins"]), 10, GOLD, (self.width // 2 + 112, 192))

        self.list.draw(surface)
        draw_text(surface, "SETAS/WASD navegar · ENTER confirmar · <> trocar modo · M mudo · F11 tela cheia",
                  7, DIM, (self.width // 2, self.height - 18), "center")
