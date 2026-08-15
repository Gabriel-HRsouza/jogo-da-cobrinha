import pygame
import tkinter as tk
from tkinter import ttk
import threading
import queue
import copy
import sys
import time

from main import Game
from systems.shop import Shop

# -------------------------
# Trainer Backend State
# -------------------------
class TrainerState:
    def __init__(self):
        self.cmd_queue = queue.Queue()
        
        # Freezes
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
        self.snapshot = None

    def log(self, msg):
        t = time.strftime("%H:%M:%S")
        s = f"[{t}] {msg}"
        self.logs.append(s)
        if len(self.logs) > 50:
            self.logs.pop(0)

# -------------------------
# Pygame Injection Logic
# -------------------------
def inject_trainer(game: Game, ts: TrainerState):
    original_handle_events = game.handle_events
    original_end_game = game.end_game
    original_save = game.save_mgr.save
    
    # --- PATCH SAVE ---
    def patched_save():
        if ts.ram_only and not ts.allow_save:
            return # Block save
        original_save()
        
    game.save_mgr.save = patched_save
    
    # --- PATCH END GAME ---
    def patched_end_game():
        if ts.god_mode:
            return # Ignore death
        original_end_game()
        
    game.end_game = patched_end_game
    
    # --- PATCH HANDLE EVENTS (Main Injection Loop) ---
    def patched_handle_events():
        # 1. Process Trainer Commands
        while not ts.cmd_queue.empty():
            cmd, args = ts.cmd_queue.get()
            process_command(game, ts, cmd, args)
            
        # 2. Enforce Freezes
        if ts.freeze_coins:
            game.save_mgr.data["coins"] = ts.frozen_coins_val
        if ts.freeze_xp:
            game.save_mgr.data["xp"] = ts.frozen_xp_val
        if ts.freeze_level:
            game.save_mgr.data["level"] = ts.frozen_level_val
        if ts.freeze_score and hasattr(game, "score"):
            game.score = ts.frozen_score_val
            
        if ts.infinite_combo:
            game.progression.combo_timer = 5.0
            game.session_max_combo = max(game.session_max_combo, game.progression.combo)
            
        if ts.force_skin:
            game.save_mgr.data["equipped_skin"] = ts.forced_skin_val
            
        # 3. Game Mods
        if game.state == "PLAYING" and game.snake and game.food:
            if ts.no_wall_collision:
                head = game.snake.body[0]
                grid_w = game.width // game.tile_size
                grid_h = (game.height - 50) // game.tile_size
                wrapped_x = head[0] % grid_w
                wrapped_y = head[1] % grid_h
                if head[0] != wrapped_x or head[1] != wrapped_y:
                    game.snake.body[0] = (wrapped_x, wrapped_y)
                    
            if ts.auto_collect:
                # Simple pathfinding
                head = game.snake.body[0]
                food = game.food.position
                dx = food[0] - head[0]
                dy = food[1] - head[1]
                
                if dx > 0 and game.snake.direction != (-1, 0):
                    game.snake.new_direction = (1, 0)
                elif dx < 0 and game.snake.direction != (1, 0):
                    game.snake.new_direction = (-1, 0)
                elif dy > 0 and game.snake.direction != (0, -1):
                    game.snake.new_direction = (0, 1)
                elif dy < 0 and game.snake.direction != (0, 1):
                    game.snake.new_direction = (0, -1)

            # Speed Mod
            base_speed = 0.1 - min(0.05, game.save_mgr.data["level"] * 0.002)
            game.snake.move_delay = base_speed / ts.game_speed_mult

        # Check Hotkeys
        events = original_handle_events()
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_F2:
                    ts.god_mode = not ts.god_mode
                    ts.log(f"God Mode {'ON' if ts.god_mode else 'OFF'}")
                elif e.key == pygame.K_F3:
                    process_command(game, ts, "UNLOCK_ALL_SKINS", {})
                elif e.key == pygame.K_F4:
                    game.save_mgr.data["coins"] += 10000
                    ts.log("+10.000 Coins")
                elif e.key == pygame.K_F5:
                    game.save_mgr.data["level"] += 1
                    ts.log("+1 Level")
                elif e.key == pygame.K_F6:
                    game.progression.combo += 10
                    ts.infinite_combo = True
                    ts.log("Max Combo + Infinite Timer ON")
                elif e.key == pygame.K_F7:
                    ts.freeze_game = not ts.freeze_game
                    ts.log(f"Freeze Game {'ON' if ts.freeze_game else 'OFF'}")
                elif e.key == pygame.K_F8:
                    ts.auto_collect = not ts.auto_collect
                    ts.log(f"Auto Collect {'ON' if ts.auto_collect else 'OFF'}")
                elif e.key == pygame.K_F12:
                    disable_all_mods(ts)

        return [] if ts.freeze_game else events
        
    game.handle_events = patched_handle_events

