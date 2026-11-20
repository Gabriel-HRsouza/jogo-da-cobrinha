import copy
import json
import os

from config import SAVE_PATH


class SaveManager:
    def __init__(self, filename=SAVE_PATH):
        self.filename = filename
        self.default_data = {
            "level": 1,
            "xp": 0,
            "coins": 0,
            "equipped_skin": "Classic",
            "unlocked_skins": ["Classic"],
            "high_score": 0,
            "high_scores": {"classic": 0, "infinite": 0, "obstacles": 0},
            "last_mode": "classic",
            "longest_snake": 0,
            "max_combo": 0,
            "total_apples": 0,
            "games_played": 0,
            "total_playtime": 0.0,
            "deaths": 0,
            "settings": {
                "music_volume": 0.5,
                "sfx_volume": 0.6,
                "fullscreen": False,
                "particles": True,
                "screen_shake": True,
            },
            "achievements": [],
            "missions": {},
        }
        self.data = self.load()

    def load(self):
        if not os.path.exists(self.filename):
            data = copy.deepcopy(self.default_data)
            self._save_raw(data)
            return data
        try:
            with open(self.filename, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for k, v in self.default_data.items():
                if k not in loaded:
                    loaded[k] = copy.deepcopy(v)
                elif isinstance(v, dict):
                    for sub_k, sub_v in v.items():
                        loaded[k].setdefault(sub_k, copy.deepcopy(sub_v))
            return loaded
        except Exception as e:
            print(f"Erro ao carregar save: {e}. Usando padrão.")
            return copy.deepcopy(self.default_data)

    def save(self):
        self._save_raw(self.data)

    def _save_raw(self, data):
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        tmp = self.filename + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            os.replace(tmp, self.filename)
        except Exception as e:
            print(f"Erro ao salvar: {e}")

    def update_stat(self, key, value, add=False):
        if key in self.data:
            if add:
                self.data[key] += value
            else:
                self.data[key] = value
            self.save()

    def mode_high(self, mode):
        return self.data["high_scores"].get(mode, 0)

    def check_high_score(self, score, mode="classic"):
        is_new = score > self.mode_high(mode)
        if is_new:
            self.data["high_scores"][mode] = score
        if score > self.data["high_score"]:
            self.data["high_score"] = score
        self.save()
        return is_new
