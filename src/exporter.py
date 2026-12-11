"""Export rezultate in formate SRT, VTT, TXT si JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from .models import Segment

TextVariant = Literal["original", "translated", "bilingual"]


def format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def format_vtt_timestamp(seconds: float) -> str:
    return format_srt_timestamp(seconds).replace(",", ".")


def _pick_text(seg: Segment, variant: TextVariant) -> str:
    orig = seg.text.strip()
    trans = seg.translated_text.strip()
    if variant == "translated":
        return trans or orig
    if variant == "bilingual":
        if trans and trans != orig:
            return f"{orig}\n{trans}"
        return orig
    return orig


def build_srt(segments: list[Segment], variant: TextVariant = "original") -> str:
    blocks: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        body = _pick_text(seg, variant)
        if not body:
            continue
        blocks.append(
            f"{idx}\n"
            f"{format_srt_timestamp(seg.start)} --> {format_srt_timestamp(seg.end)}\n"
            f"{body}"
        )
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def build_vtt(segments: list[Segment], variant: TextVariant = "original") -> str:
    blocks: list[str] = ["WEBVTT"]
    for seg in segments:
        body = _pick_text(seg, variant)
        if not body:
            continue
        blocks.append(
            f"{format_vtt_timestamp(seg.start)} --> {format_vtt_timestamp(seg.end)}\n"
            f"{body}"
        )
    return "\n\n".join(blocks) + "\n"


def build_txt(
    segments: list[Segment],
    variant: TextVariant = "original",
    include_timestamps: bool = False,
) -> str:
    lines: list[str] = []
    for seg in segments:
        body = _pick_text(seg, variant)
        if not body:
            continue
        if include_timestamps:
            lines.append(
                f"[{format_srt_timestamp(seg.start)} - {format_srt_timestamp(seg.end)}] "
                f"({seg.source.upper()}) {body}"
            )
        else:
            lines.append(body)
    return "\n".join(lines) + ("\n" if lines else "")


def export_segments(
    segments: list[Segment],
    output_path: str,
    fmt: Literal["srt", "vtt", "txt", "json"],
    variant: TextVariant = "original",
    include_timestamps: bool = False,
) -> Path:
    path = Path(output_path)
    if fmt == "srt":
        content = build_srt(segments, variant=variant)
    elif fmt == "vtt":
        content = build_vtt(segments, variant=variant)
    elif fmt == "txt":
        content = build_txt(
            segments, variant=variant, include_timestamps=include_timestamps
        )
    elif fmt == "json":
        payload = [
            {
                "start": round(s.start, 3),
                "end": round(s.end, 3),
                "source": s.source,
                "language": s.language,
                "text": s.text,
                "translated_text": s.translated_text,
                "confidence": s.confidence,
            }
            for s in segments
        ]
        content = json.dumps(payload, ensure_ascii=False, indent=2)
    else:
        raise ValueError(f"Format de export necunoscut: {fmt}")

    path.write_text(content, encoding="utf-8")
    return path
