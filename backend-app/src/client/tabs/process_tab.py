# -*- coding: utf-8 -*-
"""
进程管理标签页 — 远程进程列表、搜索过滤、终止进程。
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

from ...common.styles import (
    COLOR_PRIMARY, COLOR_SUCCESS, COLOR_ERROR,
    COLOR_TEXT_SECONDARY, COLOR_WARNING,
)

MOCK_PROCESSES = [
    {"pid": 1, "name": "systemd", "cpu_percent": 0.1, "memory_mb": 12.3, "status": "running", "username": "root"},
    {"pid": 1024, "name": "python3", "cpu_percent": 15.2, "memory_mb": 128.5, "status": "running", "username": "user"},
    {"pid": 2048, "name": "chrome", "cpu_percent": 8.7, "memory_mb": 512.0, "status": "running", "username": "user"},
    {"pid": 3072, "name": "code", "cpu_percent": 5.3, "memory_mb": 340.2, "status": "running", "username": "user"},
    {"pid": 4096, "name": "node", "cpu_percent": 3.1, "memory_mb": 95.8, "status": "running", "username": "user"},
    {"pid": 5120, "name": "nginx", "cpu_percent": 0.2, "memory_mb": 8.4, "status": "sleeping", "username": "www-data"},
    {"pid": 6144, "name": "postgres", "cpu_percent": 1.5, "memory_mb": 64.0, "status": "running", "username": "postgres"},
    {"pid": 7168, "name": "sshd", "cpu_percent": 0.0, "memory_mb": 5.6, "status": "sleeping", "username": "root"},
]


class ProcessTab(QWidget):
    """远程进程管理标签"""

    sig_request_list = Signal()
    sig_kill_process = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_processes = []
        self._init_ui()
        self._load_mock_data()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        title = QLabel("进程管理")
        title.setProperty("class", "heading")
        header_layout.addWidget(title)
        header_layout.addStretch()

        self._count_label = QLabel("共 0 个进程")
        self._count_label.setProperty("class", "secondary")
        header_layout.addWidget(self._count_label)
        layout.addLayout(header_layout)

        ctrl_layout = QHBoxLayout()
        ctrl_layout.setSpacing(8)

        self._search = QLineEdit()
        self._search.setPlaceholderText("搜索进程名称...")
        self._search.textChanged.connect(self._filter)
        ctrl_layout.addWidget(self._search, 1)

        btn_refresh = QPushButton("刷新")
        btn_refresh.clicked.connect(self._on_refresh)
        ctrl_layout.addWidget(btn_refresh)

        self._btn_kill = QPushButton("终止进程")
        self._btn_kill.setProperty("class", "danger")
        self._btn_kill.clicked.connect(self._on_kill)
        ctrl_layout.addWidget(self._btn_kill)
        layout.addLayout(ctrl_layout)

        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels(
            ["PID", "名称", "CPU %", "内存 (MB)", "状态", "用户"]
        )
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        for col in (0, 2, 3, 4, 5):
            self._table.horizontalHeader().setSectionResizeMode(col, QHeaderView.Fixed)
        self._table.setColumnWidth(0, 70)
        self._table.setColumnWidth(2, 80)
        self._table.setColumnWidth(3, 100)
        self._table.setColumnWidth(4, 80)
        self._table.setColumnWidth(5, 100)
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.setSortingEnabled(True)
        layout.addWidget(self._table, 1)

    def _load_mock_data(self):
        self.on_process_list(MOCK_PROCESSES)

    def _populate_table(self, procs: list):
        self._table.setSortingEnabled(False)
        self._table.setRowCount(0)
        for proc in procs:
            row = self._table.rowCount()
            self._table.insertRow(row)

            pid_item = QTableWidgetItem()
            pid_item.setData(Qt.DisplayRole, proc["pid"])
            self._table.setItem(row, 0, pid_item)

            self._table.setItem(row, 1, QTableWidgetItem(proc["name"]))

            cpu_item = QTableWidgetItem()
            cpu_item.setData(Qt.DisplayRole, proc["cpu_percent"])
            cpu_val = proc["cpu_percent"]
            if cpu_val > 50:
                cpu_item.setForeground(QColor(COLOR_ERROR))
            elif cpu_val > 20:
                cpu_item.setForeground(QColor(COLOR_WARNING))
            self._table.setItem(row, 2, cpu_item)

            mem_item = QTableWidgetItem()
            mem_item.setData(Qt.DisplayRole, proc["memory_mb"])
            self._table.setItem(row, 3, mem_item)

            status_item = QTableWidgetItem(proc["status"])
            status_color = COLOR_SUCCESS if proc["status"] == "running" else COLOR_TEXT_SECONDARY
            status_item.setForeground(QColor(status_color))
            self._table.setItem(row, 4, status_item)

            self._table.setItem(row, 5, QTableWidgetItem(proc["username"]))
            self._table.setRowHeight(row, 30)

        self._table.setSortingEnabled(True)

    def _filter(self, text: str):
        keyword = text.strip().lower()
        if not keyword:
            self._populate_table(self._all_processes)
            return
        filtered = [
            p for p in self._all_processes
            if keyword in p["name"].lower() or keyword in str(p["pid"])
        ]
        self._populate_table(filtered)

    def _on_refresh(self):
        self.sig_request_list.emit()

    def _on_kill(self):
        row = self._table.currentRow()
        if row < 0:
            return
        pid_item = self._table.item(row, 0)
        name_item = self._table.item(row, 1)
        if not pid_item:
            return
        pid = int(pid_item.data(Qt.DisplayRole))
        name = name_item.text() if name_item else str(pid)

        reply = QMessageBox.warning(
            self, "确认终止",
            f"确定要终止进程 {name} (PID {pid}) 吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.sig_kill_process.emit(pid)

    def on_process_list(self, procs: list):
        self._all_processes = procs
        self._count_label.setText(f"共 {len(procs)} 个进程")
        keyword = self._search.text().strip().lower()
        if keyword:
            self._filter(keyword)
        else:
            self._populate_table(procs)

    def on_kill_result(self, success: bool, message: str):
        if success:
            self.sig_request_list.emit()
