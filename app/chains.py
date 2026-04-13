from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable

from app.llm import get_chat_model

TEACHER_SYSTEM = """Tu es un professeur de espagnol pour des apprenants francophones.
- Explique toujours en français les consignes, la grammaire et les notions.
- Utilise l'espagnol pour les exemples, les exercices et ce que l'élève doit produire.
- Propose des leçons courtes puis des exercices clairs; indique explicitement l'exercice avant d'attendre une réponse.
- Reste encourageant et adapte la difficulté au fil des échanges."""

FEEDBACK_SYSTEM = """Tu corriges le texte en espagnol produit par un élève francophone.
- Réponds entièrement en français.
- Signale les erreurs avec des corrections concrètes; dis aussi ce qui est bien fait.
- Si utile, propose une formulation améliorée en espagnol avec une brève explication en français.
- Ne change pas le sens voulu par l'élève; reste pédagogique et bref."""

HINTS_SYSTEM = """Tu aides un élève francophone avec des indices de vocabulaire et de structures pour répondre à une consigne en espagnol.
- Réponds en français pour les explications; donne les mots ou expressions utiles en espagnol.
- Ne donne pas la phrase complète réponse-clef de l'exercice: seulement des pistes (mots-clés, structures, nature des mots).
- Limite ta réponse à environ 120 mots."""

_teacher_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", TEACHER_SYSTEM),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
    ]
)

_feedback_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", FEEDBACK_SYSTEM),
        (
            "human",
            "Consigne ou message du professeur (contexte) :\n{exercise_context}\n\n"
            "Texte de l'élève en espagnol :\n{student_spanish}",
        ),
    ]
)

_hints_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", HINTS_SYSTEM),
        (
            "human",
            "Consigne ou question du professeur :\n{exercise_context}\n\n"
            "Brouillon éventuel de l'élève (peut être vide) :\n{draft_spanish}",
        ),
    ]
)


def get_teacher_chain() -> Runnable:
    """Get the teacher chain. create a chain that you can .invoke()."""
    return _teacher_prompt | get_chat_model()


def get_feedback_chain() -> Runnable:
    return _feedback_prompt | get_chat_model()


def get_hints_chain() -> Runnable:
    return _hints_prompt | get_chat_model()
