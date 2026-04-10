# -*- coding: utf-8 -*-
"""
即时通信标签页 — 双向文字聊天面板。
"""

from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit,
)
from PySide6.QtCore import Signal
from PySide6.QtGui import QFont, QTextCursor

from ...common.styles import (
    COLOR_PRIMARY, COLOR_SUCCESS, COLOR_ACCENT,
    COLOR_TEXT_SECONDARY, COLOR_BG_ELEVATED, COLOR_BORDER,
)

MOCK_MESSAGES = [
    {"from": "system", "text": "欢迎使用 RemoteForge 即时通信"},
    {"from": "system", "text": "连接被控端后即可开始聊天"},
    {"from": "system", "text": "消息传输已加密，请放心使用"},
]


class ChatTab(QWidget):
    """即时通信标签"""

    sig_send_chat = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self._load_mock_data()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QLabel("即时通信")
        header.setProperty("class", "heading")
        layout.addWidget(header)

        hint = QLabel("与被控端进行双向文字通信")
        hint.setProperty("class", "secondary")
        layout.addWidget(hint)

        self._chat_area = QTextEdit()
        self._chat_area.setReadOnly(True)
        self._chat_area.setFont(QFont("JetBrains Mono", 12))
        self._chat_area.setStyleSheet(
            f"background-color: {COLOR_BG_ELEVATED}; "
            f"border: 1px solid {COLOR_BORDER}; border-radius: 8px; "
            f"padding: 12px;"
        )
        layout.addWidget(self._chat_area, 1)

        input_layout = QHBoxLayout()
        input_layout.setSpacing(8)

        self._input = QLineEdit()
        self._input.setPlaceholderText("输入消息...")
        self._input.returnPressed.connect(self._on_send)
        input_layout.addWidget(self._input, 1)

        self._btn_send = QPushButton("发送")
        self._btn_send.setFixedWidth(80)
        self._btn_send.clicked.connect(self._on_send)
        input_layout.addWidget(self._btn_send)
        layout.addLayout(input_layout)

    def _load_mock_data(self):
        for msg in MOCK_MESSAGES:
            self._append_system(msg["text"])

    def _on_send(self):
        text = self._input.text().strip()
        if not text:
            return
        self._append_local(text)
        self.sig_send_chat.emit(text)
        self._input.clear()

    def _append_local(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self._chat_area.append(
            f'<div style="text-align: right; margin: 4px 0;">'
            f'<span style="color: {COLOR_TEXT_SECONDARY}; font-size: 11px;">{ts}</span><br/>'
            f'<span style="background-color: {COLOR_PRIMARY}; color: white; '
            f'padding: 4px 10px; border-radius: 10px; font-size: 13px;">{text}</span>'
            f'</div>'
        )
        self._scroll_to_bottom()

    def _append_remote(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self._chat_area.append(
            f'<div style="text-align: left; margin: 4px 0;">'
            f'<span style="color: {COLOR_TEXT_SECONDARY}; font-size: 11px;">[被控端] {ts}</span><br/>'
            f'<span style="background-color: #21262D; color: #C9D1D9; '
            f'padding: 4px 10px; border-radius: 10px; font-size: 13px;">{text}</span>'
            f'</div>'
        )
        self._scroll_to_bottom()

    def _append_system(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self._chat_area.append(
            f'<div style="text-align: center; margin: 8px 0;">'
            f'<span style="color: {COLOR_ACCENT}; font-size: 11px;">'
            f'[{ts}] {text}</span></div>'
        )

    def _scroll_to_bottom(self):
        cursor = self._chat_area.textCursor()
        cursor.movePosition(QTextCursor.End)
        self._chat_area.setTextCursor(cursor)

    def on_chat_received(self, text: str):
        self._append_remote(text)
