"""Modele de date si constante (varianta usoara: vorbire -> text + traducere)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

# Limbile suportate: Whisper transcrie oricare dintre ele, iar traducerea offline
# are pachete Argos pentru toate (direct sau prin engleza).
SOURCE_LANGUAGES: list[tuple[str, str]] = [
    ("auto", "Detectare automata"),
    ("ro", "Romana (ro)"),
    ("en", "Engleza (en)"),
    ("de", "Germana (de)"),
    ("it", "Italiana (it)"),
    ("fr", "Franceza (fr)"),
    ("es", "Spaniola (es)"),
    ("pt", "Portugheza (pt)"),
]

TARGET_LANGUAGES: list[tuple[str, str]] = [
    ("none", "Fara traducere (doar text original)"),
    ("ro", "Romana (ro)"),
    ("en", "Engleza (en)"),
    ("de", "Germana (de)"),
    ("it", "Italiana (it)"),
    ("fr", "Franceza (fr)"),
    ("es", "Spaniola (es)"),
    ("pt", "Portugheza (pt)"),
]

# Doar "medium": modelele mai mici (tiny / base / small) transcriu slab romana.
WHISPER_MODELS: list[str] = [
    "medium",
]


@dataclass
class Segment:
    """Un segment de text transcris, cu timestamp-uri."""

    start: float
    end: float
    text: str
    source: Literal["audio"] = "audio"
    translated_text: str = ""
    language: str = ""
    confidence: float | None = None


@dataclass
class ExtractionConfig:
    """Optiunile alese de utilizator inainte de procesare."""

    source_lang: str = "auto"

    # Vorbire -> text (Whisper, pe procesor)
    whisper_model: str = "medium"

    # Traducere offline (pachete Argos Translate)
    translate_enabled: bool = False
    target_lang: str = "ro"


@dataclass
class ExtractionResult:
    """Rezultatul complet al procesarii unui video."""

    video_path: str
    video_duration: float
    detected_audio_language: str | None = None
    segments: list[Segment] = field(default_factory=list)
