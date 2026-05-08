"""Conversation avec le professeur en ligne de commande."""

from __future__ import annotations

import os
import shutil
import sys
from uuid import uuid4

from colorama import Fore, Style, init
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from rich.align import Align
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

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


def _get_console() -> Console:
    # Rich gère le rendu Markdown et les largeurs; on respecte NO_COLOR et les sorties non-TTY.
    # Ne pas activer soft_wrap : avec soft_wrap, print() force no_wrap sur le rendu, le Markdown
    # dans les Panel ne se replie plus et split_and_crop_lines tronque le texte à la largeur.
    no_color = (not sys.stdout.isatty()) or bool(os.environ.get("NO_COLOR"))
    return Console(
        no_color=no_color,
        highlight=False,
    )


def _bubble_width() -> int:
    # Largeur max des "bulles" type messagerie.
    cols = shutil.get_terminal_size(fallback=(100, 24)).columns
    # 80% de la largeur, bornée.
    return max(40, min(100, int(cols * 0.80)))


def _print_message(
    console: Console,
    *,
    who: str,
    text: str,
    side: str,  # "left" | "right"
    border_style: str,
) -> None:
    md = Markdown(text.strip() or "…")
    panel = Panel(
        md,
        title=who,
        border_style=border_style,
        width=_bubble_width(),
        padding=(0, 1),
    )
    if side == "right":
        console.print(Align(panel, align="right"))
    else:
        console.print(Align(panel, align="left"))
    console.print()


def _print_transcript(
    *,
    user: str,
    prof: str,
    reset: str,
    messages: list[BaseMessage],
) -> None:
    console = _get_console()
    for m in messages:
        if isinstance(m, HumanMessage):
            text = message_content(m)
            _print_message(
                console,
                who="Vous",
                text=text,
                side="right",
                border_style="bright_blue",
            )
        elif isinstance(m, AIMessage):
            text = message_content(m)
            _print_message(
                console,
                who="Professeur",
                text=text,
                side="left",
                border_style="green",
            )


def run() -> None:
    _init_styles()
    console = _get_console()
    user = Fore.LIGHTBLUE_EX
    prof = Fore.GREEN
    hints_style = Fore.RED
    translate_style = Fore.YELLOW
    lesson_style = Fore.MAGENTA

    session_id = str(uuid4())
    reset = Style.RESET_ALL
    console.print(
        "Tuteur espagnol — mode terminal\n"
        "Quitter : quit, exit, q · Ctrl+C ou Ctrl+D.\n"
        "Fichiers : /save chemin.json · /load chemin.json\n"
        "Indices : /hints <consigne ou question> (ou /hint …) — sans texte, utilise le dernier message du professeur.\n"
        "Traduction mot à mot : /trad <phrase en espagnol> (obligatoire, uniquement ce texte est analysé).\n"
    )
    # Le professeur démarre la session (accueil court + annonce de la leçon à venir).
    _print_message(
        console,
        who="Professeur",
        text=start_session_welcome(session_id),
        side="left",
        border_style="green",
    )

    lesson_shown = False
    while True:
        try:
            sys.stdout.write(f"{user}Vous> {reset}")
            sys.stdout.flush()
            line = input().strip()
        except (EOFError, KeyboardInterrupt):
            console.print()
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
                console.print(
                    "Usage : /hints <consigne ou question>\n"
                    "Sans texte : il faut au moins un message du professeur dans le chat.\n"
                )
                continue
            try:
                hints_text = run_hints(ctx, "")
            except ValueError as e:
                console.print(f"Erreur : {e}\n")
                continue
            except Exception as e:
                console.print(f"Erreur : {e}\n")
                continue
            # Indices: panneau compact, markdown.
            panel = Panel(
                Markdown(hints_text.strip() or "…"),
                title="Indices",
                border_style="red",
                width=_bubble_width(),
                padding=(0, 1),
            )
            console.print(panel)
            console.print()

            continue

        if tr_phrase is not None:
            phrase = tr_phrase.strip()
            if not phrase:
                console.print("Usage : /trad <phrase en espagnol>\n")
                continue
            try:
                gloss = run_translate("", phrase)
            except ValueError as e:
                console.print(f"Erreur : {e}\n")
                continue
            except Exception as e:
                console.print(f"Erreur : {e}\n")
                continue
            panel = Panel(
                Markdown(gloss.strip() or "…"),
                title="Traduction mot à mot",
                border_style="yellow",
                width=_bubble_width(),
                padding=(0, 1),
            )
            console.print(panel)
            console.print()
            continue

        if low.startswith("/save"):
            rest = line[5:].strip().strip('"').strip("'")
            if not rest:
                console.print("Indiquez un chemin. Usage : /save chemin/vers/fichier.json\n")
                continue
            try:
                save_session_conversation(session_id, rest)
            except OSError as e:
                console.print(f"Erreur d’enregistrement : {e}\n")
                continue
            except Exception as e:
                console.print(f"Erreur : {e}\n")
                continue
            console.print(f"Conversation enregistrée : {rest}\n")
            continue

        if low.startswith("/load"):
            rest = line[5:].strip().strip('"').strip("'")
            if not rest:
                console.print("Usage : /load chemin/vers/fichier.json\n")
                continue
            try:
                messages = load_session_conversation(session_id, rest)
            except FileNotFoundError:
                console.print(f"Fichier introuvable : {rest}\n")
                continue
            except ValueError as e:
                console.print(f"Fichier invalide : {e}\n")
                continue
            except OSError as e:
                console.print(f"Erreur de lecture : {e}\n")
                continue
            except Exception as e:
                console.print(f"Erreur : {e}\n")
                continue
            console.print(f"Conversation chargée : {rest}\n")
            _print_transcript(user=user, prof=prof, reset=reset, messages=messages)
            continue

        try:
            reply, lesson_intro = chat_turn(session_id, line)
        except ValueError as e:
            console.print(f"Erreur : {e}\n")
            continue
        except Exception as e:
            fallback = lesson_display_after_failed_first_turn(session_id)
            if fallback:
                panel = Panel(
                    Markdown(fallback.strip() or "…"),
                    title="Leçon",
                    border_style="magenta",
                    width=_bubble_width(),
                    padding=(0, 1),
                )
                console.print(panel)
                console.print()
            console.print(f"Erreur : {e}\n")
            continue

        # N'affiche pas la leçon avant la réponse de l'élève (premier message).
        if not lesson_shown:
            lesson_text = session_lesson_display_text(session_id)
            if lesson_text:
                panel = Panel(
                    Markdown(lesson_text.strip() or "…"),
                    title="Leçon",
                    border_style="magenta",
                    width=_bubble_width(),
                    padding=(0, 1),
                )
                console.print(panel)
                console.print()
                lesson_shown = True

        # Affiche la phrase de l'utilisateur (bulle à droite) puis la réponse (à gauche).
        _print_message(
            console,
            who="Vous",
            text=line,
            side="right",
            border_style="bright_blue",
        )
        _print_message(
            console,
            who="Professeur",
            text=reply,
            side="left",
            border_style="green",
        )
