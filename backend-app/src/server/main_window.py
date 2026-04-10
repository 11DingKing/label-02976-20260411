# -*- coding: utf-8 -*-
"""
被控端（Server）主窗口 — 服务状态面板、连接管理、活动日志、设置。
"""

import time
import logging
from datetime import datetime

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QGroupBox, QSpinBox, QSplitter, QStatusBar,
    QAbstractItemView, QMessageBox,
)
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont, QColor

from ..common.constants import DEFAULT_PORT, DEFAULT_PASSWORD, APP_NAME
from ..common.styles import (
    GLOBAL_QSS, COLOR_PRIMARY, COLOR_SUCCESS, COLOR_ERROR,
    COLOR_TEXT_SECONDARY, COLOR_BG_SURFACE, COLOR_BORDER,
    COLOR_BG_ELEVATED, COLOR_ACCENT,
)
from .server_core import ServerCore

logger = logging.getLogger(__name__)


class ServerMainWindow(QMainWindow):
    """被控端主界面"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — 被控端")
        self.setMinimumSize(900, 620)
        self.resize(1000, 700)
        self.setStyleSheet(GLOBAL_QSS)

        self._server = ServerCore(self)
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
        main_layout.addWidget(self._build_config_group())

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_connections_group())
        splitter.addWidget(self._build_log_group())
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        main_layout.addWidget(splitter, 1)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_label = QLabel("就绪")
        self._clock_label = QLabel()
        self._status_bar.addWidget(self._status_label, 1)
        self._status_bar.addPermanentWidget(self._clock_label)

    def _build_header(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        title = QLabel(f"◆  {APP_NAME} 被控端")
        title.setProperty("class", "heading")
        title.setStyleSheet(f"font-size: 18px; color: {COLOR_PRIMARY};")

        self._status_dot = QLabel("●")
        self._status_dot.setStyleSheet(f"color: {COLOR_ERROR}; font-size: 16px;")
        self._status_text = QLabel("未启动")
        self._status_text.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY};")

        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self._status_dot)
        layout.addWidget(self._status_text)
        return layout

    def _build_config_group(self) -> QGroupBox:
        group = QGroupBox("服务配置")
        layout = QHBoxLayout(group)
        layout.setSpacing(12)

        layout.addWidget(QLabel("监听端口:"))
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1024, 65535)
        self._port_spin.setValue(DEFAULT_PORT)
        self._port_spin.setFixedWidth(100)
        layout.addWidget(self._port_spin)

        layout.addWidget(QLabel("认证密码:"))
        self._password_input = QLineEdit(DEFAULT_PASSWORD)
        self._password_input.setEchoMode(QLineEdit.Password)
        self._password_input.setFixedWidth(180)
        layout.addWidget(self._password_input)

        layout.addStretch()

        self._btn_start = QPushButton("启动服务")
        self._btn_start.setFixedWidth(120)
        layout.addWidget(self._btn_start)

        self._btn_stop = QPushButton("停止服务")
        self._btn_stop.setProperty("class", "danger")
        self._btn_stop.setFixedWidth(120)
        self._btn_stop.setEnabled(False)
        layout.addWidget(self._btn_stop)

        return group

    def _build_connections_group(self) -> QGroupBox:
        group = QGroupBox("连接管理")
        layout = QVBoxLayout(group)

        self._conn_count_label = QLabel("当前连接: 0")
        self._conn_count_label.setStyleSheet(
            f"color: {COLOR_ACCENT}; font-weight: 600;"
        )
        layout.addWidget(self._conn_count_label)

        self._conn_table = QTableWidget(0, 3)
        self._conn_table.setHorizontalHeaderLabels(["地址", "连接时间", "状态"])
        self._conn_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self._conn_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._conn_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._conn_table.setAlternatingRowColors(True)
        layout.addWidget(self._conn_table)

        return group

    def _build_log_group(self) -> QGroupBox:
        group = QGroupBox("活动日志")
        layout = QVBoxLayout(group)

        self._log_area = QTextEdit()
        self._log_area.setReadOnly(True)
        self._log_area.setFont(QFont("JetBrains Mono", 11))
        self._log_area.setStyleSheet(
            f"background-color: {COLOR_BG_ELEVATED}; "
            f"border: 1px solid {COLOR_BORDER}; border-radius: 6px;"
        )
        layout.addWidget(self._log_area)

        btn_layout = QHBoxLayout()
        btn_clear = QPushButton("清空日志")
        btn_clear.setProperty("class", "secondary")
        btn_clear.clicked.connect(self._log_area.clear)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_clear)
        layout.addLayout(btn_layout)

        return group

    def _connect_signals(self):
        self._btn_start.clicked.connect(self._on_start)
        self._btn_stop.clicked.connect(self._on_stop)

        self._server.sig_log.connect(self._append_log)
        self._server.sig_client_connected.connect(self._on_client_connected)
        self._server.sig_client_disconnected.connect(self._on_client_disconnected)
        self._server.sig_client_count.connect(self._on_client_count)
        self._server.sig_started.connect(
            lambda: self._set_running_state(True)
        )
        self._server.sig_stopped.connect(
            lambda: self._set_running_state(False)
        )

    def _start_clock(self):
        timer = QTimer(self)
        timer.timeout.connect(
            lambda: self._clock_label.setText(
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )
        timer.start(1000)

    def _on_start(self):
        port = self._port_spin.value()
        password = self._password_input.text().strip()
        if not password:
            QMessageBox.warning(self, "提示", "请设置认证密码")
            return
        self._server.configure(port, password)
        self._server.start()

    def _on_stop(self):
        self._server.stop()

    def _set_running_state(self, running: bool):
        self._btn_start.setEnabled(not running)
        self._btn_stop.setEnabled(running)
        self._port_spin.setEnabled(not running)
        self._password_input.setEnabled(not running)
        if running:
            self._status_dot.setStyleSheet(
                f"color: {COLOR_SUCCESS}; font-size: 16px;"
            )
            self._status_text.setText("运行中")
            self._status_label.setText(
                f"监听端口: {self._port_spin.value()}"
            )
        else:
            self._status_dot.setStyleSheet(
                f"color: {COLOR_ERROR}; font-size: 16px;"
            )
            self._status_text.setText("已停止")
            self._status_label.setText("就绪")

    def _append_log(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        color = COLOR_TEXT_SECONDARY
        if "失败" in text or "异常" in text or "超时" in text:
            color = COLOR_ERROR
        elif "成功" in text or "启动" in text:
            color = COLOR_SUCCESS
        elif "命令" in text or "截图" in text:
            color = COLOR_PRIMARY
        self._log_area.append(
            f'<span style="color:{color}">[{ts}]</span> {text}'
        )

    def _on_client_connected(self, addr: str):
        row = self._conn_table.rowCount()
        self._conn_table.insertRow(row)
        self._conn_table.setItem(row, 0, QTableWidgetItem(addr))
        self._conn_table.setItem(
            row, 1,
            QTableWidgetItem(datetime.now().strftime("%H:%M:%S")),
        )
        item_status = QTableWidgetItem("已连接")
        item_status.setForeground(QColor(COLOR_SUCCESS))
        self._conn_table.setItem(row, 2, item_status)

    def _on_client_disconnected(self, addr: str):
        for row in range(self._conn_table.rowCount()):
            item = self._conn_table.item(row, 0)
            if item and item.text() == addr:
                self._conn_table.removeRow(row)
                break

    def _on_client_count(self, count: int):
        self._conn_count_label.setText(f"当前连接: {count}")

    def closeEvent(self, event):
        if self._server.is_running:
            self._server.stop()
        event.accept()
