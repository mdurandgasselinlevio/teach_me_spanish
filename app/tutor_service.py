"""Logique métier du tuteur (chat, indices, correction) sans couche HTTP."""

from app.chains import get_feedback_chain, get_hints_chain, get_teacher_chain
from app.session_store import store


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


def chat_turn(session_id: str, message: str) -> str:
    text = message.strip()
    if not text:
        raise ValueError("Message vide")
    store.ensure_session(session_id)
    history = store.get_history(session_id)
    chain = get_teacher_chain()
    result = chain.invoke({"chat_history": history, "input": text})
    reply = message_content(result)
    store.append_exchange(session_id, text, reply)
    return reply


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
