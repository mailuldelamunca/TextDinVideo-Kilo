"""Orchestrator: vorbire -> text (Whisper) + traducere offline optionala."""

from __future__ import annotations

from typing import Callable

from .ffmpeg_utils import get_video_info
from .models import ExtractionConfig, ExtractionResult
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
    """Transcrie vorbirea din video si, optional, traduce textul."""
    log = log_cb or (lambda _msg: None)
    report = progress_cb or (lambda _pct, _msg: None)
    cancelled = is_cancelled or (lambda: False)

    info = get_video_info(video_path)
    do_translate = config.translate_enabled and config.target_lang != "none"
    stages = 2 if do_translate else 1
    stage_idx = 0

    def stage_progress(local_pct: int, msg: str) -> None:
        overall = int(((stage_idx + (local_pct / 100.0)) / stages) * 100)
        report(min(99, overall), msg)

    segments, detected_lang = transcribe_video_audio(
        video_path,
        config,
        progress_cb=stage_progress,
        log_cb=log,
        is_cancelled=cancelled,
    )
    stage_idx += 1

    if do_translate and segments and not cancelled():
        src_for_trans = (
            config.source_lang if config.source_lang != "auto" else (detected_lang or "en")
        )
        translate_segments(
            segments,
            source_lang=src_for_trans,
            target_lang=config.target_lang,
            config=config,
            progress_cb=stage_progress,
            log_cb=log,
            is_cancelled=cancelled,
        )

    report(100, f"Procesare completa: {len(segments)} segmente.")
    return ExtractionResult(
        video_path=video_path,
        video_duration=info.duration,
        detected_audio_language=detected_lang,
        segments=segments,
    )
