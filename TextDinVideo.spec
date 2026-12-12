# -*- mode: python ; coding: utf-8 -*-
# TextDinVideo Lite: un singur fisier .exe, doar procesor.
# Vorbire -> text (faster-whisper / CTranslate2) + traducere offline (pachete Argos).
# Fara CUDA, fara PyTorch, fara OCR, fara Ollama, fara ffmpeg extern (audio prin PyAV).
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

ROOT = Path(SPECPATH)
ICON = str(ROOT / "assets" / "app.ico")

datas = [(ICON, "assets")]
binaries = []
hiddenimports = [
    "src.ffmpeg_utils",
    "src.models",
    "src.transcriber",
    "src.translator",
    "src.exporter",
    "src.pipeline",
    "src.ui.main_window",
]

for pkg in ("av", "faster_whisper"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# Traducere: doar gestiunea pachetelor Argos + tokenizer (sentencepiece / BPE cu sacremoses)
for pkg in ("argostranslate", "sacremoses"):
    datas += collect_data_files(pkg)
hiddenimports += [
    "argostranslate.package",
    "argostranslate.settings",
    "argostranslate.networking",
    "argostranslate.tokenizer",
    "argostranslate.apply_bpe",
    "argostranslate.utils",
    "sentencepiece",
    "sacremoses",
]

for pkg in ("ctranslate2", "onnxruntime"):
    binaries += collect_dynamic_libs(pkg)
    hiddenimports += collect_submodules(pkg)

excludes = [
    # Grele si nefolosite in varianta Lite
    "torch",
    "torchvision",
    "stanza",
    "spacy",
    "thinc",
    "easyocr",
    "rapidocr_onnxruntime",
    "cv2",
    "scipy",
    "skimage",
    "sympy",
    "nvidia",
    "triton",
    "argostranslate.translate",
    "argostranslate.sbd",
    "argostranslate.apis",
    "argostranslate.fewshot",
    # Altele
    "tkinter",
    "matplotlib",
    "IPython",
    "jupyter",
    "notebook",
    "pytest",
    "PyInstaller",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtQuick",
    "PySide6.QtQml",
    "PySide6.QtPdf",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.QtMultimedia",
    "PySide6.QtNetwork",
    "PySide6.QtOpenGL",
    "PySide6.QtSvg",
]

a = Analysis(
    ["src/main.py"],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

splash = Splash(
    "assets/splash.png",
    binaries=a.binaries,
    datas=a.datas,
    text_pos=None,
    text_size=12,
    minify_script=True,
    always_on_top=True,
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    splash,
    splash.binaries,
    [],
    name="TextDinVideoLite",
    icon=ICON,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
