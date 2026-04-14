"""Interface bureau Tkinter pour le tuteur espagnol."""

from __future__ import annotations

import os
import sys
import threading
import tkinter as tk
from tkinter import scrolledtext, ttk
from uuid import uuid4

from app.tutor_service import chat_turn, lesson_display_after_failed_first_turn

def _ui_font(size: int, *, bold: bool = False) -> tuple[str, int, str] | tuple[str, int]:
    # Famille unique : évite les tuples multi-polices non supportés par Tk.
    if bold:
        return "DejaVu Sans", size, "bold"
    return "DejaVu Sans", size


# Conversation : utilisateur (bleu) · professeur (vert) · leçon (gris)
_COLOR_USER_TEXT = "#1565C0"
_COLOR_PROF_TEXT = "#2E7D32"
_COLOR_LESSON_TEXT = "#4E342E"


def _require_graphical_display() -> None:
    """Tkinter sur Linux/WSL attend DISPLAY ou WAYLAND_DISPLAY (session SSH nue = erreur)."""
    if sys.platform != "linux":
        return
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        return
    msg = (
        "Tkinter ne peut pas ouvrir de fenêtre : aucun affichage graphique "
        "(variables DISPLAY et WAYLAND_DISPLAY vides).\n\n"
        "Exemples de correction :\n"
        "  • Session SSH : reconnecter avec transfert X11 — ssh -X user@hôte (ou -Y)\n"
        "  • Même machine avec bureau : souvent export DISPLAY=:0\n"
        "  • Ouvrir un terminal depuis votre session graphique (pas seulement SSH).\n"
    )
    sys.stderr.write(msg)
    raise SystemExit(1)


def run() -> None:
    _require_graphical_display()
    try:
        root = tk.Tk()
    except tk.TclError as e:
        sys.stderr.write(
            "Impossible d'initialiser l'interface graphique (Tk).\n"
            f"Détail : {e}\n"
        )
        raise SystemExit(1) from e
    root.title("Tuteur espagnol")
    root.minsize(720, 560)
    root.geometry("900x640")

    session_id = str(uuid4())
    busy_chat = {"v": False}

    header = ttk.Frame(root, padding=(12, 10))
    header.pack(fill=tk.X)
    ttk.Label(header, text="Tuteur espagnol", font=_ui_font(18, bold=True)).pack(
        anchor=tk.W
    )
    ttk.Label(
        header,
        text="Pour francophones · conversation avec le professeur",
        font=_ui_font(10),
    ).pack(anchor=tk.W)

    chat_frame = ttk.Frame(root, padding=6)
    chat_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

    ttk.Label(
        chat_frame,
        text="Leçon du jour (lecture seule)",
        font=_ui_font(11, bold=True),
    ).pack(anchor=tk.W)
    lesson_panel = scrolledtext.ScrolledText(
        chat_frame,
        height=8,
        wrap=tk.WORD,
        font=_ui_font(10),
        foreground=_COLOR_LESSON_TEXT,
        state=tk.DISABLED,
    )
    lesson_panel.pack(fill=tk.BOTH, expand=False, pady=(2, 8))

    def set_lesson_panel(text: str) -> None:
        lesson_panel.configure(state=tk.NORMAL)
        lesson_panel.delete("1.0", tk.END)
        lesson_panel.insert(tk.END, text)
        lesson_panel.configure(state=tk.DISABLED)

    set_lesson_panel(
        "La leçon s’affichera ici après votre premier message au professeur."
    )

    ttk.Label(
        chat_frame,
        text="Conversation avec le professeur",
        font=_ui_font(11, bold=True),
    ).pack(anchor=tk.W)
    chat_log = scrolledtext.ScrolledText(
        chat_frame,
        height=16,
        wrap=tk.WORD,
        font=_ui_font(10),
        state=tk.DISABLED,
    )
    chat_log.tag_configure("chat_user", foreground=_COLOR_USER_TEXT)
    chat_log.tag_configure("chat_prof", foreground=_COLOR_PROF_TEXT)
    chat_log.pack(fill=tk.BOTH, expand=True, pady=(4, 8))

    def append_chat(role: str, text: str) -> None:
        tag = "chat_user" if role == "user" else "chat_prof"
        chat_log.configure(state=tk.NORMAL)
        label = "Vous" if role == "user" else "Professeur"
        chat_log.insert(tk.END, f"{label}\n", tag)
        chat_log.insert(tk.END, f"{text}\n\n", tag)
        chat_log.see(tk.END)
        chat_log.configure(state=tk.DISABLED)

    input_frame = ttk.Frame(chat_frame)
    input_frame.pack(fill=tk.X)
    ttk.Label(input_frame, text="Votre message").pack(anchor=tk.W)
    chat_input = scrolledtext.ScrolledText(
        input_frame,
        height=4,
        wrap=tk.WORD,
        font=_ui_font(10),
        foreground=_COLOR_USER_TEXT,
    )
    chat_input.pack(fill=tk.X, pady=(2, 6))
    btn_send = ttk.Button(input_frame, text="Envoyer")
    btn_send.pack(anchor=tk.E, pady=(0, 4))

    footer = ttk.Frame(root, padding=(12, 4))
    footer.pack(fill=tk.X, side=tk.BOTTOM)
    sid_short = f"{session_id[:8]}…"
    ttk.Label(footer, text=f"Session : {sid_short}").pack(anchor=tk.W)

    def update_send_state() -> None:
        btn_send.configure(state=tk.DISABLED if busy_chat["v"] else tk.NORMAL)

    def on_send() -> None:
        if busy_chat["v"]:
            return
        message = chat_input.get("1.0", tk.END).strip()
        if not message:
            return
        busy_chat["v"] = True
        update_send_state()
        append_chat("user", message)
        chat_input.delete("1.0", tk.END)

        def work() -> None:
            try:
                reply, lesson_intro = chat_turn(session_id, message)

                def ok() -> None:
                    if lesson_intro:
                        set_lesson_panel(lesson_intro)
                    append_chat("assistant", reply)
                    busy_chat["v"] = False
                    update_send_state()

                root.after(0, ok)
            except ValueError as e:
                err_msg = str(e)

                def err() -> None:
                    fb = lesson_display_after_failed_first_turn(session_id)
                    if fb:
                        set_lesson_panel(fb)
                    append_chat("assistant", f"Erreur : {err_msg}")
                    busy_chat["v"] = False
                    update_send_state()

                root.after(0, err)
            except Exception as e:
                err_msg = str(e)

                def err_u() -> None:
                    fb = lesson_display_after_failed_first_turn(session_id)
                    if fb:
                        set_lesson_panel(fb)
                    append_chat("assistant", f"Erreur : {err_msg}")
                    busy_chat["v"] = False
                    update_send_state()

                root.after(0, err_u)

        threading.Thread(target=work, daemon=True).start()

    btn_send.configure(command=on_send)

    root.mainloop()
