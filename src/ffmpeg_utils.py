"""Utilitare media (PyAV integrat + fallback FFmpeg/FFprobe din PATH)."""

from __future__ import annotations

import json
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass
class VideoInfo:
    """Metadate de baza ale unui fisier video."""

    path: str
    duration: float
    width: int
    height: int
    fps: float
    has_audio: bool


def ensure_ffmpeg() -> tuple[str, str]:
    """Verifica prezenta ffmpeg si ffprobe in PATH (optional cand PyAV este disponibil)."""
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        raise RuntimeError("FFmpeg/FFprobe nu se afla in PATH.")
    return ffmpeg_bin, ffprobe_bin


def _hidden_startupinfo() -> subprocess.STARTUPINFO | None:
    if hasattr(subprocess, "STARTUPINFO"):
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        return si
    return None


def _get_video_info_pyav(path: Path) -> VideoInfo:
    import av

    with av.open(str(path)) as container:
        duration = float(container.duration / av.time_base) if container.duration else 0.0
        width = 0
        height = 0
        fps = 0.0
        has_audio = len(container.streams.audio) > 0

        if container.streams.video:
            vstream = container.streams.video[0]
            width = int(vstream.width or 0)
            height = int(vstream.height or 0)
            rate = vstream.average_rate or vstream.base_rate
            if rate:
                fps = float(rate)
            if duration <= 0.0 and vstream.duration and vstream.time_base:
                duration = float(vstream.duration * vstream.time_base)

    return VideoInfo(
        path=str(path),
        duration=duration,
        width=width,
        height=height,
        fps=fps,
        has_audio=has_audio,
    )


def get_video_info(video_path: str) -> VideoInfo:
    """Citeste durata, rezolutia, FPS si existenta pistei audio (PyAV integrat sau ffprobe)."""
    path = Path(video_path)
    if not path.is_file():
        raise FileNotFoundError(f"Fisierul video nu exista: {video_path}")

    try:
        return _get_video_info_pyav(path)
    except Exception:
        pass

    _, ffprobe_bin = ensure_ffmpeg()
    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        startupinfo=_hidden_startupinfo(),
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFprobe a esuat pentru {path.name}: {proc.stderr.strip()}")

    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams", [])
    fmt = data.get("format", {})

    duration = float(fmt.get("duration") or 0.0)
    width = 0
    height = 0
    fps = 0.0
    has_audio = False

    for stream in streams:
        codec_type = stream.get("codec_type")
        if codec_type == "video" and width == 0:
            width = int(stream.get("width") or 0)
            height = int(stream.get("height") or 0)
            rate_str = stream.get("r_frame_rate") or "0/1"
            if "/" in rate_str:
                num, den = rate_str.split("/", 1)
                den_f = float(den) if float(den) != 0 else 1.0
                fps = float(num) / den_f
            if duration <= 0.0 and stream.get("duration"):
                duration = float(stream["duration"])
        elif codec_type == "audio":
            has_audio = True

    return VideoInfo(
        path=str(path),
        duration=duration,
        width=width,
        height=height,
        fps=fps,
        has_audio=has_audio,
    )


def _extract_audio_wav_pyav(video_path: str, output_wav: str) -> str:
    import av

    with av.open(video_path) as container:
        if not container.streams.audio:
            raise RuntimeError("Videoclipul nu contine pista audio.")
        audio_stream = container.streams.audio[0]
        resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)

        with wave.open(output_wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)

            for packet in container.demux(audio_stream):
                for frame in packet.decode():
                    for resampled in resampler.resample(frame):
                        wf.writeframes(bytes(resampled.planes[0]))

            # Golire buffer final din resampler
            for resampled in resampler.resample(None):
                wf.writeframes(bytes(resampled.planes[0]))

    return output_wav


def extract_audio_wav(video_path: str, output_wav: str) -> str:
    """Extrage pista audio in WAV 16kHz mono PCM (PyAV integrat sau ffmpeg extern)."""
    try:
        return _extract_audio_wav_pyav(video_path, output_wav)
    except Exception as pyav_exc:
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            raise RuntimeError(
                f"Nu s-a putut extrage audio-ul din video: {pyav_exc}"
            ) from pyav_exc

        cmd = [
            ffmpeg_bin,
            "-y",
            "-i",
            video_path,
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            output_wav,
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            startupinfo=_hidden_startupinfo(),
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Nu s-a putut extrage audio-ul din video: {proc.stderr[-500:].strip()}"
            )
        return output_wav
