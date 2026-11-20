"""SNAKE EVOLUTION — GOD MODE TRAINER

Painel de trapaças (Tkinter) que roda numa thread paralela e manipula o jogo
vivo na memória. Todos os comandos que mexem no pygame são enfileirados e
executados na thread principal do jogo (seguro).

    python snake_godmode.py      ou      ./jogar.sh --godmode
"""
import copy
import math
import queue
import random
import threading
import time
from collections import deque

import pygame
import tkinter as tk
from tkinter import font as tkfont

from config import MODES, MODE_ORDER, draw_text
from main import Game
from systems.shop import Shop


# =====================================================================
# Estado do trainer
# =====================================================================
class TrainerState:
    def __init__(self):
        self.cmd_queue = queue.Queue()
        self.freeze_coins = False
        self.frozen_coins_val = 0
        self.freeze_xp = False
        self.frozen_xp_val = 0
        self.freeze_level = False
        self.frozen_level_val = 0
        self.freeze_score = False
        self.frozen_score_val = 0
        self.freeze_game = False
        self.force_skin = False
        self.forced_skin_val = "Classic"
        self.infinite_combo = False
        self.god_mode = False
        self.no_wall_collision = False
        self.auto_collect = False
        self.ram_only = True
        self.allow_save = False
        self.game_speed_mult = 1.0
        self.logs = []
        self.log_serial = 0
        self.snapshot = None

    def log(self, msg, kind="info"):
        self.logs.append((time.strftime("%H:%M:%S"), msg, kind))
        self.log_serial += 1
        if len(self.logs) > 200:
            self.logs.pop(0)

    def active_mods(self):
        out = []
        if self.god_mode: out.append("GOD")
        if self.auto_collect: out.append("BOT")
        if self.no_wall_collision: out.append("SEM PAREDES")
        if self.infinite_combo: out.append("COMBO ∞")
        if self.game_speed_mult != 1.0: out.append(f"VEL x{self.game_speed_mult:g}")
        if self.freeze_game: out.append("CONGELADO")
        if self.freeze_coins or self.freeze_xp or self.freeze_level or self.freeze_score: out.append("FREEZE")
        if self.force_skin: out.append("SKIN FIXA")
        return out


# =====================================================================
# Bot (auto-pilot) com busca em largura
# =====================================================================
DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def _neighbors(cell, gw, gh, wrap):
    for d in DIRS:
        nx, ny = cell[0] + d[0], cell[1] + d[1]
        if wrap:
            nx %= gw
            ny %= gh
        elif not (0 <= nx < gw and 0 <= ny < gh):
            continue
        yield d, (nx, ny)


def _flood(start, blocked, gw, gh, wrap, limit=400):
    seen = {start}
    dq = deque([start])
    while dq and len(seen) < limit:
        c = dq.popleft()
        for _, n in _neighbors(c, gw, gh, wrap):
            if n not in seen and n not in blocked:
                seen.add(n)
                dq.append(n)
    return len(seen)


def bot_direction(game):
    s = game.snake
    gw, gh = game.grid
    wrap = s.wrap or s.invincible
    blocked = set(s.body[:-1]) | set(game.obstacles)
    if s.invincible:
        blocked = set()
    targets = {game.food.position}
    if game.bonus:
        targets.add(game.bonus.position)
    start = s.body[0]
    rev = (-s.direction[0], -s.direction[1])
    # BFS até a comida mais próxima
    first = {}
    dq = deque()
    for d, n in _neighbors(start, gw, gh, wrap):
        if d == rev or n in blocked:
            continue
        first[n] = d
        dq.append(n)
    while dq:
        c = dq.popleft()
        if c in targets:
            d = first[c]
            # só segue se depois de comer ainda houver espaço para respirar
            nxt = ((start[0] + d[0]) % gw, (start[1] + d[1]) % gh) if wrap else (start[0] + d[0], start[1] + d[1])
            if _flood(nxt, blocked | {start}, gw, gh, wrap) > len(s.body) or s.invincible:
                return d
            break
        for _, n in _neighbors(c, gw, gh, wrap):
            if n not in first and n not in blocked:
                first[n] = first[c]
                dq.append(n)
    # Sem caminho seguro: vai para onde houver mais espaço livre
    best, best_space = None, -1
    for d, n in _neighbors(start, gw, gh, wrap):
        if d == rev or n in blocked:
            continue
        space = _flood(n, blocked | {start}, gw, gh, wrap)
        if space > best_space:
            best, best_space = d, space
    return best


