"""Punct de intrare pentru aplicatia desktop TextDinVideo."""

from __future__ import annotations

import multiprocessing
import os
import sys
import traceback
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def _write_crash_log(text: str) -> None:
    try:
        log_dir = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TextDinVideo"
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "crash.log").write_text(text, encoding="utf-8")
    except Exception:
        pass


def _close_splash() -> None:
    try:
        import pyi_splash  # type: ignore

        pyi_splash.close()
    except Exception:
        pass


def _run_smoke_test(out_file: str | None = None) -> int:
    """Verifica modulele esentiale in mediul impachetat (.exe)."""
    steps: list[str] = []

    def record(msg: str) -> None:
        steps.append(msg)
        if out_file:
            Path(out_file).write_text("\n".join(steps) + "\n", encoding="utf-8")

    try:
        record("START")
        import av  # noqa: F401
        record("OK:av")
        import faster_whisper  # noqa: F401
        record("OK:faster_whisper")
        import argostranslate.package  # noqa: F401
        import ctranslate2  # noqa: F401
        import sentencepiece  # noqa: F401
        record("OK:traducere")

        from PySide6.QtWidgets import QApplication
        from src.ui.main_window import MainWindow

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        app = QApplication.instance() or QApplication([])
        win = MainWindow()
        win.close()
        app.processEvents()
        record("SMOKE_TEST_OK")
        print("SMOKE_TEST_OK")
        return 0
    except BaseException:
        tb = traceback.format_exc()
        record("ERROR:\n" + tb)
        _write_crash_log(tb)
        return 1


def _selftest(video: str, report_path: str, model: str = "medium") -> int:
    """TextDinVideoLite.exe --selftest <video> <raport.txt> [model]: transcriere + traducere."""
    import time

    lines: list[str] = []

    def log(msg: str) -> None:
        lines.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
        Path(report_path).write_text("\n".join(lines), encoding="utf-8")

    try:
        from src.models import ExtractionConfig
        from src.pipeline import run_extraction_pipeline
        from src.translator import translate_segments

        log(f"frozen={getattr(sys, 'frozen', False)}")
        t0 = time.time()
        cfg = ExtractionConfig(source_lang="auto", whisper_model=model,
                               translate_enabled=True, target_lang="en")
        res = run_extraction_pipeline(video, cfg, log_cb=log)
        log(f"Transcriere + traducere EN: {len(res.segments)} segmente in {time.time() - t0:.0f}s")
        for s in res.segments[:3]:
            log(f"  {s.start:.1f}s: {s.text[:90]} => EN: {s.translated_text[:90]}")
        src = res.detected_audio_language or "en"
        for tgt in ("de", "it", "fr", "es", "pt"):
            if tgt == src:
                continue
            first = res.segments[:3]
            translate_segments(first, source_lang=src, target_lang=tgt, log_cb=log)
            log(f"  {tgt.upper()}: {first[0].translated_text[:90]}")
        log("REZULTAT OK")
        return 0
    except BaseException:
        log("ESUAT:\n" + traceback.format_exc())
        return 1


def main() -> int:
    multiprocessing.freeze_support()

    if len(sys.argv) >= 4 and sys.argv[1] == "--selftest":
        _close_splash()
        return _selftest(sys.argv[2], sys.argv[3], *(sys.argv[4:5]))

    smoke_out: str | None = None
    is_smoke = False
    for arg in sys.argv[1:]:
        if arg == "--smoke-test":
            is_smoke = True
        elif arg.startswith("--smoke-test-out="):
            is_smoke = True
            smoke_out = arg.split("=", 1)[1]

    if is_smoke:
        _close_splash()
        return _run_smoke_test(smoke_out)

    try:
        from PySide6.QtWidgets import QApplication
        from src.ui.main_window import MainWindow

        if sys.platform == "win32":
            try:
                import ctypes

                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                    "TextDinVideo.Lite"
                )
            except Exception:
                pass

        from PySide6.QtGui import QIcon

        app = QApplication(sys.argv)
        app.setApplicationName("TextDinVideo Lite")
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        icon_file = base / "assets" / "app.ico"
        if icon_file.is_file():
            app.setWindowIcon(QIcon(str(icon_file)))
        window = MainWindow()
        window.show()
        _close_splash()
        return app.exec()
    except BaseException:
        _close_splash()
        tb = traceback.format_exc()
        _write_crash_log(tb)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
