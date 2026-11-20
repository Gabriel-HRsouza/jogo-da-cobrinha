class ProgressionManager:
    def __init__(self, save_mgr):
        self.save_mgr = save_mgr
        self.combo = 0
        self.combo_timer = 0
        self.max_combo_timer = 4.0  # segundos até perder o combo
        self.combo_multiplier = 1.0
        self.levels_gained = 0  # consumido pela interface para mostrar "LEVEL UP"

    def add_xp(self, base_xp):
        xp_gain = int(base_xp * self.combo_multiplier)
        self.save_mgr.data["xp"] += xp_gain
        self._check_level_up()
        self.save_mgr.save()
        return xp_gain
        
    def add_coins(self, amount):
        coins_gain = int(amount * self.combo_multiplier)
        self.save_mgr.data["coins"] += coins_gain
        self.save_mgr.save()
        return coins_gain

    def _check_level_up(self):
        # Simple XP curve: Level 1 = 1000 XP, Level 2 = 1200 XP...
        while True:
            current_level = self.save_mgr.data["level"]
            xp_required = 1000 + (current_level - 1) * 200
            if self.save_mgr.data["xp"] >= xp_required:
                self.save_mgr.data["xp"] -= xp_required
                self.save_mgr.data["level"] += 1
                # Give a reward for leveling up!
                self.save_mgr.data["coins"] += current_level * 50
                self.levels_gained += 1
            else:
                break

    def get_xp_progress(self):
        current_level = self.save_mgr.data["level"]
        xp_required = 1000 + (current_level - 1) * 200
        return self.save_mgr.data["xp"], xp_required

    def eat_apple(self, base_xp=50, base_coins=5):
        self.combo += 1
        self.combo_timer = self.max_combo_timer
        
        # Calculate multiplier: x1.1 per combo step, max x5
        self.combo_multiplier = min(5.0, 1.0 + ((self.combo - 1) * 0.1))
        
        if self.combo > self.save_mgr.data["max_combo"]:
            self.save_mgr.data["max_combo"] = self.combo
            
        # Base rewards
        xp = self.add_xp(base_xp)
        coins = self.add_coins(base_coins)
        return xp, coins

    def update(self, dt):
        if self.combo > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.combo = 0
                self.combo_multiplier = 1.0
                self.combo_timer = 0
