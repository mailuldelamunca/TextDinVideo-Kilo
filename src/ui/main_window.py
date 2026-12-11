"""Fereastra principala a aplicatiei desktop TextDinVideo."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..exporter import TextVariant, build_txt, export_segments, format_srt_timestamp
from ..ffmpeg_utils import get_video_info
from ..models import (
    SOURCE_LANGUAGES,
    TARGET_LANGUAGES,
    WHISPER_MODELS,
    ExtractionConfig,
    ExtractionResult,
    Segment,
)
from ..pipeline import run_extraction_pipeline
from ..translator import list_ollama_models, translate_segments

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".m4v", ".flv", ".wmv", ".ts"}

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #14161a;
    color: #e6e9ef;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #2a2f3a;
    border-radius: 8px;
    margin-top: 10px;
    padding: 12px 10px 10px 10px;
    font-weight: 600;
    color: #9ecbff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 6px;
}
QPushButton {
    background-color: #262b36;
    border: 1px solid #384050;
    border-radius: 6px;
    padding: 7px 14px;
    color: #e6e9ef;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #313847;
    border-color: #4f5b73;
}
QPushButton:disabled {
    background-color: #1b1e24;
    color: #6c7380;
    border-color: #252932;
}
QPushButton#PrimaryBtn {
    background-color: #2563eb;
    border-color: #3b82f6;
    color: #ffffff;
    font-weight: 600;
    padding: 9px 16px;
}
QPushButton#PrimaryBtn:hover {
    background-color: #1d4ed8;
}
QPushButton#DangerBtn {
    background-color: #991b1b;
    border-color: #dc2626;
    color: #ffffff;
}
QComboBox, QDoubleSpinBox {
    background-color: #1d2028;
    border: 1px solid #323846;
    border-radius: 5px;
    padding: 5px 8px;
    color: #e6e9ef;
}
QTableWidget, QPlainTextEdit {
    background-color: #101216;
    border: 1px solid #2a2f3a;
    border-radius: 6px;
    gridline-color: #232732;
    selection-background-color: #2563eb;
}
QHeaderView::section {
    background-color: #1b1f27;
    color: #cbd5e1;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #2d3340;
    font-weight: 600;
}
QTabWidget::pane {
    border: 1px solid #2a2f3a;
    border-radius: 6px;
}
QTabBar::tab {
    background-color: #1c2028;
    border: 1px solid #2a2f3a;
    padding: 7px 14px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}
QTabBar::tab:selected {
    background-color: #262c38;
    color: #ffffff;
    border-bottom-color: #262c38;
}
QProgressBar {
    background-color: #1c2028;
    border: 1px solid #2f3542;
    border-radius: 6px;
    text-align: center;
    height: 20px;
}
QProgressBar::chunk {
    background-color: #2563eb;
    border-radius: 5px;
}
"""


class ExtractionWorker(QThread):
    progress = Signal(int, str)
    log_message = Signal(str)
    finished_result = Signal(object)
    failed = Signal(str)

    def __init__(self, video_path: str, config: ExtractionConfig) -> None:
        super().__init__()
        self.video_path = video_path
        self.config = config
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            res = run_extraction_pipeline(
                self.video_path,
                self.config,
                progress_cb=lambda pct, msg: self.progress.emit(pct, msg),
                log_cb=lambda msg: self.log_message.emit(msg),
                is_cancelled=lambda: self._cancelled,
            )
            self.finished_result.emit(res)
        except Exception as exc:
            self.failed.emit(str(exc))


