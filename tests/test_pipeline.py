"""Teste automate end-to-end pentru pipeline-ul TextDinVideo."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from src.exporter import build_srt, build_txt, build_vtt, export_segments
from src.models import ExtractionConfig, Segment
from src.pipeline import run_extraction_pipeline
from src.translator import translate_segments


def _create_synthetic_video(out_mp4: Path) -> None:
    """Genereaza un video scurt cu voce reala (Windows SAPI) si text vizual clar."""
    wav_path = out_mp4.with_suffix(".wav")

    # 1. Generare voce WAV cu System.Speech (Windows)
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SetOutputToWaveFile('{wav_path}'); "
        "$s.Speak('Hello world. Welcome to local subtitle extraction.'); "
        "$s.Dispose()"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        check=True,
        capture_output=True,
    )

    # 2. Video simplu (imagine colorata 960x540) + vocea, combinate cu FFmpeg
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x24201c:s=960x540:r=25:d=6",
            "-i",
            str(wav_path),
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
        capture_output=True,
    )
    wav_path.unlink(missing_ok=True)


class TestTextDinVideo(unittest.TestCase):
    def test_exporter_formats(self) -> None:
        segs = [
            Segment(
                start=0.5,
                end=2.25,
                text="Hello world",
                translated_text="Salut lume",
                source="audio",
            )
        ]
        srt = build_srt(segs, variant="original")
        self.assertIn("00:00:00,500 --> 00:00:02,250", srt)
        self.assertIn("Hello world", srt)

        vtt = build_vtt(segs, variant="bilingual")
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("Hello world\nSalut lume", vtt)

        txt = build_txt(segs, variant="translated", include_timestamps=True)
        self.assertIn("(AUDIO) Salut lume", txt)

        with tempfile.TemporaryDirectory() as tmp:
            p = export_segments(segs, str(Path(tmp) / "out.json"), fmt="json")
            self.assertTrue(p.is_file())
            self.assertIn('"Salut lume"', p.read_text(encoding="utf-8"))

    def test_pyav_without_external_ffmpeg(self) -> None:
        from unittest.mock import patch
        from src.ffmpeg_utils import extract_audio_wav, get_video_info

        with tempfile.TemporaryDirectory() as tmp:
            video_path = Path(tmp) / "sample.mp4"
            wav_out = Path(tmp) / "extracted.wav"
            _create_synthetic_video(video_path)

            with patch("src.ffmpeg_utils.shutil.which", return_value=None):
                info = get_video_info(str(video_path))
                self.assertTrue(info.has_audio)
                self.assertGreater(info.duration, 1.0)
                self.assertEqual(info.width, 960)
                self.assertEqual(info.height, 540)

                extract_audio_wav(str(video_path), str(wav_out))
                self.assertTrue(wav_out.is_file())
                self.assertGreater(wav_out.stat().st_size, 10000)

    def test_end_to_end_audio_and_translation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video_path = Path(tmp) / "sample.mp4"
            _create_synthetic_video(video_path)

            cfg = ExtractionConfig(
                source_lang="en",
                whisper_model="tiny",
                translate_enabled=True,
                target_lang="ro",
            )

            logs: list[str] = []
            res = run_extraction_pipeline(str(video_path), cfg, log_cb=logs.append)

            self.assertGreaterEqual(len(res.segments), 1, f"Logs: {logs}")
            combined = " ".join(s.text.lower() for s in res.segments)
            self.assertIn("hello", combined, f"Logs: {logs}")
            self.assertTrue(
                any(bool(s.translated_text.strip()) for s in res.segments),
                f"Traducere goala. Logs: {logs}",
            )

            # Traducere ulterioara in alta limba (en -> de), fara reprocesare
            translate_segments(res.segments, source_lang="en", target_lang="de", log_cb=logs.append)
            self.assertTrue(any(bool(s.translated_text.strip()) for s in res.segments))

    def test_gui_startup_offscreen(self) -> None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtWidgets import QApplication
        from src.ui.main_window import MainWindow

        app = QApplication.instance() or QApplication([])
        win = MainWindow()
        self.assertIn("TextDinVideo", win.windowTitle())
        win.close()
        app.processEvents()


if __name__ == "__main__":
    unittest.main()
