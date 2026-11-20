"""Constantes globais e utilitários compartilhados do Snake Evolution."""
import os
import pygame

ROOT = os.path.dirname(os.path.abspath(__file__))


def asset(*parts):
    return os.path.join(ROOT, "assets", *parts)


FONT_PATH = asset("fonts", "PressStart2P.ttf")
ICON_PATH = os.path.join(ROOT, "iconfinder-snake-4591880_122131.ico")
SAVE_PATH = os.path.join(ROOT, "data", "save.json")

WIDTH, HEIGHT = 800, 650
HUD_H = 50
TILE = 20
GRID_W = WIDTH // TILE                 # 40 colunas
GRID_H = (HEIGHT - HUD_H) // TILE      # 30 linhas
FPS = 60

# Velocidade (segundos por passo)
BASE_DELAY = 0.115
MIN_DELAY = 0.050
DELAY_PER_APPLE = 0.0018

MODES = {
    "classic": {"name": "CLÁSSICO", "desc": "Paredes matam. O clássico de sempre.",
                "wrap": False, "obstacles": False, "color": (80, 255, 140)},
    "infinite": {"name": "INFINITO", "desc": "Sem paredes: atravesse as bordas!",
                 "wrap": True, "obstacles": False, "color": (90, 200, 255)},
    "obstacles": {"name": "OBSTÁCULOS", "desc": "Blocos surgem enquanto você cresce.",
                  "wrap": False, "obstacles": True, "color": (255, 140, 60)},
}
MODE_ORDER = ["classic", "infinite", "obstacles"]

# Paleta
BG = (8, 9, 16)
BG_GRID_A = (13, 15, 26)
BG_GRID_B = (16, 18, 31)
TEXT = (235, 240, 255)
DIM = (130, 140, 170)
GOLD = (255, 210, 60)
ACCENT = (0, 255, 150)

_font_cache = {}


def font(size):
    if size not in _font_cache:
        try:
            _font_cache[size] = pygame.font.Font(FONT_PATH, size)
        except Exception:
            _font_cache[size] = pygame.font.Font(None, size * 2)
    return _font_cache[size]


def draw_text(surface, text, size, color, pos, anchor="topleft", shadow=True, alpha=None):
    f = font(size)
    img = f.render(str(text), True, color)
    rect = img.get_rect(**{anchor: pos})
    if shadow:
        sh = f.render(str(text), True, (0, 0, 0))
        if alpha is not None:
            sh.set_alpha(int(alpha * 0.6))
        surface.blit(sh, (rect.x + 2, rect.y + 2))
    if alpha is not None:
        img.set_alpha(int(alpha))
    surface.blit(img, rect)
    return rect


def draw_coin_icon(surface, center, r=8):
    cx, cy = int(center[0]), int(center[1])
    pygame.draw.circle(surface, (150, 100, 0), (cx + 1, cy + 1), r)
    pygame.draw.circle(surface, GOLD, (cx, cy), r)
    pygame.draw.circle(surface, (255, 240, 150), (cx, cy), r - 3, 2)
    pygame.draw.line(surface, (200, 140, 0), (cx, cy - r + 4), (cx, cy + r - 4), 2)