class TranslationWorker(QThread):
    progress = Signal(int, str)
    log_message = Signal(str)
    finished_segments = Signal(list)
    failed = Signal(str)

    def __init__(
        self,
        segments: list[Segment],
        source_lang: str,
        target_lang: str,
        config: ExtractionConfig,
    ) -> None:
        super().__init__()
        self.segments = segments
        self.source_lang = source_lang
        self.target_lang = target_lang
        self.config = config
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            updated = translate_segments(
                self.segments,
                source_lang=self.source_lang,
                target_lang=self.target_lang,
                config=self.config,
                progress_cb=lambda pct, msg: self.progress.emit(pct, msg),
                log_cb=lambda msg: self.log_message.emit(msg),
                is_cancelled=lambda: self._cancelled,
            )
            self.finished_segments.emit(updated)
        except Exception as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    """Fereastra principala a aplicatiei desktop TextDinVideo."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("TextDinVideo — Extragere Subtitrari & OCR + Traducere Locala")
        self.resize(1240, 800)
        self.setAcceptDrops(True)

        self._video_path: str | None = None
        self._result: ExtractionResult | None = None
        self._worker: QThread | None = None
        self._updating_table = False

        self._build_ui()
        self.setStyleSheet(DARK_STYLESHEET)
        self._sync_option_visibility()
        self._refresh_ollama_models()

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # --- Bara superioara selectie video ---
        file_group = QGroupBox("1. Fisier Video (poti trage fisierul aici - Drag & Drop)")
        file_layout = QHBoxLayout(file_group)

        self.video_label = QLabel("Niciun video selectat.")
        self.video_label.setStyleSheet("color: #cbd5e1;")
        self.browse_btn = QPushButton("Alege Video...")
        self.browse_btn.clicked.connect(self._browse_video)

        file_layout.addWidget(self.video_label, stretch=1)
        file_layout.addWidget(self.browse_btn)
        root.addWidget(file_group)

        # --- Splitter principal: Stanga (Optiuni) | Dreapta (Rezultate) ---
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Panou Stanga: Optiuni configurabile la inceput
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 6, 0)

        mode_group = QGroupBox("2. Optiuni de extragere (configurabile la inceput)")
        mode_form = QFormLayout(mode_group)

        self.mode_combo = QComboBox()
        self.mode_combo.addItem("Ambele (Audio + Text pe ecran OCR)", "both")
        self.mode_combo.addItem("Doar Audio (Vorbire -> Subtitrare)", "audio")
        self.mode_combo.addItem("Doar Text Vizual (OCR din imagine)", "ocr")
        self.mode_combo.currentIndexChanged.connect(self._sync_option_visibility)

        self.source_lang_combo = QComboBox()
        for code, label in SOURCE_LANGUAGES:
            self.source_lang_combo.addItem(label, code)

        mode_form.addRow("Mod extragere:", self.mode_combo)
        mode_form.addRow("Limba video:", self.source_lang_combo)
        left_layout.addWidget(mode_group)

        # Grup Audio
        self.audio_group = QGroupBox("Optiuni Audio (Whisper Local)")
        audio_form = QFormLayout(self.audio_group)

        self.whisper_model_combo = QComboBox()
        for m in WHISPER_MODELS:
            hint = " (recomandat)" if m == "small" else ""
            self.whisper_model_combo.addItem(f"{m}{hint}", m)
        self.whisper_model_combo.setCurrentIndex(2)  # small

        self.device_combo = QComboBox()
        self.device_combo.addItem("Auto (GPU CUDA daca exista)", "auto")
        self.device_combo.addItem("GPU NVIDIA (CUDA)", "cuda")
        self.device_combo.addItem("Procesor (CPU)", "cpu")

        audio_form.addRow("Model Whisper:", self.whisper_model_combo)
        audio_form.addRow("Dispozitiv:", self.device_combo)
        left_layout.addWidget(self.audio_group)

        # Grup OCR
        self.ocr_group = QGroupBox("Optiuni Text Vizual (OCR Local)")
        ocr_form = QFormLayout(self.ocr_group)

        self.ocr_engine_combo = QComboBox()
        self.ocr_engine_combo.addItem("EasyOCR (diacritice & multilingv)", "easyocr")
        self.ocr_engine_combo.addItem("RapidOCR (foarte rapid, ONNX)", "rapidocr")

        self.ocr_interval_spin = QDoubleSpinBox()
        self.ocr_interval_spin.setRange(0.2, 10.0)
        self.ocr_interval_spin.setSingleStep(0.5)
        self.ocr_interval_spin.setValue(1.0)
        self.ocr_interval_spin.setSuffix(" s")

        self.ocr_region_combo = QComboBox()
        self.ocr_region_combo.addItem("Tot ecranul", "full")
        self.ocr_region_combo.addItem("Zona subtitrari (jos 35%)", "bottom_third")
        self.ocr_region_combo.addItem("Partea de sus (35%)", "top_third")

        ocr_form.addRow("Motor OCR:", self.ocr_engine_combo)
        ocr_form.addRow("Interval scanare:", self.ocr_interval_spin)
        ocr_form.addRow("Zona imagine:", self.ocr_region_combo)
        left_layout.addWidget(self.ocr_group)

        # Grup Traducere
        trans_group = QGroupBox("Optiuni Traducere Locala")
        trans_form = QFormLayout(trans_group)

        self.translate_checkbox = QCheckBox("Tradu automat imediat dupa extragere")
        self.translate_checkbox.toggled.connect(self._sync_option_visibility)

        self.target_lang_combo = QComboBox()
        for code, label in TARGET_LANGUAGES:
            if code != "none":
                self.target_lang_combo.addItem(label, code)
        # Selecteaza Romana implicit
        ro_idx = self.target_lang_combo.findData("ro")
        if ro_idx >= 0:
            self.target_lang_combo.setCurrentIndex(ro_idx)

        self.translator_backend_combo = QComboBox()
        self.translator_backend_combo.addItem("Offline (Argos Translate)", "argos")
        self.translator_backend_combo.addItem("LLM Local (Ollama)", "ollama")
        self.translator_backend_combo.currentIndexChanged.connect(
            self._sync_option_visibility
        )

        self.ollama_row_widget = QWidget()
        ollama_row = QHBoxLayout(self.ollama_row_widget)
        ollama_row.setContentsMargins(0, 0, 0, 0)
        self.ollama_model_combo = QComboBox()
        self.ollama_model_combo.setEditable(True)
        self.ollama_refresh_btn = QPushButton("↻")
        self.ollama_refresh_btn.setFixedWidth(32)
        self.ollama_refresh_btn.setToolTip("Reincarca modelele Ollama locale")
        self.ollama_refresh_btn.clicked.connect(self._refresh_ollama_models)
        ollama_row.addWidget(self.ollama_model_combo, stretch=1)
        ollama_row.addWidget(self.ollama_refresh_btn)

        trans_form.addRow(self.translate_checkbox)
        trans_form.addRow("Limba tinta:", self.target_lang_combo)
        trans_form.addRow("Motor traducere:", self.translator_backend_combo)
        trans_form.addRow("Model Ollama:", self.ollama_row_widget)
        left_layout.addWidget(trans_group)

        # Butoane Pornire / Oprire + Progres
        action_row = QHBoxLayout()
        self.start_btn = QPushButton("Porneste Extragerea")
        self.start_btn.setObjectName("PrimaryBtn")
        self.start_btn.clicked.connect(self._start_extraction)

        self.cancel_btn = QPushButton("Opreste")
        self.cancel_btn.setObjectName("DangerBtn")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel_worker)

        action_row.addWidget(self.start_btn, stretch=1)
        action_row.addWidget(self.cancel_btn)
        left_layout.addLayout(action_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.status_label = QLabel("Pregatit.")
        self.status_label.setStyleSheet("color: #94a3b8;")
        left_layout.addWidget(self.progress_bar)
        left_layout.addWidget(self.status_label)
        left_layout.addStretch(1)

        # Panou Dreapta: Rezultate, Traducere ulterioara, Export
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(6, 0, 0, 0)

        # Bara traducere ulterioara pe textul deja extras
        post_trans_group = QGroupBox("3. Rezultate & Traducere pe textul extras")
        post_trans_layout = QHBoxLayout(post_trans_group)

        post_trans_layout.addWidget(QLabel("Limba tinta:"))
        self.post_target_combo = QComboBox()
        for code, label in TARGET_LANGUAGES:
            if code != "none":
                self.post_target_combo.addItem(label, code)
        if ro_idx >= 0:
            self.post_target_combo.setCurrentIndex(ro_idx)

        self.translate_now_btn = QPushButton("Tradu textul extras")
        self.translate_now_btn.setEnabled(False)
        self.translate_now_btn.clicked.connect(self._translate_existing)

        post_trans_layout.addWidget(self.post_target_combo, stretch=1)
        post_trans_layout.addWidget(self.translate_now_btn)
        right_layout.addWidget(post_trans_group)

        # Tab-uri rezultate
        self.tabs = QTabWidget()

        self.table = QTableWidget(0, 5)
        self.table.setWordWrap(True)
        self.table.setHorizontalHeaderLabels(
            ["Start", "End", "Sursa", "Text Original", "Traducere"]
        )
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.itemChanged.connect(self._on_table_item_changed)

        self.orig_text_edit = QPlainTextEdit()
        self.orig_text_edit.setReadOnly(True)
        self.orig_text_edit.setPlaceholderText("Textul original extras va aparea aici...")

        self.trans_text_edit = QPlainTextEdit()
        self.trans_text_edit.setReadOnly(True)
        self.trans_text_edit.setPlaceholderText("Textul tradus va aparea aici...")

        self.log_edit = QPlainTextEdit()
        self.log_edit.setReadOnly(True)

        self.tabs.addTab(self.table, "Subtitrari / Segmente")
        self.tabs.addTab(self.orig_text_edit, "Text Continuu (Original)")
        self.tabs.addTab(self.trans_text_edit, "Text Continuu (Tradus)")
        self.tabs.addTab(self.log_edit, "Jurnal (Log)")
        right_layout.addWidget(self.tabs, stretch=1)

        # Bara Export
        export_bar = QHBoxLayout()
        export_bar.addWidget(QLabel("Varianta export:"))
        self.export_variant_combo = QComboBox()
        self.export_variant_combo.addItem("Original", "original")
        self.export_variant_combo.addItem("Tradus", "translated")
        self.export_variant_combo.addItem("Bilingv (Original + Tradus)", "bilingual")

        self.copy_btn = QPushButton("Copiaza Text")
        self.copy_btn.setEnabled(False)
        self.copy_btn.clicked.connect(self._copy_text)

        self.export_srt_btn = QPushButton("Export .SRT")
        self.export_srt_btn.setEnabled(False)
        self.export_srt_btn.clicked.connect(lambda: self._export_file("srt"))

        self.export_vtt_btn = QPushButton("Export .VTT")
        self.export_vtt_btn.setEnabled(False)
        self.export_vtt_btn.clicked.connect(lambda: self._export_file("vtt"))

        self.export_txt_btn = QPushButton("Export .TXT")
        self.export_txt_btn.setEnabled(False)
        self.export_txt_btn.clicked.connect(lambda: self._export_file("txt"))

        export_bar.addWidget(self.export_variant_combo)
        export_bar.addStretch(1)
        export_bar.addWidget(self.copy_btn)
        export_bar.addWidget(self.export_srt_btn)
        export_bar.addWidget(self.export_vtt_btn)
        export_bar.addWidget(self.export_txt_btn)
        right_layout.addLayout(export_bar)

        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([410, 810])
        root.addWidget(splitter, stretch=1)

        self.setCentralWidget(central)

    # --- Drag & Drop ---
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if Path(url.toLocalFile()).suffix.lower() in VIDEO_EXTENSIONS:
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        for url in event.mimeData().urls():
            local = url.toLocalFile()
            if Path(local).suffix.lower() in VIDEO_EXTENSIONS:
                self._load_video(local)
                break

    def _browse_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecteaza un fisier video",
            "",
            "Fisiere Video (*.mp4 *.mkv *.avi *.mov *.webm *.m4v *.ts);;Toate fisierele (*.*)",
        )
        if path:
            self._load_video(path)

    def _load_video(self, path: str) -> None:
        try:
            info = get_video_info(path)
            self._video_path = path
            audio_txt = "Da" if info.has_audio else "Nu"
            self.video_label.setText(
                f"{Path(path).name}  |  {info.duration:.1f}s  |  "
                f"{info.width}x{info.height}  |  Audio: {audio_txt}"
            )
            self._append_log(f"Video incarcat: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "Eroare video", str(exc))

    def _sync_option_visibility(self) -> None:
        mode = self.mode_combo.currentData()
        self.audio_group.setEnabled(mode in ("audio", "both"))
        self.ocr_group.setEnabled(mode in ("ocr", "both"))

        backend = self.translator_backend_combo.currentData()
        is_ollama = backend == "ollama"
        self.ollama_row_widget.setVisible(is_ollama)

    def _refresh_ollama_models(self) -> None:
        self.ollama_model_combo.clear()
        models = list_ollama_models()
        if models:
            for m in models:
                self.ollama_model_combo.addItem(m)
        else:
            self.ollama_model_combo.addItem("qwen2.5:7b")

    def _build_config(self) -> ExtractionConfig:
        return ExtractionConfig(
            mode=self.mode_combo.currentData(),
            source_lang=self.source_lang_combo.currentData(),
            whisper_model=self.whisper_model_combo.currentData(),
            device=self.device_combo.currentData(),
            ocr_engine=self.ocr_engine_combo.currentData(),
            ocr_interval_sec=float(self.ocr_interval_spin.value()),
            ocr_region=self.ocr_region_combo.currentData(),
            translate_enabled=self.translate_checkbox.isChecked(),
            target_lang=self.target_lang_combo.currentData(),
            translator_backend=self.translator_backend_combo.currentData(),
            ollama_model=self.ollama_model_combo.currentText().strip() or "qwen2.5:7b",
        )

    def _set_running(self, running: bool) -> None:
        self.start_btn.setEnabled(not running)
        self.browse_btn.setEnabled(not running)
        self.cancel_btn.setEnabled(running)
        has_segs = bool(self._result and self._result.segments)
        self.translate_now_btn.setEnabled((not running) and has_segs)
        self.copy_btn.setEnabled((not running) and has_segs)
        self.export_srt_btn.setEnabled((not running) and has_segs)
        self.export_vtt_btn.setEnabled((not running) and has_segs)
        self.export_txt_btn.setEnabled((not running) and has_segs)

    def _start_extraction(self) -> None:
        if not self._video_path:
            QMessageBox.warning(self, "Lipseste video", "Selecteaza mai intai un fisier video.")
            return

        config = self._build_config()
        self.progress_bar.setValue(0)
        self.status_label.setText("Pornire procesare...")
        self._append_log("=== Pornire procesare noua ===")

        worker = ExtractionWorker(self._video_path, config)
        worker.progress.connect(self._on_progress)
        worker.log_message.connect(self._append_log)
        worker.finished_result.connect(self._on_extraction_finished)
        worker.failed.connect(self._on_worker_failed)

        self._worker = worker
        self._set_running(True)
        worker.start()

    def _translate_existing(self) -> None:
        if not self._result or not self._result.segments:
            return
        config = self._build_config()
        target_lang = self.post_target_combo.currentData()
        src_lang = (
            config.source_lang
            if config.source_lang != "auto"
            else (self._result.detected_audio_language or "en")
        )

        self.progress_bar.setValue(0)
        self.status_label.setText(f"Traducere in {target_lang}...")
        worker = TranslationWorker(
            self._result.segments,
            source_lang=src_lang,
            target_lang=target_lang,
            config=config,
        )
        worker.progress.connect(self._on_progress)
        worker.log_message.connect(self._append_log)
        worker.finished_segments.connect(self._on_translation_finished)
        worker.failed.connect(self._on_worker_failed)

        self._worker = worker
        self._set_running(True)
        worker.start()

    def _cancel_worker(self) -> None:
        if self._worker is not None and hasattr(self._worker, "cancel"):
            self._worker.cancel()
            self.status_label.setText("Se opreste...")

    def _on_progress(self, pct: int, msg: str) -> None:
        self.progress_bar.setValue(pct)
        self.status_label.setText(msg)

    def _append_log(self, msg: str) -> None:
        self.log_edit.appendPlainText(msg)

    def _on_extraction_finished(self, res: ExtractionResult) -> None:
        self._result = res
        self._worker = None
        self._render_segments()
        self._set_running(False)
        self.progress_bar.setValue(100)
        self.status_label.setText(
            f"Finalizat: {len(res.segments)} segmente"
            + (
                f" (limba detectata: {res.detected_audio_language})"
                if res.detected_audio_language
                else ""
            )
        )

    def _on_translation_finished(self, segments: list[Segment]) -> None:
        if self._result is not None:
            self._result.segments = segments
        self._worker = None
        self._render_segments()
        self._set_running(False)
        self.progress_bar.setValue(100)
        self.status_label.setText("Traducere finalizata.")

    def _on_worker_failed(self, err: str) -> None:
        self._worker = None
        self._set_running(False)
        self.status_label.setText("Eroare la procesare.")
        self._append_log(f"EROARE: {err}")
        QMessageBox.critical(self, "Eroare procesare", err)

    def _render_segments(self) -> None:
        segs = self._result.segments if self._result else []
        self._updating_table = True
        self.table.setRowCount(len(segs))

        for row, seg in enumerate(segs):
            start_item = QTableWidgetItem(format_srt_timestamp(seg.start))
            end_item = QTableWidgetItem(format_srt_timestamp(seg.end))
            src_item = QTableWidgetItem(seg.source.upper())
            orig_item = QTableWidgetItem(seg.text)
            trans_item = QTableWidgetItem(seg.translated_text)

            for ro_item in (start_item, end_item, src_item):
                ro_item.setFlags(ro_item.flags() & ~Qt.ItemFlag.ItemIsEditable)

            self.table.setItem(row, 0, start_item)
            self.table.setItem(row, 1, end_item)
            self.table.setItem(row, 2, src_item)
            self.table.setItem(row, 3, orig_item)
            self.table.setItem(row, 4, trans_item)

        self._updating_table = False
        self.table.resizeRowsToContents()
        self._refresh_plain_text_views()

    def _on_table_item_changed(self, item: QTableWidgetItem) -> None:
        if self._updating_table or not self._result:
            return
        row = item.row()
        col = item.column()
        if 0 <= row < len(self._result.segments):
            if col == 3:
                self._result.segments[row].text = item.text()
            elif col == 4:
                self._result.segments[row].translated_text = item.text()
            self._refresh_plain_text_views()

    def _refresh_plain_text_views(self) -> None:
        segs = self._result.segments if self._result else []
        self.orig_text_edit.setPlainText(build_txt(segs, variant="original"))
        self.trans_text_edit.setPlainText(build_txt(segs, variant="translated"))

    def _copy_text(self) -> None:
        if not self._result or not self._result.segments:
            return
        variant: TextVariant = self.export_variant_combo.currentData()
        txt = build_txt(self._result.segments, variant=variant)
        QApplication.clipboard().setText(txt)
        self.status_label.setText("Text copiat in clipboard.")

    def _export_file(self, fmt: Literal["srt", "vtt", "txt"]) -> None:
        if not self._result or not self._result.segments:
            return
        variant: TextVariant = self.export_variant_combo.currentData()
        default_stem = Path(self._result.video_path).stem
        suffix = f"_{variant}" if variant != "original" else ""
        default_name = str(
            Path(self._result.video_path).with_name(f"{default_stem}{suffix}.{fmt}")
        )
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            f"Salveaza fisier .{fmt.upper()}",
            default_name,
            f"Fisier {fmt.upper()} (*.{fmt})",
        )
        if not out_path:
            return
        try:
            export_segments(self._result.segments, out_path, fmt=fmt, variant=variant)
            self.status_label.setText(f"Exportat: {Path(out_path).name}")
            self._append_log(f"Exportat fisier: {out_path}")
        except Exception as exc:
            QMessageBox.critical(self, "Eroare export", str(exc))
