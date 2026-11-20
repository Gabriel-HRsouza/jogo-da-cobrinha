import math
import random
import sys

import pygame

pygame.mixer.pre_init(44100, -16, 2, 512)

from config import (WIDTH, HEIGHT, HUD_H, TILE, GRID_W, GRID_H, FPS, BASE_DELAY, MIN_DELAY, DELAY_PER_APPLE,
                    MODES, ICON_PATH, BG_GRID_A, BG_GRID_B, TEXT, GOLD, draw_text)
from game.snake import Snake
from game.food import Food
from game.effects import EffectsManager
from systems.save_manager import SaveManager
from systems.audio_manager import AudioManager
from systems.progression import ProgressionManager
from systems.shop import Shop
from ui.menu import MainMenu
from ui.hud import HUD
from ui.screens import GameOverScreen, ShopScreen, SettingsScreen, PauseScreen

SLOW_DURATION = 6.0
SLOW_FACTOR = 1.7
OBSTACLE_SHAPES = [
    [(0, 0)], [(0, 0), (1, 0)], [(0, 0), (0, 1)], [(0, 0), (1, 0), (0, 1), (1, 1)],
    [(0, 0), (1, 0), (2, 0)], [(0, 0), (0, 1), (0, 2)], [(0, 0), (1, 0), (1, 1)],
]


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Snake Evolution")
        try:
            pygame.display.set_icon(pygame.image.load(ICON_PATH))
        except Exception:
            pass

        self.save_mgr = SaveManager()
        self.audio_mgr = AudioManager()
        st = self.save_mgr.data["settings"]
        self.audio_mgr.set_volumes(st["sfx_volume"], st["music_volume"])
        self.muted = False

        self.base_width = self.width = WIDTH
        self.base_height = self.height = HEIGHT
        self.tile_size = TILE
        flags = pygame.SCALED | (pygame.FULLSCREEN if st["fullscreen"] else 0)
        try:
            self.screen = pygame.display.set_mode((self.width, self.height), flags, vsync=1)
        except pygame.error:
            self.screen = pygame.display.set_mode((self.width, self.height), flags)
        self.clock = pygame.time.Clock()
        pygame.key.set_repeat()

        self.world_surface = pygame.Surface((self.width, self.height))
        self.game_area = pygame.Surface((self.width, self.height - HUD_H))
        self._bg_cache = {}

        self.effects = EffectsManager()
        self.progression = ProgressionManager(self.save_mgr)
        self.hud = HUD(self.save_mgr, self.progression)
        self.menu = MainMenu(self.width, self.height, self.save_mgr, self.audio_mgr)
        self.shop_screen = ShopScreen(self.width, self.height, self.save_mgr, self.audio_mgr)
        self.game_over_screen = GameOverScreen(self.width, self.height, self.save_mgr, self.audio_mgr)
        self.settings_screen = SettingsScreen(self.width, self.height, self.save_mgr, self.audio_mgr,
                                              on_change=self.apply_setting)
        self.pause_screen = PauseScreen(self.width, self.height, self.audio_mgr)
        self.apply_setting(None)

        self.state = "MENU"  # MENU, SHOP, SETTINGS, COUNTDOWN, PLAYING, PAUSE, DYING, GAME_OVER
        self.mode = self.menu.mode
        self.snake = None
        self.food = None
        self.bonus = None
        self.obstacles = set()
        self.obstacle_age = {}
        self.score = 0
        self.apples_eaten = 0
        self.session_xp = 0
        self.session_coins = 0
        self.session_max_combo = 0
        self.time_alive = 0.0
        self.countdown = 0.0
        self.dying_timer = 0.0
        self.slow_time = 0.0
        self.toast = ("", 0.0)
        self.audio_mgr.play_music("menu")

    # ------------------------------------------------------------ settings
    def apply_setting(self, key):
        st = self.save_mgr.data["settings"]
        self.effects.particles_enabled = st["particles"]
        self.effects.shake_enabled = st["screen_shake"]
        if not getattr(self, "muted", False):
            self.audio_mgr.set_volumes(st["sfx_volume"], st["music_volume"])
        if key == "fullscreen":
            self._set_fullscreen(st["fullscreen"])
        if key == "sfx_volume":
            self.audio_mgr.play_sound("coin")

    def _set_fullscreen(self, on):
        is_full = bool(pygame.display.get_surface().get_flags() & pygame.FULLSCREEN)
        if on != is_full:
            pygame.display.toggle_fullscreen()

    def _show_toast(self, text):
        self.toast = (text, 1.6)

    # --------------------------------------------------------------- partida
    @property
    def grid(self):
        return GRID_W, GRID_H

    def compute_delay(self):
        lvl_bonus = min(0.012, self.save_mgr.data["level"] * 0.0004)
        d = max(MIN_DELAY, BASE_DELAY - self.apples_eaten * DELAY_PER_APPLE - lvl_bonus)
        if self.slow_time > 0:
            d *= SLOW_FACTOR
        return d

    def start_game(self):
        self.mode = self.menu.mode
        self.save_mgr.data["last_mode"] = self.mode
        mode = MODES[self.mode]
        gw, gh = self.grid
        self.snake = Snake(gw // 4, gh // 2, self.tile_size)
        self.snake.wrap = mode["wrap"]
        self.obstacles = set()
        self.obstacle_age = {}
        self.bonus = None
        self.bonus_timer = random.uniform(10, 16)
        self.slow_time = 0.0
        self.food = Food(gw, gh, self.tile_size)
        self.food.spawn(gw, gh, self.snake.body, kind="apple")
        if mode["obstacles"]:
            self.add_obstacles(6)

        self.score = 0
        self.apples_eaten = 0
        self.session_xp = 0
        self.session_coins = 0
        self.session_max_combo = 0
        self.time_alive = 0.0
        self.progression.combo = 0
        self.progression.combo_timer = 0
        self.progression.combo_multiplier = 1.0
        self.progression.levels_gained = 0
        self.snake.move_delay = self.compute_delay()
        self.hud.mode = self.mode
        self.hud.shown_score = 0
        self.effects.clear()

        self.countdown = 3.0
        self._last_count = 4
        self.state = "COUNTDOWN"
        self.audio_mgr.set_duck(False)
        self.audio_mgr.play_music("game")

    def add_obstacles(self, count):
        gw, gh = self.grid
        head = self.snake.body[0]
        dx, dy = self.snake.direction
        for _ in range(count):
            for _attempt in range(60):
                shape = random.choice(OBSTACLE_SHAPES)
                ox, oy = random.randint(1, gw - 4), random.randint(1, gh - 4)
                cells = [(ox + sx, oy + sy) for sx, sy in shape]
                ok = True
                for c in cells:
                    if (c in self.obstacles or c in self.snake.body or c == self.food.position
                            or (self.bonus and c == self.bonus.position)
                            or abs(c[0] - head[0]) + abs(c[1] - head[1]) < 6):
                        ok = False
                        break
                    # nunca bem na frente da cabeça
                    if dx and c[1] == head[1] and 0 < (c[0] - head[0]) * dx < 14:
                        ok = False
                        break
                    if dy and c[0] == head[0] and 0 < (c[1] - head[1]) * dy < 14:
                        ok = False
                        break
                if ok:
                    for c in cells:
                        self.obstacles.add(c)
                        self.obstacle_age[c] = 0.0
                    break

    def end_game(self):
        self.audio_mgr.play_sound("die")
        self.effects.screen_shake(0.5, 10)
        self.effects.screen_flash((255, 40, 40), 0.5)
        skin = Shop.get_skin(self.save_mgr.data["equipped_skin"])
        length = len(self.snake.body)
        self.effects.add_death_explosion(self.snake.body, self.tile_size, skin["color"], HUD_H)

        is_highscore = self.save_mgr.check_high_score(self.score, self.mode)
        d = self.save_mgr.data
        d["total_apples"] += self.apples_eaten
        d["games_played"] += 1
        d["deaths"] += 1
        d["total_playtime"] += self.time_alive
        if length > d["longest_snake"]:
            d["longest_snake"] = length
        self.save_mgr.save()

        self.snake.body = []
        self.audio_mgr.stop_music(300)
        self.game_over_screen.set_stats(self.score, self.session_xp, self.session_coins, self.session_max_combo,
                                        is_highscore, self.mode, length, self.apples_eaten, self.time_alive)
        self.dying_timer = 1.1
        self.state = "DYING"

    # ---------------------------------------------------------------- eventos
    def handle_events(self):
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                self.quit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    st = self.save_mgr.data["settings"]
                    st["fullscreen"] = not st["fullscreen"]
                    self.save_mgr.save()
                    self._set_fullscreen(st["fullscreen"])
                elif event.key == pygame.K_m and self.state not in ("SHOP",):
                    self.muted = not self.muted
                    st = self.save_mgr.data["settings"]
                    if self.muted:
                        self.audio_mgr.set_volumes(0, 0)
                    else:
                        self.audio_mgr.set_volumes(st["sfx_volume"], st["music_volume"])
                    self._show_toast("SOM DESLIGADO" if self.muted else "SOM LIGADO")

            if self.state in ("PLAYING", "COUNTDOWN"):
                self.snake.handle_input(event)
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_p):
                    self.pause()
                elif event.type == pygame.WINDOWFOCUSLOST and self.state == "PLAYING":
                    self.pause()
        return events

    def pause(self):
        self._pre_pause_state = self.state
        self.state = "PAUSE"
        self.pause_screen.list.selected = 0
        self.audio_mgr.set_duck(True)
        self.audio_mgr.play_sound("pause")

    def quit(self):
        self.save_mgr.save()
        pygame.quit()
        sys.exit()

    # -------------------------------------------------------------- update
    def update(self, dt):
        self.effects.update(dt)
        self.audio_mgr.update()
        if self.toast[1] > 0:
            self.toast = (self.toast[0], self.toast[1] - dt)
        for c in self.obstacle_age:
            self.obstacle_age[c] += dt

        if self.state == "COUNTDOWN":
            self.countdown -= dt
            n = math.ceil(self.countdown)
            if n != self._last_count:
                self._last_count = n
                if n > 0:
                    self.audio_mgr.play_sound("beep")
                else:
                    self.audio_mgr.play_sound("go")
                    self.effects.add_banner("VAI!", (120, 255, 150), 40, 0.8)
                    self.state = "PLAYING"
            return

        if self.state == "DYING":
            self.dying_timer -= dt
            if self.dying_timer <= 0:
                self.state = "GAME_OVER"
                self.audio_mgr.play_sound("gameover")
                self.audio_mgr.play_music("menu")
            return

        if self.state != "PLAYING":
            return

        self.time_alive += dt
        self.progression.update(dt)
        gw, gh = self.grid

        if self.slow_time > 0:
            self.slow_time -= dt
            if self.slow_time <= 0:
                self.snake.move_delay = self.compute_delay()
        self.hud.slow_time = max(0.0, self.slow_time)
        self.hud.slow_max = SLOW_DURATION

        # Item bônus temporário
        if self.bonus:
            if not self.bonus.update(dt):
                self.bonus = None
        else:
            self.bonus_timer -= dt
            if self.bonus_timer <= 0:
                self.bonus_timer = random.uniform(12, 20)
                kind = random.choices(["golden", "coin", "slow"], weights=[4, 4, 3])[0]
                b = Food(gw, gh, self.tile_size, ttl=7.0)
                if b.spawn(gw, gh, self.snake.body, self.obstacles | {self.food.position}, kind=kind):
                    self.bonus = b
        self.food.update(dt)

        if self.snake.update(dt, gw, gh, self.obstacles):
            if not self.snake.alive:
                self.end_game()
                if self.state == "PLAYING":  # God Mode do trainer ignorou a morte
                    self.snake.alive = True
                return
            head = self.snake.body[0]
            if head == self.food.position:
                self.eat(self.food, head)
                gw, gh = self.grid
                blocked = set(self.obstacles)
                if self.bonus:
                    blocked.add(self.bonus.position)
                if not self.food.spawn(gw, gh, self.snake.body, blocked):
                    self.effects.add_banner("ZERADO!", GOLD, 34, 3)
                    self.end_game()
                    return
                if MODES[self.mode]["obstacles"] and self.apples_eaten % 4 == 0 and len(self.obstacles) < 70:
                    self.add_obstacles(1)
            elif self.bonus and head == self.bonus.position:
                self.eat(self.bonus, head)
                self.bonus = None

    def eat(self, item, head):
        ts = self.tile_size
        px, py = head[0] * ts + ts // 2, head[1] * ts + ts // 2 + HUD_H
        xp, coins = self.progression.eat_apple(item.xp, item.coins)
        combo = self.progression.combo
        pts = max(1, round(item.points * 10 * self.progression.combo_multiplier))
        self.score += pts
        self.apples_eaten += 1
        self.session_xp += xp
        self.session_coins += coins
        self.session_max_combo = max(self.session_max_combo, combo)

        self.audio_mgr.play_eat(combo)
        self.effects.add_explosion(px, py, item.color, 18)
        self.effects.add_floating_text(px, py - 14, f"+{pts}", (255, 255, 255), 12)
        self.snake.grow(min(3, item.points))

        if item.type == "golden":
            self.audio_mgr.play_sound("golden")
            self.effects.add_ring(px, py, (255, 215, 0), 30, 6)
            self.effects.screen_flash((255, 215, 0), 0.35)
            self.effects.screen_shake(0.15, 4)
        elif item.type == "coin":
            self.audio_mgr.play_sound("coin")
            self.effects.add_floating_text(px, py + 6, f"+{coins} moedas", GOLD, 9)
        elif item.type == "slow":
            self.audio_mgr.play_sound("slow")
            self.slow_time = SLOW_DURATION
            self.effects.screen_flash((90, 170, 255), 0.35)
            self.effects.add_ring(px, py, (120, 200, 255), 30, 5)

        if combo >= 5 and combo % 5 == 0:
            self.audio_mgr.play_sound("combo")
            self.effects.add_banner(f"COMBO x{combo}!", (255, 150, 40), 30, 1.0)

        if self.progression.levels_gained:
            self.progression.levels_gained = 0
            lvl = self.save_mgr.data["level"]
            self.audio_mgr.play_sound("level_up")
            self.effects.add_banner("LEVEL UP!", (120, 200, 255), 36, 1.8,
                                    sub=f"Nível {lvl}  ·  +{(lvl - 1) * 50} moedas")
            self.effects.screen_flash((120, 200, 255), 0.4)
            for _ in range(3):
                self.effects.add_explosion(random.randint(100, self.width - 100), random.randint(150, 400),
                                           (120, 200, 255), 25)

        self.snake.move_delay = self.compute_delay()

    # ---------------------------------------------------------------- draw
    def _background(self):
        key = self.mode
        if key not in self._bg_cache:
            s = pygame.Surface(self.game_area.get_size())
            for y in range(GRID_H):
                for x in range(GRID_W):
                    s.fill(BG_GRID_A if (x + y) % 2 else BG_GRID_B, (x * TILE, y * TILE, TILE, TILE))
            col = MODES[key]["color"]
            if MODES[key]["wrap"]:
                # bordas tracejadas = portais
                w, h = s.get_size()
                for i in range(0, w, 16):
                    pygame.draw.line(s, col, (i, 0), (i + 8, 0), 2)
                    pygame.draw.line(s, col, (i, h - 2), (i + 8, h - 2), 2)
                for i in range(0, h, 16):
                    pygame.draw.line(s, col, (0, i), (0, i + 8), 2)
                    pygame.draw.line(s, col, (w - 2, i), (w - 2, i + 8), 2)
            else:
                pygame.draw.rect(s, (200, 60, 70), s.get_rect(), 2)
            self._bg_cache[key] = s
        return self._bg_cache[key]

    def _draw_obstacles(self, surf):
        t = pygame.time.get_ticks() / 1000
        for (x, y) in self.obstacles:
            age = self.obstacle_age.get((x, y), 9)
            k = min(1.0, age * 3)
            r = pygame.Rect(x * TILE, y * TILE, TILE, TILE)
            if k < 1:
                # aviso piscando antes de virar sólido
                if int(age * 12) % 2 == 0:
                    pygame.draw.rect(surf, (255, 80, 60), r, 2, border_radius=4)
                continue
            pygame.draw.rect(surf, (60, 62, 80), r, border_radius=4)
            pygame.draw.rect(surf, (95, 98, 125), r.inflate(-4, -4), border_radius=3)
            pygame.draw.line(surf, (140, 145, 175), (r.x + 4, r.y + 4), (r.right - 6, r.y + 4), 2)
            glow = int(60 + 40 * math.sin(t * 3 + x + y))
            pygame.draw.rect(surf, (glow + 120, 70, 60), r, 1, border_radius=4)

    def draw(self):
        dx, dy = self.effects.get_shake_offset()
        world = self.world_surface
        in_game = self.state in ("COUNTDOWN", "PLAYING", "PAUSE", "DYING", "GAME_OVER")

        if in_game:
            world.fill((0, 0, 0))
            area = self.game_area
            area.blit(self._background(), (0, 0))
            if self.slow_time > 0:
                tint = pygame.Surface(area.get_size(), pygame.SRCALPHA)
                tint.fill((40, 90, 200, int(35 + 15 * math.sin(pygame.time.get_ticks() / 150))))
                area.blit(tint, (0, 0))
            self._draw_obstacles(area)
            if self.food:
                self.food.draw(area)
            if self.bonus:
                self.bonus.draw(area)
            if self.snake:
                self.snake.draw(area, Shop.get_skin(self.save_mgr.data["equipped_skin"]))
            world.blit(area, (0, HUD_H))
            self.effects.draw(world)
            self.hud.draw(world, self.score)

            if self.state == "COUNTDOWN":
                n = max(1, math.ceil(self.countdown))
                frac = self.countdown - (n - 1)
                size = int(40 + 50 * frac)
                draw_text(world, str(n), min(90, size), TEXT, (self.width // 2, self.height // 2), "center",
                          alpha=int(255 * min(1.0, frac * 2)))
                draw_text(world, "use SETAS ou WASD", 10, (180, 190, 220), (self.width // 2, self.height // 2 + 70),
                          "center")
            self.effects.draw_overlay(world)

            self.screen.fill((0, 0, 0))
            self.screen.blit(world, (dx, dy))
            if self.state == "PAUSE":
                self.pause_screen.draw(self.screen)
            elif self.state == "GAME_OVER":
                self.game_over_screen.draw(self.screen)
        elif self.state == "MENU":
            self.menu.draw(self.screen, 0)
        elif self.state == "SHOP":
            self.shop_screen.draw(self.screen)
        elif self.state == "SETTINGS":
            self.settings_screen.draw(self.screen)

        if self.toast[1] > 0:
            draw_text(self.screen, self.toast[0], 10, (255, 255, 255), (self.width // 2, self.height - 40), "center",
                      alpha=int(255 * min(1.0, self.toast[1] * 2)))
        pygame.display.flip()

    # ----------------------------------------------------------------- loop
    def run(self):
        while True:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            prev_state = self.state
            events = self.handle_events()
            if self.state != prev_state:  # ex.: ESC acabou de pausar; não reprocessar a mesma tecla
                events = []

            if self.state == "MENU":
                action = self.menu.update(events)
                if action == "play":
                    self.start_game()
                elif action == "shop":
                    self.state = "SHOP"
                elif action == "settings":
                    self.settings_screen.list.selected = 0
                    self.state = "SETTINGS"
                elif action == "quit":
                    self.quit()
            elif self.state == "SHOP":
                if self.shop_screen.update(events, dt) == "menu":
                    self.state = "MENU"
            elif self.state == "SETTINGS":
                if self.settings_screen.update(events) == "menu":
                    self.state = "MENU"
            elif self.state == "PAUSE":
                action = self.pause_screen.update(events)
                if action == "resume":
                    self.state = getattr(self, "_pre_pause_state", "PLAYING")
                    self.audio_mgr.set_duck(False)
                elif action == "restart":
                    self.start_game()
                elif action == "menu":
                    self.audio_mgr.set_duck(False)
                    self.audio_mgr.play_music("menu")
                    self.state = "MENU"
            elif self.state == "GAME_OVER":
                action = self.game_over_screen.update(events, dt)
                if action == "restart":
                    self.start_game()
                elif action == "menu":
                    self.state = "MENU"

            self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()
