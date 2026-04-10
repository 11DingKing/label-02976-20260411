# -*- coding: utf-8 -*-
"""
RemoteForge 控制端启动入口。
"""

import sys
import os
import logging
from logging.handlers import RotatingFileHandler

# -----------------------------------------------------------------------
# 日志配置：同时输出到控制台和滚动文件（单文件最大 5 MB，保留 3 份）
# -----------------------------------------------------------------------
_LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(_LOG_DIR, exist_ok=True)

_formatter = logging.Formatter(
    "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

_console_handler = logging.StreamHandler(sys.stdout)
_console_handler.setFormatter(_formatter)

_file_handler = RotatingFileHandler(
    os.path.join(_LOG_DIR, "client.log"),
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding="utf-8",
)
_file_handler.setFormatter(_formatter)

logging.basicConfig(level=logging.INFO, handlers=[_console_handler, _file_handler])

# -----------------------------------------------------------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import Qt
from src.client.main_window import ClientMainWindow

logger = logging.getLogger(__name__)


def _handle_uncaught(exc_type, exc_value, exc_tb):
    """将未捕获异常写入日志，避免程序无声崩溃。"""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_tb)
        return
    logger.critical("未捕获异常", exc_info=(exc_type, exc_value, exc_tb))


sys.excepthook = _handle_uncaught


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("RemoteForge Client")

    try:
        window = ClientMainWindow()
        window.show()
        sys.exit(app.exec())
    except Exception as exc:
        logger.critical("启动失败: %s", exc, exc_info=True)
        QMessageBox.critical(None, "启动失败", str(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()
