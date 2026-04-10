# -*- coding: utf-8 -*-
"""
文件管理标签页 — 远程文件浏览、上传、下载，带进度条。
"""

import os
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QProgressBar,
    QFileDialog, QAbstractItemView, QMessageBox,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from ...common.styles import (
    COLOR_PRIMARY, COLOR_SUCCESS, COLOR_ACCENT,
    COLOR_TEXT_SECONDARY, COLOR_BG_SURFACE,
)
from ...common.utils import format_size

MOCK_FILES = [
    {"name": "Documents", "is_dir": True, "size": 0, "modified": 1708900000},
    {"name": "Desktop", "is_dir": True, "size": 0, "modified": 1708890000},
    {"name": "Downloads", "is_dir": True, "size": 0, "modified": 1708880000},
    {"name": "config.yaml", "is_dir": False, "size": 2048, "modified": 1708870000},
    {"name": "startup.log", "is_dir": False, "size": 15360, "modified": 1708860000},
    {"name": "backup.tar.gz", "is_dir": False, "size": 52428800, "modified": 1708850000},
]


class FileTab(QWidget):
    """远程文件管理标签"""

    sig_request_list = Signal(str)
    sig_upload = Signal(str, str)       # local_path, remote_dir
    sig_download = Signal(str, str)     # remote_path, local_dir

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_path = os.path.expanduser("~")
        self._init_ui()
        self._load_mock_data()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QLabel("文件管理")
        header.setProperty("class", "heading")
        layout.addWidget(header)

        path_layout = QHBoxLayout()
        path_layout.setSpacing(8)

        self._btn_up = QPushButton("↑ 上级")
        self._btn_up.setProperty("class", "secondary")
        self._btn_up.setFixedWidth(80)
        self._btn_up.clicked.connect(self._go_up)
        path_layout.addWidget(self._btn_up)

        self._path_input = QLineEdit(self._current_path)
        self._path_input.returnPressed.connect(self._navigate)
        path_layout.addWidget(self._path_input, 1)

        btn_go = QPushButton("前往")
        btn_go.setFixedWidth(70)
        btn_go.clicked.connect(self._navigate)
        path_layout.addWidget(btn_go)

        btn_refresh = QPushButton("刷新")
        btn_refresh.setProperty("class", "secondary")
        btn_refresh.setFixedWidth(70)
        btn_refresh.clicked.connect(self._refresh)
        path_layout.addWidget(btn_refresh)

        layout.addLayout(path_layout)

        self._table = QTableWidget(0, 4)
        self._table.setHorizontalHeaderLabels(["名称", "大小", "修改时间", "类型"])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Fixed)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Fixed)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Fixed)
        self._table.setColumnWidth(1, 100)
        self._table.setColumnWidth(2, 150)
        self._table.setColumnWidth(3, 80)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.doubleClicked.connect(self._on_double_click)
        layout.addWidget(self._table, 1)

        self._progress = QProgressBar()
        self._progress.setVisible(False)
        layout.addWidget(self._progress)

        self._progress_label = QLabel("")
        self._progress_label.setProperty("class", "secondary")
        self._progress_label.setVisible(False)
        layout.addWidget(self._progress_label)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        btn_upload = QPushButton("上传文件")
        btn_upload.clicked.connect(self._on_upload)
        btn_layout.addWidget(btn_upload)

        btn_download = QPushButton("下载选中")
        btn_download.setProperty("class", "secondary")
        btn_download.clicked.connect(self._on_download)
        btn_layout.addWidget(btn_download)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)

    def _load_mock_data(self):
        self._populate_table(MOCK_FILES)

    def _populate_table(self, items: list):
        self._table.setRowCount(0)
        for item in items:
            row = self._table.rowCount()
            self._table.insertRow(row)

            icon = "[DIR]" if item["is_dir"] else "[FILE]"
            name_item = QTableWidgetItem(f"  {icon}  {item['name']}")
            name_item.setData(Qt.UserRole, item["name"])
            if item["is_dir"]:
                name_item.setForeground(QColor(COLOR_PRIMARY))
            self._table.setItem(row, 0, name_item)

            size_text = "--" if item["is_dir"] else format_size(item["size"])
            self._table.setItem(row, 1, QTableWidgetItem(size_text))

            if item["modified"] > 0:
                mtime = datetime.fromtimestamp(item["modified"]).strftime(
                    "%Y-%m-%d %H:%M"
                )
            else:
                mtime = "--"
            self._table.setItem(row, 2, QTableWidgetItem(mtime))

            type_text = "目录" if item["is_dir"] else "文件"
            type_item = QTableWidgetItem(type_text)
            type_item.setForeground(
                QColor(COLOR_ACCENT if item["is_dir"] else COLOR_TEXT_SECONDARY)
            )
            self._table.setItem(row, 3, type_item)

            self._table.setRowHeight(row, 32)

    def _go_up(self):
        parent = os.path.dirname(self._current_path)
        if parent and parent != self._current_path:
            self._current_path = parent
            self._path_input.setText(parent)
            self.sig_request_list.emit(parent)

    def _navigate(self):
        path = self._path_input.text().strip()
        if path:
            self._current_path = path
            self.sig_request_list.emit(path)

    def _refresh(self):
        self.sig_request_list.emit(self._current_path)

    def _on_double_click(self, index):
        row = index.row()
        name_item = self._table.item(row, 0)
        type_item = self._table.item(row, 3)
        if name_item and type_item and type_item.text() == "目录":
            dir_name = name_item.data(Qt.UserRole)
            if not dir_name:
                return
            new_path = os.path.join(self._current_path, dir_name)
            self._current_path = new_path
            self._path_input.setText(new_path)
            self.sig_request_list.emit(new_path)

    def _on_upload(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择要上传的文件")
        if path:
            self.sig_upload.emit(path, self._current_path)
            self._progress.setVisible(True)
            self._progress_label.setVisible(True)
            self._progress_label.setText(f"正在上传: {os.path.basename(path)}")

    def _on_download(self):
        row = self._table.currentRow()
        if row < 0:
            return
        type_item = self._table.item(row, 3)
        if type_item and type_item.text() == "目录":
            QMessageBox.information(self, "提示", "暂不支持下载目录，请选择文件")
            return
        name_item = self._table.item(row, 0)
        if not name_item:
            return
        filename = name_item.data(Qt.UserRole)
        if not filename:
            return
        remote_path = os.path.join(self._current_path, filename)

        local_dir = QFileDialog.getExistingDirectory(self, "选择保存目录")
        if local_dir:
            self.sig_download.emit(remote_path, local_dir)
            self._progress.setVisible(True)
            self._progress_label.setVisible(True)
            self._progress_label.setText(f"正在下载: {filename}")

    def on_file_list(self, path: str, items: list):
        self._current_path = path
        self._path_input.setText(path)
        self._populate_table(items)

    def on_progress(self, filename: str, current: int, total: int):
        if total > 0:
            percent = int(current * 100 / total)
            self._progress.setValue(percent)
            self._progress_label.setText(
                f"{filename}: {format_size(current)} / {format_size(total)}"
            )

    def on_transfer_done(self, success: bool, message: str):
        self._progress.setVisible(False)
        self._progress_label.setVisible(False)
        self._progress.setValue(0)
