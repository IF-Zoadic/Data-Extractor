"""
Default :) Media Extractor Hacker
Dark Theme Version (Simple, Clean, Modern)
"""

import sys
import os
import shutil
from pathlib import Path
from PyQt5 import QtCore, QtGui, QtWidgets

# --- File type sets ---
IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.tiff', '.tif'}
VIDEO_EXTS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.webm', '.mpeg', '.mpg'}


def ensure_unique_dst(dst_path: Path) -> Path:
    """Ensure unique destination file name."""
    if not dst_path.exists():
        return dst_path
    stem, suffix = dst_path.stem, dst_path.suffix
    parent = dst_path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


class Worker(QtCore.QThread):
    progress_changed = QtCore.pyqtSignal(int)
    status_changed = QtCore.pyqtSignal(str)
    finished_signal = QtCore.pyqtSignal(int, int)

    def __init__(self, src_folder: str, images_out: str, videos_out: str, move_files: bool = True):
        super().__init__()
        self.src_folder = Path(src_folder)
        self.images_out = Path(images_out)
        self.videos_out = Path(videos_out)
        self.move_files = move_files
        self._is_running = True

    def run(self):
        try:
            self.images_out.mkdir(parents=True, exist_ok=True)
            self.videos_out.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            self.status_changed.emit(f"Failed to create output folders: {e}")
            self.finished_signal.emit(0, 0)
            return

        all_files = []
        for root, _, files in os.walk(self.src_folder):
            if Path(root) in [self.images_out, self.videos_out]:
                continue
            for f in files:
                all_files.append(Path(root) / f)

        total = len(all_files)
        if total == 0:
            self.status_changed.emit("No files found in the folder.")
            self.finished_signal.emit(0, 0)
            return

        processed, img_count, vid_count = 0, 0, 0

        for p in all_files:
            if not self._is_running:
                self.status_changed.emit("Cancelled")
                break
            try:
                ext = p.suffix.lower()
                if ext in IMAGE_EXTS:
                    dst = ensure_unique_dst(self.images_out / p.name)
                    (shutil.move if self.move_files else shutil.copy2)(str(p), str(dst))
                    img_count += 1
                    self.status_changed.emit(f"Image: {p.name}")
                elif ext in VIDEO_EXTS:
                    dst = ensure_unique_dst(self.videos_out / p.name)
                    (shutil.move if self.move_files else shutil.copy2)(str(p), str(dst))
                    vid_count += 1
                    self.status_changed.emit(f"Video: {p.name}")
            except Exception as e:
                self.status_changed.emit(f"Error {p.name}: {e}")

            processed += 1
            self.progress_changed.emit(int(processed / total * 100))
            QtCore.QThread.msleep(5)

        self.finished_signal.emit(img_count, vid_count)

    def stop(self):
        self._is_running = False


class FancyButton(QtWidgets.QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.setMinimumHeight(40)
        self.setStyleSheet("""
            QPushButton {
                background-color: #1e90ff;
                color: white;
                border-radius: 6px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #63b3ff;
            }
            QPushButton:pressed {
                background-color: #0d6efd;
            }
        """)


class MainWindow(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Default :) Media Extractor Hacker")
        self.resize(720, 420)
        self.worker = None
        self.setup_ui()

    def setup_ui(self):
        layout = QtWidgets.QVBoxLayout(self)

        # Title
        title = QtWidgets.QLabel("📂 Default :) Media Extractor Hacker")
        title.setAlignment(QtCore.Qt.AlignCenter)
        title.setStyleSheet("font-size:18px; font-weight:bold; color:#ffffff;")
        layout.addWidget(title)

        # Form layout
        form = QtWidgets.QGridLayout()

        self.src_input = QtWidgets.QLineEdit()
        self.src_input.setPlaceholderText("Select source folder...")
        browse_btn = FancyButton("Browse")
        browse_btn.clicked.connect(self.browse_folder)

        form.addWidget(QtWidgets.QLabel("Source Folder:"), 0, 0)
        form.addWidget(self.src_input, 0, 1)
        form.addWidget(browse_btn, 0, 2)

        self.move_checkbox = QtWidgets.QCheckBox("Move files (default). Uncheck = Copy files.")
        self.move_checkbox.setChecked(True)
        form.addWidget(self.move_checkbox, 1, 1, 1, 2)

        layout.addLayout(form)

        # Buttons row
        btn_row = QtWidgets.QHBoxLayout()
        self.start_btn = FancyButton("▶ Start")
        self.start_btn.clicked.connect(self.start_process)
        btn_row.addWidget(self.start_btn)

        self.cancel_btn = FancyButton("✖ Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_process)
        btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)

        # Progress
        self.progress = QtWidgets.QProgressBar()
        layout.addWidget(self.progress)

        # Status
        self.status = QtWidgets.QLabel("Ready")
        self.status.setStyleSheet("color:#bbbbbb;")
        layout.addWidget(self.status)

    def browse_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Source Folder")
        if folder:
            self.src_input.setText(folder)

    def start_process(self):
        src = self.src_input.text().strip()
        if not src or not os.path.isdir(src):
            QtWidgets.QMessageBox.warning(self, "Invalid", "Please select a valid folder.")
            return

        images_out, videos_out = os.path.join(src, "Images"), os.path.join(src, "Videos")
        move_files = self.move_checkbox.isChecked()

        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress.setValue(0)
        self.status.setText("Starting...")

        self.worker = Worker(src, images_out, videos_out, move_files=move_files)
        self.worker.progress_changed.connect(self.progress.setValue)
        self.worker.status_changed.connect(self.status.setText)
        self.worker.finished_signal.connect(self.on_finished)
        self.worker.start()

    def cancel_process(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.cancel_btn.setEnabled(False)

    def on_finished(self, img_count, vid_count):
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.status.setText(f"Done — Images: {img_count}, Videos: {vid_count}")
        QtWidgets.QMessageBox.information(
            self,
            "Finished",
            f"Finished extracting.\nImages: {img_count}\nVideos: {vid_count}"
        )


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)

    # Simple Dark Style
    app.setStyleSheet("""
        QWidget {
            background-color: #2b2b2b;
            color: #f0f0f0;
            font-family: "Segoe UI", sans-serif;
            font-size: 11pt;
        }
        QLineEdit, QCheckBox {
            background-color: #3c3c3c;
            border: 1px solid #555;
            border-radius: 6px;
            padding: 6px;
        }
        QProgressBar {
            background-color: #3c3c3c;
            border: 1px solid #555;
            border-radius: 6px;
            text-align: center;
        }
        QProgressBar::chunk {
            background-color: #1e90ff;
            border-radius: 6px;
        }
        QGroupBox {
            border: 1px solid #555;
            border-radius: 6px;
            margin-top: 10px;
            padding: 6px;
        }
    """)

    w = MainWindow()
    w.show()
    sys.exit(app.exec_())
