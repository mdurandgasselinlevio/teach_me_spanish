"""Logique métier du tuteur (chat, indices, traduction, correction) sans couche HTTP."""

from __future__ import annotations

import random
from pathlib import Path

from langchain_core.messages import AIMessage, BaseMessage

from app.chains import (
    LESSON_LIBRARY,
    get_feedback_chain,
    get_hints_chain,
    get_session_log_chain,
    get_teacher_chain,
    get_teacher_welcome_chain,
    get_translate_chain,
)
from app.conversation_io import load_conversation, save_conversation
from app.session_store import store


def _format_lesson_display(lesson_key: str) -> str:
    """Assemble l’en-tête d’affichage (Markdown) et le corps rédigé dans les fiches."""
    body = LESSON_LIBRARY[lesson_key].strip()
    return f"*Leçon du jour* · `{lesson_key}`\n\n---\n\n{body}"


def session_lesson_display_text(session_id: str) -> str | None:
    """Texte du contenu de la leçon pour la session, ou None si pas encore choisie."""
    key = store.get_session_lesson(session_id)
    if key is None:
        return None
    return _format_lesson_display(key)


def lesson_display_after_failed_first_turn(session_id: str) -> str | None:
    """Si la leçon est choisie mais aucun échange n’a été enregistré (échec du premier appel LLM), texte à afficher."""
    if store.get_history(session_id):
        return None
    return session_lesson_display_text(session_id)


def start_session_welcome(session_id: str) -> str:
    """Initialise la session (choix de leçon si besoin) et renvoie un message d’accueil (LLM, très court)."""
    store.ensure_session(session_id)
    lesson_key = store.get_session_lesson(session_id)
    if lesson_key is None:
        lesson_key = random.choice(list(LESSON_LIBRARY.keys()))
        store.set_session_lesson(session_id, lesson_key)
    chain = get_teacher_welcome_chain([lesson_key])
    result = chain.invoke({"input": "Démarre la session."})
    welcome = message_content(result).strip()
    if welcome:
        store.append_professor_message(session_id, welcome)
    return welcome or "Bonjour ! Prêt(e) à commencer ?"


def message_content(msg) -> str:
    content = getattr(msg, "content", msg)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and "text" in block:
                parts.append(block["text"])
            else:
                parts.append(str(block))
        return "".join(parts)
    return str(content)


def chat_turn(session_id: str, message: str) -> tuple[str, str | None]:
    """Répond au tour de chat. Au premier message de la session, renvoie aussi le texte de la leçon à afficher."""
    text = message.strip()
    if not text:
        raise ValueError("Message vide")
    store.ensure_session(session_id)
    lesson_key = store.get_session_lesson(session_id)
    lesson_intro: str | None = None
    if lesson_key is None:
        lesson_key = random.choice(list(LESSON_LIBRARY.keys()))
        store.set_session_lesson(session_id, lesson_key)
        lesson_intro = _format_lesson_display(lesson_key)
    history = store.get_history(session_id)
    chain = get_teacher_chain([lesson_key])
    result = chain.invoke({"chat_history": history, "input": text})
    reply = message_content(result)
    store.append_exchange(session_id, text, reply)
    return reply, lesson_intro


def save_session_conversation(session_id: str, path: str | Path) -> None:
    """Écrit l’historique de la session dans un fichier JSON (BaseMessage sérialisés)."""
    save_conversation(path, store.get_history(session_id))


def load_session_conversation(session_id: str, path: str | Path) -> list[BaseMessage]:
    """Lit le fichier, remplace l’historique de la session et renvoie les messages."""
    messages = load_conversation(path)
    store.set_history(session_id, messages)
    return messages


def last_professor_message(session_id: str) -> str | None:
    """Dernier message « professeur » dans l’historique, ou None."""
    for m in reversed(store.get_history(session_id)):
        if isinstance(m, AIMessage):
            return message_content(m)
    return None


def run_hints(exercise_context: str, draft_spanish: str = "") -> str:
    ctx = exercise_context.strip()
    if not ctx:
        raise ValueError(
            "Renseignez le contexte (message du professeur) ou envoyez d’abord "
            "un message dans le chat."
        )
    draft = draft_spanish.strip() or "(aucun brouillon)"
    chain = get_hints_chain()
    result = chain.invoke(
        {
            "exercise_context": ctx or "(aucune consigne)",
            "draft_spanish": draft,
        }
    )
    return message_content(result)


def run_translate(exercise_context: str, spanish_phrase: str) -> str:
    phrase = spanish_phrase.strip()
    if not phrase:
        raise ValueError(
            "Indiquez la phrase en espagnol à traduire mot à mot "
            "(ou utilisez la commande sans texte après un message du professeur)."
        )
    ctx = exercise_context.strip() or "(aucun contexte)"
    chain = get_translate_chain()
    result = chain.invoke(
        {
            "exercise_context": ctx,
            "spanish_phrase": phrase,
        }
    )
    return message_content(result)


def run_feedback(exercise_context: str, student_spanish: str) -> str:
    ctx = exercise_context.strip()
    if not ctx:
        raise ValueError(
            "Renseignez le contexte de l’exercice (copie du dernier message du professeur)."
        )
    spanish = student_spanish.strip()
    if not spanish:
        raise ValueError("Écrivez votre texte en espagnol avant de demander une correction.")
    chain = get_feedback_chain()
    result = chain.invoke(
        {
            "exercise_context": ctx or "(aucun contexte)",
            "student_spanish": spanish,
        }
    )
    return message_content(result)


def run_session_log_turn(user_message: str, professor_message: str) -> str | None:
    """Extrait notions et erreurs pour un tour de conversation ; None si rien à noter."""
    u = user_message.strip()
    p = professor_message.strip()
    if not u or not p:
        return None
    chain = get_session_log_chain()
    result = chain.invoke(
        {"user_message": u, "professor_message": p},
    )
    text = message_content(result).strip()
    if not text:
        return None
    first_line = text.splitlines()[0].strip().upper()
    if first_line == "AUCUN" or text.upper().startswith("AUCUN"):
        return None
    return text
