# -*- coding: utf-8 -*-
"""
系统信息标签页 — CPU/内存/磁盘/网络等信息仪表盘。
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QGroupBox, QProgressBar,
)
from PySide6.QtCore import Signal

from ...common.styles import (
    COLOR_PRIMARY, COLOR_SUCCESS, COLOR_WARNING, COLOR_ERROR,
    COLOR_ACCENT, COLOR_TEXT_SECONDARY, COLOR_BG_ELEVATED,
    COLOR_BORDER, COLOR_BG_SURFACE,
)

MOCK_SYSINFO = {
    "os": "Windows 11 10.0.22631",
    "hostname": "WORKSTATION-01",
    "architecture": "AMD64",
    "python_version": "3.12.2",
    "cpu_model": "Intel(R) Core(TM) i7-12700K",
    "cpu_cores_physical": 12,
    "cpu_cores_logical": 20,
    "cpu_freq_mhz": 3600.0,
    "cpu_percent": 23.5,
    "memory_total": "32.0 GB",
    "memory_used": "14.2 GB",
    "memory_percent": 44.4,
    "disk_total": "512.0 GB",
    "disk_used": "287.3 GB",
    "disk_percent": 56.1,
    "network_interfaces": {"Ethernet": "192.168.1.100", "Wi-Fi": "192.168.1.101"},
    "uptime": "3h 24m 18s",
}


class InfoCard(QGroupBox):
    """信息卡片组件"""

    def __init__(self, title: str, parent=None):
        super().__init__(title, parent)
        self.setStyleSheet(
            f"QGroupBox {{ background-color: {COLOR_BG_ELEVATED}; "
            f"border: 1px solid {COLOR_BORDER}; border-radius: 8px; "
            f"margin-top: 18px; padding: 16px 12px 12px 12px; }}"
            f"QGroupBox::title {{ color: {COLOR_ACCENT}; font-weight: 600; "
            f"subcontrol-origin: margin; subcontrol-position: top left; "
            f"padding: 0 8px; }}"
        )


class SysInfoTab(QWidget):
    """系统信息标签"""

    sig_request_sysinfo = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()
        self._load_mock_data()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        title = QLabel("系统信息")
        title.setProperty("class", "heading")
        header_layout.addWidget(title)
        header_layout.addStretch()

        self._btn_refresh = QPushButton("刷新")
        self._btn_refresh.clicked.connect(self._on_refresh)
        header_layout.addWidget(self._btn_refresh)
        layout.addLayout(header_layout)

        grid = QGridLayout()
        grid.setSpacing(12)

        self._card_os = InfoCard("操作系统")
        os_layout = QVBoxLayout()
        self._lbl_os = QLabel("--")
        self._lbl_hostname = QLabel("--")
        self._lbl_arch = QLabel("--")
        self._lbl_uptime = QLabel("--")
        for lbl in (self._lbl_os, self._lbl_hostname, self._lbl_arch, self._lbl_uptime):
            lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 12px; background: transparent;")
            os_layout.addWidget(lbl)
        self._card_os.setLayout(os_layout)
        grid.addWidget(self._card_os, 0, 0)

        self._card_cpu = InfoCard("CPU")
        cpu_layout = QVBoxLayout()
        self._lbl_cpu_model = QLabel("--")
        self._lbl_cpu_cores = QLabel("--")
        self._lbl_cpu_freq = QLabel("--")
        self._cpu_bar = QProgressBar()
        self._cpu_bar.setFormat("CPU: %p%")
        for lbl in (self._lbl_cpu_model, self._lbl_cpu_cores, self._lbl_cpu_freq):
            lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 12px; background: transparent;")
            cpu_layout.addWidget(lbl)
        cpu_layout.addWidget(self._cpu_bar)
        self._card_cpu.setLayout(cpu_layout)
        grid.addWidget(self._card_cpu, 0, 1)

        self._card_mem = InfoCard("内存")
        mem_layout = QVBoxLayout()
        self._lbl_mem_total = QLabel("--")
        self._lbl_mem_used = QLabel("--")
        self._mem_bar = QProgressBar()
        self._mem_bar.setFormat("内存: %p%")
        for lbl in (self._lbl_mem_total, self._lbl_mem_used):
            lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 12px; background: transparent;")
            mem_layout.addWidget(lbl)
        mem_layout.addWidget(self._mem_bar)
        self._card_mem.setLayout(mem_layout)
        grid.addWidget(self._card_mem, 1, 0)

        self._card_disk = InfoCard("磁盘")
        disk_layout = QVBoxLayout()
        self._lbl_disk_total = QLabel("--")
        self._lbl_disk_used = QLabel("--")
        self._disk_bar = QProgressBar()
        self._disk_bar.setFormat("磁盘: %p%")
        for lbl in (self._lbl_disk_total, self._lbl_disk_used):
            lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 12px; background: transparent;")
            disk_layout.addWidget(lbl)
        disk_layout.addWidget(self._disk_bar)
        self._card_disk.setLayout(disk_layout)
        grid.addWidget(self._card_disk, 1, 1)

        self._card_net = InfoCard("网络接口")
        net_layout = QVBoxLayout()
        self._lbl_net = QLabel("--")
        self._lbl_net.setStyleSheet(
            f"color: {COLOR_TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        self._lbl_net.setWordWrap(True)
        net_layout.addWidget(self._lbl_net)
        self._card_net.setLayout(net_layout)
        grid.addWidget(self._card_net, 2, 0, 1, 2)

        layout.addLayout(grid, 1)

    def _load_mock_data(self):
        self.on_sysinfo(MOCK_SYSINFO)

    def _on_refresh(self):
        self.sig_request_sysinfo.emit()

    def _color_for_percent(self, percent: float) -> str:
        if percent < 60:
            return COLOR_SUCCESS
        elif percent < 85:
            return COLOR_WARNING
        return COLOR_ERROR

    def on_sysinfo(self, info: dict):
        self._lbl_os.setText(f"系统: {info.get('os', '--')}")
        self._lbl_hostname.setText(f"主机名: {info.get('hostname', '--')}")
        self._lbl_arch.setText(f"架构: {info.get('architecture', '--')}")
        self._lbl_uptime.setText(f"运行时间: {info.get('uptime', '--')}")

        self._lbl_cpu_model.setText(f"型号: {info.get('cpu_model', '--')}")
        self._lbl_cpu_cores.setText(
            f"核心: {info.get('cpu_cores_physical', '--')} 物理 / "
            f"{info.get('cpu_cores_logical', '--')} 逻辑"
        )
        self._lbl_cpu_freq.setText(f"频率: {info.get('cpu_freq_mhz', '--')} MHz")
        cpu_pct = info.get("cpu_percent", 0)
        self._cpu_bar.setValue(int(cpu_pct))
        self._cpu_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {self._color_for_percent(cpu_pct)}; border-radius: 3px; }}"
        )

        self._lbl_mem_total.setText(f"总量: {info.get('memory_total', '--')}")
        self._lbl_mem_used.setText(f"已用: {info.get('memory_used', '--')}")
        mem_pct = info.get("memory_percent", 0)
        self._mem_bar.setValue(int(mem_pct))
        self._mem_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {self._color_for_percent(mem_pct)}; border-radius: 3px; }}"
        )

        self._lbl_disk_total.setText(f"总量: {info.get('disk_total', '--')}")
        self._lbl_disk_used.setText(f"已用: {info.get('disk_used', '--')}")
        disk_pct = info.get("disk_percent", 0)
        self._disk_bar.setValue(int(disk_pct))
        self._disk_bar.setStyleSheet(
            f"QProgressBar::chunk {{ background-color: {self._color_for_percent(disk_pct)}; border-radius: 3px; }}"
        )

        net_info = info.get("network_interfaces", {})
        net_lines = [f"{iface}: {addr}" for iface, addr in net_info.items()]
        self._lbl_net.setText("\n".join(net_lines) if net_lines else "无可用网络接口")
