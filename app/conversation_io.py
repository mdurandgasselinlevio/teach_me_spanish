"""Enregistrer / recharger une conversation sous forme de liste de BaseMessage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from langchain_core.messages import BaseMessage
from langchain_core.messages.base import messages_to_dict
from langchain_core.messages.utils import messages_from_dict

SCHEMA_VERSION = 1


def save_conversation(path: str | Path, messages: Sequence[BaseMessage]) -> None:
    path = Path(path)
    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "messages": messages_to_dict(list(messages)),
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_conversation(path: str | Path) -> list[BaseMessage]:
    path = Path(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return messages_from_dict(raw)
    if isinstance(raw, dict) and "messages" in raw:
        return messages_from_dict(raw["messages"])
    raise ValueError("Fichier de conversation invalide (attendu: objet avec clé 'messages').")
