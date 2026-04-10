# -*- coding: utf-8 -*-
"""
控制端（Client）主窗口 — 连接栏 + 六功能标签页 + 状态栏 + Toast 通知。
"""

import logging
from datetime import datetime

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTabWidget,
    QStatusBar, QSpinBox, QMessageBox,
)
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect
from PySide6.QtGui import QFont

from ..common.constants import DEFAULT_PORT, DEFAULT_PASSWORD, APP_NAME
from ..common.styles import (
    GLOBAL_QSS, COLOR_PRIMARY, COLOR_SUCCESS, COLOR_ERROR,
    COLOR_TEXT_SECONDARY, COLOR_BG_SURFACE, COLOR_BORDER,
    COLOR_BG_ELEVATED, COLOR_ACCENT, COLOR_WARNING,
)
from .client_core import ClientCore
from .tabs import (
    CommandTab, FileTab, ScreenshotTab,
    SysInfoTab, ProcessTab, ChatTab,
)

logger = logging.getLogger(__name__)


class ToastWidget(QLabel):
    """浮动通知组件"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(36)
        self.setStyleSheet(
            f"background-color: {COLOR_BG_ELEVATED}; "
            f"color: {COLOR_SUCCESS}; border: 1px solid {COLOR_BORDER}; "
            f"border-radius: 6px; padding: 0 16px; font-size: 13px;"
        )
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)

    def show_message(self, text: str, msg_type: str = "info", duration: int = 3000):
        color_map = {
            "success": COLOR_SUCCESS,
            "error": COLOR_ERROR,
            "warning": COLOR_WARNING,
            "info": COLOR_PRIMARY,
        }
        color = color_map.get(msg_type, COLOR_PRIMARY)
        self.setStyleSheet(
            f"background-color: {COLOR_BG_ELEVATED}; "
            f"color: {color}; border: 1px solid {color}; "
            f"border-radius: 6px; padding: 0 16px; font-size: 13px; "
            f"font-weight: 500;"
        )
        self.setText(text)
        self.adjustSize()
        if self.parent():
            pw = self.parent().width()
            self.setGeometry(
                (pw - self.width()) // 2, 8,
                self.width() + 32, 36,
            )
        self.show()
        self._timer.start(duration)

    def _fade_out(self):
        self.hide()


class ClientMainWindow(QMainWindow):
    """控制端主界面"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — 控制端")
        self.setMinimumSize(1024, 680)
        self.resize(1120, 760)
        self.setStyleSheet(GLOBAL_QSS)

        self._client = ClientCore(self)
        self._init_ui()
        self._connect_signals()
        self._start_clock()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(16, 16, 16, 8)
        main_layout.setSpacing(12)

        main_layout.addLayout(self._build_header())
        main_layout.addLayout(self._build_connection_bar())
        main_layout.addWidget(self._build_tabs(), 1)

        self._toast = ToastWidget(central)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_label = QLabel("未连接")
        self._clock_label = QLabel()
        self._status_bar.addWidget(self._status_label, 1)
        self._status_bar.addPermanentWidget(self._clock_label)

    def _build_header(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        title = QLabel(f"◆  {APP_NAME} 控制端")
        title.setStyleSheet(
            f"font-size: 18px; font-weight: 700; color: {COLOR_PRIMARY};"
        )

        self._conn_dot = QLabel("●")
        self._conn_dot.setStyleSheet(f"color: {COLOR_ERROR}; font-size: 16px;")
        self._conn_text = QLabel("未连接")
        self._conn_text.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY};")

        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self._conn_dot)
        layout.addWidget(self._conn_text)
        return layout

    def _build_connection_bar(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(8)

        bar_container = QWidget()
        bar_container.setStyleSheet(
            f"background-color: {COLOR_BG_SURFACE}; "
            f"border: 1px solid {COLOR_BORDER}; border-radius: 8px;"
        )
        bar_layout = QHBoxLayout(bar_container)
        bar_layout.setContentsMargins(12, 8, 12, 8)
        bar_layout.setSpacing(10)

        bar_layout.addWidget(QLabel("目标地址:"))
        self._host_input = QLineEdit("127.0.0.1")
        self._host_input.setFixedWidth(160)
        bar_layout.addWidget(self._host_input)

        bar_layout.addWidget(QLabel("端口:"))
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1024, 65535)
        self._port_spin.setValue(DEFAULT_PORT)
        self._port_spin.setFixedWidth(90)
        bar_layout.addWidget(self._port_spin)

        bar_layout.addWidget(QLabel("密码:"))
        self._pass_input = QLineEdit(DEFAULT_PASSWORD)
        self._pass_input.setEchoMode(QLineEdit.Password)
        self._pass_input.setFixedWidth(140)
        bar_layout.addWidget(self._pass_input)

        bar_layout.addStretch()

        self._btn_connect = QPushButton("连接")
        self._btn_connect.setFixedWidth(100)
        bar_layout.addWidget(self._btn_connect)

        self._btn_disconnect = QPushButton("断开")
        self._btn_disconnect.setProperty("class", "danger")
        self._btn_disconnect.setFixedWidth(100)
        self._btn_disconnect.setEnabled(False)
        bar_layout.addWidget(self._btn_disconnect)

        layout.addWidget(bar_container)
        return layout

    def _build_tabs(self) -> QTabWidget:
        self._tabs = QTabWidget()

        self._cmd_tab = CommandTab()
        self._file_tab = FileTab()
        self._screenshot_tab = ScreenshotTab()
        self._sysinfo_tab = SysInfoTab()
        self._process_tab = ProcessTab()
        self._chat_tab = ChatTab()

        self._tabs.addTab(self._cmd_tab, "  命令执行  ")
        self._tabs.addTab(self._file_tab, "  文件管理  ")
        self._tabs.addTab(self._screenshot_tab, "  屏幕截图  ")
        self._tabs.addTab(self._sysinfo_tab, "  系统信息  ")
        self._tabs.addTab(self._process_tab, "  进程管理  ")
        self._tabs.addTab(self._chat_tab, "  即时通信  ")

        return self._tabs

    def _connect_signals(self):
        self._btn_connect.clicked.connect(self._on_connect)
        self._btn_disconnect.clicked.connect(self._on_disconnect)

        self._client.sig_connected.connect(self._on_connected)
        self._client.sig_disconnected.connect(self._on_disconnected)
        self._client.sig_auth_result.connect(self._on_auth_result)
        self._client.sig_error.connect(self._on_error)

        self._client.sig_cmd_result.connect(self._cmd_tab.on_result)
        self._client.sig_file_list.connect(self._file_tab.on_file_list)
        self._client.sig_file_progress.connect(self._file_tab.on_progress)
        self._client.sig_file_download_end.connect(self._file_tab.on_transfer_done)
        self._client.sig_file_upload_end.connect(self._file_tab.on_transfer_done)
        self._client.sig_screenshot.connect(self._screenshot_tab.on_screenshot)
        self._client.sig_sysinfo.connect(self._sysinfo_tab.on_sysinfo)
        self._client.sig_process_list.connect(self._process_tab.on_process_list)
        self._client.sig_process_kill_result.connect(self._process_tab.on_kill_result)
        self._client.sig_chat_received.connect(self._chat_tab.on_chat_received)

        self._cmd_tab.sig_send_command.connect(self._client.send_command)
        self._file_tab.sig_request_list.connect(self._client.request_file_list)
        self._file_tab.sig_upload.connect(self._client.upload_file)
        self._file_tab.sig_download.connect(self._client.request_download)
        self._screenshot_tab.sig_request_screenshot.connect(
            self._client.request_screenshot
        )
        self._sysinfo_tab.sig_request_sysinfo.connect(
            self._client.request_sysinfo
        )
        self._process_tab.sig_request_list.connect(
            self._client.request_process_list
        )
        self._process_tab.sig_kill_process.connect(self._client.kill_process)
        self._chat_tab.sig_send_chat.connect(self._client.send_chat)

    def _start_clock(self):
        timer = QTimer(self)
        timer.timeout.connect(
            lambda: self._clock_label.setText(
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )
        timer.start(1000)

    def _on_connect(self):
        host = self._host_input.text().strip()
        port = self._port_spin.value()
        password = self._pass_input.text().strip()
        if not host:
            self._toast.show_message("请输入目标地址", "warning")
            return
        if not password:
            self._toast.show_message("请输入认证密码", "warning")
            return
        self._btn_connect.setEnabled(False)
        self._btn_connect.setText("连接中...")
        self._client.connect_to(host, port, password)

    def _on_disconnect(self):
        self._client.disconnect()

    def _on_connected(self):
        self._toast.show_message("已建立 TCP 连接，等待认证...", "info")

    def _on_auth_result(self, success: bool, message: str):
        if success:
            self._set_connected_state(True)
            self._toast.show_message("认证成功，已连接", "success")
            self._status_label.setText(
                f"已连接: {self._host_input.text()}:{self._port_spin.value()}"
            )
        else:
            self._set_connected_state(False)
            self._toast.show_message(f"认证失败: {message}", "error")

    def _on_disconnected(self, reason: str):
        self._set_connected_state(False)
        self._toast.show_message(f"已断开: {reason}", "warning")
        self._status_label.setText("未连接")

    def _on_error(self, text: str):
        self._set_connected_state(False)
        self._toast.show_message(text, "error")

    def _set_connected_state(self, connected: bool):
        self._btn_connect.setEnabled(not connected)
        self._btn_connect.setText("连接" if not connected else "已连接")
        self._btn_disconnect.setEnabled(connected)
        self._host_input.setEnabled(not connected)
        self._port_spin.setEnabled(not connected)
        self._pass_input.setEnabled(not connected)

        if connected:
            self._conn_dot.setStyleSheet(f"color: {COLOR_SUCCESS}; font-size: 16px;")
            self._conn_text.setText("已连接")
        else:
            self._conn_dot.setStyleSheet(f"color: {COLOR_ERROR}; font-size: 16px;")
            self._conn_text.setText("未连接")

    def closeEvent(self, event):
        if self._client.is_connected:
            self._client.disconnect()
        event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_toast") and self._toast.isVisible():
            pw = self.centralWidget().width()
            self._toast.setGeometry(
                (pw - self._toast.width()) // 2, 8,
                self._toast.width(), 36,
            )