def disable_all_mods(ts):
    ts.freeze_coins = False
    ts.freeze_xp = False
    ts.freeze_level = False
    ts.freeze_score = False
    ts.freeze_game = False
    ts.force_skin = False
    ts.infinite_combo = False
    ts.god_mode = False
    ts.no_wall_collision = False
    ts.auto_collect = False
    ts.game_speed_mult = 1.0
    ts.log("All Mods Disabled (F12)")

def process_command(game, ts, cmd, args):
    try:
        if cmd == "SET_COINS":
            game.save_mgr.data["coins"] = args["val"]
            if ts.freeze_coins: ts.frozen_coins_val = args["val"]
            ts.log(f"Coins set to {args['val']}")
        elif cmd == "ADD_COINS":
            game.save_mgr.data["coins"] += args["val"]
            if ts.freeze_coins: ts.frozen_coins_val = game.save_mgr.data["coins"]
            ts.log(f"Added {args['val']} Coins")
        elif cmd == "SET_XP":
            game.save_mgr.data["xp"] = args["val"]
            if ts.freeze_xp: ts.frozen_xp_val = args["val"]
            ts.log(f"XP set to {args['val']}")
        elif cmd == "ADD_XP":
            game.save_mgr.data["xp"] += args["val"]
            if ts.freeze_xp: ts.frozen_xp_val = game.save_mgr.data["xp"]
            ts.log(f"Added {args['val']} XP")
        elif cmd == "SET_LEVEL":
            game.save_mgr.data["level"] = args["val"]
            if ts.freeze_level: ts.frozen_level_val = args["val"]
            ts.log(f"Level set to {args['val']}")
        elif cmd == "ADD_LEVEL":
            game.save_mgr.data["level"] += args["val"]
            if ts.freeze_level: ts.frozen_level_val = game.save_mgr.data["level"]
            ts.log(f"Added {args['val']} Level")
        elif cmd == "SET_SCORE":
            game.score = args["val"]
            if ts.freeze_score: ts.frozen_score_val = args["val"]
            ts.log(f"Score set to {args['val']}")
            
        elif cmd == "UNLOCK_ALL_SKINS":
            for skin in Shop.SKINS.keys():
                if skin not in game.save_mgr.data["unlocked_skins"]:
                    game.save_mgr.data["unlocked_skins"].append(skin)
            ts.log("All Skins Unlocked")
        elif cmd == "LOCK_ALL_SKINS":
            game.save_mgr.data["unlocked_skins"] = ["Classic"]
            game.save_mgr.data["equipped_skin"] = "Classic"
            ts.log("All Skins Locked (Except Classic)")
        elif cmd == "EQUIP_SKIN":
            skin = args["val"]
            if skin not in game.save_mgr.data["unlocked_skins"]:
                game.save_mgr.data["unlocked_skins"].append(skin)
            game.save_mgr.data["equipped_skin"] = skin
            ts.log(f"Equipped Skin: {skin}")
            
        elif cmd == "GROW_SNAKE":
            if game.snake:
                game.snake.grow(args["val"])
                ts.log(f"Snake growing by {args['val']}")
        elif cmd == "SHRINK_SNAKE":
            if game.snake and len(game.snake.body) > 3:
                game.snake.body = game.snake.body[:-1]
                ts.log("Snake shrinked by 1")
                
        elif cmd == "SET_COMBO":
            game.progression.combo = args["val"]
            ts.log(f"Combo set to {args['val']}")
            
        elif cmd == "SPAWN_FOOD":
            if game.food:
                game.food.type = args["val"]
                grid_w = game.width // game.tile_size
                grid_h = (game.height - 50) // game.tile_size
                game.food.spawn(grid_w, grid_h, game.snake.body)
                ts.log(f"Spawned {args['val']} food")
        elif cmd == "TELEPORT_FOOD":
            if game.food and game.snake:
                head = game.snake.body[0]
                d = game.snake.direction
                target = (head[0] + d[0]*2, head[1] + d[1]*2)
                game.food.position = target
                ts.log("Teleported food near snake")
                
        elif cmd == "CREATE_SNAPSHOT":
            ts.snapshot = copy.deepcopy(game.save_mgr.data)
            ts.log("Snapshot Created")
        elif cmd == "RESTORE_SNAPSHOT":
            if ts.snapshot:
                game.save_mgr.data = copy.deepcopy(ts.snapshot)
                ts.log("Snapshot Restored")
                
    except Exception as e:
        ts.log(f"ERROR: {e}")

