import math
import pygame

KEY_DIRS = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
}

_matrix_font = None


def _shade(c, amt):
    return tuple(max(0, min(255, int(v + amt))) for v in c[:3])


class Snake:
    def __init__(self, x, y, tile_size):
        self.tile_size = tile_size
        self.body = [(x, y), (x - 1, y), (x - 2, y)]
        self.prev_body = list(self.body)
        self.direction = (1, 0)
        self.new_direction = (1, 0)
        self.input_queue = []
        self.grow_pending = 0
        self.alive = True
        self.move_timer = 0.0
        self.move_delay = 0.1
        self.wrap = False
        self.invincible = False  # usado pelo God Mode Trainer
        self.eat_pulse = 0.0

    # ------------------------------------------------------------- controle
    def handle_input(self, event):
        if event.type != pygame.KEYDOWN:
            return
        d = KEY_DIRS.get(event.key)
        if not d:
            return
        last = self.input_queue[-1] if self.input_queue else self.new_direction
        if d == last or (d[0] == -last[0] and d[1] == -last[1]):
            return
        if len(self.input_queue) < 3:
            self.input_queue.append(d)

    def _next_direction(self):
        if self.input_queue:
            self.new_direction = self.input_queue.pop(0)
        nd = self.new_direction
        if nd[0] == -self.direction[0] and nd[1] == -self.direction[1]:
            nd = self.direction
        self.direction = nd

    # ---------------------------------------------------------------- lógica
    def next_head(self, grid_width, grid_height):
        hx, hy = self.body[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]
        if self.wrap:
            nx %= grid_width
            ny %= grid_height
        return nx, ny

    def update(self, dt, grid_width, grid_height, obstacles=()):
        if not self.alive:
            return False
        self.eat_pulse = max(0.0, self.eat_pulse - dt * 3)
        self.move_timer += dt
        if self.move_timer < self.move_delay:
            return False
        self.move_timer -= self.move_delay
        if self.move_timer > self.move_delay:  # evita "atropelos" após travadas
            self.move_timer = 0.0
        return self.step(grid_width, grid_height, obstacles)

    def step(self, grid_width, grid_height, obstacles=()):
        self._next_direction()
        new_head = self.next_head(grid_width, grid_height)
        body_check = self.body if self.grow_pending > 0 else self.body[:-1]
        if self.invincible:
            new_head = (new_head[0] % grid_width, new_head[1] % grid_height)
        elif (new_head[0] < 0 or new_head[0] >= grid_width or
                new_head[1] < 0 or new_head[1] >= grid_height or
                new_head in body_check or new_head in obstacles):
            self.alive = False
            self.prev_body = list(self.body)
            return True
        self.prev_body = list(self.body)
        self.body.insert(0, new_head)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.body.pop()
        return True

    def grow(self, amount=1):
        self.grow_pending += amount
        self.eat_pulse = 1.0

    # ------------------------------------------------------------ desenho
    def _positions(self):
        """Posições interpoladas (em pixels, canto sup. esquerdo) para movimento suave."""
        ts = self.tile_size
        if not self.alive or self.move_delay <= 0:
            prog = 1.0
        else:
            prog = min(1.0, self.move_timer / self.move_delay)
        out = []
        for i, seg in enumerate(self.body):
            prev = self.prev_body[i] if i < len(self.prev_body) else self.prev_body[-1] if self.prev_body else seg
            dx, dy = seg[0] - prev[0], seg[1] - prev[1]
            if abs(dx) > 1 or abs(dy) > 1:  # atravessou a borda: sem interpolação
                out.append((seg[0] * ts, seg[1] * ts, True))
            else:
                # Começa na posição anterior e chega na atual
                fx = prev[0] + dx * prog
                fy = prev[1] + dy * prog
                out.append((fx * ts, fy * ts, False))
        return out

    def draw(self, surface, skin_data):
        if not self.body:
            return
        global _matrix_font
        ts = self.tile_size
        base_color = skin_data["color"]
        head_color = skin_data["head_color"]
        glow = skin_data.get("glow", False)
        style = skin_data.get("style", "normal")
        t = pygame.time.get_ticks()
        pos = self._positions()
        n = len(pos)
        half = ts / 2

        def seg_color(i):
            is_head = i == 0
            c = head_color if is_head else base_color
            if style == "rainbow":
                col = pygame.Color(0)
                col.hsva = ((t // 5 + i * 18) % 360, 90, 100, 100)
                c = (col.r, col.g, col.b)
            elif style == "striped" and not is_head and i % 2 == 0:
                c = _shade(c, -150)
            elif not is_head:
                # leve degradê até a cauda
                c = _shade(c, -50 * (i / max(1, n)))
            return c

        layer = surface
        if style == "ghost":
            layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)

        # Brilho
        if glow and style != "ghost":
            gs = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            for i in range(n - 1, -1, -1):
                x, y, _ = pos[i]
                c = seg_color(i)
                pygame.draw.circle(gs, (*c, 38), (x + half, y + half), half + 6)
            surface.blit(gs, (0, 0))

        # Conectores entre segmentos (corpo contínuo)
        for i in range(n - 1, 0, -1):
            x1, y1, _ = pos[i]
            x2, y2, _ = pos[i - 1]
            if abs(x1 - x2) <= ts * 1.05 and abs(y1 - y2) <= ts * 1.05:
                c = seg_color(i)
                pygame.draw.line(layer, c, (x1 + half, y1 + half), (x2 + half, y2 + half), ts - 4)

        # Segmentos
        for i in range(n - 1, -1, -1):
            x, y, _ = pos[i]
            is_head = i == 0
            c = seg_color(i)
            shrink = 0 if is_head else int(min(5, i * 5 / max(1, n)))
            if is_head and self.eat_pulse > 0:
                shrink = -int(4 * self.eat_pulse)
            rect = pygame.Rect(round(x), round(y), ts, ts).inflate(-shrink, -shrink)
            col = (*c, 140) if style == "ghost" else c
            pygame.draw.rect(layer, col, rect, border_radius=7)

            if style == "spiky" and not is_head and i % 2 == 0:
                pygame.draw.polygon(layer, (255, 255, 255), [
                    (rect.centerx, rect.top - 4), (rect.left + 4, rect.top + 3), (rect.right - 4, rect.top + 3)])
            elif style == "robot":
                pygame.draw.rect(layer, (45, 45, 55), rect.inflate(-8, -8), border_radius=2)
                blink = (t // 300 + i) % 4 == 0
                pygame.draw.rect(layer, (0, 255, 255) if not blink else (255, 60, 60), rect.inflate(-13, -13))
            elif style == "matrix" and not is_head:
                if _matrix_font is None:
                    _matrix_font = pygame.font.SysFont("monospace", 13, bold=True)
                ch = "1" if (i + t // 180) % 2 == 0 else "0"
                txt = _matrix_font.render(ch, True, (0, 70, 0))
                layer.blit(txt, txt.get_rect(center=rect.center))
            elif style not in ("ghost", "rainbow", "striped"):
                # brilho superior estilo "gel"
                hl = pygame.Rect(rect.x + 4, rect.y + 3, rect.w - 8, max(2, rect.h // 4))
                pygame.draw.rect(layer, _shade(c, 70), hl, border_radius=3)

            part = skin_data.get("particles")
            if part and not is_head:
                phase = math.sin(t / 150 + i)
                if part == "fire":
                    pygame.draw.circle(layer, (255, 220, 0), rect.center, 2 + int(phase > 0))
                elif part == "ice":
                    pygame.draw.circle(layer, (255, 255, 255), rect.center, 2)
                elif part == "sparkle" and (i + t // 120) % 5 == 0:
                    cx, cy = rect.center
                    pygame.draw.line(layer, (255, 255, 255), (cx - 4, cy), (cx + 4, cy), 2)
                    pygame.draw.line(layer, (255, 255, 255), (cx, cy - 4), (cx, cy + 4), 2)

        if style == "ghost":
            surface.blit(layer, (0, 0))

        self._draw_head_details(surface, pos[0], style, t)

    def _draw_head_details(self, surface, head_pos, style, t):
        ts = self.tile_size
        x, y = round(head_pos[0]), round(head_pos[1])
        dx, dy = self.direction
        cx, cy = x + ts // 2, y + ts // 2
        eye_c, pupil_c = (255, 255, 255), (10, 10, 20)
        if style == "robot":
            eye_c, pupil_c = (255, 40, 40), (255, 255, 0)
        if not self.alive:
            pupil_c = (200, 0, 0)
        er = max(3, ts // 5)
        # Língua (pisca de vez em quando)
        if self.alive and (t // 120) % 9 == 0:
            tx, ty = cx + dx * (ts // 2 + 5), cy + dy * (ts // 2 + 5)
            pygame.draw.line(surface, (255, 60, 90), (cx + dx * ts // 2, cy + dy * ts // 2), (tx, ty), 2)
        px, py = -dy, dx  # perpendicular
        for side in (-1, 1):
            ex = cx + dx * 3 + px * side * 5
            ey = cy + dy * 3 + py * side * 5
            pygame.draw.circle(surface, eye_c, (ex, ey), er)
            pygame.draw.circle(surface, pupil_c, (ex + dx * 1, ey + dy * 1), max(1, er - 2))

    @staticmethod
    def draw_preview(surface, skin_data, rect, tile=16):
        """Mini cobra estática para a loja."""
        s = Snake(0, 0, tile)
        cols = max(3, rect.w // tile)
        s.body = [(cols - 1 - i, 0) for i in range(cols)]
        s.prev_body = list(s.body)
        s.alive = True
        s.move_timer = s.move_delay
        surf = pygame.Surface((rect.w + 20, tile + 20), pygame.SRCALPHA)
        sub = pygame.Surface((cols * tile, tile), pygame.SRCALPHA)
        s.draw(sub, skin_data)
        surf.blit(sub, (0, 10))
        surface.blit(surf, (rect.x, rect.y - 10))
