"""Configurare automata pentru bibliotecile CUDA instalate in venv pe Windows."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_CONFIGURED = False


def configure_cuda_dll_paths() -> bool:
    """Adauga directoarele cu DLL-uri NVIDIA din venv in PATH / add_dll_directory.

    Returneaza True daca a gasit cel putin un director cu DLL-uri CUDA.
    """
    global _CONFIGURED
    if _CONFIGURED:
        return True

    found = False
    if sys.platform != "win32":
        _CONFIGURED = True
        return False

    candidate_roots: list[Path] = []

    if getattr(sys, "frozen", False):
        # PyInstaller one-file: DLL-urile colectate sunt extrase pe langa executabil / _MEIPASS
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidate_roots.append(Path(meipass))
        candidate_roots.append(Path(sys.executable).parent)
    else:
        candidate_roots = [
            Path(sys.prefix) / "Lib" / "site-packages" / "nvidia",
        ]

    dll_dirs: list[Path] = []
    for root in candidate_roots:
        if root.is_dir():
            for bin_dir in root.glob("*/bin"):
                if bin_dir.is_dir():
                    dll_dirs.append(bin_dir)
            # PyInstaller extrage DLL-urile plan in radacina _MEIPASS / folderul exe
            if any(root.glob("*.dll")):
                dll_dirs.append(root)

    if dll_dirs:
        current_path = os.environ.get("PATH", "")
        new_parts = [str(d) for d in dll_dirs if str(d) not in current_path]
        if new_parts:
            os.environ["PATH"] = os.pathsep.join(new_parts) + os.pathsep + current_path
        for d in dll_dirs:
            try:
                os.add_dll_directory(str(d))
                found = True
            except OSError:
                pass

    _CONFIGURED = True
    return found


def has_nvidia_cuda_runtime() -> bool:
    """Verifica rapid daca ctranslate2 poate accesa cel putin un GPU CUDA."""
    configure_cuda_dll_paths()
    try:
        import ctranslate2

        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False
