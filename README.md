# TextDinVideo Lite

**Turn the speech in any video into text — locally, on your own computer, on the CPU only — and translate it offline.**

🇷🇴 **[Citește în limba română ↓](#romana)**

---

<a id="english"></a>

## 🇬🇧 English

### What problem does it solve?

You have a video (a tutorial, an interview, a lecture) and you need what is said in it as text: subtitles to add to the video, a transcript to read or search, or a translation into another language. Online services cost money, have upload limits and send your footage to someone else's servers. Heavy local tools need a powerful NVIDIA graphics card and gigabytes of extra software.

**TextDinVideo Lite** is the lightweight edition of TextDinVideo. It does one job well, **100% locally on Windows, using only the processor**:

- it turns **speech into subtitles** in the language actually spoken in the video;
- it **translates** the text offline, without sending anything to the internet;
- it exports ready-to-use **.srt / .vtt / .txt / .json** files.

It needs **no NVIDIA graphics card, no Ollama, no FFmpeg installation and no Python** (when using the executable). The executable is a **single ~143 MB file**; the full edition of TextDinVideo is ~6 GB.

### Main features

- **Speech → text** with `faster-whisper`, model **`medium`**, on the CPU (int8 quantization). The spoken language can be detected automatically or chosen explicitly. The smaller models (`tiny`, `base`, `small`) were removed on purpose because their Romanian transcriptions are poor.
- **Original language preserved:** speech is transcribed, never force-translated to English.
- **Offline translation** between **Romanian, English, German, Italian, French, Spanish and Portuguese**, using Argos Translate language packs. Each pack (~100 MB) is downloaded automatically the first time it is needed; afterwards everything works offline. When there is no direct pack, the translation goes through English (e.g. ro → en → de).
- Translate **automatically** right after transcription, or **later** into another language without processing the video again.
- **Built-in editor:** an editable table (Start, End, Original text, Translation), continuous-text tabs and a processing log.
- **Export** to `.srt`, `.vtt`, `.txt`, `.json` in *Original*, *Translated* or *Bilingual* variants.
- **Drag & drop** of video files.

Not included in Lite (available in the full TextDinVideo): reading on-screen text (OCR), NVIDIA GPU acceleration, Ollama translation, downloading videos from links.

### Requirements

| Component | Details |
|---|---|
| Operating system | Windows 10 / 11, 64-bit |
| Python | 3.11 (only when running from source) |
| Graphics card | Not needed — everything runs on the CPU |
| Disk space | ~143 MB for the executable, plus ~1.5 GB for the Whisper `medium` model and ~100 MB per translation pack, downloaded once on first use |
| Internet | Only the first time, to download the model and the language packs; processing itself is offline |
| Speed | On a modern desktop CPU, about real time (8 minutes of video ≈ 9–10 minutes); slower on laptops |

### Installation

#### Option A — Ready-made executable

Download **`TextDinVideoLite.exe`** (from GitHub Releases), put it anywhere and double-click it. Nothing else needs to be installed.

#### Option B — From source

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
```

Start the application by double-clicking **`run.bat`**, or:

```powershell
.\.venv\Scripts\python.exe -m src.main
```

#### Building the executable yourself

```powershell
.\build_exe.ps1
```

The result is `dist\TextDinVideoLite.exe` — a single file, with the application icon from `assets\app.ico`.

### How to use it

The interface is in Romanian; the button names are given below as they appear on screen, with their meaning in brackets.

1. Press **Alege Video...** (*Choose video*) or drag a video file into the window.
2. Choose **Limba vorbita** (*Spoken language*), or leave **Detectare automata** (*Automatic detection*).
3. *(Optional)* tick **Tradu automat imediat dupa extragere** (*Translate automatically after extraction*) and choose **Limba tinta** (*Target language*).
4. Press **Porneste Extragerea** (*Start extraction*). Progress is shown in the bar and in the **Jurnal (Log)** tab.
5. **Review and correct** the text directly in the table.
6. *(Optional)* translate the text into another language with **Tradu textul extras** (*Translate extracted text*).
7. **Export** with **Export .SRT / .VTT / .TXT** (Original / Tradus = *Translated* / Bilingv = *Bilingual*), or **Copiaza Text** (*Copy text*) to the clipboard.

**Diagnostics:** `TextDinVideoLite.exe --selftest <video> <report.txt>` runs the whole chain (transcription + translation into EN, DE, IT, FR, ES, PT) without the interface and writes the result to the report.

**Automated tests (from source):**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### License

Copyright © 2026 **Ionita George Razvan**

This project is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see the [LICENSE](LICENSE) file for the full text.

In short: you may use, study, modify and share this software, but **any derivative work — including any modified version offered to users over a network, such as a web service or SaaS built on this code — must also be released as open source under the same AGPL-3.0 license**, with its complete source code made available to its users.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. Third-party components (faster-whisper, CTranslate2, Argos Translate language packs, PyAV / FFmpeg libraries, Qt / PySide6, etc.) remain under their own licenses.

<p align="right"><a href="#english">↑ Back to top</a></p>

---

<a id="romana"></a>

## 🇷🇴 Română

🇬🇧 **[Read in English ↑](#english)**

### Ce problemă rezolvă?

Ai un videoclip (un tutorial, un interviu, un curs) și ai nevoie de ce se spune în el, sub formă de text: subtitrări pe care să le pui în video, o transcriere pe care s-o citești sau în care să cauți, ori o traducere în altă limbă. Serviciile online costă bani, au limite la încărcare și îți trimit materialele pe serverele altcuiva. Programele locale grele cer o placă video NVIDIA puternică și gigabytes de programe în plus.

**TextDinVideo Lite** este varianta ușoară a TextDinVideo. Face un singur lucru, bine, **100% local, pe Windows, folosind doar procesorul**:

- transformă **vorbirea în subtitrări**, în limba în care se vorbește efectiv în video;
- **traduce** textul offline, fără să trimită nimic pe internet;
- exportă fișiere gata de folosit: **.srt / .vtt / .txt / .json**.

**Nu are nevoie de placă video NVIDIA, de Ollama, de FFmpeg instalat sau de Python** (la folosirea executabilului). Executabilul este **un singur fișier de ~143 MB**; varianta completă TextDinVideo are ~6 GB.

### Funcționalități principale

- **Vorbire → text** cu `faster-whisper`, modelul **`medium`**, pe procesor (cuantizare int8). Limba vorbită poate fi detectată automat sau aleasă explicit. Modelele mai mici (`tiny`, `base`, `small`) au fost scoase intenționat, pentru că transcriu slab româna.
- **Limba originală păstrată:** vorbirea este transcrisă, niciodată tradusă forțat în engleză.
- **Traducere offline** între **română, engleză, germană, italiană, franceză, spaniolă și portugheză**, cu pachetele de limbă Argos Translate. Fiecare pachet (~100 MB) se descarcă automat prima dată când e nevoie de el; după aceea totul merge offline. Unde nu există pachet direct, traducerea trece prin engleză (de ex. ro → en → de).
- Traducere **automată**, imediat după transcriere, sau **ulterioară**, în altă limbă, fără să reprocesezi videoclipul.
- **Editor integrat:** tabel editabil (Start, End, Text original, Traducere), tab-uri cu textul continuu și jurnalul procesării.
- **Export** în `.srt`, `.vtt`, `.txt`, `.json`, în variantele *Original*, *Tradus* sau *Bilingv*.
- **Drag & drop** pentru fișiere video.

Nu sunt incluse în Lite (există în TextDinVideo complet): citirea textului de pe ecran (OCR), accelerarea pe placa video NVIDIA, traducerea cu Ollama, descărcarea videoclipurilor din link-uri.

### Cerințe

| Componentă | Detalii |
|---|---|
| Sistem de operare | Windows 10 / 11, 64-bit |
| Python | 3.11 (doar la rularea din cod sursă) |
| Placă video | Nu e necesară — totul rulează pe procesor |
| Spațiu pe disc | ~143 MB pentru executabil, plus ~1,5 GB pentru modelul Whisper `medium` și ~100 MB pentru fiecare pachet de traducere, descărcate o singură dată, la prima folosire |
| Internet | Doar prima dată, pentru descărcarea modelului și a pachetelor de limbă; procesarea în sine e offline |
| Viteză | Pe un procesor desktop modern, cam în timp real (8 minute de video ≈ 9–10 minute); mai lent pe laptopuri |

### Instalare

#### Varianta A — Executabilul gata făcut

Descarcă **`TextDinVideoLite.exe`** (din GitHub Releases), pune-l oriunde vrei și pornește-l cu dublu-click. Nu trebuie instalat nimic altceva.

#### Varianta B — Din cod sursă

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
```

Pornește aplicația cu dublu-click pe **`run.bat`**, sau:

```powershell
.\.venv\Scripts\python.exe -m src.main
```

#### Construirea executabilului

```powershell
.\build_exe.ps1
```

Rezultatul este `dist\TextDinVideoLite.exe` — un singur fișier, cu iconița aplicației din `assets\app.ico`.

### Cum se folosește

1. Apasă **Alege Video...** sau trage un fișier video în fereastră.
2. Alege **Limba vorbită** sau lasă **Detectare automată**.
3. *(Opțional)* bifează **Tradu automat imediat după extragere** și alege **Limba țintă**.
4. Apasă **Pornește Extragerea**. Progresul apare în bară și în tab-ul **Jurnal (Log)**.
5. **Verifică și corectează** textul direct în tabel.
6. *(Opțional)* tradu textul în altă limbă cu **Tradu textul extras**.
7. **Exportă** cu **Export .SRT / .VTT / .TXT** (Original / Tradus / Bilingv) sau **Copiază Text** în clipboard.

**Diagnostic:** `TextDinVideoLite.exe --selftest <video> <raport.txt>` rulează tot lanțul (transcriere + traducere în EN, DE, IT, FR, ES, PT) fără interfață și scrie rezultatul în raport.

**Teste automate (din cod sursă):**

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Licență

Copyright © 2026 **Ionita George Razvan**

Acest proiect este licențiat sub **GNU Affero General Public License v3.0 (AGPL-3.0)**. Textul integral se află în fișierul [LICENSE](LICENSE).

Pe scurt: poți folosi, studia, modifica și distribui acest program, dar **orice produs derivat — inclusiv orice versiune modificată oferită utilizatorilor prin rețea, cum ar fi un serviciu web sau SaaS construit pe acest cod — trebuie să rămână open-source sub aceeași licență AGPL-3.0**, cu codul sursă complet pus la dispoziția utilizatorilor săi.

Acest program este distribuit în speranța că va fi util, dar FĂRĂ NICIO GARANȚIE; nici măcar garanția implicită de VANDABILITATE sau POTRIVIRE PENTRU UN ANUMIT SCOP. Componentele terțe (faster-whisper, CTranslate2, pachetele de limbă Argos Translate, bibliotecile PyAV / FFmpeg, Qt / PySide6 etc.) rămân sub propriile lor licențe.

<p align="right"><a href="#romana">↑ Înapoi sus</a></p>
