"""Motor local de extragere text vizual (OCR) din cadrele video."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any, Callable

import cv2
import numpy as np

from .models import ExtractionConfig, Segment

ProgressCallback = Callable[[int, str], None]
LogCallback = Callable[[str], None]
CancelCheck = Callable[[], bool]

# Mapare coduri standard -> coduri EasyOCR (atunci cand difera)
_EASYOCR_LANG_MAP: dict[str, str] = {
    "auto": "en",
    "ro": "ro",
    "en": "en",
    "fr": "fr",
    "de": "de",
    "es": "es",
    "it": "it",
    "pt": "pt",
    "hu": "hu",
    "uk": "uk",
    "ru": "ru",
    "tr": "tr",
    "nl": "nl",
    "pl": "pl",
}


def _crop_region(frame: np.ndarray, region: str) -> np.ndarray:
    h, _w = frame.shape[:2]
    if region == "bottom_third":
        return frame[int(h * 0.65) :, :]
    if region == "top_third":
        return frame[: int(h * 0.35), :]
    return frame


def _frames_are_similar(prev_gray: np.ndarray | None, curr_gray: np.ndarray) -> bool:
    if prev_gray is None or prev_gray.shape != curr_gray.shape:
        return False
    diff = cv2.absdiff(prev_gray, curr_gray)
    return float(np.mean(diff)) < 2.2


def _text_similarity(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _create_ocr_reader(config: ExtractionConfig, log: LogCallback) -> tuple[str, Any]:
    engine = config.ocr_engine
    if engine == "rapidocr":
        log("Initializare motor OCR local: RapidOCR (ONNX)...")
        from rapidocr_onnxruntime import RapidOCR

        return "rapidocr", RapidOCR()

    # EasyOCR (suporta diacritice romanesti si >80 limbi)
    lang_code = _EASYOCR_LANG_MAP.get(config.source_lang, "en")
    langs = ["en"] if lang_code == "en" else [lang_code, "en"]
    use_gpu = config.device != "cpu"
    if use_gpu:
        try:
            import torch

            use_gpu = torch.cuda.is_available()
        except Exception:
            use_gpu = False

    log(f"Initializare motor OCR local: EasyOCR (limbi={langs}, GPU={use_gpu})...")
    import easyocr

    reader = easyocr.Reader(langs, gpu=use_gpu, verbose=False)
    return "easyocr", reader


def _run_ocr_on_frame(
    engine: str,
    reader: Any,
    frame_bgr: np.ndarray,
    min_conf: float,
) -> tuple[str, float | None]:
    if engine == "rapidocr":
        result, _ = reader(frame_bgr)
        if not result:
            return "", None
        lines: list[str] = []
        confs: list[float] = []
        for item in result:
            text = str(item[1]).strip()
            conf = float(item[2])
            if text and conf >= min_conf:
                lines.append(text)
                confs.append(conf)
        avg_conf = sum(confs) / len(confs) if confs else None
        return " ".join(lines).strip(), avg_conf

    # EasyOCR
    results = reader.readtext(frame_bgr, detail=1, paragraph=True)
    if not results:
        return "", None
    lines = []
    confs = []
    for item in results:
        if len(item) >= 3:
            text = str(item[1]).strip()
            conf = float(item[2])
        else:
            text = str(item[1]).strip()
            conf = 1.0
        if text and conf >= min_conf:
            lines.append(text)
            confs.append(conf)
    avg_conf = sum(confs) / len(confs) if confs else None
    return " ".join(lines).strip(), avg_conf


def extract_visual_text_ocr(
    video_path: str,
    config: ExtractionConfig,
    progress_cb: ProgressCallback | None = None,
    log_cb: LogCallback | None = None,
    is_cancelled: CancelCheck | None = None,
) -> list[Segment]:
    """Scaneaza cadrele video la intervalul ales si extrage textul afisat pe ecran."""
    log = log_cb or (lambda _msg: None)
    report = progress_cb or (lambda _pct, _msg: None)
    cancelled = is_cancelled or (lambda: False)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Nu s-a putut deschide fisierul video pentru OCR: {video_path}")

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
        if fps <= 0.0:
            fps = 25.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        duration = total_frames / fps if total_frames > 0 else 0.0

        interval_sec = max(0.2, float(config.ocr_interval_sec))
        frame_step = max(1, int(round(fps * interval_sec)))

        report(5, "Initializare motor OCR...")
        engine, reader = _create_ocr_reader(config, log)
        if cancelled():
            return []

        log(
            f"Scanare OCR (interval={interval_sec:.1f}s, zona={config.ocr_region}, "
            f"cadre totale≈{total_frames})..."
        )

        segments: list[Segment] = []
        active_seg: Segment | None = None
        prev_gray: np.ndarray | None = None

        frame_idx = 0
        while True:
            if cancelled():
                log("Scanarea OCR a fost oprita de utilizator.")
                break

            ret = cap.grab()
            if not ret:
                break

            if frame_idx % frame_step == 0:
                ok, frame = cap.retrieve()
                if not ok or frame is None:
                    frame_idx += 1
                    continue

                t_sec = frame_idx / fps
                cropped = _crop_region(frame, config.ocr_region)

                # Downscale pentru verificarea rapida de cadru static
                small = cv2.resize(cropped, (0, 0), fx=0.5, fy=0.5) if cropped.shape[1] > 640 else cropped
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

                if _frames_are_similar(prev_gray, gray):
                    if active_seg is not None:
                        active_seg.end = t_sec + interval_sec
                else:
                    prev_gray = gray
                    text, conf = _run_ocr_on_frame(
                        engine, reader, cropped, config.ocr_min_confidence
                    )
                    if text:
                        if (
                            active_seg is not None
                            and _text_similarity(active_seg.text, text)
                            >= config.ocr_similarity_threshold
                        ):
                            active_seg.end = t_sec + interval_sec
                            if len(text) > len(active_seg.text):
                                active_seg.text = text
                        else:
                            if active_seg is not None:
                                segments.append(active_seg)
                            active_seg = Segment(
                                start=t_sec,
                                end=t_sec + interval_sec,
                                text=text,
                                source="ocr",
                                language=config.source_lang if config.source_lang != "auto" else "",
                                confidence=conf,
                            )
                    else:
                        if active_seg is not None:
                            segments.append(active_seg)
                            active_seg = None

                if total_frames > 0:
                    pct = min(98, 10 + int((frame_idx / total_frames) * 88))
                    report(pct, f"Scanare OCR: {t_sec:.1f}s / {duration:.1f}s")

            frame_idx += 1

        if active_seg is not None:
            segments.append(active_seg)

        report(100, f"Scanare OCR finalizata ({len(segments)} segmente).")
        log(f"OCR finalizat: {len(segments)} segmente unice extrase.")
        return segments
    finally:
        cap.release()
