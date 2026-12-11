# TextDinVideo

Aplicație desktop **100% locală** pentru Windows, construită în Python + PySide6, care extrage textul și subtitrările dintr-un videoclip:
- **Din Audio (Speech-to-Text)** în limba originală vorbită (fără traducere forțată în engleză), folosind `faster-whisper` cu accelerare GPU NVIDIA (CUDA) sau CPU.
- **Din Imagine (OCR vizual)** din textul afișat pe ecran (slide-uri, titluri, subtitrări arse în video), cu **EasyOCR** (suport diacritice românești și peste 80 de limbi) sau **RapidOCR** (ONNX foarte rapid).
- **Ambele moduri combinate** sau **selectabile la început**, înainte de procesare.
- **Traducere locală opțională** (atât automat după extragere, cât și ulterior pe textul deja extras) prin **Argos Translate** (offline) sau **Ollama** (LLM local).

---

## Cerințe de sistem

- Windows 10 / 11 (64-bit)
- Python 3.11 (recomandat pentru compatibilitate cu toate bibliotecile ML)
- `ffmpeg` și `ffprobe` disponibile în `PATH`
- *(Opțional)* GPU NVIDIA cu CUDA pentru viteză ridicată; aplicația comută automat pe CPU dacă GPU-ul nu este disponibil.
- *(Opțional)* Ollama instalat și pornit local pentru traducere contextuală cu LLM.

---

## Instalare și rulare

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
```

Pornire aplicație desktop:
- Dublu-click pe **`run.bat`**, sau din terminal:
```powershell
.\.venv\Scripts\python.exe -m src.main
```

---

## Rulare teste automate

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Construire executabil portabil (`TextDinVideo.exe`)

Aplicația poate fi împachetată într-un singur executabil Windows (`dist\TextDinVideo.exe`) care include PyAV (fără să ceară Python sau `ffmpeg.exe` pe alt calculator Windows):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build_exe.ps1
```

Poți copia direct fișierul `dist\TextDinVideo.exe` pe un alt PC cu Windows 10/11 (64-bit) și să îl rulezi cu dublu-click. *(Notă: pentru prima utilizare a unei limbi noi sau a unui model Whisper, este necesară conexiune la internet o singură dată pentru descărcarea modelului în cache-ul local al utilizatorului; ulterior funcționează offline.)*

---

## Funcționalități principale

1. **Alegere opțiuni dinaintea procesării:**
   - Mod extragere: *Ambele (Audio + OCR)*, *Doar Audio*, *Doar Text Vizual (OCR)*.
   - Limba video: *Detectare automată* sau limbă explicită (`ro`, `en`, `fr`, `de`, `es`, `it`, etc.).
   - Model Whisper (`tiny` -> `large-v3`) și dispozitiv (`Auto`, `CUDA`, `CPU`).
   - Motor OCR (`EasyOCR` / `RapidOCR`), interval de scanare și zonă de interes (*Tot ecranul*, *Zona subtitrări jos 35%*, *Partea de sus 35%*).
   - Traducere automată sau ulterioară fără re-procesarea video-ului.
2. **Editor integrat & Export:**
   - Tabel editabil cu `Start`, `End`, `Sursa (AUDIO/OCR)`, `Text Original` și `Traducere`.
   - Tab-uri separate pentru text continuu (Original / Tradus) și jurnal de execuție.
   - Export în `.srt`, `.vtt`, `.txt` și `.json` în variantele *Original*, *Tradus* sau *Bilingv*.
