# 🐍 Snake Evolution

Fala galera! 👋 Sejam muito bem-vindos ao **Snake Evolution**, um projeto insano onde pegamos aquele clássico jogo da cobrinha e injetamos uma dose gigante de Arcade, Cyberpunk e pura diversão! 

Desenvolvido em Python com o poder do `pygame-ce`, esse não é só mais um clone. Aqui nós temos loja de skins, level up, sistema de combos dinâmicos, partículas voando pra todo lado e até um **Trainer (God Mode)** injetável na memória!

![Snake Gameplay](assets/img/gameplay.png)

---

## ✨ Features (O que tem de bom aqui?)

- 🏎️ **Movimento suave a 60 FPS:** a cobra desliza entre as casas (interpolação), com fila de comandos para curvas rápidas sem perder teclas.
- 🎮 **3 Modos de jogo:** *Clássico* (paredes matam), *Infinito* (atravesse as bordas) e *Obstáculos* (blocos aparecem enquanto você cresce). Cada modo tem seu próprio recorde.
- 🎵 **Trilha sonora chiptune original, sintetizada em tempo real:** uma música para o menu e outra para a partida, com troca suave (crossfade). O som de comer sobe de tom conforme o combo!
- 💥 **Juice & Feel:** partículas, tremor de tela, flashes, textos flutuantes, contagem regressiva 3-2-1 e banners de *LEVEL UP* e *COMBO*.
- 🍎 **Itens especiais:** Maçã Dourada (estrela, +pontos), Moeda (+moedas) e Relógio (câmera lenta por 6s). Itens bônus aparecem por tempo limitado.
- 🛒 **Loja de Skins** com prévia animada de cada cobra (Neon, Zebra, Fogo, Gelo, Fantasma, Matrix, Robótica, Arco-Íris...).
- 📈 **Progressão:** XP, níveis com recompensa em moedas e multiplicador de combo.
- ⚙️ **Ajustes:** volume de música/efeitos, partículas, tremor de tela e tela cheia — tudo salvo.
- ⌨️ **Tudo jogável só no teclado** (ou mouse).

---

## 🛠️ Como Jogar

### Linux (jeito fácil)
Dê dois cliques no atalho **Snake Evolution** da Área de Trabalho, ou rode:
```bash
./jogar.sh
```
Na primeira vez ele cria um ambiente virtual (`.venv`) e instala as dependências sozinho.

### Manual
```bash
pip install -r requirements.txt   # pygame-ce + numpy
python main.py
```

### Controles
| Tecla | Ação |
|---|---|
| Setas / WASD | Mover a cobra / navegar nos menus |
| ◄ ► no menu | Trocar o modo de jogo |
| Enter / Espaço | Confirmar |
| Esc / P | Pausar |
| M | Ligar/desligar o som |
| F11 | Tela cheia |
| R (Game Over) | Jogar de novo |

---

## 💻 MODO DESENVOLVEDOR (God Mode Trainer)

Ah, então você quer quebrar as regras? Eu também! 😎
Eu criei uma ferramenta à parte chamada `snake_godmode.py`. É um **Trainer Injetável** construído em Tkinter que roda em uma thread paralela e manipula os objetos vivos na RAM do Pygame sem modificar nenhuma linha de código do jogo base!

![God Mode Interface](assets/img/godmode.png)

**Como iniciar o Modo Deus:**
```bash
python snake_godmode.py     # ou: ./jogar.sh --godmode  (ou o atalho "Snake Evolution God Mode" na Área de Trabalho)
```

### O que o Trainer faz?
- **Auto-Farm Bot:** Cansado de farmar? Ligue o bot e veja a cobra caçar a comida sozinha!
- **Modificar Atributos:** Edite seus *Coins*, *XP* e *Level* em tempo real. Você pode até "congelar" (*freeze*) esses valores.
- **Ignorar a Morte:** Ative o *God Mode* para bater de cara nas paredes e sair ileso, ou ative o *No Wall Collision* para atravessar o cenário (estilo Pac-Man).
- **Destrancar a Loja:** Desbloqueie todas as skins com um único clique.
- **RAM-Only Mode:** Por padrão, nada do que você faz com os cheats é salvo no seu progresso real. Pode avacalhar o quanto quiser, que ao fechar, seu save original estará intacto!

---

## 🏗️ Estrutura do Projeto

Para os curiosos, o projeto foi dividido em módulos para não virar um código macarrônico:

- `main.py`: O coração do jogo (Máquina de Estados).
- `game/`: Lógica pesada da cobra, maçãs, colisões e renderização das skins maravilhosas.
- `game/effects.py`: O motor de física das partículas! 
- `systems/`: Persistência (`save_manager.py`), loja, economia e áudio.
- `systems/synth.py`: O sintetizador chiptune que compõe as músicas e efeitos em tempo real (use `python generate_audio.py` para exportar em WAV).
- `config.py`: Constantes (tamanho da tela, velocidade, modos de jogo).
- `ui/`: Menus, botões e telas bonitinhas usando a fonte Press Start 2P.

---

Curtiu? Clonem, joguem, quebrem o God Mode e tentem bater os próprios recordes! 🔥
