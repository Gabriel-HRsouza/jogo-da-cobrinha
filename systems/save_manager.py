import json
import os

class SaveManager:
    def __init__(self, filename="data/save.json"):
        self.filename = filename
        self.default_data = {
            "level": 1,
            "xp": 0,
            "coins": 0,
            "equipped_skin": "Classic",
            "unlocked_skins": ["Classic"],
            "high_score": 0,
            "longest_snake": 0,
            "max_combo": 0,
            "total_apples": 0,
            "games_played": 0,
            "total_playtime": 0.0,
            "deaths": 0,
            "settings": {
                "music_volume": 0.5,
                "sfx_volume": 0.5,
                "fullscreen": False,
                "particles": True,
                "screen_shake": True
            },
            "achievements": [],
            "missions": {}
        }
        self.data = self.load()

    def load(self):
        if not os.path.exists(self.filename):
            self._save_raw(self.default_data)
            return self.default_data.copy()
        try:
            with open(self.filename, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                # Merge with default to ensure all keys exist
                for k, v in self.default_data.items():
                    if k not in loaded:
                        loaded[k] = v
                    elif isinstance(v, dict):
                        for sub_k, sub_v in v.items():
                            if sub_k not in loaded[k]:
                                loaded[k][sub_k] = sub_v
                return loaded
        except Exception as e:
            print(f"Error loading save: {e}. Reverting to defaults.")
            return self.default_data.copy()

    def save(self):
        self._save_raw(self.data)

    def _save_raw(self, data):
        # Create dir if not exists
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        try:
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"Error saving data: {e}")

    def update_stat(self, key, value, add=False):
        if key in self.data:
            if add:
                self.data[key] += value
            else:
                self.data[key] = value
            self.save()

    def check_high_score(self, score):
        if score > self.data["high_score"]:
            self.data["high_score"] = score
            self.save()
            return True
        return False
