import os
import json
from systems.save_manager import SaveManager

def migrate():
    placar_arq = "placar.txt"
    save_mgr = SaveManager()
    
    if os.path.exists(placar_arq):
        try:
            with open(placar_arq, "r") as f:
                linhas = f.read().splitlines()
                if len(linhas) >= 2:
                    macas = int(linhas[0])
                    tempo = float(linhas[1])
                    
                    # Salva no novo sistema
                    if macas > save_mgr.data["high_score"]:
                        save_mgr.data["high_score"] = macas
                    
                    if tempo > save_mgr.data["total_playtime"]:
                        save_mgr.data["total_playtime"] += tempo
                        
                    save_mgr.save()
                    print("Placar antigo migrado com sucesso.")
            # Renomear para não migrar novamente
            os.rename(placar_arq, "placar_old.txt")
        except Exception as e:
            print(f"Erro ao migrar placar: {e}")

if __name__ == "__main__":
    migrate()
