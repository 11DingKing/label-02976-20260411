# -*- coding: utf-8 -*-
"""
全局常量定义 — 协议参数、网络配置、应用元数据。
"""

APP_NAME = "RemoteForge"
APP_VERSION = "1.0.0"

DEFAULT_PORT = 29847
CHUNK_SIZE = 64 * 1024          # 文件分块大小 64KB
HEARTBEAT_INTERVAL = 15         # 心跳间隔 (秒)
HEARTBEAT_TIMEOUT = 45          # 心跳超时 (秒)
AUTH_TIMEOUT = 10               # 认证超时 (秒)
MAX_FILE_SIZE = 500 * 1024 * 1024  # 单文件上限 500MB
RECV_BUFFER = 8192              # Socket 接收缓冲区
DEFAULT_PASSWORD = "remoteforge"
