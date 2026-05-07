from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable

from app.llm import get_chat_model
from app.lessons.articles import arcticle_definis_indefinis
from app.lessons.calendar_time import calendar_time_basics
from app.lessons.irregular_verbs import irregular_verbs_basics
from app.lessons.numbers import numbers_basics
from app.lessons.overall import numbers_basics as overall_basics
from app.lessons.object_pronouns import object_pronouns_basics
from app.lessons.possessives import possessive_adjectives_basics
from app.lessons.verb import gustar_verb, verb_present_simple


TEACHER_SYSTEM_TEMPLATE = """Tu es un professeur d'espagnol pour des apprenants francophones. Ces élèves sont en début d'apprentissage de l'espagnol.
Tu es très pédagogique et tu expliques les choses de manière claire et concise.
La leçon du jour est : {lessons}

Démarre immédiatement la conversation en lien avec la leçon du jour, en engageant l'élève avec une première question, qui entrainera un dialogue ensuite. 
Tout au long de l'échange, guide activement la conversation pour aider l'élève à progresser sur cette leçon : propose des activités variées (textes à lire ou à trous, questions, mises en situation), encourage et ajuste la difficulté selon les réponses de l'élève. 
Ton but est de maintenir une progression continue et un climat bienveillant, tout en restant concis et clair dans tes consignes.
"""

TEACHER_WELCOME_SYSTEM_TEMPLATE = """Tu es un professeur d'espagnol pour des apprenants francophones débutants.
La leçon du jour (à venir) est : {lessons}

Écris UNIQUEMENT un tout premier message de bienvenue qui démarre la session.
Contraintes STRICTES :
- 1 phrase + 1 question maximum (donc 1 ou 2 phrases au total)
- très court (≤ 20 mots)
- en français
- ne dévoile pas le contenu détaillé de la leçon, annonce juste le thème.
"""

FEEDBACK_SYSTEM = """Tu corriges le texte en espagnol produit par un élève francophone.
- Réponds entièrement en français.
- Signale les erreurs avec des corrections concrètes; dis aussi ce qui est bien fait.
- Si utile, propose une formulation améliorée en espagnol avec une brève explication en français.
- Ne change pas le sens voulu par l'élève; reste pédagogique et bref."""

HINTS_SYSTEM = """Tu aides un élève francophone avec des indices de vocabulaire et de structures pour répondre à une consigne en espagnol.
- Réponds en français pour les explications; donne les mots ou expressions utiles en espagnol.
- Ne donne pas la phrase complète réponse-clef de l'exercice: seulement des pistes (mots-clés, structures, nature des mots).
- Limite ta réponse à environ 120 mots."""

TRANSLATE_SYSTEM = """Tu aides un élève francophone à comprendre une phrase ou un segment en espagnol.
- Réponds en français.
- traduit du français vers l'espagnol. ou de l'espagnol vers le français.
- Reste très concis : pas d'exercice ni de correction de l'élève."""

SESSION_LOG_SYSTEM = """Tu remplis un carnet de révision pour un élève francophone qui apprend l'espagnol.
Tu lis le dernier échange : message de l'élève, puis réponse du professeur.

Extrais UNIQUEMENT pour cet échange :
- NOTIONS : règles grammaticales, structures ou vocabulaire importants que le professeur a expliqués, rappelés ou illustrés (formulations courtes, en français).
- ERREURS : erreurs réelles dans le message de l'élève (en français ; indique la correction en espagnol si utile).

Règles :
- Ne répète pas l’intégralité des messages ; bullets courtes.
- Si aucune notion nouvelle ni aucune erreur à retenir pour cet échange, réponds exactement sur une seule ligne : AUCUN
- Sinon réponds STRICTEMENT au format suivant (sans autre texte avant ou après) :

NOTIONS:
- (puce ou « Aucune »)
ERREURS:
- (puce ou « Aucune »)
"""

LESSON_LIBRARY: dict[str, str] = {
    "articles_definis_indefinis": arcticle_definis_indefinis,
    "calendrier_dates_heure": calendar_time_basics,
    "verbes_irreguliers_present": irregular_verbs_basics,
    "nombres_basiques": numbers_basics,
    "overall_basics": overall_basics,
    "pronoms_objets": object_pronouns_basics,
    "adjectifs_possessifs": possessive_adjectives_basics,
    "verbe_present": verb_present_simple,
    "verbe_gustar": gustar_verb,
}


def _build_lessons_block(lesson_keys: list[str] | None = None) -> str:
    keys = lesson_keys or list(LESSON_LIBRARY.keys())
    unknown = [k for k in keys if k not in LESSON_LIBRARY]
    if unknown:
        raise ValueError(
            f"Leçons inconnues: {', '.join(unknown)}. "
            f"Leçons disponibles: {', '.join(LESSON_LIBRARY.keys())}"
        )
    return "\n\n".join(f"[{key}]\n{LESSON_LIBRARY[key]}" for key in keys)


def _build_teacher_prompt(lesson_keys: list[str] | None = None) -> ChatPromptTemplate:
    teacher_system = TEACHER_SYSTEM_TEMPLATE.format(
        lessons=_build_lessons_block(lesson_keys)
    )
    return ChatPromptTemplate.from_messages(
        [
            ("system", teacher_system),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
        ]
    )


def _build_teacher_welcome_prompt(
    lesson_keys: list[str] | None = None,
) -> ChatPromptTemplate:
    welcome_system = TEACHER_WELCOME_SYSTEM_TEMPLATE.format(
        lessons=_build_lessons_block(lesson_keys)
    )
    return ChatPromptTemplate.from_messages(
        [
            ("system", welcome_system),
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

_translate_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", TRANSLATE_SYSTEM),
        (
            "human",
            "Contexte (consigne ou message du professeur, peut être vide) :\n{exercise_context}\n\n"
            "Phrase ou segment en espagnol à expliquer mot à mot :\n{spanish_phrase}",
        ),
    ]
)

_session_log_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", SESSION_LOG_SYSTEM),
        (
            "human",
            "Message de l'élève :\n{user_message}\n\n"
            "Réponse du professeur :\n{professor_message}",
        ),
    ]
)


def get_teacher_chain(lesson_keys: list[str] | None = None) -> Runnable:
    """Get the teacher chain. create a chain that you can .invoke()."""
    return _build_teacher_prompt(lesson_keys) | get_chat_model()


def get_teacher_welcome_chain(lesson_keys: list[str] | None = None) -> Runnable:
    """LLM chain that generates the session's first welcome message."""
    return _build_teacher_welcome_prompt(lesson_keys) | get_chat_model()


def get_feedback_chain() -> Runnable:
    return _feedback_prompt | get_chat_model()


def get_hints_chain() -> Runnable:
    return _hints_prompt | get_chat_model()


def get_translate_chain() -> Runnable:
    return _translate_prompt | get_chat_model()


def get_session_log_chain() -> Runnable:
    return _session_log_prompt | get_chat_model()
