# 🐍 Snake Evolution

Fala galera! 👋 Sejam muito bem-vindos ao **Snake Evolution**, um projeto insano onde pegamos aquele clássico jogo da cobrinha e injetamos uma dose gigante de Arcade, Cyberpunk e pura diversão! 

Desenvolvido em Python com o poder do `pygame-ce`, esse não é só mais um clone. Aqui nós temos loja de skins, level up, sistema de combos dinâmicos, partículas voando pra todo lado e até um **Trainer (God Mode)** injetável na memória!

![Snake Gameplay](assets/img/gameplay.png)

---

## ✨ Features (O que tem de bom aqui?)

- 🏎️ **Gameplay Fluida a 60 FPS:** Nada daquelas cobrinhas travadas. O movimento é responsivo e o grid cresce com você!
- 💥 **Juice & Feel:** Efeitos de trepidação de tela (*screen shake*), explosões de partículas com gravidade e fricção, e textos de dano flutuantes!
- 🛒 **Sistema de Loja e Skins:** Cansei da cobra verde. Aqui você junta *Coins* jogando e desbloqueia skins Épicas e Míticas (Matrix, Cyberpunk, Arco-Íris, Robótica) com efeitos visuais e renders procedurais.
- 📈 **Progressão Real:** Ganhe XP, suba de nível, devore Maçãs Douradas e mantenha seu multiplicador de Combo alto pra maximizar os lucros!
- 💾 **Auto-Save:** Tudo é salvo automaticamente em um arquivo `save.json`. Seus high-scores e moedas estão seguros.
- 🎵 **Trilha Sonora e Efeitos Chiptune:** Todos gerados de forma procedural para dar aquela nostalgia de 8-bits!

---

## 🛠️ Como Jogar

É muito simples rodar o projeto. Se você quer apenas jogar a experiência pura:

1. Instale os requisitos (basicamente o Pygame-CE):
   ```bash
   pip install -r requirements.txt
   ```
2. Rode o jogo principal:
   ```bash
   python main.py
   ```

*(Ou vá na pasta `dist/Snake Evolution` e abra o `.exe` caso você já tenha compilado o jogo!)*

---

## 💻 MODO DESENVOLVEDOR (God Mode Trainer)

Ah, então você quer quebrar as regras? Eu também! 😎
Eu criei uma ferramenta à parte chamada `snake_godmode.py`. É um **Trainer Injetável** construído em Tkinter que roda em uma thread paralela e manipula os objetos vivos na RAM do Pygame sem modificar nenhuma linha de código do jogo base!

![God Mode Interface](assets/img/godmode.png)

**Como iniciar o Modo Deus:**
```bash
python snake_godmode.py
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
- `systems/`: Tudo que cuida de persistência (`save_manager.py`), loja, economia, áudio.
- `ui/`: Menus, botões e telas bonitinhas usando a fonte Press Start 2P.

---

Curtiu? Clonem, joguem, quebrem o God Mode e tentem bater os próprios recordes! 🔥
