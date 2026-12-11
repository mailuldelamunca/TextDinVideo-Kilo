"""Modele de date si constante pentru configurarea extragerii si traducerii."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

ExtractionMode = Literal["audio", "ocr", "both"]
OcrEngineType = Literal["easyocr", "rapidocr"]
OcrRegionType = Literal["full", "bottom_third", "top_third"]
TranslatorBackendType = Literal["argos", "ollama"]

SOURCE_LANGUAGES: list[tuple[str, str]] = [
    ("auto", "Detectare automata"),
    ("ro", "Romana (ro)"),
    ("en", "Engleza (en)"),
    ("fr", "Franceza (fr)"),
    ("de", "Germana (de)"),
    ("es", "Spaniola (es)"),
    ("it", "Italiana (it)"),
    ("pt", "Portugheza (pt)"),
    ("hu", "Maghiara (hu)"),
    ("uk", "Ucraineana (uk)"),
    ("ru", "Rusa (ru)"),
    ("tr", "Turca (tr)"),
    ("nl", "Olandeza (nl)"),
    ("pl", "Poloneza (pl)"),
]

TARGET_LANGUAGES: list[tuple[str, str]] = [
    ("none", "Fara traducere (doar text original)"),
    ("ro", "Romana (ro)"),
    ("en", "Engleza (en)"),
    ("fr", "Franceza (fr)"),
    ("de", "Germana (de)"),
    ("es", "Spaniola (es)"),
    ("it", "Italiana (it)"),
    ("pt", "Portugheza (pt)"),
    ("hu", "Maghiara (hu)"),
    ("uk", "Ucraineana (uk)"),
    ("ru", "Rusa (ru)"),
    ("tr", "Turca (tr)"),
    ("nl", "Olandeza (nl)"),
    ("pl", "Poloneza (pl)"),
]

WHISPER_MODELS: list[str] = [
    "tiny",
    "base",
    "small",
    "medium",
    "large-v3",
]


@dataclass
class Segment:
    """Reprezinta un segment de text extras (din audio sau OCR) cu timestamp-uri."""

    start: float
    end: float
    text: str
    source: Literal["audio", "ocr"] = "audio"
    translated_text: str = ""
    language: str = ""
    confidence: float | None = None


@dataclass
class ExtractionConfig:
    """Optiunile alese de utilizator inainte de procesare."""

    mode: ExtractionMode = "both"
    source_lang: str = "auto"

    # Audio (Whisper)
    whisper_model: str = "small"
    device: Literal["auto", "cuda", "cpu"] = "auto"

    # Vizual (OCR)
    ocr_engine: OcrEngineType = "easyocr"
    ocr_interval_sec: float = 1.0
    ocr_region: OcrRegionType = "full"
    ocr_similarity_threshold: float = 0.82
    ocr_min_confidence: float = 0.35

    # Traducere
    translate_enabled: bool = False
    target_lang: str = "ro"
    translator_backend: TranslatorBackendType = "argos"
    ollama_model: str = "qwen2.5:7b"
    ollama_url: str = "http://localhost:11434"


@dataclass
class ExtractionResult:
    """Rezultatul complet al procesarii unui video."""

    video_path: str
    video_duration: float
    detected_audio_language: str | None = None
    segments: list[Segment] = field(default_factory=list)
