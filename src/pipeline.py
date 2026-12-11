"""Orchestrator complet pentru extragerea audio/OCR si traducere."""

from __future__ import annotations

from typing import Callable

from .ffmpeg_utils import get_video_info
from .models import ExtractionConfig, ExtractionResult, Segment
from .ocr_extractor import extract_visual_text_ocr
from .transcriber import transcribe_video_audio
from .translator import translate_segments

ProgressCallback = Callable[[int, str], None]
LogCallback = Callable[[str], None]
CancelCheck = Callable[[], bool]


def run_extraction_pipeline(
    video_path: str,
    config: ExtractionConfig,
    progress_cb: ProgressCallback | None = None,
    log_cb: LogCallback | None = None,
    is_cancelled: CancelCheck | None = None,
) -> ExtractionResult:
    """Executa fluxul configurat: Audio, OCR sau Ambele + Traducere optionala."""
    log = log_cb or (lambda _msg: None)
    report = progress_cb or (lambda _pct, _msg: None)
    cancelled = is_cancelled or (lambda: False)

    info = get_video_info(video_path)
    all_segments: list[Segment] = []
    detected_audio_lang: str | None = None

    do_audio = config.mode in ("audio", "both")
    do_ocr = config.mode in ("ocr", "both")
    do_translate = config.translate_enabled and config.target_lang != "none"

    # Alocare ponderi progres
    stages = int(do_audio) + int(do_ocr) + int(do_translate)
    stages = max(stages, 1)
    stage_idx = 0

    def stage_progress(local_pct: int, msg: str) -> None:
        overall = int(((stage_idx + (local_pct / 100.0)) / stages) * 100)
        report(min(99, overall), msg)

    if do_audio and not cancelled():
        audio_segs, detected_audio_lang = transcribe_video_audio(
            video_path,
            config,
            progress_cb=stage_progress,
            log_cb=log,
            is_cancelled=cancelled,
        )
        all_segments.extend(audio_segs)
        stage_idx += 1

    if do_ocr and not cancelled():
        ocr_segs = extract_visual_text_ocr(
            video_path,
            config,
            progress_cb=stage_progress,
            log_cb=log,
            is_cancelled=cancelled,
        )
        all_segments.extend(ocr_segs)
        stage_idx += 1

    all_segments.sort(key=lambda s: (s.start, 0 if s.source == "audio" else 1))

    if do_translate and all_segments and not cancelled():
        src_for_trans = (
            config.source_lang
            if config.source_lang != "auto"
            else (detected_audio_lang or "en")
        )
        translate_segments(
            all_segments,
            source_lang=src_for_trans,
            target_lang=config.target_lang,
            config=config,
            progress_cb=stage_progress,
            log_cb=log,
            is_cancelled=cancelled,
        )
        stage_idx += 1

    report(100, f"Procesare completa: {len(all_segments)} segmente.")
    return ExtractionResult(
        video_path=video_path,
        video_duration=info.duration,
        detected_audio_language=detected_audio_lang,
        segments=all_segments,
    )
