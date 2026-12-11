"""Field mapping: which note field plays which role in the game.

Roles are fixed; note types differ. A known profile is used when it matches,
otherwise roles are guessed from field names. The player can override any role
in the settings screen (stored in the save file).
"""

from __future__ import annotations

ROLES = [
    "word",
    "reading",
    "word_furigana",
    "meaning",
    "word_audio",
    "pos",
    "caution",
    "sentence",
    "sentence_furigana",
    "sentence_english",
    "sentence_clozed",
    "sentence_audio",
    "order",
]

PROFILES: dict[str, dict[str, str]] = {
    # Core 2000 / Core 6k "Optimized" note type, as used by the player's deck.
    "Core 2000": {
        "word": "Vocabulary-Kanji",
        "reading": "Vocabulary-Kana",
        "word_furigana": "Vocabulary-Furigana",
        "meaning": "Vocabulary-English",
        "word_audio": "Vocabulary-Audio",
        "pos": "Vocabulary-Pos",
        "caution": "Caution",
        "sentence": "Expression",
        "sentence_furigana": "Reading",
        "sentence_english": "Sentence-English",
        "sentence_clozed": "Sentence-Clozed",
        "sentence_audio": "Sentence-Audio",
        "order": "Optimized-Voc-Index",
    },
}

# Used only when no profile matches. Order matters: first hit wins.
GUESSES: dict[str, list[str]] = {
    "word": ["Vocabulary-Kanji", "Kanji", "Word", "Vocab", "Expression", "Front"],
    "reading": ["Vocabulary-Kana", "Kana", "Reading", "Hiragana", "Yomi"],
    "word_furigana": ["Vocabulary-Furigana", "Furigana"],
    "meaning": ["Vocabulary-English", "Meaning", "English", "Definition", "Back"],
    "word_audio": ["Vocabulary-Audio", "Audio", "Sound", "KankenAudio"],
    "pos": ["Vocabulary-Pos", "Part of Speech", "POS"],
    "caution": ["Caution"],
    "sentence": ["Sentence", "SentenceFront", "Example"],
    "sentence_furigana": ["Sentence-Furigana", "SentenceFurigana"],
    "sentence_english": ["Sentence-English", "SentenceBack", "Sentence Meaning"],
    "sentence_clozed": ["Sentence-Clozed"],
    "sentence_audio": ["Sentence-Audio", "SentenceAudio"],
    "order": ["Optimized-Voc-Index", "Core-Index", "Index", "Order"],
}


def detect(field_names: list[str]) -> tuple[str, dict[str, str]]:
    """Return (profile name, role -> field name) for a note type's fields."""
    names = set(field_names)
    for profile, mapping in PROFILES.items():
        if all(f in names for f in mapping.values()):
            return profile, dict(mapping)
    lowered = {n.lower(): n for n in field_names}
    mapping: dict[str, str] = {}
    used: set[str] = set()
    for role in ROLES:
        for guess in GUESSES.get(role, []):
            hit = lowered.get(guess.lower())
            if hit and hit not in used:
                mapping[role] = hit
                used.add(hit)
                break
    return "guessed", mapping
