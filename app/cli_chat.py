"""Conversation avec le professeur en ligne de commande."""

from __future__ import annotations

import os
import sys
from uuid import uuid4

from colorama import Fore, Style, init

from app.tutor_service import chat_turn


def _init_styles() -> None:
    # Désactive les codes couleur si pas de TTY ou NO_COLOR (proche du bureau : bleu / vert)
    init(
        autoreset=False,
        strip=not sys.stdout.isatty() or bool(os.environ.get("NO_COLOR")),
    )


def run() -> None:
    _init_styles()
    user = Fore.LIGHTBLUE_EX
    prof = Fore.GREEN
    session_id = str(uuid4())
    reset = Style.RESET_ALL
    print(
        "Tuteur espagnol — mode terminal\n"
        "Commandes : quit, exit, q · Ctrl+C ou Ctrl+D pour quitter.\n"
    )
    while True:
        try:
            sys.stdout.write(f"{user}Vous> {reset}")
            sys.stdout.flush()
            line = input().strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line.lower() in ("quit", "exit", "q"):
            break
        try:
            reply = chat_turn(session_id, line)
        except ValueError as e:
            print(f"Erreur : {e}\n")
            continue
        except Exception as e:
            print(f"Erreur : {e}\n")
            continue
        print(f"{prof}Professeur> {reply}{reset}\n")
