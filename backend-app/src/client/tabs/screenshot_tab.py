# -*- coding: utf-8 -*-
"""
屏幕截图标签页 — 请求远程截图、查看、保存到本地。
"""

import os
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFileDialog, QScrollArea,
    QCheckBox, QSpinBox,
)
from PySide6.QtCore import Qt, Signal, QTimer, QByteArray
from PySide6.QtGui import QPixmap, QImage

from ...common.styles import (
    COLOR_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_BG_ELEVATED,
    COLOR_BORDER, COLOR_SUCCESS,
)


class ScreenshotTab(QWidget):
    """远程屏幕截图标签"""

    sig_request_screenshot = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_data: bytes = b""
        self._auto_timer = QTimer(self)
        self._auto_timer.timeout.connect(self._on_capture)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        title = QLabel("屏幕截图")
        title.setProperty("class", "heading")
        header_layout.addWidget(title)
        header_layout.addStretch()

        self._status_label = QLabel("就绪")
        self._status_label.setProperty("class", "secondary")
        header_layout.addWidget(self._status_label)
        layout.addLayout(header_layout)

        ctrl_layout = QHBoxLayout()
        ctrl_layout.setSpacing(12)

        self._btn_capture = QPushButton("立即截图")
        self._btn_capture.clicked.connect(self._on_capture)
        ctrl_layout.addWidget(self._btn_capture)

        self._chk_auto = QCheckBox("自动刷新")
        self._chk_auto.toggled.connect(self._on_auto_toggle)
        ctrl_layout.addWidget(self._chk_auto)

        ctrl_layout.addWidget(QLabel("间隔(秒):"))
        self._interval_spin = QSpinBox()
        self._interval_spin.setRange(1, 60)
        self._interval_spin.setValue(5)
        self._interval_spin.setFixedWidth(70)
        ctrl_layout.addWidget(self._interval_spin)

        ctrl_layout.addStretch()

        btn_save = QPushButton("保存到本地")
        btn_save.setProperty("class", "secondary")
        btn_save.clicked.connect(self._on_save)
        ctrl_layout.addWidget(btn_save)
        layout.addLayout(ctrl_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"QScrollArea {{ background-color: {COLOR_BG_ELEVATED}; "
            f"border: 1px solid {COLOR_BORDER}; border-radius: 8px; }}"
        )

        self._image_label = QLabel("连接被控端后点击「立即截图」查看远程屏幕")
        self._image_label.setAlignment(Qt.AlignCenter)
        self._image_label.setStyleSheet(
            f"color: {COLOR_TEXT_SECONDARY}; font-size: 14px; padding: 40px;"
        )
        scroll.setWidget(self._image_label)
        layout.addWidget(scroll, 1)

        self._info_label = QLabel("")
        self._info_label.setProperty("class", "secondary")
        layout.addWidget(self._info_label)

    def _on_capture(self):
        self._status_label.setText("正在请求截图...")
        self._status_label.setStyleSheet(f"color: {COLOR_PRIMARY};")
        self.sig_request_screenshot.emit()

    def _on_auto_toggle(self, checked: bool):
        if checked:
            interval_ms = self._interval_spin.value() * 1000
            self._auto_timer.start(interval_ms)
            self._on_capture()
        else:
            self._auto_timer.stop()

    def _on_save(self):
        if not self._current_data:
            return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"screenshot_{ts}.png"
        path, _ = QFileDialog.getSaveFileName(
            self, "保存截图", default_name, "PNG 图片 (*.png)"
        )
        if path:
            with open(path, "wb") as f:
                f.write(self._current_data)

    def on_screenshot(self, data: bytes):
        """接收到截图数据"""
        self._current_data = data
        qimg = QImage.fromData(QByteArray(data), "PNG")
        if qimg.isNull():
            self._status_label.setText("截图解析失败")
            return
        pixmap = QPixmap.fromImage(qimg)
        scaled = pixmap.scaled(
            self._image_label.width() - 20,
            self._image_label.height() - 20,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self._image_label.setPixmap(scaled)
        self._image_label.setAlignment(Qt.AlignCenter)

        size_kb = len(data) / 1024
        ts = datetime.now().strftime("%H:%M:%S")
        self._status_label.setText("截图成功")
        self._status_label.setStyleSheet(f"color: {COLOR_SUCCESS};")
        self._info_label.setText(
            f"分辨率: {pixmap.width()}×{pixmap.height()}  |  "
            f"大小: {size_kb:.1f} KB  |  时间: {ts}"
        )
