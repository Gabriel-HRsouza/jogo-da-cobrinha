#!/usr/bin/env bash
# Inicia o Snake Evolution (cria o ambiente virtual na primeira execução).
set -e
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
cd "$DIR"
if [ ! -x .venv/bin/python ]; then
    echo "Preparando o jogo pela primeira vez..."
    python3 -m venv .venv
    .venv/bin/pip install -q -r requirements.txt
fi
if [ "$1" = "--godmode" ]; then
    exec .venv/bin/python snake_godmode.py
fi
exec .venv/bin/python main.py "$@"
