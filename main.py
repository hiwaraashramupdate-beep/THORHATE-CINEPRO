import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFileDialog, QMessageBox, QVBoxLayout,
    QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QLabel, QSplitter,
    QTableWidget, QTableWidgetItem, QDoubleSpinBox, QFormLayout, QGroupBox,
    QLineEdit, QProgressDialog
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
AUDIO_EXTS = {".mp3", ".wav", ".aac", ".m4a", ".flac", ".ogg"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
MEDIA_EXTS = VIDEO_EXTS | AUDIO_EXTS | IMAGE_EXTS


def ffmpeg_available():
    return shutil.which("ffmpeg") and shutil.which("ffprobe")


def probe_duration(path):
    if Path(path).suffix.lower() in IMAGE_EXTS:
        return 5.0
    try:
        raw = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path
        ], stderr=subprocess.DEVNULL, text=True, timeout=15).strip()
        return max(0.1, float(raw))
    except Exception:
        return 0.0


class VideoEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("THORHATE CINEPRO — v0.1")
        self.resize(1440, 900)
        self.media = []
        self.clips = []
        self.current_project = None
        self._build_ui()
        self._build_menu()
        self.statusBar().showMessage("Ready • Import media to begin")
        if not ffmpeg_available():
            QMessageBox.warning(
                self, "FFmpeg not found",
                "FFmpeg and FFprobe were not found on PATH. You can explore the interface, "
                "but exporting and media duration detection require FFmpeg."
            )

    def _build_ui(self):
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #17191f; color: #e8eaf0; }
            QGroupBox { border: 1px solid #343945; border-radius: 7px; margin-top: 10px; padding: 8px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #9da8bd; }
            QListWidget, QTableWidget, QLineEdit { background: #20242d; border: 1px solid #343945; border-radius: 5px; }
            QHeaderView::section { background: #292e39; color: #cbd2df; padding: 6px; border: 0; }
            QPushButton { background: #343c4b; border: 1px solid #485266; border-radius: 5px; padding: 7px 12px; }
            QPushButton:hover { background: #46536a; }
            QPushButton#primary { background: #246bce; border-color: #3984e8; font-weight: bold; }
            QDoubleSpinBox { background: #20242d; border: 1px solid #343945; padding: 4px; }
        """)
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(8)

        toolbar = QHBoxLayout()
        brand = QLabel("SANTOSH  <b>VIDEO EDITOR</b>")
        brand.setStyleSheet("font-size: 18px; color: #ffffff;")
        toolbar.addWidget(brand)
        toolbar.addStretch()
        for label, slot, primary in [
            ("＋ Import Media", self.import_media, False),
            ("＋ Add to Timeline", self.add_to_timeline, False),
            ("Export MP4", self.export_video, True),
        ]:
            b = QPushButton(label)
            b.setObjectName("primary" if primary else "")
            b.clicked.connect(slot)
            toolbar.addWidget(b)
        outer.addLayout(toolbar)

        main_split = QSplitter(Qt.Horizontal)

        media_box = QGroupBox("MEDIA LIBRARY")
        media_layout = QVBoxLayout(media_box)
        self.media_list = QListWidget()
        self.media_list.itemDoubleClicked.connect(self.preview_media)
        media_layout.addWidget(self.media_list)
        media_hint = QLabel("Double-click an item to preview it.")
        media_hint.setStyleSheet("color:#8f9aaf;")
        media_layout.addWidget(media_hint)
        main_split.addWidget(media_box)

        center = QWidget()
        center_layout = QVBoxLayout(center)
        preview_box = QGroupBox("PROGRAM MONITOR")
        preview_layout = QVBoxLayout(preview_box)
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(560, 315)
        self.video_widget.setStyleSheet("background:#08090c;")
        preview_layout.addWidget(self.video_widget)
        controls = QHBoxLayout()
        self.play_button = QPushButton("▶ Play")
        self.play_button.clicked.connect(self.toggle_play)
        controls.addWidget(self.play_button)
        self.preview_label = QLabel("No media loaded")
        self.preview_label.setStyleSheet("color:#aeb8c9;")
        controls.addWidget(self.preview_label, 1)
        preview_layout.addLayout(controls)
        center_layout.addWidget(preview_box, 1)

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video_widget)
        self.player.playbackStateChanged.connect(
            lambda state: self.play_button.setText("⏸ Pause" if state == QMediaPlayer.PlayingState else "▶ Play")
        )
        main_split.addWidget(center)

        inspector = QGroupBox("CLIP INSPECTOR")
        inspector_layout = QVBoxLayout(inspector)
        self.selected_label = QLabel("Select a timeline clip")
        self.selected_label.setWordWrap(True)
        inspector_layout.addWidget(self.selected_label)
        form = QFormLayout()
        self.in_spin = QDoubleSpinBox()
        self.out_spin = QDoubleSpinBox()
        for spin in (self.in_spin, self.out_spin):
            spin.setRange(0, 999999)
            spin.setDecimals(2)
            spin.setSuffix(" sec")
        self.in_spin.valueChanged.connect(self.update_selected_clip)
        self.out_spin.valueChanged.connect(self.update_selected_clip)
        form.addRow("In point", self.in_spin)
        form.addRow("Out point", self.out_spin)
        inspector_layout.addLayout(form)
        apply_btn = QPushButton("Apply trim")
        apply_btn.clicked.connect(self.update_selected_clip)
        inspector_layout.addWidget(apply_btn)
        inspector_layout.addStretch()
        main_split.addWidget(inspector)
        main_split.setSizes([260, 820, 260])
        outer.addWidget(main_split, 3)

        timeline_box = QGroupBox("TIMELINE  •  Sequence order")
        timeline_layout = QVBoxLayout(timeline_box)
        self.timeline = QTableWidget(0, 4)
        self.timeline.setHorizontalHeaderLabels(["#", "Clip / File", "In (sec)", "Out (sec)"])
        self.timeline.horizontalHeader().setStretchLastSection(True)
        self.timeline.setSelectionBehavior(QTableWidget.SelectRows)
        self.timeline.setSelectionMode(QTableWidget.SingleSelection)
        self.timeline.itemSelectionChanged.connect(self.load_selected_clip)
        self.timeline.setMinimumHeight(190)
        timeline_layout.addWidget(self.timeline)
        tl_buttons = QHBoxLayout()
        for label, slot in [
            ("↑ Move up", lambda: self.move_clip(-1)),
            ("↓ Move down", lambda: self.move_clip(1)),
            ("Remove clip", self.remove_clip),
            ("Clear timeline", self.clear_timeline),
        ]:
            b = QPushButton(label)
            b.clicked.connect(slot)
            tl_buttons.addWidget(b)
        tl_buttons.addStretch()
        self.duration_label = QLabel("Sequence: 00:00")
        tl_buttons.addWidget(self.duration_label)
        timeline_layout.addLayout(tl_buttons)
        outer.addWidget(timeline_box, 2)
        self.setCentralWidget(root)

    def _build_menu(self):
        file_menu = self.menuBar().addMenu("File")
        actions = [
            ("New Project", self.new_project),
            ("Open Project…", self.open_project),
            ("Save Project", self.save_project),
            ("Save Project As…", self.save_project_as),
            ("Import Media…", self.import_media),
            ("Export MP4…", self.export_video),
            ("Exit", self.close),
        ]
        for label, callback in actions:
            action = QAction(label, self)
            action.triggered.connect(callback)
            file_menu.addAction(action)

    def import_media(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Import media", "", "Media Files (*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.mp3 *.wav *.aac *.m4a *.flac *.ogg *.png *.jpg *.jpeg *.bmp *.webp);;All Files (*.*)"
        )
        for path in paths:
            if any(x["path"] == path for x in self.media):
                continue
            duration = probe_duration(path)
            item = {"path": path, "duration": duration}
            self.media.append(item)
            row = QListWidgetItem(f"{Path(path).name}\n{duration:.2f}s  •  {Path(path).suffix[1:].upper()}")
            row.setToolTip(path)
            self.media_list.addItem(row)
        if paths:
            self.statusBar().showMessage(f"Imported {len(paths)} media file(s)", 4000)

    def preview_media(self, item=None):
        item = item or self.media_list.currentItem()
        if not item:
            return
        path = item.toolTip()
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()
        self.preview_label.setText(Path(path).name)

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def add_to_timeline(self):
        row = self.media_list.currentRow()
        if row < 0:
            QMessageBox.information(self, "Select media", "Select a media item in the Media Library first.")
            return
        source = self.media[row]
        duration = source["duration"] or 5.0
        self.clips.append({"path": source["path"], "in": 0.0, "out": duration})
        self.refresh_timeline()
        self.statusBar().showMessage("Added clip to timeline", 3000)

    def refresh_timeline(self):
        self.timeline.setRowCount(len(self.clips))
        for i, clip in enumerate(self.clips):
            self.timeline.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.timeline.setItem(i, 1, QTableWidgetItem(Path(clip["path"]).name))
            self.timeline.setItem(i, 2, QTableWidgetItem(f'{clip["in"]:.2f}'))
            self.timeline.setItem(i, 3, QTableWidgetItem(f'{clip["out"]:.2f}'))
            self.timeline.item(i, 1).setToolTip(clip["path"])
        self.timeline.resizeColumnsToContents()
        total = sum(max(0, c["out"] - c["in"]) for c in self.clips)
        self.duration_label.setText(f"Sequence: {int(total//60):02d}:{int(total%60):02d}")

    def selected_index(self):
        rows = self.timeline.selectionModel().selectedRows()
        return rows[0].row() if rows else -1

    def load_selected_clip(self):
        i = self.selected_index()
        if i < 0 or i >= len(self.clips):
            return
        clip = self.clips[i]
        self.selected_label.setText(Path(clip["path"]).name)
        self.in_spin.blockSignals(True)
        self.out_spin.blockSignals(True)
        self.in_spin.setValue(clip["in"])
        self.out_spin.setValue(clip["out"])
        self.in_spin.blockSignals(False)
        self.out_spin.blockSignals(False)

    def update_selected_clip(self, *_):
        i = self.selected_index()
        if i < 0 or i >= len(self.clips):
            return
        clip = self.clips[i]
        clip["in"] = min(self.in_spin.value(), max(0, clip["out"] - 0.05))
        clip["out"] = max(self.out_spin.value(), clip["in"] + 0.05)
        self.refresh_timeline()
        self.timeline.selectRow(i)

    def move_clip(self, delta):
        i = self.selected_index()
        j = i + delta
        if i < 0 or j < 0 or j >= len(self.clips):
            return
        self.clips[i], self.clips[j] = self.clips[j], self.clips[i]
        self.refresh_timeline()
        self.timeline.selectRow(j)

    def remove_clip(self):
        i = self.selected_index()
        if i >= 0:
            self.clips.pop(i)
            self.refresh_timeline()
            self.selected_label.setText("Select a timeline clip")

    def clear_timeline(self):
        self.clips.clear()
        self.refresh_timeline()
        self.selected_label.setText("Select a timeline clip")

    def new_project(self):
        self.clips.clear()
        self.media.clear()
        self.media_list.clear()
        self.refresh_timeline()
        self.current_project = None
        self.setWindowTitle("THORHATE CINEPRO — New Project")

    def save_project(self):
        if not self.current_project:
            self.save_project_as()
            return
        self._write_project(self.current_project)

    def save_project_as(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save project", "MyProject.sve", "THORHATE CINEPRO Project (*.sve)")
        if path:
            if not path.lower().endswith(".sve"):
                path += ".sve"
            self.current_project = path
            self._write_project(path)

    def _write_project(self, path):
        data = {"version": 1, "media": self.media, "clips": self.clips}
        try:
            Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
            self.statusBar().showMessage(f"Project saved: {path}", 5000)
        except Exception as exc:
            QMessageBox.critical(self, "Save failed", str(exc))

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open project", "", "THORHATE CINEPRO Project (*.sve)")
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            self.media = [m for m in data.get("media", []) if Path(m["path"]).exists()]
            self.clips = [c for c in data.get("clips", []) if Path(c["path"]).exists()]
            self.media_list.clear()
            for m in self.media:
                row = QListWidgetItem(f'{Path(m["path"]).name}\n{m["duration"]:.2f}s')
                row.setToolTip(m["path"])
                self.media_list.addItem(row)
            self.current_project = path
            self.refresh_timeline()
            self.setWindowTitle(f"THORHATE CINEPRO — {Path(path).name}")
        except Exception as exc:
            QMessageBox.critical(self, "Open failed", f"Could not open project:\n{exc}")

    def export_video(self):
        if not self.clips:
            QMessageBox.information(self, "Nothing to export", "Add at least one clip to the timeline.")
            return
        if not ffmpeg_available():
            QMessageBox.critical(self, "FFmpeg required", "Install FFmpeg and add ffmpeg.exe and ffprobe.exe to PATH.")
            return
        output, _ = QFileDialog.getSaveFileName(self, "Export MP4", "Export.mp4", "MP4 Video (*.mp4)")
        if not output:
            return
        if not output.lower().endswith(".mp4"):
            output += ".mp4"
        temp_dir = Path(output).parent / (Path(output).stem + "_sve_temp")
        temp_dir.mkdir(exist_ok=True)
        progress = QProgressDialog("Rendering video…", "Cancel", 0, len(self.clips), self)
        progress.setWindowTitle("Export")
        progress.setWindowModality(Qt.WindowModal)
        rendered = []
        try:
            for idx, clip in enumerate(self.clips):
                if progress.wasCanceled():
                    raise RuntimeError("Export cancelled.")
                duration = clip["out"] - clip["in"]
                temp_file = temp_dir / f"clip_{idx:04d}.mp4"
                cmd = [
                    "ffmpeg", "-y", "-ss", str(clip["in"]), "-i", clip["path"],
                    "-t", str(duration),
                    "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", "aresample=async=1:first_pts=0",
                    "-shortest", str(temp_file)
                ]
                # Still images need a finite input duration.
                if Path(clip["path"]).suffix.lower() in IMAGE_EXTS:
                    cmd = [
                        "ffmpeg", "-y", "-loop", "1", "-t", str(duration), "-i", clip["path"],
                        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", str(temp_file)
                    ]
                result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
                if result.returncode != 0:
                    raise RuntimeError(result.stderr[-1800:])
                rendered.append(temp_file)
                progress.setValue(idx + 1)
                QApplication.processEvents()

            concat_file = temp_dir / "concat.txt"
            concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in rendered), encoding="utf-8")
            result = subprocess.run([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-c", "copy", "-movflags", "+faststart", output
            ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if result.returncode != 0:
                raise RuntimeError(result.stderr[-1800:])
            progress.setValue(len(self.clips))
            QMessageBox.information(self, "Export complete", f"Video exported successfully:\n{output}")
            self.statusBar().showMessage("Export complete", 5000)
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
        finally:
            progress.close()
            # Keep temporary files only if a failed export may need debugging.
            if Path(output).exists():
                shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    window = VideoEditor()
    window.show()
    sys.exit(app.exec())
