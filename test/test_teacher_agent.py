"""Tests manuels / intégration pour l'agent professeur (Ollama requis).

Exécution (depuis la racine du projet) :

    set RUN_TEACHER_TEST=1
    pytest tests/test_teacher_agent.py -s -v

Sans RUN_TEACHER_TEST=1, le test est ignoré (pas d'appel réseau).
"""

from __future__ import annotations

import os
import uuid

import pytest

from app.tutor_service import chat_turn


pytestmark = pytest.mark.llm



def test_teacher_chat_turn_manual() -> None:
    """Un tour de conversation avec le professeur : vérifie une réponse non vide."""
    session_id = str(uuid.uuid4())
    user_message = (
        "Bonjour. Je suis francophone et je débute en espagnol. "
        "Propose-moi une lessons sur les verbes espagnols."
    )
    reply, _lesson_intro = chat_turn(session_id, user_message)
    print(reply)
    assert isinstance(reply, str)
    assert reply.strip(), "Le professeur devrait renvoyer du texte."
    print("\n--- Message utilisateur ---\n", user_message, sep="")
    print("\n--- Réponse professeur ---\n", reply, "\n", sep="")