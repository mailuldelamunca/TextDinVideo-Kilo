"""Traducere locala offline, varianta usoara (fara PyTorch, fara Ollama).

Folosim pachetele de limba Argos Translate (modele CTranslate2 + tokenizer),
dar rulam traducerea direct cu CTranslate2 pe procesor. Modulul
`argostranslate.translate` nu este importat, pentru ca el trage dupa sine
`stanza` -> PyTorch (sute de MB), inutil pentru randuri scurte de subtitrare.
"""

from __future__ import annotations

import re
from typing import Callable

from .models import ExtractionConfig, Segment

ProgressCallback = Callable[[int, str], None]
LogCallback = Callable[[str], None]
CancelCheck = Callable[[], bool]

# Impartire simpla in propozitii (subtitrarile sunt scurte)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+")

_TRANSLATORS: dict[str, object] = {}


def _installed_packages():
    import argostranslate.package

    return argostranslate.package.get_installed_packages()


def _find_installed(from_code: str, to_code: str):
    for pkg in _installed_packages():
        if pkg.from_code == from_code and pkg.to_code == to_code:
            return pkg
    return None


def _install_from_index(from_code: str, to_code: str, log: LogCallback) -> bool:
    import argostranslate.package

    available = argostranslate.package.get_available_packages()
    pkg = next(
        (p for p in available if p.from_code == from_code and p.to_code == to_code),
        None,
    )
    if pkg is None:
        return False
    log(f"Descarcare model offline {from_code} -> {to_code} (o singura data)...")
    path = pkg.download()
    # Echivalentul argostranslate.package.install_from_path, dar fara importul
    # argostranslate.translate (care ar incarca stanza / PyTorch)
    import zipfile

    from argostranslate import settings

    with zipfile.ZipFile(path, "r") as zipf:
        zipf.extractall(path=settings.package_data_dir)
    log("Model instalat local. Traducerile viitoare pentru aceasta pereche sunt 100% offline.")
    return True


def _resolve_route(source_lang: str, target_lang: str, log: LogCallback) -> list:
    """Intoarce lista de pachete de aplicat: [direct] sau [src->en, en->tgt]."""
    direct = _find_installed(source_lang, target_lang)
    if direct is not None:
        return [direct]
    if source_lang != "en" and target_lang != "en":
        p1 = _find_installed(source_lang, "en")
        p2 = _find_installed("en", target_lang)
        if p1 is not None and p2 is not None:
            return [p1, p2]

    # Lipseste ceva: descarcam din indexul Argos (necesita internet o singura data)
    import argostranslate.package

    log(f"Cautare pachet Argos Translate pentru {source_lang} -> {target_lang}...")
    argostranslate.package.update_package_index()
    if _install_from_index(source_lang, target_lang, log):
        return [_find_installed(source_lang, target_lang)]
    if source_lang != "en" and target_lang != "en":
        ok1 = _find_installed(source_lang, "en") is not None or _install_from_index(
            source_lang, "en", log
        )
        ok2 = _find_installed("en", target_lang) is not None or _install_from_index(
            "en", target_lang, log
        )
        if ok1 and ok2:
            return [_find_installed(source_lang, "en"), _find_installed("en", target_lang)]

    raise RuntimeError(
        f"Nu exista un model de traducere offline pentru {source_lang} -> {target_lang}."
    )


def _get_translator(pkg):
    import ctranslate2

    key = str(pkg.package_path)
    tr = _TRANSLATORS.get(key)
    if tr is None:
        tr = ctranslate2.Translator(
            str(pkg.package_path / "model"), device="cpu", compute_type="int8"
        )
        _TRANSLATORS[key] = tr
    return tr


def _translate_with_package(pkg, text: str) -> str:
    sentences = [s for s in _SENTENCE_SPLIT_RE.split(text.strip()) if s.strip()]
    if not sentences:
        return ""
    tokenized = [pkg.tokenizer.encode(s) for s in sentences]
    prefix = getattr(pkg, "target_prefix", "") or ""
    results = _get_translator(pkg).translate_batch(
        tokenized,
        target_prefix=[[prefix]] * len(tokenized) if prefix else None,
        replace_unknowns=True,
        beam_size=4,
        length_penalty=0.2,
    )
    out: list[str] = []
    for res in results:
        value = pkg.tokenizer.decode(res.hypotheses[0])
        if prefix and value.startswith(prefix):
            value = value[len(prefix) :]
        out.append(value.strip())
    return " ".join(out).strip()


def translate_segments(
    segments: list[Segment],
    source_lang: str,
    target_lang: str,
    config: ExtractionConfig | None = None,
    progress_cb: ProgressCallback | None = None,
    log_cb: LogCallback | None = None,
    is_cancelled: CancelCheck | None = None,
) -> list[Segment]:
    """Traduce segmentele pastrand timestamp-urile originale."""
    log = log_cb or (lambda _msg: None)
    report = progress_cb or (lambda _pct, _msg: None)
    cancelled = is_cancelled or (lambda: False)

    if not segments or target_lang == "none":
        return segments

    effective_src = source_lang if source_lang and source_lang != "auto" else "en"
    if effective_src == target_lang:
        log(f"Limba sursa si tinta coincid ({target_lang}); se copiaza textul original.")
        for seg in segments:
            seg.translated_text = seg.text
        report(100, "Limba tinta este identica cu limba sursa.")
        return segments

    route = _resolve_route(effective_src, target_lang, log)
    route_txt = " -> ".join([route[0].from_code] + [p.to_code for p in route])
    log(f"Traducere offline {len(segments)} segmente ({route_txt})...")

    total = max(len(segments), 1)
    for idx, seg in enumerate(segments):
        if cancelled():
            log("Traducerea a fost oprita de utilizator.")
            break
        text = seg.text.strip()
        if not text:
            seg.translated_text = ""
            continue
        for pkg in route:
            text = _translate_with_package(pkg, text)
        seg.translated_text = text

        if idx % 3 == 0 or idx == total - 1:
            report(int(((idx + 1) / total) * 100), f"Traducere offline: {idx + 1}/{total}")
    return segments