# -------------------------
# Tkinter GUI (Trainer)
# -------------------------
class TrainerGUI(tk.Tk):
    def __init__(self, game, ts):
        super().__init__()
        self.game = game
        self.ts = ts
        
        self.title("SNAKE EVOLUTION - GOD MODE")
        self.geometry("750x650")
        self.configure(bg="#1E1E1E")
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Colors
        bg_col = "#1E1E1E"
        fg_col = "#FFFFFF"
        self.style.configure(".", background=bg_col, foreground=fg_col, fieldbackground="#2D2D2D")
        self.style.configure("TNotebook", background=bg_col)
        self.style.configure("TNotebook.Tab", background="#2D2D2D", foreground=fg_col, padding=[10, 5])
        self.style.map("TNotebook.Tab", background=[("selected", "#4A90E2")])
        self.style.configure("TButton", background="#333333", foreground=fg_col)
        self.style.map("TButton", background=[("active", "#4A90E2")])
        self.style.configure("TCheckbutton", background=bg_col, foreground=fg_col)
        
        # Top Header
        header = tk.Frame(self, bg="#2A2A2A", height=60)
        header.pack(fill=tk.X)
        tk.Label(header, text="SNAKE EVOLUTION — GOD MODE", font=("Consolas", 16, "bold"), bg="#2A2A2A", fg="#4A90E2").pack(pady=5)
        
        self.lbl_status = tk.Label(header, text="GAME: CONNECTED | STATE: WAITING", font=("Consolas", 10), bg="#2A2A2A", fg="#00FF00")
        self.lbl_status.pack()
        
        self.ram_only_var = tk.BooleanVar(value=True)
        cb_ram = ttk.Checkbutton(header, text="RAM ONLY MODE: ON (Will not save)", variable=self.ram_only_var, command=self.toggle_ram_mode)
        cb_ram.pack(side=tk.RIGHT, padx=10, pady=5)
        
        # Notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.create_player_tab()
        self.create_skins_tab()
        self.create_game_tab()
        self.create_fun_tab()
        self.create_debug_tab()
        
        # Status Update Loop
        self.update_status()

    def toggle_ram_mode(self):
        self.ts.ram_only = self.ram_only_var.get()
        if not self.ts.ram_only:
            self.ts.log("WARNING: RAM ONLY is OFF. Cheats may be saved.")
        else:
            self.ts.log("RAM ONLY is ON.")

    def send_cmd(self, cmd, **kwargs):
        self.ts.cmd_queue.put((cmd, kwargs))

    # --- TABS ---
    
    def create_player_tab(self):
        tab = tk.Frame(self.notebook, bg="#1E1E1E")
        self.notebook.add(tab, text="PLAYER")
        
        def create_stat_row(parent, label, get_val_cmd, add_cmds):
            row = tk.Frame(parent, bg="#1E1E1E")
            row.pack(fill=tk.X, pady=10)
            
            tk.Label(row, text=label, font=("Consolas", 12), bg="#1E1E1E", fg="#FFF", width=10, anchor="w").pack(side=tk.LEFT, padx=10)
            
            entry_var = tk.StringVar(value="0")
            entry = ttk.Entry(row, textvariable=entry_var, width=10, font=("Consolas", 12))
            entry.pack(side=tk.LEFT, padx=5)
            
            ttk.Button(row, text="SET", command=lambda: self.send_cmd(get_val_cmd, val=int(entry_var.get() or 0))).pack(side=tk.LEFT, padx=5)
            
            for btn_txt, val, cmd_type in add_cmds:
                ttk.Button(row, text=btn_txt, command=lambda v=val, c=cmd_type: self.send_cmd(c, val=v)).pack(side=tk.LEFT, padx=2)
                
            return entry_var

        self.var_coins = create_stat_row(tab, "Coins", "SET_COINS", [("+100", 100, "ADD_COINS"), ("+10.000", 10000, "ADD_COINS"), ("MAX", 999999, "SET_COINS")])
        self.var_xp = create_stat_row(tab, "XP", "SET_XP", [("+1.000", 1000, "ADD_XP"), ("MAX", 999999, "SET_XP")])
        self.var_lvl = create_stat_row(tab, "Level", "SET_LEVEL", [("+1", 1, "ADD_LEVEL"), ("MAX", 100, "SET_LEVEL")])
        self.var_score = create_stat_row(tab, "Score", "SET_SCORE", [("+100", 100, "SET_SCORE"), ("MAX", 99999, "SET_SCORE")]) # Score uses SET for additions dynamically to avoid issues
        
        ttk.Separator(tab, orient="horizontal").pack(fill=tk.X, pady=20)
        
        f_frame = tk.LabelFrame(tab, text="FREEZE VALUES", bg="#1E1E1E", fg="#FFF", font=("Consolas", 12))
        f_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.cb_f_coins = tk.BooleanVar()
        self.cb_f_xp = tk.BooleanVar()
        self.cb_f_lvl = tk.BooleanVar()
        self.cb_f_score = tk.BooleanVar()
        
        def toggle_freeze(var, attr):
            setattr(self.ts, attr, var.get())
            self.ts.log(f"{attr} toggled to {var.get()}")
            if attr == "freeze_coins": self.ts.frozen_coins_val = int(self.var_coins.get() or 0)
            if attr == "freeze_xp": self.ts.frozen_xp_val = int(self.var_xp.get() or 0)
            if attr == "freeze_level": self.ts.frozen_level_val = int(self.var_lvl.get() or 0)
            if attr == "freeze_score": self.ts.frozen_score_val = int(self.var_score.get() or 0)
            
        ttk.Checkbutton(f_frame, text="Freeze Coins", variable=self.cb_f_coins, command=lambda: toggle_freeze(self.cb_f_coins, "freeze_coins")).pack(side=tk.LEFT, padx=10, pady=10)
        ttk.Checkbutton(f_frame, text="Freeze XP", variable=self.cb_f_xp, command=lambda: toggle_freeze(self.cb_f_xp, "freeze_xp")).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(f_frame, text="Freeze Level", variable=self.cb_f_lvl, command=lambda: toggle_freeze(self.cb_f_lvl, "freeze_level")).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(f_frame, text="Freeze Score", variable=self.cb_f_score, command=lambda: toggle_freeze(self.cb_f_score, "freeze_score")).pack(side=tk.LEFT, padx=10)

    def create_skins_tab(self):
        tab = tk.Frame(self.notebook, bg="#1E1E1E")
        self.notebook.add(tab, text="SKINS")
        
        tk.Label(tab, text="UNLOCKS", font=("Consolas", 14), bg="#1E1E1E", fg="#FFF").pack(pady=10)
        btn_frame = tk.Frame(tab, bg="#1E1E1E")
        btn_frame.pack()
        ttk.Button(btn_frame, text="UNLOCK ALL SKINS", command=lambda: self.send_cmd("UNLOCK_ALL_SKINS"), width=25).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="LOCK ALL SKINS", command=lambda: self.send_cmd("LOCK_ALL_SKINS"), width=25).pack(side=tk.LEFT, padx=10)
        
        ttk.Separator(tab, orient="horizontal").pack(fill=tk.X, pady=20)
        
        tk.Label(tab, text="EQUIP SKIN", font=("Consolas", 14), bg="#1E1E1E", fg="#FFF").pack(pady=10)
        
        self.skin_var = tk.StringVar(value="Classic")
        skins = list(Shop.SKINS.keys())
        dd = ttk.Combobox(tab, textvariable=self.skin_var, values=skins, state="readonly", font=("Consolas", 12))
        dd.pack(pady=5)
        
        ttk.Button(tab, text="EQUIP", command=lambda: self.send_cmd("EQUIP_SKIN", val=self.skin_var.get())).pack(pady=10)
        
        self.cb_f_skin = tk.BooleanVar()
        def toggle_f_skin():
            self.ts.force_skin = self.cb_f_skin.get()
            self.ts.forced_skin_val = self.skin_var.get()
        ttk.Checkbutton(tab, text="Force Selected Skin", variable=self.cb_f_skin, command=toggle_f_skin).pack(pady=10)

    def create_game_tab(self):
        tab = tk.Frame(self.notebook, bg="#1E1E1E")
        self.notebook.add(tab, text="GAME")
        
        col1 = tk.Frame(tab, bg="#1E1E1E")
        col1.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10)
        col2 = tk.Frame(tab, bg="#1E1E1E")
        col2.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10)
        
        # CHEATS
        tk.Label(col1, text="CHEATS", font=("Consolas", 14), bg="#1E1E1E", fg="#4A90E2").pack(pady=10)
        
        self.cb_god = tk.BooleanVar()
        ttk.Checkbutton(col1, text="God Mode (No Game Over)", variable=self.cb_god, command=lambda: setattr(self.ts, "god_mode", self.cb_god.get())).pack(anchor="w", pady=5)
        
        self.cb_wall = tk.BooleanVar()
        ttk.Checkbutton(col1, text="No Wall Collision (Wrap-around)", variable=self.cb_wall, command=lambda: setattr(self.ts, "no_wall_collision", self.cb_wall.get())).pack(anchor="w", pady=5)
        
        self.cb_auto = tk.BooleanVar()
        ttk.Checkbutton(col1, text="Auto Collect Food (Bot)", variable=self.cb_auto, command=lambda: setattr(self.ts, "auto_collect", self.cb_auto.get())).pack(anchor="w", pady=5)
        
        # SPEED
        tk.Label(col1, text="GAME SPEED", font=("Consolas", 14), bg="#1E1E1E", fg="#4A90E2").pack(pady=(20, 10))
        self.speed_var = tk.DoubleVar(value=1.0)
        def update_speed(*args): self.ts.game_speed_mult = self.speed_var.get()
        ttk.Radiobutton(col1, text="0.25x", variable=self.speed_var, value=0.25, command=update_speed).pack(anchor="w")
        ttk.Radiobutton(col1, text="1.00x", variable=self.speed_var, value=1.0, command=update_speed).pack(anchor="w")
        ttk.Radiobutton(col1, text="3.00x", variable=self.speed_var, value=3.0, command=update_speed).pack(anchor="w")
        
        self.cb_freeze_game = tk.BooleanVar()
        ttk.Checkbutton(col1, text="Freeze Game Engine", variable=self.cb_freeze_game, command=lambda: setattr(self.ts, "freeze_game", self.cb_freeze_game.get())).pack(anchor="w", pady=10)
        
        # SNAKE / FOOD
        tk.Label(col2, text="SNAKE & FOOD", font=("Consolas", 14), bg="#1E1E1E", fg="#4A90E2").pack(pady=10)
        
        tk.Label(col2, text="Snake Length:", bg="#1E1E1E", fg="#FFF").pack(anchor="w")
        f = tk.Frame(col2, bg="#1E1E1E")
        f.pack(anchor="w")
        ttk.Button(f, text="+1", command=lambda: self.send_cmd("GROW_SNAKE", val=1), width=5).pack(side=tk.LEFT, padx=2)
        ttk.Button(f, text="+10", command=lambda: self.send_cmd("GROW_SNAKE", val=10), width=5).pack(side=tk.LEFT, padx=2)
        ttk.Button(f, text="-1", command=lambda: self.send_cmd("SHRINK_SNAKE"), width=5).pack(side=tk.LEFT, padx=2)
        
        tk.Label(col2, text="Spawn Food:", bg="#1E1E1E", fg="#FFF").pack(anchor="w", pady=(20, 0))
        self.food_var = tk.StringVar(value="apple")
        ttk.Combobox(col2, textvariable=self.food_var, values=["apple", "golden", "coin"], state="readonly").pack(anchor="w", pady=5)
        ttk.Button(col2, text="SPAWN", command=lambda: self.send_cmd("SPAWN_FOOD", val=self.food_var.get())).pack(anchor="w")
        ttk.Button(col2, text="TELEPORT TO SNAKE", command=lambda: self.send_cmd("TELEPORT_FOOD")).pack(anchor="w", pady=5)
        
        # COMBO
        tk.Label(col2, text="Combo:", bg="#1E1E1E", fg="#FFF").pack(anchor="w", pady=(20, 0))
        self.cb_inf_combo = tk.BooleanVar()
        ttk.Checkbutton(col2, text="Infinite Combo Timer", variable=self.cb_inf_combo, command=lambda: setattr(self.ts, "infinite_combo", self.cb_inf_combo.get())).pack(anchor="w")
        ttk.Button(col2, text="SET x10 COMBO", command=lambda: self.send_cmd("SET_COMBO", val=10)).pack(anchor="w", pady=5)

    def create_fun_tab(self):
        tab = tk.Frame(self.notebook, bg="#1E1E1E")
        self.notebook.add(tab, text="FUN")
        
        tk.Label(tab, text="FUN MODS", font=("Consolas", 14), bg="#1E1E1E", fg="#FFF").pack(pady=10)
        tk.Label(tab, text="(These are handled via Game/Skins tab logic)", bg="#1E1E1E", fg="#AAA").pack()
        
        ttk.Button(tab, text="RAINBOW SNAKE", command=lambda: self.send_cmd("EQUIP_SKIN", val="Rainbow")).pack(pady=10)
        ttk.Button(tab, text="GIANT SPEED BOOST", command=lambda: self.speed_var.set(5.0) or setattr(self.ts, "game_speed_mult", 5.0)).pack(pady=10)

    def create_debug_tab(self):
        tab = tk.Frame(self.notebook, bg="#1E1E1E")
        self.notebook.add(tab, text="DEBUG")
        
        # Real-time Stats
        self.lbl_debug_stats = tk.Label(tab, text="", font=("Consolas", 10), bg="#1E1E1E", fg="#00FF00", justify="left")
        self.lbl_debug_stats.pack(anchor="w", padx=10, pady=10)
        
        # Snapshots
        f = tk.Frame(tab, bg="#1E1E1E")
        f.pack(fill=tk.X, padx=10)
        ttk.Button(f, text="CREATE SNAPSHOT", command=lambda: self.send_cmd("CREATE_SNAPSHOT")).pack(side=tk.LEFT, padx=5)
        ttk.Button(f, text="RESTORE SNAPSHOT", command=lambda: self.send_cmd("RESTORE_SNAPSHOT")).pack(side=tk.LEFT, padx=5)
        ttk.Button(f, text="DISABLE ALL MODS (F12)", command=lambda: disable_all_mods(self.ts)).pack(side=tk.RIGHT, padx=5)
        
        # Logs
        self.log_txt = tk.Text(tab, height=15, bg="#000", fg="#00FF00", font=("Consolas", 9), state="disabled")
        self.log_txt.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def update_status(self):
        # Update connection
        state = self.game.state
        self.lbl_status.config(text=f"GAME: CONNECTED | STATE: {state} | FPS: {self.game.clock.get_fps():.0f}")
        
        # Update Debug Stats
        snake_len = len(self.game.snake.body) if self.game.snake else 0
        score = getattr(self.game, 'score', 0)
        stats = (
            f"State: {state}\n"
            f"Score: {score}\n"
            f"Level: {self.game.save_mgr.data.get('level', 0)}\n"
            f"XP: {self.game.save_mgr.data.get('xp', 0)}\n"
            f"Coins: {self.game.save_mgr.data.get('coins', 0)}\n"
            f"Combo: {self.game.progression.combo:.1f}x\n"
            f"Snake Length: {snake_len}\n"
            f"Current Skin: {self.game.save_mgr.data.get('equipped_skin', '')}\n"
        )
        if self.game.snake and len(self.game.snake.body) > 0:
            head = self.game.snake.body[0]
            stats += f"Position: X={head[0]}, Y={head[1]}\n"
            
        self.lbl_debug_stats.config(text=stats)
        
        # Update Checkboxes based on TS (in case F-keys changed them)
        self.cb_god.set(self.ts.god_mode)
        self.cb_wall.set(self.ts.no_wall_collision)
        self.cb_auto.set(self.ts.auto_collect)
        self.cb_freeze_game.set(self.ts.freeze_game)
        self.cb_f_coins.set(self.ts.freeze_coins)
        
        # Update Logs
        self.log_txt.config(state="normal")
        self.log_txt.delete(1.0, tk.END)
        self.log_txt.insert(tk.END, "\n".join(self.ts.logs))
        self.log_txt.see(tk.END)
        self.log_txt.config(state="disabled")
        
        # Loop
        self.after(200, self.update_status)

# -------------------------
# Entry Point
# -------------------------
def run_trainer(game, ts):
    gui = TrainerGUI(game, ts)
    gui.mainloop()
    
if __name__ == "__main__":
    game = Game()
    ts = TrainerState()
    
    inject_trainer(game, ts)
    
    ts.log("God Mode Initialized")
    
    # Start Trainer GUI in a background thread
    t = threading.Thread(target=run_trainer, args=(game, ts), daemon=True)
    t.start()
    
    # Run Pygame Main Loop (blocking on main thread)
    try:
        game.run()
    except KeyboardInterrupt:
        pass
