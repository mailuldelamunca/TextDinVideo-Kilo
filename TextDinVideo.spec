# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

datas = []
binaries = []
hiddenimports = [
    "src.cuda_utils",
    "src.ffmpeg_utils",
    "src.models",
    "src.transcriber",
    "src.ocr_extractor",
    "src.translator",
    "src.exporter",
    "src.pipeline",
    "src.ui.main_window",
]

for pkg in ("av", "faster_whisper", "rapidocr_onnxruntime", "easyocr", "minisbd", "torchvision"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

for pkg in ("argostranslate", "sacremoses", "spacy", "stanza"):
    datas += collect_data_files(pkg)

for pkg in ("ctranslate2", "onnxruntime"):
    binaries += collect_dynamic_libs(pkg)
    hiddenimports += collect_submodules(pkg)

hiddenimports += collect_submodules("argostranslate")
hiddenimports += collect_submodules("spacy")
hiddenimports += collect_submodules("thinc")
hiddenimports += collect_submodules("stanza")

excludes = [
    "nvidia",
    "triton",
    "tkinter",
    "matplotlib",
    "IPython",
    "jupyter",
    "notebook",
    "pytest",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtQuick",
    "PySide6.QtQml",
    "PySide6.QtPdf",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.QtMultimedia",
]

a = Analysis(
    ["src/main.py"],
    pathex=["."],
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

# Eliminare defensiva a oricaror DLL-uri/fisiere din pachetele nvidia CUDA
a.binaries = [x for x in a.binaries if "\\nvidia\\" not in x[1].lower() and "/nvidia/" not in x[1].lower()]
a.datas = [x for x in a.datas if "\\nvidia\\" not in x[1].lower() and "/nvidia/" not in x[1].lower()]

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
    name="TextDinVideo",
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
