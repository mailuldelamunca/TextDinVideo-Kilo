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
        import cv2  # noqa: F401
        record("OK:cv2")
        import faster_whisper  # noqa: F401
        record("OK:faster_whisper")
        import rapidocr_onnxruntime  # noqa: F401
        from rapidocr_onnxruntime import RapidOCR

        _ = RapidOCR()
        record("OK:rapidocr")
        import easyocr  # noqa: F401
        record("OK:easyocr")
        import argostranslate.translate  # noqa: F401
        record("OK:argostranslate")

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


def main() -> int:
    multiprocessing.freeze_support()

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
        from src.cuda_utils import configure_cuda_dll_paths
        from src.ui.main_window import MainWindow

        configure_cuda_dll_paths()
        app = QApplication(sys.argv)
        app.setApplicationName("TextDinVideo")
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
