import ctypes
import io
import json
import os
import subprocess
import sys
import threading

from PyQt6.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

IS_FROZEN = getattr(sys, "frozen", False)
BASE_DIR = (
    os.path.dirname(sys.executable)
    if IS_FROZEN
    else r"C:\Users\user\PycharmProjects\jarvis-Female Secretary-Creator"
)
PYTHON_EXE = r"C:\Users\user\AppData\Local\OpenJarvis\src\.venv\Scripts\python.exe"
JARVIS_SCRIPT = os.path.join(BASE_DIR, "voice_jarvis.py")
VOICE_EXE = os.path.join(BASE_DIR, "voice_jarvis.exe")
POS_FILE = os.path.join(BASE_DIR, "jarvis_control_pos.json")
SINGLE_INSTANCE_KEY = "JarvisVoiceControlSingleInstance"


def _resolve_icon_path() -> str | None:
    candidates = [
        os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "imsges", "icon.ico"),
        os.path.join(BASE_DIR, "imsges", "icon.ico"),
        os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "imsges", "icon.png"),
        os.path.join(BASE_DIR, "imsges", "icon.png"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _cleanup_stray_jarvis() -> None:
    ps_cmd = (
        "Get-CimInstance Win32_Process | "
        "Where-Object { $_.Name -eq 'voice_jarvis.exe' -or ($_.Name -like '*python*' -and $_.CommandLine -like '*voice_jarvis.py*') } | "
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


class JarvisLogWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("자비스(Jarvis) 실시간 로그")
        self.resize(740, 380)
        icon_path = _resolve_icon_path()
        if icon_path:
            self.setWindowIcon(QIcon(icon_path))
        self.setStyleSheet("background-color: #111827; color: #E2E8F0;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        self.log_view = QPlainTextEdit(self)
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(1000)
        self.log_view.setFont(QFont("Malgun Gothic", 9))
        self.log_view.setStyleSheet(
            """
            QPlainTextEdit {
                background-color: #0F172A;
                color: #E2E8F0;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 6px;
                font-family: "Consolas", "Malgun Gothic", "맑은 고딕", monospace;
            }
            """
        )
        layout.addWidget(self.log_view)

    def append_line(self, line: str) -> None:
        bar = self.log_view.verticalScrollBar()
        at_bottom = True
        saved_value = 0
        if bar is not None:
            saved_value = bar.value()
            at_bottom = (bar.maximum() <= 0) or (saved_value >= bar.maximum() - 4)
        self.log_view.appendPlainText(line)
        if bar is not None:
            if at_bottom:
                bar.setValue(bar.maximum())
            else:
                bar.setValue(saved_value)

    def show_near_screen_center(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is not None:
            geom = screen.availableGeometry()
            x = geom.left() + max(20, (geom.width() - self.width()) // 2)
            y = geom.top() + max(20, (geom.height() - self.height()) // 2)
            self.move(x, y)
        self.showNormal()
        self.raise_()
        self.activateWindow()


class JarvisControlWidget(QWidget):
    log_received = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self._is_on = False
        self._proc: subprocess.Popen | None = None
        self._drag_offset: QPoint | None = None
        self._ready_gen = 0
        self._log_window = JarvisLogWindow()
        self.log_received.connect(self._log_window.append_line)

        self.setWindowTitle("자비스(Jarvis)음성 콘트롤")
        icon_path = _resolve_icon_path()
        if icon_path:
            self.setWindowIcon(QIcon(icon_path))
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

    def _read_proc_output(self, proc: subprocess.Popen) -> None:
        if proc.stdout is None:
            return
        try:
            reader = io.TextIOWrapper(
                proc.stdout, encoding="utf-8", errors="replace", line_buffering=True
            )
            for raw_line in reader:
                line = raw_line.rstrip("\r\n")
                if line:
                    self.log_received.emit(line)
        except Exception:
            pass

    def _start_jarvis(self) -> None:
        _cleanup_stray_jarvis()
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        launch_cmd = (
            [VOICE_EXE]
            if (IS_FROZEN and os.path.isfile(VOICE_EXE))
            else [PYTHON_EXE, "-u", JARVIS_SCRIPT]
        )
        self._log_window.log_view.clear()
        self._log_window.append_line("[시스템] 자비스 음성 비서를 시작합니다...")
        self._log_window.show_near_screen_center()
        try:
            self._proc = subprocess.Popen(
                launch_cmd,
                cwd=BASE_DIR,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=0,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            threading.Thread(
                target=self._read_proc_output, args=(self._proc,), daemon=True
            ).start()
        except Exception as e:
            self._log_window.append_line(f"[오류] 실행 실패: {e}")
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
        self._log_window.hide()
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
        self._log_window.close()
        event.accept()


def main() -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "Jarvis.VoiceControl.App"
        )
    except Exception:
        pass
    app = QApplication(sys.argv)
    icon_path = _resolve_icon_path()
    if icon_path:
        app.setWindowIcon(QIcon(icon_path))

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
    if "--on" in sys.argv[1:]:
        QTimer.singleShot(150, widget._start_jarvis)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
