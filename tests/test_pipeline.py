"""Teste automate end-to-end pentru pipeline-ul TextDinVideo."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from src.exporter import build_srt, build_txt, build_vtt, export_segments
from src.models import ExtractionConfig, Segment
from src.pipeline import run_extraction_pipeline
from src.translator import translate_segments


def _create_synthetic_video(out_mp4: Path) -> None:
    """Genereaza un video scurt cu voce reala (Windows SAPI) si text vizual clar."""
    wav_path = out_mp4.with_suffix(".wav")
    silent_mp4 = out_mp4.with_name("silent_tmp.mp4")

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

    # 2. Generare video 4 secunde (25 fps) cu text clar pe ecran
    fps = 25
    total_frames = 4 * fps
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(silent_mp4), fourcc, fps, (960, 540))
    for i in range(total_frames):
        frame = np.zeros((540, 960, 3), dtype=np.uint8)
        frame[:] = (24, 28, 36)
        label = "SCREEN TEXT ONE" if i < 50 else "SCREEN TEXT TWO"
        cv2.putText(
            frame,
            label,
            (120, 440),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.8,
            (255, 255, 255),
            4,
            cv2.LINE_AA,
        )
        writer.write(frame)
    writer.release()

    # 3. Combinare video + audio cu FFmpeg
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(silent_mp4),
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
    silent_mp4.unlink(missing_ok=True)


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

    def test_end_to_end_both_and_translation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video_path = Path(tmp) / "sample.mp4"
            _create_synthetic_video(video_path)

            cfg = ExtractionConfig(
                mode="both",
                source_lang="en",
                whisper_model="tiny",
                device="auto",
                ocr_engine="rapidocr",
                ocr_interval_sec=1.0,
                ocr_region="bottom_third",
                translate_enabled=False,
            )

            logs: list[str] = []
            res = run_extraction_pipeline(
                str(video_path),
                cfg,
                log_cb=logs.append,
            )

            audio_segs = [s for s in res.segments if s.source == "audio"]
            ocr_segs = [s for s in res.segments if s.source == "ocr"]

            self.assertGreaterEqual(len(audio_segs), 1, f"Logs: {logs}")
            self.assertGreaterEqual(len(ocr_segs), 1, f"Logs: {logs}")

            combined_ocr = " ".join(s.text.upper() for s in ocr_segs)
            self.assertIn("SCREEN", combined_ocr)

            # Traducere locala cu Argos (en -> ro)
            cfg.translator_backend = "argos"
            translated = translate_segments(
                res.segments,
                source_lang="en",
                target_lang="ro",
                config=cfg,
                log_cb=logs.append,
            )
            self.assertTrue(
                any(bool(s.translated_text.strip()) for s in translated),
                f"Traducere goala. Logs: {logs}",
            )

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
