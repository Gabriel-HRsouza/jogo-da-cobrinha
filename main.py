import pygame
import sys
import time
from game.snake import Snake
from game.food import Food
from game.effects import EffectsManager
from systems.save_manager import SaveManager
from systems.audio_manager import AudioManager
from systems.progression import ProgressionManager
from systems.shop import Shop
from ui.menu import MainMenu
from ui.hud import HUD
from ui.screens import GameOverScreen, ShopScreen

class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Snake Evolution")
        try:
            icon = pygame.image.load("iconfinder-snake-4591880_122131.ico")
            pygame.display.set_icon(icon)
        except Exception as e:
            print(f"Não foi possível carregar o ícone: {e}")
        
        self.save_mgr = SaveManager()
        self.audio_mgr = AudioManager()
        
        # Apply settings
        self.audio_mgr.set_volumes(
            self.save_mgr.data["settings"]["sfx_volume"],
            self.save_mgr.data["settings"]["music_volume"]
        )
        
        self.base_width = 800
        self.base_height = 600
        self.width = self.base_width
        self.height = self.base_height
        self.tile_size = 20
        
        self.screen = pygame.display.set_mode((self.width, self.height))
        self.clock = pygame.time.Clock()
        
        self.state = "MENU" # MENU, PLAYING, GAME_OVER, SHOP, PAUSE
        
        self.menu = MainMenu(self.width, self.height)
        self.shop_screen = ShopScreen(self.width, self.height, self.save_mgr)
        self.game_over_screen = GameOverScreen(self.width, self.height, self.save_mgr)
        
        self.effects = EffectsManager()
        self.progression = ProgressionManager(self.save_mgr)
        self.hud = HUD(self.save_mgr, self.progression)
        
        self.snake = None
        self.food = None
        
        self.score = 0
        self.apples_eaten = 0
        
        # Used for the Game Over stats
        self.session_xp = 0
        self.session_coins = 0
        self.session_max_combo = 0

    def start_game(self):
        self.width = self.base_width
        self.height = self.base_height
        self.screen = pygame.display.set_mode((self.width, self.height))
        
        self.snake = Snake(self.width // self.tile_size // 2, self.height // self.tile_size // 2, self.tile_size)
        
        # Adjust speed based on level/difficulty if needed. For now, constant or slightly faster
        self.snake.move_delay = 0.1 - min(0.05, self.save_mgr.data["level"] * 0.002)
        
        self.food = Food(self.width // self.tile_size, (self.height - 50) // self.tile_size, self.tile_size)
        self.food.spawn(self.width // self.tile_size, (self.height - 50) // self.tile_size, self.snake.body)
        
        self.score = 0
        self.apples_eaten = 0
        self.session_xp = 0
        self.session_coins = 0
        self.session_max_combo = 0
        
        self.progression.combo = 0
        
        self.state = "PLAYING"
        self.audio_mgr.play_music('assets/music/bgm.wav')
        self.audio_mgr.play_sound('click')
        
    def end_game(self):
        self.audio_mgr.play_sound('die')
        self.effects.screen_shake(0.5, 10)
        
        # Death explosion
        skin_data = Shop.get_skin(self.save_mgr.data["equipped_skin"])
        self.effects.add_death_explosion(self.snake.body, self.tile_size, skin_data["color"])
        # Hide snake body so it looks like it shattered
        self.snake.body = []
        
        is_highscore = self.save_mgr.check_high_score(self.score)
        self.save_mgr.update_stat("total_apples", self.apples_eaten, True)
        self.save_mgr.update_stat("games_played", 1, True)
        self.save_mgr.update_stat("deaths", 1, True)
        if len(self.snake.body) > self.save_mgr.data["longest_snake"]:
            self.save_mgr.update_stat("longest_snake", len(self.snake.body))
            
        self.game_over_screen.width = self.width
        self.game_over_screen.height = self.height
        
        # Re-center buttons if window grew
        btn_w, btn_h = 250, 60
        self.game_over_screen.btn_restart.rect.x = self.width//2 - btn_w - 20
        self.game_over_screen.btn_restart.rect.y = self.height - 120
        self.game_over_screen.btn_menu.rect.x = self.width//2 + 20
        self.game_over_screen.btn_menu.rect.y = self.height - 120
        
        self.audio_mgr.stop_music()
        self.game_over_screen.set_stats(self.score, self.session_xp, self.session_coins, self.session_max_combo, is_highscore)
        self.state = "GAME_OVER"

    def handle_events(self):
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
                
            if self.state == "PLAYING":
                self.snake.handle_input(event)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.state = "PAUSE"
                    
            elif self.state == "PAUSE":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.state = "PLAYING"
                    
        return events

    def update(self, dt):
        self.effects.update(dt)
        
        if self.state == "PLAYING":
            self.progression.update(dt)
            
            grid_w = self.width // self.tile_size
            grid_h = (self.height - 50) // self.tile_size # Reserve 50px for HUD
            
            # Snake update returns True if moved
            if self.snake.update(dt, grid_w, grid_h):
                if not self.snake.alive:
                    self.end_game()
                    return
                
                # Check food collision
                head = self.snake.body[0]
                if head == self.food.position:
                    self.audio_mgr.play_sound('eat')
                    self.effects.add_explosion(head[0]*self.tile_size + 10, head[1]*self.tile_size + 10 + 50, self.food.color)
                    
                    self.score += self.food.points * int(self.progression.combo_multiplier)
                    self.apples_eaten += 1
                    
                    xp, coins = self.progression.eat_apple()
                    self.session_xp += xp
                    self.session_coins += coins
                    if self.progression.combo > self.session_max_combo:
                        self.session_max_combo = self.progression.combo
                    
                    self.effects.add_floating_text(head[0]*self.tile_size, head[1]*self.tile_size + 50, f"+{xp} XP", (100, 200, 255))
                    
                    self.snake.grow(self.food.points)
                    self.food.spawn(grid_w, grid_h, self.snake.body)
                    
                    # Grow window mechanic
                    if self.apples_eaten % 5 == 0 and self.width < 1280 and self.height < 720:
                        self.width += 50
                        self.height += 50
                        self.screen = pygame.display.set_mode((self.width, self.height))

    def draw(self):
        # Apply screen shake
        dx, dy = self.effects.get_shake_offset()
        
        # Create a surface for the game world
        world_surface = pygame.Surface((self.width, self.height))
        world_surface.fill((15, 15, 20)) # Dark background
        
        if self.state == "PLAYING" or self.state == "PAUSE" or self.state == "GAME_OVER":
            # Grid lines (optional, for arcade feel)
            # Draw game
            
            # Offset for HUD
            game_area = pygame.Surface((self.width, self.height - 50))
            game_area.fill((10, 10, 15))
            
            if self.snake:
                skin_data = Shop.get_skin(self.save_mgr.data["equipped_skin"])
                self.snake.draw(game_area, skin_data)
            if self.food:
                self.food.draw(game_area)
                
            world_surface.blit(game_area, (0, 50))
            self.hud.draw(world_surface, self.score)
            
        if self.state == "PAUSE":
            s = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            s.fill((0, 0, 0, 150))
            world_surface.blit(s, (0,0))
            font = pygame.font.SysFont("Arial", 48, bold=True)
            text = font.render("PAUSADO", True, (255, 255, 255))
            world_surface.blit(text, (self.width//2 - text.get_width()//2, self.height//2 - text.get_height()//2))

        # Draw effects over everything
        self.effects.draw(world_surface)

        # Blit world to screen with shake
        self.screen.fill((0,0,0))
        self.screen.blit(world_surface, (dx, dy))

        # UI Screens (no shake)
        if self.state == "MENU":
            self.menu.width = self.width
            self.menu.height = self.height
            self.menu.draw(self.screen, 0)
        elif self.state == "SHOP":
            self.shop_screen.width = self.width
            self.shop_screen.height = self.height
            self.shop_screen.draw(self.screen)
        elif self.state == "GAME_OVER":
            self.game_over_screen.draw(self.screen)
            
        pygame.display.flip()

    def run(self):
        while True:
            dt = self.clock.tick(60) / 1000.0 # 60 FPS
            events = self.handle_events()
            
            if self.state == "MENU":
                action = self.menu.update(events)
                if action == "play":
                    self.start_game()
                elif action == "shop":
                    self.state = "SHOP"
                elif action == "quit":
                    pygame.quit()
                    sys.exit()
            
            elif self.state == "SHOP":
                action = self.shop_screen.update(events)
                if action == "menu":
                    self.state = "MENU"
                    
            elif self.state == "GAME_OVER":
                action = self.game_over_screen.update(events)
                if action == "restart":
                    self.start_game()
                elif action == "menu":
                    self.width = self.base_width
                    self.height = self.base_height
                    self.screen = pygame.display.set_mode((self.width, self.height))
                    self.state = "MENU"
                    
            self.update(dt)
            self.draw()

if __name__ == "__main__":
    game = Game()
    game.run()
