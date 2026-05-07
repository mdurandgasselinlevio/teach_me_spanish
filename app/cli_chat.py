"""Conversation avec le professeur en ligne de commande."""

from __future__ import annotations

import os
import sys
from uuid import uuid4

from colorama import Fore, Style, init
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from app.tutor_service import (
    chat_turn,
    last_professor_message,
    lesson_display_after_failed_first_turn,
    load_session_conversation,
    message_content,
    run_hints,
    run_translate,
    session_lesson_display_text,
    save_session_conversation,
    start_session_welcome,
)


def _init_styles() -> None:
    # Désactive les codes couleur si pas de TTY ou NO_COLOR (proche du bureau : bleu / vert)
    init(
        autoreset=False,
        strip=not sys.stdout.isatty() or bool(os.environ.get("NO_COLOR")),
    )


def _print_transcript(
    *,
    user: str,
    prof: str,
    reset: str,
    messages: list[BaseMessage],
) -> None:
    for m in messages:
        if isinstance(m, HumanMessage):
            text = message_content(m)
            print(f"{user}Vous\n{text}{reset}\n")
        elif isinstance(m, AIMessage):
            text = message_content(m)
            print(f"{prof}Professeur\n{text}{reset}\n")


def run() -> None:
    _init_styles()
    user = Fore.LIGHTBLUE_EX
    prof = Fore.GREEN
    hints_style = Fore.RED
    translate_style = Fore.YELLOW
    lesson_style = Fore.MAGENTA

    session_id = str(uuid4())
    reset = Style.RESET_ALL
    print(
        "Tuteur espagnol — mode terminal\n"
        "Quitter : quit, exit, q · Ctrl+C ou Ctrl+D.\n"
        "Fichiers : /save chemin.json · /load chemin.json\n"
        "Indices : /hints <consigne ou question> (ou /hint …) — sans texte, utilise le dernier message du professeur.\n"
        "Traduction mot à mot : /trad <phrase en espagnol> (obligatoire, uniquement ce texte est analysé).\n"
    )
    # Le professeur démarre la session (accueil court + annonce de la leçon à venir).
    print(f"{prof}Professeur> {start_session_welcome(session_id)}{reset}\n")

    lesson_shown = False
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
        low = line.lower()
        if low in ("quit", "exit", "q"):
            break

        if low.startswith("/hints"):
            question = line[6:].strip()
        elif low.startswith("/hint"):
            question = line[5:].strip()
        else:
            question = None

        if low == "/trad" or low.startswith("/trad "):
            tr_phrase = line[len("/trad") :].strip()
        else:
            tr_phrase = None

        if question is not None:
            ctx = question.strip() or (last_professor_message(session_id) or "")
            if not ctx.strip():
                print(
                    "Usage : /hints <consigne ou question>\n"
                    "Sans texte : il faut au moins un message du professeur dans le chat.\n"
                )
                continue
            try:
                hints_text = run_hints(ctx, "")
            except ValueError as e:
                print(f"Erreur : {e}\n")
                continue
            except Exception as e:
                print(f"Erreur : {e}\n")
                continue
            print(f"{hints_style}Indices\n{hints_text}{reset}\n")

            continue

        if tr_phrase is not None:
            phrase = tr_phrase.strip()
            if not phrase:
                print("Usage : /trad <phrase en espagnol>\n")
                continue
            try:
                gloss = run_translate("", phrase)
            except ValueError as e:
                print(f"Erreur : {e}\n")
                continue
            except Exception as e:
                print(f"Erreur : {e}\n")
                continue
            print(f"{translate_style}Traduction mot à mot\n{gloss}{reset}\n")
            continue

        if low.startswith("/save"):
            rest = line[5:].strip().strip('"').strip("'")
            if not rest:
                print("Indiquez un chemin. Usage : /save chemin/vers/fichier.json\n")
                continue
            try:
                save_session_conversation(session_id, rest)
            except OSError as e:
                print(f"Erreur d’enregistrement : {e}\n")
                continue
            except Exception as e:
                print(f"Erreur : {e}\n")
                continue
            print(f"Conversation enregistrée : {rest}\n")
            continue

        if low.startswith("/load"):
            rest = line[5:].strip().strip('"').strip("'")
            if not rest:
                print("Usage : /load chemin/vers/fichier.json\n")
                continue
            try:
                messages = load_session_conversation(session_id, rest)
            except FileNotFoundError:
                print(f"Fichier introuvable : {rest}\n")
                continue
            except ValueError as e:
                print(f"Fichier invalide : {e}\n")
                continue
            except OSError as e:
                print(f"Erreur de lecture : {e}\n")
                continue
            except Exception as e:
                print(f"Erreur : {e}\n")
                continue
            print(f"Conversation chargée : {rest}\n")
            _print_transcript(user=user, prof=prof, reset=reset, messages=messages)
            continue

        try:
            reply, lesson_intro = chat_turn(session_id, line)
        except ValueError as e:
            print(f"Erreur : {e}\n")
            continue
        except Exception as e:
            fallback = lesson_display_after_failed_first_turn(session_id)
            if fallback:
                print(f"{lesson_style}{fallback}{reset}\n")
            print(f"Erreur : {e}\n")
            continue

        # N'affiche pas la leçon avant la réponse de l'élève (premier message).
        if not lesson_shown:
            lesson_text = session_lesson_display_text(session_id)
            if lesson_text:
                print(f"{lesson_style}{lesson_text}{reset}\n")
                lesson_shown = True

        print(f"{prof}Professeur> {reply}{reset}\n")
