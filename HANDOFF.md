# HANDOFF — TextDinVideo

**Data:** 2026-12-11  
**Workspace local:** `d:\Text din Video`  
**Repository GitHub:** `https://github.com/mailuldelamunca/TextDinVideo-Kilo` *(private)* — variantă Kilo (build standalone `.exe` PyInstaller)  
**Branch:** `main`  

---

## 1. Rezumat executiv

Aplicația desktop **TextDinVideo** este implementată complet, testată end-to-end și pregătită pentru utilizare **100% locală** pe Windows (Python 3.11 + PySide6). Extrage textul din videoclipuri în limba originală atât din **vorbire (Audio -> Speech-to-Text)**, cât și din **imagine (Text vizual -> OCR)**, cu alegerea opțiunilor încă de la început și cu traducere locală opțională (automată sau ulterioară pe textul deja extras).

---

## 2. Arhitectură & Fișiere implementate

- [`src/models.py`](src/models.py) — Structurile `Segment`, `ExtractionConfig`, `ExtractionResult` și listele de limbi/modele.
- [`src/cuda_utils.py`](src/cuda_utils.py) — Detectare GPU CUDA și configurare automată a căilor către DLL-urile `nvidia-cublas-cu12` / `nvidia-cudnn-cu12` din `.venv`.
- [`src/ffmpeg_utils.py`](src/ffmpeg_utils.py) — Verificare `ffmpeg` / `ffprobe`, citire metadate video și extragere audio WAV 16 kHz mono.
- [`src/transcriber.py`](src/transcriber.py) — Transcriere locală în limba originală (`task="transcribe"`) cu `faster-whisper`, VAD filter și fallback automat CUDA -> CPU.
- [`src/ocr_extractor.py`](src/ocr_extractor.py) — Extragere text vizual din cadre cu `EasyOCR` (suport diacritice românești și 80+ limbi) sau `RapidOCR` (ONNX), cu optimizare skip pentru cadre statice, decupare zonă (`full` / `bottom_third` / `top_third`) și deduplicare în segmente cu timestamp.
- [`src/translator.py`](src/translator.py) — Traducere locală cu `Argos Translate` (offline, cu instalare automată a pachetului de limbă la prima folosire, inclusiv rute pivot prin `en`) și integrare opțională cu `Ollama` local (`http://localhost:11434`).
- [`src/exporter.py`](src/exporter.py) — Export în `.srt`, `.vtt`, `.txt` și `.json` (variante: `original`, `translated`, `bilingual`).
- [`src/pipeline.py`](src/pipeline.py) — Orchestrator pentru modurile `audio`, `ocr` și `both` + traducere opțională.
- [`src/ui/main_window.py`](src/ui/main_window.py) — Interfață desktop dark-mode PySide6 cu Drag & Drop, configurare opțiuni înainte de pornire, tabel editabil de subtitrări, tab-uri de text continuu/log și traducere ulterioară fără re-procesare.
- [`src/main.py`](src/main.py) & [`run.bat`](run.bat) — Punct de intrare și lansator rapid Windows.
- [`tests/test_pipeline.py`](tests/test_pipeline.py) — Suită de teste automate end-to-end (export, video sintetic cu voce Windows SAPI + text OCR + traducere `en -> ro`, pornire GUI offscreen).

---

## 3. Mediu & Verificări executate

- **Mediu Python:** `.venv` creat cu Python `3.11.9` (`py -3.11`), toate dependențele din `requirements.txt` instalate.
- **Accelerare hardware verificată:** `CUDA: True` (NVIDIA GeForce RTX 4070), `OpenCV 5.1.0`, `FFmpeg 9.0.2`.
- **Teste rulate:** `python -m unittest discover -s tests -v`
  - `test_end_to_end_both_and_translation` — **PASS** (extragere audio Whisper + OCR RapidOCR + traducere Argos `en -> ro` pe video sintetic)
  - `test_exporter_formats` — **PASS** (`.srt`, `.vtt`, `.txt`, `.json`)
  - `test_gui_startup_offscreen` — **PASS** (inițializare fereastră PySide6)

---

## 4. Cum se pornește aplicația

1. Dublu-click pe **`run.bat`** din `d:\Text din Video`, sau:
   ```powershell
   .\.venv\Scripts\python.exe -m src.main
   ```
2. *(Notă)* La prima folosire a unei perechi noi de limbi în Argos Translate sau a unui model Whisper nou (`small`, `medium`, `large-v3`), modelul se descarcă o singură dată în cache-ul local (`~/.cache` / `~/.local`), apoi funcționează **100% offline**.

---

## 4.5. Executabil standalone (varianta Kilo)

Un executabil PyInstaller self-contat este construit cu:

```powershell
.\build_exe.ps1
```

Rezultat: `dist/TextDinVideo.exe` (~412 MB). Pornește fără Python sau ffmpeg instalate pe mașina gazdă (toate dependențele, inclusiv ffmpeg, sunt încorporate). Ideal pentru distribuție pe mașini fără mediu Python.

---

## 5. Următorii pași posibili (opțional)

- Adăugare suport pentru procesare în lot (batch pentru un folder întreg de videoclipuri).
- Împachetare ca executabil standalone `.exe` cu PyInstaller — **FINALIZAT** (`build_exe.ps1`, `TextDinVideo.spec`, `dist/TextDinVideo.exe` ~412 MB, pornire 100% offline fără Python/ffmpeg în PATH).
- Player video integrat cu click pe rândul din tabel pentru salt direct la timestamp.

---

## 6. Actualizare 2026-12-12 — TextDinVideo Lite

Varianta Kilo a devenit **varianta ușoară** (vezi README.md):
- scos: CUDA / DLL-uri NVIDIA, PyTorch, EasyOCR și tot OCR-ul (RapidOCR, OpenCV), Ollama;
- traducerea rulează direct cu CTranslate2 peste pachetele Argos (fără `argostranslate.translate` → stanza → PyTorch);
- limbi: RO, EN, DE, IT, FR, ES, PT;
- doar modelul Whisper `medium` (tiny / base / small scoase: transcriu slab româna), doar procesor (int8);
- executabil: `dist\TextDinVideoLite.exe`, un singur fișier de ~143 MB, iconiță alb-negru;
- autotest: `TextDinVideoLite.exe --selftest <video> <raport.txt>`.
