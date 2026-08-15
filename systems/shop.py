class Shop:
    SKINS = {
        "Classic": {"rarity": "Comum", "price": 0, "color": (0, 255, 0), "head_color": (50, 205, 50), "glow": False, "style": "normal"},
        "Neon Blue": {"rarity": "Incomum", "price": 100, "color": (0, 255, 255), "head_color": (0, 200, 255), "glow": True, "style": "normal"},
        "Zebra": {"rarity": "Incomum", "price": 200, "color": (255, 255, 255), "head_color": (50, 50, 50), "glow": False, "style": "striped"},
        "Fire": {"rarity": "Rara", "price": 300, "color": (255, 69, 0), "head_color": (255, 140, 0), "glow": True, "particles": "fire", "style": "normal"},
        "Ice": {"rarity": "Rara", "price": 300, "color": (173, 216, 230), "head_color": (135, 206, 250), "glow": True, "particles": "ice", "style": "normal"},
        "Ghost": {"rarity": "Rara", "price": 400, "color": (200, 200, 200), "head_color": (230, 230, 230), "glow": True, "style": "ghost"},
        "Spiky": {"rarity": "Rara", "price": 500, "color": (150, 50, 50), "head_color": (200, 50, 50), "glow": False, "style": "spiky"},
        "Cyberpunk": {"rarity": "Épica", "price": 800, "color": (255, 0, 255), "head_color": (255, 255, 0), "glow": True, "style": "normal"},
        "Matrix": {"rarity": "Épica", "price": 900, "color": (0, 200, 0), "head_color": (0, 255, 0), "glow": True, "style": "matrix"},
        "Robotic": {"rarity": "Épica", "price": 1000, "color": (100, 100, 100), "head_color": (150, 150, 150), "glow": True, "style": "robot"},
        "Gold": {"rarity": "Lendária", "price": 1500, "color": (255, 215, 0), "head_color": (218, 165, 32), "glow": True, "particles": "sparkle", "style": "normal"},
        "Rainbow": {"rarity": "Mítica", "price": 2500, "color": (255, 255, 255), "head_color": (255, 255, 255), "glow": True, "particles": "sparkle", "style": "rainbow"}
    }
    
    RARITY_COLORS = {
        "Comum": (150, 150, 150),
        "Incomum": (0, 255, 0),
        "Rara": (0, 150, 255),
        "Épica": (163, 73, 164),
        "Lendária": (255, 128, 0),
        "Mítica": (255, 50, 50) # Red/Mythic
    }

    @classmethod
    def get_skin(cls, name):
        return cls.SKINS.get(name, cls.SKINS["Classic"])
        
    @classmethod
    def buy_skin(cls, name, save_mgr):
        skin = cls.get_skin(name)
        if name not in save_mgr.data["unlocked_skins"] and save_mgr.data["coins"] >= skin["price"]:
            save_mgr.data["coins"] -= skin["price"]
            save_mgr.data["unlocked_skins"].append(name)
            save_mgr.save()
            return True
        return False
        
    @classmethod
    def equip_skin(cls, name, save_mgr):
        if name in save_mgr.data["unlocked_skins"]:
            save_mgr.data["equipped_skin"] = name
            save_mgr.save()
            return True
        return False
