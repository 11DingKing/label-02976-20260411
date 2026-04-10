# -*- coding: utf-8 -*-
"""
命令执行标签页 — 远程终端模拟器，支持命令输入和输出显示。
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QTextCursor

from ...common.styles import (
    COLOR_PRIMARY, COLOR_SUCCESS, COLOR_ERROR,
    COLOR_TEXT_SECONDARY, COLOR_BG_ELEVATED, COLOR_BORDER,
    COLOR_BG_BASE, FONT_MONO,
)

MOCK_COMMANDS = [
    {"cmd": "whoami", "output": "remoteforge-user", "code": 0},
    {"cmd": "hostname", "output": "WORKSTATION-01", "code": 0},
    {"cmd": "python --version", "output": "Python 3.12.2", "code": 0},
]


class CommandTab(QWidget):
    """远程命令执行标签"""

    sig_send_command = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history = []
        self._history_idx = -1
        self._init_ui()
        self._load_mock_data()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QLabel("远程命令执行")
        header.setProperty("class", "heading")
        layout.addWidget(header)

        hint = QLabel("在下方输入框中输入命令，按 Enter 或点击发送按钮执行")
        hint.setProperty("class", "secondary")
        layout.addWidget(hint)

        self._output = QTextEdit()
        self._output.setReadOnly(True)
        self._output.setFont(QFont("JetBrains Mono", 12))
        self._output.setStyleSheet(
            f"background-color: {COLOR_BG_ELEVATED}; "
            f"border: 1px solid {COLOR_BORDER}; border-radius: 8px; "
            f"padding: 12px; color: #C9D1D9;"
        )
        self._output.setPlaceholderText("命令输出将显示在此处...")
        layout.addWidget(self._output, 1)

        input_layout = QHBoxLayout()
        input_layout.setSpacing(8)

        prompt_label = QLabel("$")
        prompt_label.setStyleSheet(
            f"color: {COLOR_SUCCESS}; font-size: 16px; "
            f"font-weight: bold; font-family: {FONT_MONO};"
        )
        input_layout.addWidget(prompt_label)

        self._input = QLineEdit()
        self._input.setPlaceholderText("输入命令...")
        self._input.setFont(QFont("JetBrains Mono", 13))
        self._input.returnPressed.connect(self._on_send)
        input_layout.addWidget(self._input, 1)

        self._btn_send = QPushButton("发送")
        self._btn_send.setFixedWidth(80)
        self._btn_send.clicked.connect(self._on_send)
        input_layout.addWidget(self._btn_send)

        btn_clear = QPushButton("清屏")
        btn_clear.setProperty("class", "secondary")
        btn_clear.setFixedWidth(80)
        btn_clear.clicked.connect(self._output.clear)
        input_layout.addWidget(btn_clear)

        layout.addLayout(input_layout)

    def _load_mock_data(self):
        for item in MOCK_COMMANDS:
            self._append_command(item["cmd"])
            self._append_output(item["output"], item["code"])

    def _on_send(self):
        cmd = self._input.text().strip()
        if not cmd:
            return
        self._history.append(cmd)
        self._history_idx = len(self._history)
        self._append_command(cmd)
        self.sig_send_command.emit(cmd)
        self._input.clear()

    def _append_command(self, cmd: str):
        self._output.append(
            f'<span style="color:{COLOR_SUCCESS}; font-weight:bold;">$ </span>'
            f'<span style="color:{COLOR_PRIMARY};">{cmd}</span>'
        )

    def _append_output(self, output: str, return_code: int = 0):
        color = "#C9D1D9" if return_code == 0 else COLOR_ERROR
        lines = output.rstrip("\n")
        self._output.append(
            f'<pre style="color:{color}; margin:0; white-space:pre-wrap;">{lines}</pre>'
        )
        self._output.append("")
        cursor = self._output.textCursor()
        cursor.movePosition(QTextCursor.End)
        self._output.setTextCursor(cursor)

    def on_result(self, output: str, return_code: int, command: str):
        self._append_output(output, return_code)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Up and self._history:
            self._history_idx = max(0, self._history_idx - 1)
            self._input.setText(self._history[self._history_idx])
        elif event.key() == Qt.Key_Down and self._history:
            self._history_idx = min(
                len(self._history), self._history_idx + 1
            )
            if self._history_idx < len(self._history):
                self._input.setText(self._history[self._history_idx])
            else:
                self._input.clear()
        else:
            super().keyPressEvent(event)
