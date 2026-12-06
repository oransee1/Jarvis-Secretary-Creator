import json
import os
import subprocess
import sys

from PyQt6.QtCore import QPoint, Qt, QTimer
from PyQt6.QtGui import QFont
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

BASE_DIR = r"C:\Users\user\PycharmProjects\jarvis-Female Secretary-Creator"
PYTHON_EXE = r"C:\Users\user\AppData\Local\OpenJarvis\src\.venv\Scripts\python.exe"
JARVIS_SCRIPT = os.path.join(BASE_DIR, "voice_jarvis.py")
POS_FILE = os.path.join(BASE_DIR, "jarvis_control_pos.json")
SINGLE_INSTANCE_KEY = "JarvisVoiceControlSingleInstance"


def _cleanup_stray_jarvis() -> None:
    ps_cmd = (
        "Get-CimInstance Win32_Process | "
        "Where-Object { $_.Name -like '*python*' -and $_.CommandLine -like '*voice_jarvis.py*' } | "
        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
    )
    try:
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=5,
        )
    except Exception:
        pass


class JarvisControlWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._is_on = False
        self._proc: subprocess.Popen | None = None
        self._drag_offset: QPoint | None = None
        self._ready_gen = 0

        self.setWindowTitle("자비스(Jarvis)음성 콘트롤")
        self.setFixedSize(220, 115)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._watch_timer = QTimer(self)
        self._watch_timer.setInterval(2000)
        self._watch_timer.timeout.connect(self._check_process_alive)

        self._init_ui()
        self._restore_position()
        self._apply_off_state()

    def _init_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame(self)
        self.card.setObjectName("card")
        self.card.setStyleSheet(
            """
            QFrame#card {
                background-color: #1E222A;
                border: 1px solid #323846;
                border-radius: 14px;
            }
            """
        )
        outer.addWidget(self.card)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(12, 9, 10, 11)
        card_layout.setSpacing(4)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(4)

        self.title_label = QLabel("자비스(Jarvis)음성 콘트롤", self.card)
        self.title_label.setFont(QFont("Malgun Gothic", 10, QFont.Weight.Bold))
        self.title_label.setStyleSheet("color: #F1F5F9; border: none; background: transparent;")
        top_row.addWidget(self.title_label)
        top_row.addStretch()

        self.close_btn = QPushButton("×", self.card)
        self.close_btn.setFixedSize(20, 20)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setStyleSheet(
            """
            QPushButton {
                color: #94A3B8;
                background: transparent;
                border: none;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                color: #F8FAFC;
                background-color: #334155;
            }
            """
        )
        self.close_btn.clicked.connect(self.close)
        top_row.addWidget(self.close_btn)
        card_layout.addLayout(top_row)

        self.status_label = QLabel("○ 대기 중 (OFF)", self.card)
        self.status_label.setFont(QFont("Malgun Gothic", 9))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.status_label)

        card_layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.addStretch()

        self.toggle_btn = QPushButton("전원 켜기 (OFF → ON)", self.card)
        self.toggle_btn.setFixedSize(180, 34)
        self.toggle_btn.setFont(QFont("Malgun Gothic", 9, QFont.Weight.Bold))
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.clicked.connect(self._on_toggle)
        btn_row.addWidget(self.toggle_btn)

        btn_row.addStretch()
        card_layout.addLayout(btn_row)

    def _restore_position(self) -> None:
        if not os.path.isfile(POS_FILE):
            return
        try:
            with open(POS_FILE, "r", encoding="utf-8") as f:
                pos = json.load(f)
            x, y = int(pos["x"]), int(pos["y"])
            screen = QApplication.primaryScreen()
            if screen is not None:
                geom = screen.availableGeometry()
                x = max(geom.left(), min(x, geom.right() - self.width()))
                y = max(geom.top(), min(y, geom.bottom() - self.height()))
            self.move(x, y)
        except Exception:
            pass

    def _save_position(self) -> None:
        try:
            pos = {"x": self.x(), "y": self.y()}
            with open(POS_FILE, "w", encoding="utf-8") as f:
                json.dump(pos, f, ensure_ascii=False)
        except Exception:
            pass

    def _apply_off_state(self) -> None:
        self._is_on = False
        self.status_label.setText("○ 대기 중 (OFF)")
        self.status_label.setStyleSheet(
            "color: #94A3B8; border: none; background: transparent;"
        )
        self.toggle_btn.setText("전원 켜기 (OFF → ON)")
        self.toggle_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #2563EB;
                color: #FFFFFF;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #1D4ED8;
            }
            """
        )

    def _apply_starting_state(self) -> None:
        self._is_on = True
        self.status_label.setText("◐ 준비 중...")
        self.status_label.setStyleSheet(
            "color: #FACC15; border: none; background: transparent;"
        )
        self.toggle_btn.setText("전원 끄기 (ON → OFF)")
        self.toggle_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #DC2626;
                color: #FFFFFF;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #B91C1C;
            }
            """
        )

    def _mark_listening(self, gen: int) -> None:
        if gen != self._ready_gen or not self._is_on:
            return
        if self._proc is None or self._proc.poll() is not None:
            self._stop_jarvis()
            return
        self.status_label.setText("● 청취 중 (ON)")
        self.status_label.setStyleSheet(
            "color: #22C55E; border: none; background: transparent;"
        )

    def _on_toggle(self) -> None:
        if self._is_on:
            self._stop_jarvis()
        else:
            self._start_jarvis()

    def _start_jarvis(self) -> None:
        _cleanup_stray_jarvis()
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        try:
            self._proc = subprocess.Popen(
                [PYTHON_EXE, "-u", JARVIS_SCRIPT],
                cwd=BASE_DIR,
                env=env,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except Exception:
            self._proc = None
            self._apply_off_state()
            return

        self._ready_gen += 1
        gen = self._ready_gen
        self._apply_starting_state()
        self._watch_timer.start()
        QTimer.singleShot(2500, lambda: self._mark_listening(gen))

    def _stop_jarvis(self) -> None:
        self._ready_gen += 1
        self._watch_timer.stop()
        if self._proc is not None:
            pid = self._proc.pid
            try:
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    timeout=5,
                )
            except Exception:
                pass
            self._proc = None
        _cleanup_stray_jarvis()
        self._apply_off_state()

    def _check_process_alive(self) -> None:
        if not self._is_on:
            return
        if self._proc is None or self._proc.poll() is not None:
            self._stop_jarvis()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and (
            event.buttons() & Qt.MouseButton.LeftButton
        ):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._drag_offset is not None:
            self._drag_offset = None
            self._save_position()
            event.accept()

    def closeEvent(self, event) -> None:
        self._save_position()
        if self._is_on or self._proc is not None:
            self._stop_jarvis()
        event.accept()


def main() -> None:
    app = QApplication(sys.argv)

    probe = QLocalSocket()
    probe.connectToServer(SINGLE_INSTANCE_KEY)
    if probe.waitForConnected(200):
        probe.write(b"ACTIVATE")
        probe.flush()
        probe.waitForBytesWritten(200)
        probe.disconnectFromServer()
        sys.exit(0)

    QLocalServer.removeServer(SINGLE_INSTANCE_KEY)
    server = QLocalServer()
    server.listen(SINGLE_INSTANCE_KEY)

    widget = JarvisControlWidget()

    def _activate_existing() -> None:
        conn = server.nextPendingConnection()
        if conn is not None:
            conn.close()
        widget.showNormal()
        widget.raise_()
        widget.activateWindow()

    server.newConnection.connect(_activate_existing)
    widget.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
