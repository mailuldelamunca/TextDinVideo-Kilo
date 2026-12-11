"""Motor local de traducere (Argos Translate offline + optional Ollama local)."""

from __future__ import annotations

from typing import Callable

import requests

from .models import ExtractionConfig, Segment

ProgressCallback = Callable[[int, str], None]
LogCallback = Callable[[str], None]
CancelCheck = Callable[[], bool]


def list_ollama_models(ollama_url: str = "http://localhost:11434") -> list[str]:
    """Returneaza lista modelelor instalate in Ollama local (daca serverul ruleaza)."""
    try:
        resp = requests.get(f"{ollama_url.rstrip('/')}/api/tags", timeout=2.0)
        if resp.status_code != 200:
            return []
        data = resp.json()
        return [m["name"] for m in data.get("models", []) if "name" in m]
    except Exception:
        return []


def _ensure_argos_pair(source_lang: str, target_lang: str, log: LogCallback) -> None:
    """Asigura prezenta locala a pachetului de traducere Argos (descarca la prima folosire)."""
    import argostranslate.package
    import argostranslate.translate

    installed = argostranslate.translate.get_installed_languages()
    src_obj = next((l for l in installed if l.code == source_lang), None)
    tgt_obj = next((l for l in installed if l.code == target_lang), None)
    if src_obj and tgt_obj and src_obj.get_translation(tgt_obj) is not None:
        return

    # Verifica daca exista deja o ruta instalata prin pivot 'en'
    en_obj = next((l for l in installed if l.code == "en"), None)
    has_direct_or_pivot = (
        src_obj is not None
        and tgt_obj is not None
        and en_obj is not None
        and src_obj.get_translation(en_obj) is not None
        and en_obj.get_translation(tgt_obj) is not None
    )
    if has_direct_or_pivot:
        return

    log(f"Cautare pachet local Argos Translate pentru {source_lang} -> {target_lang}...")
    argostranslate.package.update_package_index()
    available = argostranslate.package.get_available_packages()

    direct_pkg = next(
        (p for p in available if p.from_code == source_lang and p.to_code == target_lang),
        None,
    )
    if direct_pkg is not None:
        log(f"Descarcare model offline {source_lang} -> {target_lang}...")
        path = direct_pkg.download()
        argostranslate.package.install_from_path(path)
        log("Model instalat local. Traducerile viitoare pentru aceasta pereche vor fi 100% offline.")
        return

    # Incercare pivot prin engleza (ex: fr -> en -> ro)
    if source_lang != "en" and target_lang != "en":
        pkg1 = next(
            (p for p in available if p.from_code == source_lang and p.to_code == "en"),
            None,
        )
        pkg2 = next(
            (p for p in available if p.from_code == "en" and p.to_code == target_lang),
            None,
        )
        if pkg1 is not None and pkg2 is not None:
            for p in (pkg1, pkg2):
                log(f"Descarcare model offline pivot {p.from_code} -> {p.to_code}...")
                path = p.download()
                argostranslate.package.install_from_path(path)
            return

    raise RuntimeError(
        f"Nu s-a gasit un pachet Argos Translate pentru {source_lang} -> {target_lang}."
    )


def _translate_with_argos(
    segments: list[Segment],
    source_lang: str,
    target_lang: str,
    progress_cb: ProgressCallback,
    log: LogCallback,
    cancelled: CancelCheck,
) -> list[Segment]:
    import argostranslate.translate

    _ensure_argos_pair(source_lang, target_lang, log)

    installed = argostranslate.translate.get_installed_languages()
    src_obj = next((l for l in installed if l.code == source_lang), None)
    tgt_obj = next((l for l in installed if l.code == target_lang), None)
    en_obj = next((l for l in installed if l.code == "en"), None)

    direct = src_obj.get_translation(tgt_obj) if src_obj and tgt_obj else None
    pivot_1 = src_obj.get_translation(en_obj) if src_obj and en_obj else None
    pivot_2 = en_obj.get_translation(tgt_obj) if en_obj and tgt_obj else None

    total = max(len(segments), 1)
    for idx, seg in enumerate(segments):
        if cancelled():
            log("Traducerea a fost oprita de utilizator.")
            break
        if not seg.text.strip():
            seg.translated_text = ""
            continue
        if direct is not None:
            seg.translated_text = direct.translate(seg.text).strip()
        elif pivot_1 is not None and pivot_2 is not None:
            mid = pivot_1.translate(seg.text)
            seg.translated_text = pivot_2.translate(mid).strip()
        else:
            seg.translated_text = argostranslate.translate.translate(
                seg.text, source_lang, target_lang
            ).strip()

        if idx % 3 == 0 or idx == total - 1:
            progress_cb(
                int(((idx + 1) / total) * 100),
                f"Traducere offline: {idx + 1}/{total}",
            )
    return segments


def _translate_with_ollama(
    segments: list[Segment],
    source_lang: str,
    target_lang: str,
    config: ExtractionConfig,
    progress_cb: ProgressCallback,
    log: LogCallback,
    cancelled: CancelCheck,
) -> list[Segment]:
    base_url = config.ollama_url.rstrip("/")
    model = config.ollama_model
    models = list_ollama_models(base_url)
    if not models:
        raise RuntimeError(
            "Serverul Ollama nu raspunde pe "
            f"{base_url}. Porneste Ollama sau alege 'Offline (Argos Translate)'."
        )
    if model not in models:
        log(f"Modelul '{model}' nu este in Ollama; se foloseste '{models[0]}'.")
        model = models[0]

    total = max(len(segments), 1)
    for idx, seg in enumerate(segments):
        if cancelled():
            log("Traducerea Ollama a fost oprita de utilizator.")
            break
        if not seg.text.strip():
            seg.translated_text = ""
            continue

        prompt = (
            f"Translate the following subtitle line from '{source_lang}' to '{target_lang}'. "
            "Preserve tone and brevity. Output ONLY the translated text, with no quotes or notes:\n\n"
            f"{seg.text}"
        )
        resp = requests.post(
            f"{base_url}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1},
            },
            timeout=60,
        )
        resp.raise_for_status()
        seg.translated_text = (resp.json().get("response") or "").strip()
        progress_cb(
            int(((idx + 1) / total) * 100),
            f"Traducere Ollama ({model}): {idx + 1}/{total}",
        )
    return segments


def translate_segments(
    segments: list[Segment],
    source_lang: str,
    target_lang: str,
    config: ExtractionConfig,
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

    log(
        f"Traducere {len(segments)} segmente ({effective_src} -> {target_lang}) "
        f"prin {config.translator_backend}..."
    )

    if config.translator_backend == "ollama":
        return _translate_with_ollama(
            segments, effective_src, target_lang, config, report, log, cancelled
        )

    return _translate_with_argos(
        segments, effective_src, target_lang, report, log, cancelled
    )
