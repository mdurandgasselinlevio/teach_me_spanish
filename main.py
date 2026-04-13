"""Point d'entrée : interface graphique (défaut) ou chat en terminal."""

from __future__ import annotations

import argparse

from app.cli_chat import run as run_cli_chat
from app.desktop import run as run_gui


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Tuteur espagnol — bureau Tkinter ou dialogue en terminal."
    )
    parser.add_argument(
        "mode",
        nargs="?",
        choices=("gui", "chat"),
        default="gui",
        help=(
            "gui (défaut) : fenêtre graphique · chat : conversation professeur "
            "dans le terminal"
        ),
    )
    args = parser.parse_args()
    if args.mode == "gui":
        run_gui()
    else:
        run_cli_chat()


if __name__ == "__main__":
    main()
