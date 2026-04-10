# -*- coding: utf-8 -*-
"""
RCTP (Remote Control Transfer Protocol) — 自定义二进制通信协议。

帧格式:
┌──────────┬──────────┬──────────┬──────────┬──────────────────┐
│ MAGIC    │ TYPE     │ SEQ_ID   │ LENGTH   │ PAYLOAD          │
│ 4 bytes  │ 1 byte   │ 4 bytes  │ 4 bytes  │ LENGTH bytes     │
└──────────┴──────────┴──────────┴──────────┴──────────────────┘
解决粘包: 固定 13 字节头 + 精确长度读取。
"""

import json
import struct
import socket
import threading
import logging
from enum import IntEnum
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)

MAGIC = b"RCTP"
HEADER_FORMAT = "!4sBI I"       # magic(4s) type(B) seq(I) length(I)
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  # 13 bytes


class MsgType(IntEnum):
    """协议消息类型枚举，每个值对应一种请求/响应帧。"""
    AUTH_REQ            = 0x01
    AUTH_RSP            = 0x02
    CMD_REQ             = 0x10
    CMD_RSP             = 0x11
    FILE_LIST_REQ       = 0x20
    FILE_LIST_RSP       = 0x21
    FILE_UPLOAD_BEGIN   = 0x22
    FILE_UPLOAD_CHUNK   = 0x23
    FILE_UPLOAD_END     = 0x24
    FILE_DOWNLOAD_REQ   = 0x25
    FILE_DOWNLOAD_BEGIN = 0x26
    FILE_DOWNLOAD_CHUNK = 0x27
    FILE_DOWNLOAD_END   = 0x28
    SCREENSHOT_REQ      = 0x30
    SCREENSHOT_RSP      = 0x31
    SYSINFO_REQ         = 0x40
    SYSINFO_RSP         = 0x41
    PROC_LIST_REQ       = 0x50
    PROC_LIST_RSP       = 0x51
    PROC_KILL_REQ       = 0x52
    PROC_KILL_RSP       = 0x53
    CHAT_MSG            = 0x60
    HEARTBEAT           = 0xF0
    HEARTBEAT_ACK       = 0xF1
    DISCONNECT          = 0xFF


@dataclass
class Message:
    """协议消息帧，对应一个完整的 RCTP 数据帧。"""
    msg_type: MsgType
    payload: bytes = b""
    seq_id: int = 0


class Protocol:
    """
    协议编解码器，封装消息的打包、发送与接收。
    线程安全：send 操作使用互斥锁保护，recv 操作由调用方保证单线程。
    """

    def __init__(self, sock: socket.socket):
        self._sock = sock
        self._send_lock = threading.Lock()
        self._seq_counter = 0

    @property
    def socket(self) -> socket.socket:
        return self._sock

    def _next_seq(self) -> int:
        """生成自增序列号，溢出后从 1 重新计数（0 保留给外部指定）。"""
        self._seq_counter = (self._seq_counter + 1) % 0xFFFFFFFF
        return self._seq_counter

    @staticmethod
    def pack(msg: Message) -> bytes:
        """将 Message 打包为二进制帧（头部 + payload）。"""
        header = struct.pack(
            HEADER_FORMAT,
            MAGIC,
            int(msg.msg_type),
            msg.seq_id,
            len(msg.payload),
        )
        return header + msg.payload

    def send_message(self, msg_type: MsgType, payload: bytes = b"",
                     seq_id: Optional[int] = None) -> int:
        """
        线程安全地发送一条消息，返回本次使用的 seq_id。
        调用方应在外部捕获 OSError 以处理连接断开情况。
        """
        sid = seq_id if seq_id is not None else self._next_seq()
        msg = Message(msg_type=msg_type, payload=payload, seq_id=sid)
        data = self.pack(msg)
        with self._send_lock:
            self._sock.sendall(data)
        logger.debug("SEND type=0x%02X seq=%d len=%d", int(msg_type), sid, len(payload))
        return sid

    def send_json(self, msg_type: MsgType, obj: dict,
                  seq_id: Optional[int] = None) -> int:
        """将 dict 序列化为 UTF-8 JSON 后发送。"""
        payload = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        return self.send_message(msg_type, payload, seq_id)

    def recv_message(self) -> Optional[Message]:
        """
        接收一个完整消息帧（阻塞）。
        连接关闭、协议错误或 IO 异常时均返回 None。
        """
        header_data = self._recv_exact(HEADER_SIZE)
        if header_data is None:
            return None

        try:
            magic, msg_type_val, seq_id, length = struct.unpack(
                HEADER_FORMAT, header_data
            )
        except struct.error as exc:
            logger.warning("帧头解析失败: %s", exc)
            return None

        if magic != MAGIC:
            logger.warning("非法 MAGIC: %r，丢弃帧", magic)
            return None

        if length > 64 * 1024 * 1024:
            # 拒绝超过 64 MB 的单帧，防止内存耗尽攻击
            logger.warning("帧 payload 过大: %d bytes，丢弃", length)
            return None

        payload = b""
        if length > 0:
            payload = self._recv_exact(length)
            if payload is None:
                return None

        try:
            mt = MsgType(msg_type_val)
        except ValueError:
            logger.warning("未知消息类型: 0x%02X，忽略", msg_type_val)
            return None

        logger.debug("RECV type=0x%02X seq=%d len=%d", msg_type_val, seq_id, length)
        return Message(msg_type=mt, payload=payload, seq_id=seq_id)

    def _recv_exact(self, size: int) -> Optional[bytes]:
        """精确读取 size 字节，处理粘包/半包；连接断开或 IO 错误时返回 None。"""
        buf = bytearray()
        while len(buf) < size:
            try:
                chunk = self._sock.recv(size - len(buf))
            except (ConnectionResetError, ConnectionAbortedError,
                    TimeoutError, OSError):
                return None
            if not chunk:
                # 对端关闭连接（recv 返回空字节）
                return None
            buf.extend(chunk)
        return bytes(buf)

    def close(self):
        """尽力发送 DISCONNECT 帧后关闭底层 socket。"""
        try:
            self.send_message(MsgType.DISCONNECT)
        except OSError:
            pass
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self._sock.close()

    @staticmethod
    def decode_json(payload: bytes) -> dict:
        """
        将 payload 解码为 dict。
        解码失败时抛出 ValueError（统一包装 JSONDecodeError / UnicodeDecodeError）。
        """
        try:
            return json.loads(payload.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"JSON 解码失败: {exc}") from exc