# =====================================================================
# Injeção no jogo
# =====================================================================
def inject_trainer(game: Game, ts: TrainerState):
    original_handle_events = game.handle_events
    original_end_game = game.end_game
    original_update = game.update
    original_save = game.save_mgr.save
    original_hud_draw = game.hud.draw
    game._trainer_original_end_game = original_end_game

    def patched_save():
        if ts.ram_only and not ts.allow_save:
            return
        original_save()
    game.save_mgr.save = patched_save

    def patched_end_game():
        if ts.god_mode:
            return
        original_end_game()
    game.end_game = patched_end_game

    def patched_update(dt):
        if ts.freeze_game and game.state == "PLAYING":
            game.audio_mgr.update()
            return
        original_update(dt)
    game.update = patched_update

    def patched_hud_draw(surface, score):
        original_hud_draw(surface, score)
        mods = ts.active_mods()
        if ts.ram_only:
            mods.append("RAM")
        x = 10
        y = surface.get_height() - 26
        t = pygame.time.get_ticks() / 1000
        for m in mods:
            w = len(m) * 8 + 16
            col = (255, 46, 136) if m == "GOD" else (0, 255, 163) if m != "RAM" else (90, 100, 140)
            chip = pygame.Surface((w, 18), pygame.SRCALPHA)
            a = 200 if m != "GOD" else int(170 + 60 * math.sin(t * 6))
            pygame.draw.rect(chip, (*col, a), chip.get_rect(), border_radius=9)
            surface.blit(chip, (x, y))
            draw_text(surface, m, 8, (10, 10, 20), (x + w // 2, y + 9), "center", shadow=False)
            x += w + 6
        if ts.freeze_game and game.state == "PLAYING":
            draw_text(surface, "JOGO CONGELADO (F7)", 16, (120, 220, 255),
                      (surface.get_width() // 2, surface.get_height() // 2), "center")
    game.hud.draw = patched_hud_draw

    def patched_handle_events():
        while not ts.cmd_queue.empty():
            cmd, args = ts.cmd_queue.get()
            process_command(game, ts, cmd, args)

        d = game.save_mgr.data
        if ts.freeze_coins: d["coins"] = ts.frozen_coins_val
        if ts.freeze_xp: d["xp"] = ts.frozen_xp_val
        if ts.freeze_level: d["level"] = ts.frozen_level_val
        if ts.freeze_score: game.score = ts.frozen_score_val
        if ts.infinite_combo:
            game.progression.combo_timer = game.progression.max_combo_timer
            game.session_max_combo = max(game.session_max_combo, game.progression.combo)
        if ts.force_skin:
            d["equipped_skin"] = ts.forced_skin_val

        if game.snake:
            s = game.snake
            s.invincible = ts.god_mode
            s.wrap = MODES[game.mode]["wrap"] or ts.no_wall_collision
            s.move_delay = game.compute_delay() / max(0.05, ts.game_speed_mult)
            if not s.alive and ts.god_mode and game.state == "PLAYING":
                s.alive = True
            if ts.auto_collect and game.state == "PLAYING" and game.food and s.body:
                nd = bot_direction(game)
                if nd:
                    s.input_queue.clear()
                    s.new_direction = nd

        events = original_handle_events()
        for e in events:
            if e.type == pygame.KEYDOWN:
                hotkey(game, ts, e.key)
        return [e for e in events if e.type == pygame.QUIT] if ts.freeze_game else events

    game.handle_events = patched_handle_events


def _toast(game, text):
    if hasattr(game, "_show_toast"):
        game._show_toast(text)


def hotkey(game, ts, key):
    if key == pygame.K_F2:
        ts.god_mode = not ts.god_mode
        ts.log(f"God Mode {'LIGADO' if ts.god_mode else 'DESLIGADO'} (F2)", "god")
        _toast(game, f"GOD MODE {'ON' if ts.god_mode else 'OFF'}")
    elif key == pygame.K_F3:
        process_command(game, ts, "UNLOCK_ALL_SKINS", {})
    elif key == pygame.K_F4:
        process_command(game, ts, "ADD_COINS", {"val": 10000})
    elif key == pygame.K_F5:
        process_command(game, ts, "LEVEL_UP", {})
    elif key == pygame.K_F6:
        process_command(game, ts, "SET_COMBO", {"val": game.progression.combo + 10})
        ts.infinite_combo = True
    elif key == pygame.K_F7:
        ts.freeze_game = not ts.freeze_game
        ts.log(f"Jogo {'CONGELADO' if ts.freeze_game else 'descongelado'} (F7)", "warn")
    elif key == pygame.K_F8:
        ts.auto_collect = not ts.auto_collect
        ts.log(f"Auto-pilot {'LIGADO' if ts.auto_collect else 'DESLIGADO'} (F8)", "ok")
        _toast(game, f"AUTO-PILOT {'ON' if ts.auto_collect else 'OFF'}")
    elif key == pygame.K_F9:
        ts.no_wall_collision = not ts.no_wall_collision
        ts.log(f"Sem paredes {'LIGADO' if ts.no_wall_collision else 'DESLIGADO'} (F9)", "ok")
        _toast(game, f"SEM PAREDES {'ON' if ts.no_wall_collision else 'OFF'}")
    elif key == pygame.K_F10:
        process_command(game, ts, "FIREWORKS", {})
    elif key == pygame.K_F12:
        disable_all_mods(ts)
        _toast(game, "TODOS OS CHEATS DESLIGADOS")


def disable_all_mods(ts):
    ts.freeze_coins = ts.freeze_xp = ts.freeze_level = ts.freeze_score = False
    ts.freeze_game = ts.force_skin = ts.infinite_combo = False
    ts.god_mode = ts.no_wall_collision = ts.auto_collect = False
    ts.game_speed_mult = 1.0
    ts.log("Todos os cheats desativados (F12)", "warn")


def _fmt(n):
    return f"{n:,}".replace(",", ".")


def process_command(game, ts, cmd, args):
    d = game.save_mgr.data
    v = args.get("val")
    try:
        if cmd == "SET_COINS":
            d["coins"] = max(0, v); ts.frozen_coins_val = d["coins"]
            ts.log(f"Moedas = {_fmt(d['coins'])}", "gold")
        elif cmd == "ADD_COINS":
            d["coins"] = max(0, d["coins"] + v); ts.frozen_coins_val = d["coins"]
            ts.log(f"+{_fmt(v)} moedas", "gold")
            _toast(game, f"+{_fmt(v)} MOEDAS")
        elif cmd == "SET_XP":
            d["xp"] = max(0, v); ts.frozen_xp_val = d["xp"]
            ts.log(f"XP = {_fmt(d['xp'])}", "info")
        elif cmd == "ADD_XP":
            game.progression.levels_gained = 0
            d["xp"] += v
            game.progression._check_level_up()
            game.progression.levels_gained = 0
            ts.frozen_xp_val = d["xp"]; ts.frozen_level_val = d["level"]
            ts.log(f"+{_fmt(v)} XP (nível {d['level']})", "info")
        elif cmd == "SET_LEVEL":
            d["level"] = max(1, v); ts.frozen_level_val = d["level"]
            ts.log(f"Nível = {d['level']}", "info")
        elif cmd == "ADD_LEVEL":
            d["level"] = max(1, d["level"] + v); ts.frozen_level_val = d["level"]
            ts.log(f"Nível {'+' if v > 0 else ''}{v} → {d['level']}", "info")
        elif cmd == "LEVEL_UP":
            d["level"] += 1; ts.frozen_level_val = d["level"]
            game.effects.add_banner("LEVEL UP!", (120, 200, 255), 36, 1.6, sub=f"Nível {d['level']}  ·  cortesia do GOD MODE")
            game.effects.screen_flash((120, 200, 255), 0.4)
            game.audio_mgr.play_sound("level_up")
            ts.log(f"LEVEL UP → {d['level']}", "info")
        elif cmd == "SET_SCORE":
            game.score = max(0, v); ts.frozen_score_val = game.score
            ts.log(f"Score = {_fmt(game.score)}", "ok")
        elif cmd == "ADD_SCORE":
            game.score = max(0, game.score + v); ts.frozen_score_val = game.score
            ts.log(f"Score +{_fmt(v)}", "ok")

        elif cmd == "UNLOCK_ALL_SKINS":
            for skin in Shop.SKINS:
                if skin not in d["unlocked_skins"]:
                    d["unlocked_skins"].append(skin)
            game.audio_mgr.play_sound("buy")
            ts.log("Todas as skins desbloqueadas", "gold")
            _toast(game, "TODAS AS SKINS LIBERADAS")
        elif cmd == "LOCK_ALL_SKINS":
            d["unlocked_skins"] = ["Classic"]
            d["equipped_skin"] = "Classic"
            ts.log("Skins bloqueadas (exceto Classic)", "warn")
        elif cmd == "EQUIP_SKIN":
            if v not in d["unlocked_skins"]:
                d["unlocked_skins"].append(v)
            d["equipped_skin"] = v
            ts.forced_skin_val = v
            game.audio_mgr.play_sound("confirm")
            ts.log(f"Skin equipada: {v}", "gold")

        elif cmd == "GROW_SNAKE":
            if game.snake:
                game.snake.grow(v)
                ts.log(f"Cobra +{v} segmentos", "ok")
        elif cmd == "SHRINK_SNAKE":
            s = game.snake
            if s and len(s.body) > 3:
                n = max(3, len(s.body) - (v or 1))
                s.body = s.body[:n]
                s.prev_body = s.prev_body[:n]
                s.grow_pending = 0
                ts.log(f"Cobra encolheu para {n}", "ok")
        elif cmd == "SET_COMBO":
            p = game.progression
            p.combo = max(0, v)
            p.combo_timer = p.max_combo_timer
            p.combo_multiplier = min(5.0, 1.0 + (max(1, p.combo) - 1) * 0.1)
            game.session_max_combo = max(game.session_max_combo, p.combo)
            ts.log(f"Combo = x{p.combo}", "ok")

        elif cmd == "SPAWN_FOOD":
            if game.food and game.snake:
                gw, gh = game.grid
                game.food.spawn(gw, gh, game.snake.body, game.obstacles, kind=v)
                ts.log(f"Comida trocada: {v}", "ok")
        elif cmd == "SPAWN_BONUS":
            if game.snake and game.state in ("PLAYING", "COUNTDOWN", "PAUSE"):
                from game.food import Food
                gw, gh = game.grid
                b = Food(gw, gh, game.tile_size, ttl=10.0)
                if b.spawn(gw, gh, game.snake.body, game.obstacles | {game.food.position}, kind=v):
                    game.bonus = b
                    ts.log(f"Bônus criado: {v}", "ok")
        elif cmd == "TELEPORT_FOOD":
            s = game.snake
            if game.food and s and s.body:
                gw, gh = game.grid
                hx, hy = s.body[0]
                dx, dy = s.direction
                for k in (2, 3, 4, 1):
                    tx, ty = (hx + dx * k) % gw, (hy + dy * k) % gh
                    if (tx, ty) not in s.body and (tx, ty) not in game.obstacles:
                        game.food.position = (tx, ty)
                        game.food.age = 0
                        break
                ts.log("Comida teleportada para a frente da cobra", "ok")
        elif cmd == "CLEAR_OBSTACLES":
            n = len(game.obstacles)
            game.obstacles.clear()
            game.obstacle_age.clear()
            ts.log(f"{n} obstáculos removidos", "ok")
        elif cmd == "ADD_OBSTACLES":
            if game.snake and game.food:
                game.add_obstacles(v or 5)
                ts.log(f"+{v or 5} obstáculos", "warn")
        elif cmd == "SLOW_MO":
            if game.state == "PLAYING":
                game.slow_time = 10.0
                game.audio_mgr.play_sound("slow")
                game.effects.screen_flash((90, 170, 255), 0.35)
                ts.log("Câmera lenta por 10s", "info")

        elif cmd == "START_GAME":
            game.menu.mode = v
            game.start_game()
            ts.log(f"Partida iniciada: {MODES[v]['name']}", "ok")
        elif cmd == "KILL":
            if game.state == "PLAYING" and game.snake:
                game.snake.alive = False
                game._trainer_original_end_game()
                ts.log("Game Over forçado", "warn")
        elif cmd == "TO_MENU":
            game.audio_mgr.set_duck(False)
            game.audio_mgr.play_music("menu")
            game.state = "MENU"
            ts.log("Voltou ao menu", "info")

        elif cmd == "FIREWORKS":
            w, h = game.width, game.height
            cols = [(255, 60, 120), (0, 255, 163), (41, 211, 255), (255, 200, 60), (170, 110, 255)]
            for _ in range(7):
                x, y = random.randint(80, w - 80), random.randint(90, h - 160)
                c = random.choice(cols)
                game.effects.add_ring(x, y, c, 36, random.uniform(4, 7))
                game.effects.add_explosion(x, y, c, 20)
            game.effects.screen_shake(0.2, 5)
            game.audio_mgr.play_sound("golden")
            ts.log("Fogos de artifício!", "pink")
        elif cmd == "COIN_RAIN":
            d["coins"] += 1000; ts.frozen_coins_val = d["coins"]
            for _ in range(14):
                x = random.randint(40, game.width - 40)
                game.effects.add_floating_text(x, random.randint(80, game.height - 80), "+$", (255, 210, 60), 14)
                game.effects.add_explosion(x, random.randint(60, 200), (255, 210, 60), 8)
            game.audio_mgr.play_sound("coin")
            ts.log("Chuva de moedas: +1.000", "gold")
        elif cmd == "QUAKE":
            game.effects.shake_enabled = True
            game.effects.screen_shake(1.2, 16)
            game.audio_mgr.play_sound("die", 0.5)
            game.effects.shake_enabled = game.save_mgr.data["settings"]["screen_shake"]
            ts.log("TERREMOTO!", "pink")

        elif cmd == "CREATE_SNAPSHOT":
            ts.snapshot = copy.deepcopy(d)
            ts.log("Snapshot do save criado", "info")
        elif cmd == "RESTORE_SNAPSHOT":
            if ts.snapshot:
                game.save_mgr.data = copy.deepcopy(ts.snapshot)
                ts.log("Snapshot restaurado", "info")
            else:
                ts.log("Nenhum snapshot salvo ainda", "warn")
        elif cmd == "SAVE_NOW":
            ts.allow_save = True
            game.save_mgr.save()
            ts.allow_save = False
            ts.log("Progresso GRAVADO no save.json", "warn")
    except Exception as e:
        ts.log(f"ERRO em {cmd}: {e}", "err")


# =====================================================================
# Interface (Tkinter) — tema neon
# =====================================================================
C = {
    "bg": "#07080f", "side": "#0c0e1a", "panel": "#0f1120", "card": "#141729", "card2": "#1b1f36",
    "border": "#262b4a", "text": "#e8ecff", "muted": "#7b83a8", "dim": "#4a5075",
    "neon": "#00ffa3", "pink": "#ff2e88", "cyan": "#29d3ff", "gold": "#ffc83d", "red": "#ff4d5e",
    "purple": "#a66bff", "orange": "#ff9a3d",
}


def _hex(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def blend(a, b, t):
    ra, rb = _hex(a), _hex(b)
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(ra, rb))


def rgb_hex(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c[:3])


class Fonts:
    def __init__(self, root):
        fams = set(tkfont.families(root))
        mono = next((f for f in ("JetBrains Mono", "Fira Code", "Hack", "DejaVu Sans Mono") if f in fams), "TkFixedFont")
        sans = next((f for f in ("Inter", "Cantarell", "Noto Sans", "DejaVu Sans") if f in fams), "TkDefaultFont")
        self.mono, self.sans = mono, sans
        self.title = (mono, 20, "bold")
        self.h1 = (mono, 15, "bold")
        self.h2 = (mono, 11, "bold")
        self.body = (sans, 10)
        self.small = (mono, 8)
        self.label = (mono, 9, "bold")
        self.big = (mono, 22, "bold")
        self.btn = (mono, 9, "bold")
        self.nav = (mono, 10, "bold")


BTN_KINDS = {
    "primary": (C["neon"], "#04140d"), "ghost": (C["card2"], C["text"]), "danger": (C["red"], "#ffffff"),
    "gold": (C["gold"], "#1c1400"), "cyan": (C["cyan"], "#03121a"), "pink": (C["pink"], "#ffffff"),
    "purple": (C["purple"], "#ffffff"), "orange": (C["orange"], "#1c0d00"),
}


class NeonButton(tk.Label):
    def __init__(self, parent, text, command, kind="ghost", font=None, padx=12, pady=6, **kw):
        bg, fg = BTN_KINDS[kind]
        self.base, self.fg = bg, fg
        self.hover = blend(bg, "#ffffff", 0.22)
        self.command = command
        super().__init__(parent, text=text, bg=bg, fg=fg, font=font, padx=padx, pady=pady, cursor="hand2", **kw)
        self.bind("<Enter>", lambda e: self.config(bg=self.hover))
        self.bind("<Leave>", lambda e: self.config(bg=self.base))
        self.bind("<Button-1>", self._click)

    def _click(self, _):
        self.config(bg="#ffffff", fg="#000000")
        self.after(90, lambda: self.config(bg=self.hover, fg=self.fg))
        if self.command:
            self.command()


class Toggle(tk.Canvas):
    """Switch animado."""

    def __init__(self, parent, get, set_, color=C["neon"], bg=C["card"]):
        super().__init__(parent, width=50, height=26, bg=bg, highlightthickness=0, cursor="hand2")
        self.get, self.set_, self.color = get, set_, color
        self.pos = 1.0 if get() else 0.0
        self.bind("<Button-1>", self._click)
        self._draw()

    def _click(self, _):
        self.set_(not self.get())
        self.sync()

    def _draw(self):
        self.delete("all")
        track = blend(C["border"], self.color, self.pos)
        for x0 in (2, 24):
            self.create_oval(x0, 2, x0 + 24, 24, fill=track, outline="")
        self.create_rectangle(14, 2, 36, 24, fill=track, outline="")
        x = 5 + self.pos * 22
        if self.pos > 0.5:
            self.create_oval(x - 3, 2, x + 21, 26, fill=blend(track, "#ffffff", 0.25), outline="")
        self.create_oval(x, 5, x + 17, 22, fill="#ffffff" if self.pos > 0.5 else "#c9cde6", outline="")

    def sync(self):
        target = 1.0 if self.get() else 0.0
        if abs(self.pos - target) < 0.01:
            if self.pos != target:
                self.pos = target
                self._draw()
            return
        self.pos += (target - self.pos) * 0.45
        self._draw()
        self.after(16, self.sync)


class Card(tk.Frame):
    def __init__(self, parent, title=None, accent=None, fonts=None, **kw):
        super().__init__(parent, bg=C["card"], highlightthickness=1, highlightbackground=C["border"], **kw)
        if title:
            head = tk.Frame(self, bg=C["card"])
            head.pack(fill="x", padx=14, pady=(12, 6))
            tk.Frame(head, bg=accent or C["neon"], width=4, height=16).pack(side="left", padx=(0, 8))
            tk.Label(head, text=title, bg=C["card"], fg=C["text"], font=fonts.h2).pack(side="left")
        self.body = tk.Frame(self, bg=C["card"])
        self.body.pack(fill="both", expand=True, padx=14, pady=(0, 12))


class StatCard(tk.Frame):
    def __init__(self, parent, title, color, fonts, bar=False):
        super().__init__(parent, bg=C["card"], highlightthickness=1, highlightbackground=C["border"])
        tk.Frame(self, bg=color, height=3).pack(fill="x")
        tk.Label(self, text=title, bg=C["card"], fg=C["muted"], font=fonts.small).pack(anchor="w", padx=12, pady=(8, 0))
        self.val = tk.Label(self, text="—", bg=C["card"], fg=color, font=fonts.big)
        self.val.pack(anchor="w", padx=12)
        self.sub = tk.Label(self, text="", bg=C["card"], fg=C["dim"], font=fonts.small)
        self.sub.pack(anchor="w", padx=12, pady=(0, 6 if not bar else 2))
        self.color = color
        self.bar = None
        if bar:
            self.bar = tk.Canvas(self, height=6, bg=C["card"], highlightthickness=0)
            self.bar.pack(fill="x", padx=12, pady=(0, 10))

    def set(self, value, sub="", ratio=None):
        if self.val.cget("text") != str(value):
            self.val.config(text=str(value))
        self.sub.config(text=sub)
        if self.bar is not None and ratio is not None:
            w = max(1, self.bar.winfo_width())
            self.bar.delete("all")
            self.bar.create_rectangle(0, 0, w, 6, fill=C["card2"], outline="")
            self.bar.create_rectangle(0, 0, int(w * max(0, min(1, ratio))), 6, fill=self.color, outline="")


class TrainerGUI(tk.Tk):
    W, H = 1080, 690

    def __init__(self, game, ts):
        super().__init__()
        self.game, self.ts = game, ts
        self.f = Fonts(self)
        self.title("SNAKE EVOLUTION · GOD MODE")
        self.geometry(f"{self.W}x{self.H}")
        self.minsize(980, 660)
        self.configure(bg=C["bg"])
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.toggles = []
        self.pages = {}
        self.nav_items = {}
        self.current = None
        self._log_seen = -1
        self._t0 = time.time()

        self._build_header()
        self._build_footer()
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True)
        self._build_sidebar(body)
        self.content = tk.Frame(body, bg=C["bg"])
        self.content.pack(side="left", fill="both", expand=True, padx=18, pady=12)

        self._page_dashboard()
        self._page_player()
        self._page_skins()
        self._page_cheats()
        self._page_fun()
        self._page_hotkeys()
        self._page_console()
        self.show("dash")

        ts.log("God Mode conectado ao jogo", "god")
        self._animate_header()
        self._tick()

    # ------------------------------------------------------------ helpers
    def cmd(self, name, **kw):
        self.ts.cmd_queue.put((name, kw))

    def toggle(self, parent, attr, color=C["neon"], bg=C["card"], on_change=None):
        def get():
            return getattr(self.ts, attr)

        def set_(v):
            setattr(self.ts, attr, v)
            self.ts.log(f"{attr.replace('_', ' ').upper()}: {'ON' if v else 'OFF'}", "god" if attr == "god_mode" else "ok")
            if on_change:
                on_change(v)
        t = Toggle(parent, get, set_, color, bg)
        self.toggles.append(t)
        return t

    def toggle_row(self, parent, title, desc, attr, color=C["neon"], on_change=None):
        row = tk.Frame(parent, bg=C["card"])
        row.pack(fill="x", pady=5)
        txt = tk.Frame(row, bg=C["card"])
        txt.pack(side="left", fill="x", expand=True)
        tk.Label(txt, text=title, bg=C["card"], fg=C["text"], font=self.f.label).pack(anchor="w")
        tk.Label(txt, text=desc, bg=C["card"], fg=C["muted"], font=self.f.body).pack(anchor="w")
        self.toggle(row, attr, color, on_change=on_change).pack(side="right", padx=4)
        return row

    def page(self, key):
        fr = tk.Frame(self.content, bg=C["bg"])
        self.pages[key] = fr
        return fr

    def page_title(self, parent, title, subtitle, color=C["neon"]):
        hd = tk.Frame(parent, bg=C["bg"])
        hd.pack(fill="x", pady=(0, 12))
        tk.Label(hd, text=title, bg=C["bg"], fg=color, font=self.f.h1).pack(anchor="w")
        tk.Label(hd, text=subtitle, bg=C["bg"], fg=C["muted"], font=self.f.body).pack(anchor="w")

    def show(self, key):
        if self.current:
            self.pages[self.current].pack_forget()
            self.nav_items[self.current].set_active(False)
        self.current = key
        self.pages[key].pack(fill="both", expand=True)
        self.nav_items[key].set_active(True)

    # ------------------------------------------------------------- header
    def _build_header(self):
        self.header = tk.Canvas(self, height=86, bg=C["side"], highlightthickness=0)
        self.header.pack(fill="x")
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x")
        self.ram_var_frame = tk.Frame(self.header, bg=C["side"])
        tk.Label(self.ram_var_frame, text="RAM ONLY", bg=C["side"], fg=C["muted"], font=self.f.label).pack(side="left", padx=(0, 8))
        self.toggle(self.ram_var_frame, "ram_only", C["cyan"], C["side"], on_change=self._ram_changed).pack(side="left")
        self.ram_hint = tk.Label(self.ram_var_frame, text="", bg=C["side"], font=self.f.small)
        self.ram_hint.pack(side="left", padx=8)

    def _ram_changed(self, v):
        if not v:
            self.ts.log("ATENÇÃO: RAM ONLY desligado — trapaças serão GRAVADAS no save!", "err")

    def _animate_header(self):
        c = self.header
        w = max(self.winfo_width(), 900)
        t = time.time() - self._t0
        c.delete("anim")
        # linhas de grade
        for x in range(0, w, 28):
            c.create_line(x, 0, x, 86, fill="#10132a", tags="anim")
        # cobra neon do logo
        n = 14
        for i in range(n - 1, -1, -1):
            x = 30 + i * -0 + 14 + (n - i) * 11
            y = 43 + math.sin(t * 4 - i * 0.55) * 10
            col = blend(C["pink"], C["neon"], i / n)
            r = 9 - i * 0.35
            c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="", tags="anim")
        hx = 25 + n * 11
        hy = 43 + math.sin(t * 4) * 10
        c.create_oval(hx - 11, hy - 11, hx + 11, hy + 11, fill=C["neon"], outline="", tags="anim")
        c.create_oval(hx + 1, hy - 6, hx + 7, hy, fill="#ffffff", outline="", tags="anim")
        c.create_oval(hx + 1, hy + 1, hx + 7, hy + 7, fill="#ffffff", outline="", tags="anim")
        c.create_oval(hx + 4, hy - 4, hx + 7, hy - 1, fill="#000000", outline="", tags="anim")
        c.create_oval(hx + 4, hy + 3, hx + 7, hy + 6, fill="#000000", outline="", tags="anim")
        # título com brilho
        glow = blend(C["neon"], "#ffffff", (math.sin(t * 3) + 1) / 6)
        c.create_text(214, 30, text="SNAKE EVOLUTION", anchor="w", fill=glow, font=self.f.title, tags="anim")
        c.create_text(216, 58, text="G O D   M O D E   T R A I N E R", anchor="w",
                      fill=blend(C["pink"], C["purple"], (math.sin(t * 2) + 1) / 2), font=self.f.label, tags="anim")
        # status de conexão
        pulse = (math.sin(t * 5) + 1) / 2
        x0 = w - 420
        c.create_oval(x0, 22, x0 + 12, 34, fill=blend("#0a3a28", C["neon"], pulse), outline="", tags="anim")
        c.create_text(x0 + 20, 28, text="CONECTADO", anchor="w", fill=C["neon"], font=self.f.label, tags="anim")
        fps = self.game.clock.get_fps()
        c.create_text(x0 + 120, 28, text=f"{self.game.state}  ·  {fps:.0f} FPS", anchor="w", fill=C["muted"],
                      font=self.f.label, tags="anim")
        if not c.find_withtag("ramwin"):
            c.create_window(x0, 60, window=self.ram_var_frame, anchor="w", tags="ramwin")
        else:
            c.coords("ramwin", x0, 60)
        on = self.ts.ram_only
        self.ram_hint.config(text="nada é salvo" if on else "GRAVANDO NO SAVE!", fg=C["cyan"] if on else C["red"])
        self.after(40, self._animate_header)

    # ------------------------------------------------------------ sidebar
    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=C["side"], width=210)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Frame(parent, bg=C["border"], width=1).pack(side="left", fill="y")
        tk.Label(side, text="NAVEGAÇÃO", bg=C["side"], fg=C["dim"], font=self.f.small).pack(anchor="w", padx=20, pady=(18, 8))
        items = [("dash", "◉  Painel", C["neon"]), ("player", "♛  Jogador", C["gold"]), ("skins", "✦  Skins", C["purple"]),
                 ("cheats", "⚡  Trapaças", C["pink"]), ("fun", "★  Diversão", C["orange"]),
                 ("keys", "⌨  Atalhos", C["cyan"]), ("console", "▤  Console", C["muted"])]
        gui = self

        class NavItem(tk.Frame):
            def __init__(self, key, text, color):
                super().__init__(side, bg=C["side"], cursor="hand2")
                self.color = color
                self.bar = tk.Frame(self, bg=C["side"], width=4)
                self.bar.pack(side="left", fill="y")
                self.lbl = tk.Label(self, text=text, bg=C["side"], fg=C["muted"], font=gui.f.nav, anchor="w",
                                    padx=16, pady=10)
                self.lbl.pack(side="left", fill="x", expand=True)
                self.pack(fill="x", padx=(0, 10), pady=1)
                self.active = False
                for wdg in (self, self.lbl):
                    wdg.bind("<Button-1>", lambda e, k=key: gui.show(k))
                    wdg.bind("<Enter>", lambda e: self._hover(True))
                    wdg.bind("<Leave>", lambda e: self._hover(False))

            def _hover(self, on):
                if not self.active:
                    self.lbl.config(bg=C["card"] if on else C["side"], fg=C["text"] if on else C["muted"])

            def set_active(self, on):
                self.active = on
                self.bar.config(bg=self.color if on else C["side"])
                self.lbl.config(bg=C["card"] if on else C["side"], fg=self.color if on else C["muted"])

        for key, text, color in items:
            self.nav_items[key] = NavItem(key, text, color)

        # chips de cheats ativos
        tk.Label(side, text="CHEATS ATIVOS", bg=C["side"], fg=C["dim"], font=self.f.small).pack(anchor="w", padx=20, pady=(26, 6))
        self.chips = tk.Label(side, text="", bg=C["side"], fg=C["pink"], font=self.f.label, justify="left",
                              anchor="w", wraplength=180)
        self.chips.pack(anchor="w", padx=20)

    # ------------------------------------------------------------- footer
    def _build_footer(self):
        ft = tk.Frame(self, bg=C["side"])
        ft.pack(side="bottom", fill="x")
        tk.Frame(self, bg=C["border"], height=1).pack(side="bottom", fill="x")
        tk.Label(ft, text="F2 God · F3 Skins · F4 +10k · F5 Level · F6 Combo · F7 Congelar · F8 Bot · F9 Paredes · F10 Fogos",
                 bg=C["side"], fg=C["dim"], font=self.f.small).pack(side="left", padx=16, pady=8)
        NeonButton(ft, "⏻  DESATIVAR TUDO (F12)", lambda: disable_all_mods(self.ts), "danger", self.f.btn,
                   padx=10, pady=4).pack(side="right", padx=12, pady=6)

    # ============================================================ páginas
    def _page_dashboard(self):
        p = self.page("dash")
        self.page_title(p, "PAINEL AO VIVO", "Tudo que está acontecendo no jogo, em tempo real.")
        top = tk.Frame(p, bg=C["bg"])
        top.pack(fill="both", expand=True)

        mapc = Card(top, "MINIMAPA", C["neon"], self.f)
        mapc.pack(side="left", fill="y")
        self.minimap = tk.Canvas(mapc.body, width=360, height=270, bg="#0a0c18", highlightthickness=0)
        self.minimap.pack()
        self.map_info = tk.Label(mapc.body, text="", bg=C["card"], fg=C["muted"], font=self.f.small)
        self.map_info.pack(anchor="w", pady=(6, 0))

        grid = tk.Frame(top, bg=C["bg"])
        grid.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self.st_score = StatCard(grid, "SCORE", C["text"], self.f)
        self.st_coins = StatCard(grid, "MOEDAS", C["gold"], self.f)
        self.st_level = StatCard(grid, "NÍVEL", C["cyan"], self.f, bar=True)
        self.st_combo = StatCard(grid, "COMBO", C["orange"], self.f, bar=True)
        self.st_len = StatCard(grid, "TAMANHO", C["neon"], self.f)
        self.st_speed = StatCard(grid, "VELOCIDADE", C["pink"], self.f)
        cards = [self.st_score, self.st_coins, self.st_level, self.st_combo, self.st_len, self.st_speed]
        for i, sc in enumerate(cards):
            sc.grid(row=i // 2, column=i % 2, sticky="nsew", padx=5, pady=5)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        qa = Card(p, "AÇÕES RÁPIDAS", C["pink"], self.f)
        qa.pack(fill="x", pady=(14, 0))
        row = tk.Frame(qa.body, bg=C["card"])
        row.pack(fill="x")
        tk.Label(row, text="NOVA PARTIDA:", bg=C["card"], fg=C["muted"], font=self.f.label).pack(side="left", padx=(0, 8))
        kinds = {"classic": "primary", "infinite": "cyan", "obstacles": "orange"}
        for m in MODE_ORDER:
            NeonButton(row, MODES[m]["name"], lambda m=m: self.cmd("START_GAME", val=m), kinds[m], self.f.btn).pack(side="left", padx=3)
        NeonButton(row, "☠ GAME OVER", lambda: self.cmd("KILL"), "danger", self.f.btn).pack(side="right", padx=3)
        NeonButton(row, "⌂ MENU", lambda: self.cmd("TO_MENU"), "ghost", self.f.btn).pack(side="right", padx=3)
        row2 = tk.Frame(qa.body, bg=C["card"])
        row2.pack(fill="x", pady=(10, 0))
        for label, attr, col in (("GOD MODE", "god_mode", C["pink"]), ("AUTO-PILOT", "auto_collect", C["neon"]),
                                 ("SEM PAREDES", "no_wall_collision", C["cyan"]), ("COMBO ∞", "infinite_combo", C["orange"])):
            f = tk.Frame(row2, bg=C["card"])
            f.pack(side="left", padx=(0, 22))
            self.toggle(f, attr, col).pack(side="left")
            tk.Label(f, text=label, bg=C["card"], fg=C["text"], font=self.f.label).pack(side="left", padx=6)

    def _page_player(self):
        p = self.page("player")
        self.page_title(p, "JOGADOR", "Edite moedas, XP, nível e score. Use o cadeado para congelar o valor.", C["gold"])
        card = Card(p, "ATRIBUTOS", C["gold"], self.f)
        card.pack(fill="x")
        self.player_rows = {}
        rows = [
            ("coins", "MOEDAS", C["gold"], "SET_COINS", "freeze_coins",
             [("+100", "ADD_COINS", 100), ("+10K", "ADD_COINS", 10000), ("+1M", "ADD_COINS", 1000000), ("ZERAR", "SET_COINS", 0)]),
            ("xp", "XP", C["cyan"], "SET_XP", "freeze_xp",
             [("+500", "ADD_XP", 500), ("+5K", "ADD_XP", 5000), ("+50K", "ADD_XP", 50000)]),
            ("level", "NÍVEL", C["purple"], "SET_LEVEL", "freeze_level",
             [("-1", "ADD_LEVEL", -1), ("+1", "ADD_LEVEL", 1), ("+10", "ADD_LEVEL", 10), ("99", "SET_LEVEL", 99)]),
            ("score", "SCORE", C["text"], "SET_SCORE", "freeze_score",
             [("+100", "ADD_SCORE", 100), ("+1K", "ADD_SCORE", 1000), ("+100K", "ADD_SCORE", 100000)]),
        ]
        for key, label, color, set_cmd, freeze_attr, quick in rows:
            r = tk.Frame(card.body, bg=C["card2"], highlightthickness=0)
            r.pack(fill="x", pady=5)
            tk.Frame(r, bg=color, width=4).pack(side="left", fill="y")
            tk.Label(r, text=label, bg=C["card2"], fg=C["muted"], font=self.f.label, width=8, anchor="w").pack(side="left", padx=(12, 0), pady=10)
            live = tk.Label(r, text="0", bg=C["card2"], fg=color, font=self.f.h1, width=11, anchor="w")
            live.pack(side="left")
            var = tk.StringVar()
            e = tk.Entry(r, textvariable=var, width=10, bg=C["bg"], fg=C["text"], insertbackground=color,
                         relief="flat", font=self.f.h2, highlightthickness=1, highlightbackground=C["border"],
                         highlightcolor=color)
            e.pack(side="left", padx=6, ipady=4)

            def do_set(v=var, c=set_cmd):
                try:
                    self.cmd(c, val=int(v.get().replace(".", "").strip()))
                    v.set("")
                except ValueError:
                    self.ts.log("Valor inválido: digite um número", "err")
            e.bind("<Return>", lambda ev, f=do_set: f())
            NeonButton(r, "DEFINIR", do_set, "primary", self.f.btn).pack(side="left", padx=4)
            for txt, c, v in quick:
                NeonButton(r, txt, lambda c=c, v=v: self.cmd(c, val=v), "ghost", self.f.btn, padx=8).pack(side="left", padx=2)
            fz = tk.Frame(r, bg=C["card2"])
            fz.pack(side="right", padx=10)
            tk.Label(fz, text="🔒", bg=C["card2"], fg=C["muted"], font=self.f.body).pack(side="left", padx=4)

            def on_freeze(on, k=key, a=freeze_attr):
                if on:
                    val = self.game.score if k == "score" else self.game.save_mgr.data[k]
                    setattr(self.ts, f"frozen_{k}_val" if k != "level" else "frozen_level_val", val)
            self.toggle(fz, freeze_attr, color, C["card2"], on_change=on_freeze).pack(side="left")
            self.player_rows[key] = live

        snap = Card(p, "SAVE & SNAPSHOTS", C["cyan"], self.f)
        snap.pack(fill="x", pady=(14, 0))
        r = tk.Frame(snap.body, bg=C["card"])
        r.pack(fill="x")
        NeonButton(r, "📸 CRIAR SNAPSHOT", lambda: self.cmd("CREATE_SNAPSHOT"), "cyan", self.f.btn).pack(side="left", padx=(0, 6))
        NeonButton(r, "↺ RESTAURAR", lambda: self.cmd("RESTORE_SNAPSHOT"), "ghost", self.f.btn).pack(side="left", padx=6)
        NeonButton(r, "💾 GRAVAR AGORA NO SAVE", lambda: self.cmd("SAVE_NOW"), "orange", self.f.btn).pack(side="right")
        tk.Label(snap.body, text="Com RAM ONLY ligado nada é salvo. 'Gravar agora' força a gravação do estado atual (inclusive trapaças).",
                 bg=C["card"], fg=C["muted"], font=self.f.body).pack(anchor="w", pady=(8, 0))

    def _page_skins(self):
        p = self.page("skins")
        self.page_title(p, "SKINS", "Clique numa skin para equipar na hora (desbloqueia automaticamente).", C["purple"])
        bar = tk.Frame(p, bg=C["bg"])
        bar.pack(fill="x", pady=(0, 10))
        NeonButton(bar, "✦ DESBLOQUEAR TODAS", lambda: self.cmd("UNLOCK_ALL_SKINS"), "purple", self.f.btn).pack(side="left")
        NeonButton(bar, "BLOQUEAR TODAS", lambda: self.cmd("LOCK_ALL_SKINS"), "ghost", self.f.btn).pack(side="left", padx=8)
        ff = tk.Frame(bar, bg=C["bg"])
        ff.pack(side="right")
        tk.Label(ff, text="FIXAR SKIN EQUIPADA", bg=C["bg"], fg=C["muted"], font=self.f.label).pack(side="left", padx=8)

        def on_force(on):
            self.ts.forced_skin_val = self.game.save_mgr.data["equipped_skin"]
        self.toggle(ff, "force_skin", C["purple"], C["bg"], on_change=on_force).pack(side="left")

        grid = tk.Frame(p, bg=C["bg"])
        grid.pack(fill="both", expand=True)
        self.skin_cards = {}
        for i, (name, data) in enumerate(Shop.SKINS.items()):
            rc = rgb_hex(Shop.RARITY_COLORS[data["rarity"]])
            card = tk.Frame(grid, bg=C["card"], highlightthickness=2, highlightbackground=C["border"], cursor="hand2")
            card.grid(row=i // 4, column=i % 4, sticky="nsew", padx=5, pady=5)
            cv = tk.Canvas(card, width=170, height=44, bg="#0a0c18", highlightthickness=0)
            cv.pack(padx=10, pady=(10, 6))
            self._draw_skin_preview(cv, data)
            tk.Label(card, text=name, bg=C["card"], fg=C["text"], font=self.f.h2).pack(anchor="w", padx=10)
            info = tk.Frame(card, bg=C["card"])
            info.pack(fill="x", padx=10, pady=(0, 10))
            tk.Label(info, text=data["rarity"].upper(), bg=C["card"], fg=rc, font=self.f.small).pack(side="left")
            status = tk.Label(info, text="", bg=C["card"], font=self.f.small)
            status.pack(side="right")
            for w in (card, cv, status, info):
                w.bind("<Button-1>", lambda e, n=name: self.cmd("EQUIP_SKIN", val=n))
            for w in card.winfo_children():
                w.bind("<Button-1>", lambda e, n=name: self.cmd("EQUIP_SKIN", val=n))
            self.skin_cards[name] = (card, status, rc)
        for c in range(4):
            grid.columnconfigure(c, weight=1)

    def _draw_skin_preview(self, cv, data):
        style = data.get("style")
        n = 9
        for i in range(n):
            x = 14 + (n - 1 - i) * 17
            y = 22 + math.sin(i * 0.8) * 5
            if style == "rainbow":
                import colorsys
                r, g, b = colorsys.hsv_to_rgb(i / n, 0.85, 1)
                col = rgb_hex((r * 255, g * 255, b * 255))
            elif style == "striped" and i % 2 == 0 and i:
                col = "#3a3a3a"
            else:
                col = rgb_hex(data["head_color"] if i == 0 else data["color"])
            if data.get("glow"):
                cv.create_oval(x - 12, y - 12, x + 12, y + 12, fill=blend("#0a0c18", col, 0.25), outline="")
            r = 9 if i == 0 else 8 - i * 0.25
            cv.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="")
            if style == "robot":
                cv.create_rectangle(x - 3, y - 3, x + 3, y + 3, fill="#00ffff", outline="")
        hx = 14 + (n - 1) * 17
        cv.create_oval(hx + 1, 15, hx + 6, 20, fill="white", outline="")
        cv.create_oval(hx + 1, 24, hx + 6, 29, fill="white", outline="")

    def _page_cheats(self):
        p = self.page("cheats")
        self.page_title(p, "TRAPAÇAS", "Quebre as regras do jogo. Tudo vale na hora.", C["pink"])
        cols = tk.Frame(p, bg=C["bg"])
        cols.pack(fill="both", expand=True)
        left = Card(cols, "MODIFICADORES", C["pink"], self.f)
        left.pack(side="left", fill="both", expand=True, padx=(0, 7))
        self.toggle_row(left.body, "GOD MODE", "Invencível: atravessa paredes, o próprio corpo e obstáculos.", "god_mode", C["pink"])
        self.toggle_row(left.body, "AUTO-PILOT (BOT)", "IA com busca de caminho caça a comida sozinha.", "auto_collect", C["neon"])
        self.toggle_row(left.body, "SEM PAREDES", "As bordas viram portais em qualquer modo.", "no_wall_collision", C["cyan"])
        self.toggle_row(left.body, "COMBO INFINITO", "O combo nunca expira.", "infinite_combo", C["orange"])
        self.toggle_row(left.body, "CONGELAR JOGO", "Para o tempo da partida (F7 para soltar).", "freeze_game", C["cyan"])

        tk.Label(left.body, text="VELOCIDADE DA COBRA", bg=C["card"], fg=C["text"], font=self.f.label).pack(anchor="w", pady=(14, 6))
        seg = tk.Frame(left.body, bg=C["card"])
        seg.pack(anchor="w")
        self.speed_btns = {}
        for v in (0.25, 0.5, 1.0, 2.0, 3.0, 5.0):
            b = tk.Label(seg, text=f"{v:g}x", bg=C["card2"], fg=C["text"], font=self.f.btn, padx=11, pady=6, cursor="hand2")
            b.pack(side="left", padx=1)
            b.bind("<Button-1>", lambda e, v=v: self._set_speed(v))
            self.speed_btns[v] = b

        right = tk.Frame(cols, bg=C["bg"])
        right.pack(side="left", fill="both", expand=True, padx=(7, 0))
        sn = Card(right, "COBRA", C["neon"], self.f)
        sn.pack(fill="x")
        r = tk.Frame(sn.body, bg=C["card"])
        r.pack(fill="x")
        for txt, c, v, k in (("+1", "GROW_SNAKE", 1, "ghost"), ("+10", "GROW_SNAKE", 10, "ghost"), ("+50", "GROW_SNAKE", 50, "primary"),
                             ("-1", "SHRINK_SNAKE", 1, "ghost"), ("-10", "SHRINK_SNAKE", 10, "ghost")):
            NeonButton(r, txt, lambda c=c, v=v: self.cmd(c, val=v), k, self.f.btn, padx=12).pack(side="left", padx=2)
        r2 = tk.Frame(sn.body, bg=C["card"])
        r2.pack(fill="x", pady=(8, 0))
        tk.Label(r2, text="COMBO:", bg=C["card"], fg=C["muted"], font=self.f.label).pack(side="left")
        for v in (10, 25, 50, 99):
            NeonButton(r2, f"x{v}", lambda v=v: self.cmd("SET_COMBO", val=v), "orange", self.f.btn, padx=9).pack(side="left", padx=2)

        fd = Card(right, "COMIDA & ITENS", C["gold"], self.f)
        fd.pack(fill="x", pady=(14, 0))
        tk.Label(fd.body, text="TROCAR A COMIDA PRINCIPAL", bg=C["card"], fg=C["muted"], font=self.f.small).pack(anchor="w")
        r = tk.Frame(fd.body, bg=C["card"])
        r.pack(fill="x", pady=(4, 8))
        for kind, lab, k in (("apple", "🍎 MAÇÃ", "danger"), ("golden", "★ DOURADA", "gold"), ("coin", "● MOEDA", "orange"), ("slow", "◷ LENTO", "cyan")):
            NeonButton(r, lab, lambda kind=kind: self.cmd("SPAWN_FOOD", val=kind), k, self.f.btn, padx=8).pack(side="left", padx=2)
        tk.Label(fd.body, text="CRIAR ITEM BÔNUS EXTRA", bg=C["card"], fg=C["muted"], font=self.f.small).pack(anchor="w")
        r = tk.Frame(fd.body, bg=C["card"])
        r.pack(fill="x", pady=(4, 8))
        for kind, lab in (("golden", "★ DOURADA"), ("coin", "● MOEDA"), ("slow", "◷ LENTO")):
            NeonButton(r, lab, lambda kind=kind: self.cmd("SPAWN_BONUS", val=kind), "ghost", self.f.btn, padx=8).pack(side="left", padx=2)
        NeonButton(fd.body, "⇢ TELEPORTAR COMIDA PARA A FRENTE DA COBRA", lambda: self.cmd("TELEPORT_FOOD"), "primary", self.f.btn).pack(fill="x", pady=(4, 0))

        ob = Card(right, "OBSTÁCULOS", C["orange"], self.f)
        ob.pack(fill="x", pady=(14, 0))
        r = tk.Frame(ob.body, bg=C["card"])
        r.pack(fill="x")
        NeonButton(r, "LIMPAR TODOS", lambda: self.cmd("CLEAR_OBSTACLES"), "primary", self.f.btn).pack(side="left", padx=(0, 4))
        NeonButton(r, "+5 OBSTÁCULOS", lambda: self.cmd("ADD_OBSTACLES", val=5), "orange", self.f.btn).pack(side="left", padx=4)

    def _set_speed(self, v):
        self.ts.game_speed_mult = v
        self.ts.log(f"Velocidade da cobra x{v:g}", "ok")

    def _page_fun(self):
        p = self.page("fun")
        self.page_title(p, "DIVERSÃO", "Botões que não servem pra nada além de zoeira. 🎉", C["orange"])
        grid = tk.Frame(p, bg=C["bg"])
        grid.pack(fill="both", expand=True)
        tiles = [
            ("🎆", "FOGOS DE ARTIFÍCIO", "Explosões coloridas na tela", C["pink"], lambda: self.cmd("FIREWORKS")),
            ("💰", "CHUVA DE MOEDAS", "+1.000 moedas com estilo", C["gold"], lambda: self.cmd("COIN_RAIN")),
            ("🌈", "COBRA ARCO-ÍRIS", "Equipa a skin mítica", C["purple"], lambda: self.cmd("EQUIP_SKIN", val="Rainbow")),
            ("🐍", "COBRA GIGANTE", "+50 segmentos de uma vez", C["neon"], lambda: self.cmd("GROW_SNAKE", val=50)),
            ("🚀", "TURBO 3x", "Velocidade absurda", C["red"], lambda: self._set_speed(3.0)),
            ("⏳", "CÂMERA LENTA", "10 segundos em slow-motion", C["cyan"], lambda: self.cmd("SLOW_MO")),
            ("⬆", "LEVEL UP", "Sobe de nível com festa", C["cyan"], lambda: self.cmd("LEVEL_UP")),
            ("🌋", "TERREMOTO", "Tremor de tela máximo", C["orange"], lambda: self.cmd("QUAKE")),
            ("🔥", "COMBO x99", "Multiplicador no talo", C["orange"], lambda: self.cmd("SET_COMBO", val=99)),
        ]
        for i, (icon, title, desc, col, fn) in enumerate(tiles):
            t = tk.Frame(grid, bg=C["card"], highlightthickness=2, highlightbackground=C["border"], cursor="hand2")
            t.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)
            tk.Frame(t, bg=col, height=3).pack(fill="x")
            ic = tk.Label(t, text=icon, bg=C["card"], fg=col, font=(self.f.sans, 26))
            ic.pack(pady=(14, 2))
            tl = tk.Label(t, text=title, bg=C["card"], fg=C["text"], font=self.f.h2)
            tl.pack()
            dl = tk.Label(t, text=desc, bg=C["card"], fg=C["muted"], font=self.f.body)
            dl.pack(pady=(2, 14))
            ws = (t, ic, tl, dl)

            def enter(e, ws=ws, col=col):
                ws[0].config(highlightbackground=col)
                for w in ws:
                    w.config(bg=C["card2"])

            def leave(e, ws=ws):
                ws[0].config(highlightbackground=C["border"])
                for w in ws:
                    w.config(bg=C["card"])

            def click(e, fn=fn, ws=ws):
                for w in ws:
                    w.config(bg="#2a3060")
                self.after(120, lambda: [w.config(bg=C["card2"]) for w in ws])
                fn()
            for w in ws:
                w.bind("<Enter>", enter)
                w.bind("<Leave>", leave)
                w.bind("<Button-1>", click)
        for c in range(3):
            grid.columnconfigure(c, weight=1)
        for r in range(3):
            grid.rowconfigure(r, weight=1)

    def _page_hotkeys(self):
        p = self.page("keys")
        self.page_title(p, "ATALHOS", "Funcionam com a janela do JOGO em foco.", C["cyan"])
        card = Card(p, "TECLAS DE FUNÇÃO", C["cyan"], self.f)
        card.pack(fill="x")
        keys = [("F2", "Liga/desliga God Mode"), ("F3", "Desbloqueia todas as skins"), ("F4", "+10.000 moedas"),
                ("F5", "Level up instantâneo"), ("F6", "+10 de combo e combo infinito"), ("F7", "Congela/descongela o jogo"),
                ("F8", "Liga/desliga o Auto-pilot"), ("F9", "Liga/desliga Sem Paredes"), ("F10", "Fogos de artifício"),
                ("F11", "Tela cheia (do jogo)"), ("F12", "Desativa todas as trapaças")]
        for i, (k, d) in enumerate(keys):
            r = tk.Frame(card.body, bg=C["card"])
            r.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 30), pady=6)
            tk.Label(r, text=k, bg=C["card2"], fg=C["cyan"], font=self.f.h2, width=4, pady=4,
                     highlightthickness=1, highlightbackground=C["border"]).pack(side="left")
            tk.Label(r, text=d, bg=C["card"], fg=C["text"], font=self.f.body).pack(side="left", padx=10)

    def _page_console(self):
        p = self.page("console")
        self.page_title(p, "CONSOLE", "Registro de tudo que o trainer fez.", C["muted"])
        card = Card(p, None, None, self.f)
        card.pack(fill="both", expand=True)
        bar = tk.Frame(card.body, bg=C["card"])
        bar.pack(fill="x", pady=(10, 6))
        NeonButton(bar, "LIMPAR", self._clear_logs, "ghost", self.f.btn).pack(side="right")
        self.log_txt = tk.Text(card.body, bg="#05060c", fg=C["text"], font=(self.f.mono, 10), relief="flat",
                               highlightthickness=0, padx=12, pady=10, state="disabled", wrap="word")
        self.log_txt.pack(fill="both", expand=True)
        for tag, col in (("time", C["dim"]), ("info", C["cyan"]), ("ok", C["neon"]), ("warn", C["orange"]),
                         ("err", C["red"]), ("gold", C["gold"]), ("god", C["pink"]), ("pink", C["pink"])):
            self.log_txt.tag_config(tag, foreground=col)

    def _clear_logs(self):
        self.ts.logs.clear()
        self.ts.log_serial += 1

    # ================================================================ loop
    def _tick(self):
        try:
            self._refresh()
        except Exception as e:  # nunca deixar o painel morrer
            print("[trainer]", e)
        self.after(120, self._tick)

    def _refresh(self):
        g, ts = self.game, self.ts
        d = g.save_mgr.data
        for t in self.toggles:
            t.sync()
        mods = ts.active_mods()
        self.chips.config(text="\n".join("● " + m for m in mods) if mods else "nenhum", fg=C["pink"] if mods else C["dim"])

        if self.current == "dash":
            self._draw_minimap()
            self.st_score.set(_fmt(g.score), f"recorde {_fmt(g.save_mgr.mode_high(g.mode))}")
            self.st_coins.set(_fmt(d["coins"]), "congeladas" if ts.freeze_coins else "")
            xp, req = g.progression.get_xp_progress()
            self.st_level.set(d["level"], f"{_fmt(xp)} / {_fmt(req)} XP", xp / max(1, req))
            p = g.progression
            self.st_combo.set(f"x{p.combo}", f"multiplicador {p.combo_multiplier:.1f}",
                              p.combo_timer / p.max_combo_timer if p.combo else 0)
            n = len(g.snake.body) if g.snake else 0
            self.st_len.set(n, f"maior: {d['longest_snake']}")
            delay = g.snake.move_delay if g.snake else 0
            self.st_speed.set(f"{1 / delay:.1f}" if delay else "—", f"casas/seg · x{ts.game_speed_mult:g}")
        elif self.current == "player":
            for k, lbl in self.player_rows.items():
                lbl.config(text=_fmt(g.score if k == "score" else d[k]))
        elif self.current == "skins":
            for name, (card, status, rc) in self.skin_cards.items():
                if name == d["equipped_skin"]:
                    status.config(text="● EQUIPADA", fg=C["neon"])
                    card.config(highlightbackground=C["neon"])
                elif name in d["unlocked_skins"]:
                    status.config(text="LIBERADA", fg=C["muted"])
                    card.config(highlightbackground=C["border"])
                else:
                    status.config(text=f"🔒 {Shop.SKINS[name]['price']}", fg=C["dim"])
                    card.config(highlightbackground=C["border"])
        elif self.current == "cheats":
            for v, b in self.speed_btns.items():
                on = abs(v - ts.game_speed_mult) < 1e-6
                b.config(bg=C["pink"] if on else C["card2"], fg="#ffffff" if on else C["text"])
        elif self.current == "console" and ts.log_serial != self._log_seen:
            self._log_seen = ts.log_serial
            self.log_txt.config(state="normal")
            self.log_txt.delete("1.0", "end")
            for tm, msg, kind in ts.logs:
                self.log_txt.insert("end", f"[{tm}] ", "time")
                self.log_txt.insert("end", msg + "\n", kind)
            self.log_txt.see("end")
            self.log_txt.config(state="disabled")

    def _draw_minimap(self):
        g = self.game
        c = self.minimap
        c.delete("all")
        cs = 9
        gw, gh = g.grid
        c.create_rectangle(0, 0, gw * cs, gh * cs, fill="#0a0c18", outline="")
        for x in range(0, gw * cs, cs * 5):
            c.create_line(x, 0, x, gh * cs, fill="#11152a")
        for y in range(0, gh * cs, cs * 5):
            c.create_line(0, y, gw * cs, y, fill="#11152a")
        in_game = g.state in ("COUNTDOWN", "PLAYING", "PAUSE", "DYING", "GAME_OVER")
        if not in_game or not g.snake:
            c.create_text(gw * cs // 2, gh * cs // 2, text=f"{g.state}\n\naguardando partida...", fill=C["muted"],
                          font=self.f.label, justify="center")
            self.map_info.config(text="Inicie uma partida pelas ações rápidas abaixo.")
            return
        border = C["cyan"] if (g.snake.wrap or g.snake.invincible) else C["red"]
        c.create_rectangle(1, 1, gw * cs - 1, gh * cs - 1, outline=border, dash=(4, 3) if border == C["cyan"] else None)
        for (x, y) in list(g.obstacles):
            c.create_rectangle(x * cs, y * cs, x * cs + cs, y * cs + cs, fill="#5a5e7a", outline="#2a2d40")
        items = [g.food] + ([g.bonus] if g.bonus else [])
        for it in items:
            if it:
                x, y = it.position
                col = rgb_hex(it.color)
                c.create_oval(x * cs - 3, y * cs - 3, x * cs + cs + 3, y * cs + cs + 3, fill=blend("#0a0c18", col, 0.3), outline="")
                c.create_oval(x * cs + 1, y * cs + 1, x * cs + cs - 1, y * cs + cs - 1, fill=col, outline="")
        body = list(g.snake.body)
        skin = Shop.get_skin(g.save_mgr.data["equipped_skin"])
        base, head = rgb_hex(skin["color"]), rgb_hex(skin["head_color"])
        n = len(body)
        for i in range(n - 1, -1, -1):
            x, y = body[i]
            col = C["pink"] if (i == 0 and self.ts.god_mode) else head if i == 0 else blend(base, "#0a0c18", 0.5 * i / max(1, n))
            c.create_rectangle(x * cs + 1, y * cs + 1, x * cs + cs - 1, y * cs + cs - 1, fill=col, outline="")
        mode = MODES[g.mode]["name"]
        self.map_info.config(text=f"MODO {mode}  ·  cabeça {body[0] if body else '-'}  ·  {len(g.obstacles)} obstáculos")

    def _on_close(self):
        disable_all_mods(self.ts)
        self.destroy()


# =====================================================================
def run_trainer(game, ts):
    gui = TrainerGUI(game, ts)
    gui.mainloop()


if __name__ == "__main__":
    game = Game()
    ts = TrainerState()
    inject_trainer(game, ts)
    threading.Thread(target=run_trainer, args=(game, ts), daemon=True).start()
    try:
        game.run()
    except KeyboardInterrupt:
        pass
