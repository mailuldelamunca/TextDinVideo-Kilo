"""Motor local de transcriere audio (Speech-to-Text) folosind faster-whisper."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Callable

from .cuda_utils import configure_cuda_dll_paths, has_nvidia_cuda_runtime
from .ffmpeg_utils import extract_audio_wav, get_video_info
from .models import ExtractionConfig, Segment

ProgressCallback = Callable[[int, str], None]
LogCallback = Callable[[str], None]
CancelCheck = Callable[[], bool]


def _resolve_device_and_compute(requested_device: str) -> tuple[str, str]:
    configure_cuda_dll_paths()
    if requested_device == "cpu":
        return "cpu", "int8"
    if requested_device == "cuda":
        if has_nvidia_cuda_runtime():
            return "cuda", "float16"
        return "cpu", "int8"
    # auto
    if has_nvidia_cuda_runtime():
        return "cuda", "float16"
    return "cpu", "int8"


def transcribe_video_audio(
    video_path: str,
    config: ExtractionConfig,
    progress_cb: ProgressCallback | None = None,
    log_cb: LogCallback | None = None,
    is_cancelled: CancelCheck | None = None,
) -> tuple[list[Segment], str | None]:
    """Extrage audio-ul si il transcrie in limba originala (fara traducere fortata).

    Returneaza (lista_segmente, cod_limba_detectata).
    """
    log = log_cb or (lambda _msg: None)
    report = progress_cb or (lambda _pct, _msg: None)
    cancelled = is_cancelled or (lambda: False)

    info = get_video_info(video_path)
    if not info.has_audio:
        log("Videoclipul nu contine pista audio. Se omite transcrierea audio.")
        return [], None

    report(5, "Extragere pista audio...")
    log(f"Extragere audio (durata video: {info.duration:.1f}s)...")

    tmp_fd, tmp_wav = tempfile.mkstemp(suffix=".wav", prefix="tdv_audio_")
    os.close(tmp_fd)

    try:
        extract_audio_wav(video_path, tmp_wav)
        if cancelled():
            return [], None

        device, compute_type = _resolve_device_and_compute(config.device)
        log(
            f"Incarcare model Whisper '{config.whisper_model}' pe dispozitiv: "
            f"{device.upper()} ({compute_type})..."
        )
        report(12, f"Incarcare model Whisper ({config.whisper_model})...")

        from faster_whisper import WhisperModel

        try:
            model = WhisperModel(
                config.whisper_model,
                device=device,
                compute_type=compute_type,
            )
        except Exception as exc:
            if device == "cuda":
                log(f"Atentie: CUDA indisponibil ({exc}). Se comuta pe CPU (int8).")
                device, compute_type = "cpu", "int8"
                model = WhisperModel(
                    config.whisper_model,
                    device="cpu",
                    compute_type="int8",
                )
            else:
                raise

        if cancelled():
            return [], None

        language_arg = None if config.source_lang == "auto" else config.source_lang
        log(
            "Pornire transcriere in limba originala "
            f"({'detectare automata' if language_arg is None else language_arg})..."
        )
        report(18, "Transcriere audio in curs...")

        # task="transcribe" garanteaza pastrarea limbii originale vorbite
        segments_iter, whisper_info = model.transcribe(
            tmp_wav,
            task="transcribe",
            language=language_arg,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 400},
            beam_size=5,
        )

        detected_lang = getattr(whisper_info, "language", None) or language_arg
        lang_prob = getattr(whisper_info, "language_probability", None)
        if detected_lang:
            prob_str = f" ({lang_prob * 100:.0f}%)" if lang_prob is not None else ""
            log(f"Limba audio detectata: {detected_lang}{prob_str}")

        results: list[Segment] = []
        total_dur = max(info.duration, 1.0)

        for seg in segments_iter:
            if cancelled():
                log("Transcrierea audio a fost oprita de utilizator.")
                break
            text = (seg.text or "").strip()
            if not text:
                continue
            results.append(
                Segment(
                    start=float(seg.start),
                    end=float(seg.end),
                    text=text,
                    source="audio",
                    language=detected_lang or "",
                )
            )
            pct = min(98, 18 + int((float(seg.end) / total_dur) * 80))
            report(pct, f"Transcriere audio: {float(seg.end):.1f}s / {total_dur:.1f}s")

        report(100, f"Transcriere audio finalizata ({len(results)} segmente).")
        log(f"Audio finalizat: {len(results)} segmente extrase.")
        return results, detected_lang
    finally:
        try:
            Path(tmp_wav).unlink(missing_ok=True)
        except OSError:
            pass
