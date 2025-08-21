import tkinter as tk
import random
import time
import os
    
TAM = 20 # Tamanho da célula
LARGURA_INICIAL = 400  # Largura inicial da janela
ALTURA_INICIAL = 400   # Altura inicial da janela
LARGURA = LARGURA_INICIAL
ALTURA = ALTURA_INICIAL
VEL = 150  # Velocidade do jogo em milissegundos

root = tk.Tk()
root.title("Cobrinha(Simples)")
cv = tk.Canvas(root, width=LARGURA, height=ALTURA, bg="black")
cv.pack()

# Variáveis iniciais
dirx, diry = 1, 0  # Direção inicial da cobrinha
cobra = [(5, 5), (4, 5), (3, 5)]  # Posição inicial da cobra em coordenadas de células
comida = (random.randint(0, LARGURA // TAM - 1), random.randint(0, ALTURA // TAM - 1))
viva = True

# Placar
PLACAR_ARQ = "placar.txt"
recorde_macas = 0
recorde_tempo = 0.0
macas = 0
inicio_tempo = time.time()

# Carregar placar salvo
if os.path.exists(PLACAR_ARQ):
    try:
        with open(PLACAR_ARQ, "r") as f:
            linhas = f.read().splitlines()
            if len(linhas) >= 2:
                recorde_macas = int(linhas[0])
                recorde_tempo = float(linhas[1])
    except Exception:
        pass

def desenhar_cobra():
    cv.delete("all")
    # Placar no topo
    tempo_atual = int(time.time() - inicio_tempo) if viva else int(fim_tempo - inicio_tempo)
    texto_placar = f"Maçãs: {macas}  |  Recorde: {recorde_macas}  |  Tempo: {tempo_atual}s  |  Recorde Tempo: {int(recorde_tempo)}s"
    cv.create_text(LARGURA//2, 15, text=texto_placar, fill="yellow", font=("Arial", 12, "bold"))

    # Desenhar comida
    x, y = comida
    cv.create_rectangle(x * TAM, y * TAM, (x + 1) * TAM, (y + 1) * TAM, fill="red", outline="red")

    # Desenhar cobra
    for i, (x, y) in enumerate(cobra):
        cor = "lime" if i == 0 else "green"
        cv.create_rectangle(x * TAM, y * TAM, (x + 1) * TAM, (y + 1) * TAM, fill=cor)

def mudar_dir(event):
    global dirx, diry
    if (event.keysym == "Up" or event.keysym == "w" or event.keysym == "W") and diry != 1:
        dirx, diry = 0, -1
    elif (event.keysym == "Down" or event.keysym == "s" or event.keysym == "S") and diry != -1:
        dirx, diry = 0, 1
    elif (event.keysym == "Left" or event.keysym == "a" or event.keysym == "A") and dirx != 1:
        dirx, diry = -1, 0
    elif (event.keysym == "Right" or event.keysym == "d" or event.keysym == "D") and dirx != -1:
        dirx, diry = 1, 0

def reiniciar_jogo(event=None):
    global cobra, comida, dirx, diry, viva, macas, inicio_tempo, LARGURA, ALTURA
    cobra = [(5, 5), (4, 5), (3, 5)]
    dirx, diry = 1, 0
    LARGURA = LARGURA_INICIAL
    ALTURA = ALTURA_INICIAL
    cv.config(width=LARGURA, height=ALTURA)
    comida = (random.randint(0, LARGURA // TAM - 1), random.randint(0, ALTURA // TAM - 1))
    viva = True
    macas = 0
    inicio_tempo = time.time()
    desenhar_cobra()
    root.after(VEL, passo)

def passo():
    global cobra, comida, viva, macas, recorde_macas, recorde_tempo, fim_tempo, LARGURA, ALTURA
    if not viva:
        return

    cx, cy = cobra[0]
    nx, ny = cx + dirx, cy + diry

    # Verificar colisão com as bordas
    if nx < 0 or nx >= LARGURA // TAM or ny < 0 or ny >= ALTURA // TAM:
        viva = False
        fim_tempo = time.time()
        salvar_placar()
        cv.create_text(LARGURA//2, ALTURA//2, text="Game Over", fill="white", font=("Arial", 24))
        cv.create_text(LARGURA//2, ALTURA//2 + 30, text="Pressione ESPAÇO para jogar novamente", fill="white", font=("Arial", 14))
        desenhar_cobra()
        return

    # Verificar colisão com o próprio corpo
    if (nx, ny) in cobra[1:]:
        viva = False
        fim_tempo = time.time()
        salvar_placar()
        cv.create_text(LARGURA//2, ALTURA//2, text="Game Over", fill="white", font=("Arial", 24))
        cv.create_text(LARGURA//2, ALTURA//2 + 30, text="Pressione ESPAÇO para jogar novamente", fill="white", font=("Arial", 14))
        desenhar_cobra()
        return

    # Mover a cobra
    cobra.insert(0, (nx, ny))

    # Verificar se comeu
    if (nx, ny) == comida:
        macas += 1
        # Aumentar área a cada 5 maçãs
        if macas % 5 == 0:
            LARGURA += 100
            ALTURA += 100
            cv.config(width=LARGURA, height=ALTURA)
        # Gerar nova comida
        while True:
            comida = (random.randint(0, LARGURA // TAM - 1), random.randint(0, ALTURA // TAM - 1))
            if comida not in cobra:
                break
    else:
        # Se não comeu, remove a cauda
        cobra.pop()

    desenhar_cobra()
    root.after(VEL, passo)

# Função para salvar o placar
def salvar_placar():
    global recorde_macas, recorde_tempo, macas, inicio_tempo, fim_tempo
    tempo_partida = fim_tempo - inicio_tempo
    novo_recorde = False
    if macas > recorde_macas:
        recorde_macas = macas
        novo_recorde = True
    if tempo_partida > recorde_tempo:
        recorde_tempo = tempo_partida
        novo_recorde = True
    if novo_recorde:
        try:
            with open(PLACAR_ARQ, "w") as f:
                f.write(f"{recorde_macas}\n{recorde_tempo}\n")
        except Exception:
            pass

# Configurar eventos de teclado
root.bind("<KeyPress>", mudar_dir)
root.bind("<space>", reiniciar_jogo)

# Iniciar o jogo
desenhar_cobra()
root.after(VEL, passo)
root.mainloop()