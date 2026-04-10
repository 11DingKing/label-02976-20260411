# -*- coding: utf-8 -*-
"""
服务端（被控端）网络核心 — 多客户端并发管理、心跳检测、消息分发。

架构说明：
- _accept_loop  在独立线程中监听新连接。
- _client_loop  每个客户端独占一个线程，负责接收消息并调用 _dispatch。
- _heartbeat_check_loop  每 5 秒扫描一次，移除超时未心跳的客户端。
- 所有 GUI 更新通过 Qt Signal 从后台线程安全地发往主线程。
"""

import socket
import threading
import time
import logging
from typing import Dict, Optional

from PySide6.QtCore import QObject, Signal

from ..common.protocol import Protocol, MsgType, Message
from ..common.constants import (
    DEFAULT_PORT, HEARTBEAT_TIMEOUT, AUTH_TIMEOUT, RECV_BUFFER,
)
from ..common.utils import hash_password
from .handlers import RequestHandlers

logger = logging.getLogger(__name__)


class ClientSession:
    """单个已建立 TCP 连接的客户端会话，跟踪认证状态与心跳时间。"""

    def __init__(self, proto: Protocol, addr: tuple):
        self.proto = proto
        self.addr = addr
        self.ip: str = addr[0]
        self.port: int = addr[1]
        self.authenticated: bool = False
        self.connected_at: float = time.time()
        self.last_heartbeat: float = time.time()
        self.thread: Optional[threading.Thread] = None

    @property
    def display_addr(self) -> str:
        return f"{self.ip}:{self.port}"


class ServerCore(QObject):
    """
    服务端网络引擎。
    通过 Qt Signal 向 GUI 推送事件；所有 socket 操作在后台线程中运行。
    """

    sig_log = Signal(str)
    sig_client_connected = Signal(str)
    sig_client_disconnected = Signal(str)
    sig_client_count = Signal(int)
    sig_chat_received = Signal(str, str)   # (display_addr, message)
    sig_started = Signal()
    sig_stopped = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._server_socket: Optional[socket.socket] = None
        self._running = False
        self._password_hash = ""
        self._port = DEFAULT_PORT
        self._clients: Dict[str, ClientSession] = {}
        self._lock = threading.Lock()
        self._accept_thread: Optional[threading.Thread] = None
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._handlers = RequestHandlers(self)

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def client_count(self) -> int:
        with self._lock:
            return len(self._clients)

    def configure(self, port: int, password: str):
        """在启动前设置监听端口和认证密码。"""
        self._port = port
        self._password_hash = hash_password(password)

    def start(self):
        """绑定端口并启动监听线程与心跳检查线程。重复调用无效。"""
        if self._running:
            return
        try:
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server_socket.bind(("0.0.0.0", self._port))
            self._server_socket.listen(10)
            self._server_socket.settimeout(1.0)
            self._running = True

            self._accept_thread = threading.Thread(
                target=self._accept_loop, name="rctp-accept", daemon=True
            )
            self._accept_thread.start()

            self._heartbeat_thread = threading.Thread(
                target=self._heartbeat_check_loop, name="rctp-heartbeat", daemon=True
            )
            self._heartbeat_thread.start()

            self.sig_started.emit()
            self.sig_log.emit(f"服务已启动，监听端口 {self._port}")
            logger.info("服务启动: 0.0.0.0:%d", self._port)

        except OSError as exc:
            self._running = False
            self.sig_log.emit(f"启动失败: {exc}")
            logger.error("服务启动失败 (port=%d): %s", self._port, exc)

    def stop(self):
        """
        优雅停止服务：先关闭所有客户端连接，再关闭监听 socket。
        重复调用无效。
        """
        if not self._running:
            return
        self._running = False
        logger.info("正在停止服务...")

        with self._lock:
            for session in list(self._clients.values()):
                try:
                    session.proto.close()
                except OSError:
                    pass
            self._clients.clear()

        try:
            self._server_socket.close()
        except OSError:
            pass

        self.sig_stopped.emit()
        self.sig_log.emit("服务已停止")
        self.sig_client_count.emit(0)
        logger.info("服务已停止")

    def send_chat(self, addr: str, text: str):
        """向指定已认证客户端发送聊天消息，客户端不存在或未认证时静默忽略。"""
        with self._lock:
            session = self._clients.get(addr)
        if session and session.authenticated:
            try:
                session.proto.send_json(MsgType.CHAT_MSG, {"message": text})
            except OSError as exc:
                logger.warning("向 %s 发送聊天消息失败: %s", addr, exc)

    def broadcast_chat(self, text: str):
        """向所有已认证客户端广播聊天消息。"""
        with self._lock:
            sessions = [s for s in self._clients.values() if s.authenticated]
        for session in sessions:
            try:
                session.proto.send_json(MsgType.CHAT_MSG, {
                    "message": text, "from": "server"
                })
            except OSError as exc:
                logger.warning("广播聊天到 %s 失败: %s", session.display_addr, exc)

    # ------------------------------------------------------------------ #
    #  内部线程方法                                                        #
    # ------------------------------------------------------------------ #

    def _accept_loop(self):
        """监听新连接并为每个连接启动独立客户端线程。"""
        while self._running:
            try:
                client_sock, addr = self._server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                # 服务停止时 server_socket 被关闭，accept 抛 OSError
                break

            proto = Protocol(client_sock)
            session = ClientSession(proto, addr)

            with self._lock:
                self._clients[session.display_addr] = session

            session.thread = threading.Thread(
                target=self._client_loop,
                args=(session,),
                name=f"rctp-client-{session.display_addr}",
                daemon=True,
            )
            session.thread.start()

            self.sig_client_connected.emit(session.display_addr)
            self.sig_client_count.emit(self.client_count)
            self.sig_log.emit(f"新连接: {session.display_addr}")
            logger.info("新连接: %s", session.display_addr)

    def _client_loop(self, session: ClientSession):
        """
        单个客户端的消息接收主循环。
        认证失败、连接断开或未知异常时均执行清理并退出。
        """
        try:
            if not self._wait_auth(session):
                self.sig_log.emit(f"认证失败或超时: {session.display_addr}")
                logger.info("认证失败: %s", session.display_addr)
                return

            while self._running:
                msg = session.proto.recv_message()
                if msg is None:
                    # 对端关闭连接或协议错误
                    break
                self._dispatch(session, msg)

        except Exception as exc:
            logger.error(
                "客户端 %s 异常退出: %s", session.display_addr, exc, exc_info=True
            )
        finally:
            self._remove_client(session)

    def _wait_auth(self, session: ClientSession) -> bool:
        """
        等待认证帧并验证密码，超时或密码错误均返回 False。
        认证超时时 socket 阻塞时限恢复为 None（无限等待）。
        """
        session.proto.socket.settimeout(AUTH_TIMEOUT)
        try:
            msg = session.proto.recv_message()
            if msg is None or msg.msg_type != MsgType.AUTH_REQ:
                logger.debug("认证帧异常: %s", session.display_addr)
                return False

            try:
                data = Protocol.decode_json(msg.payload)
            except ValueError as exc:
                logger.warning("认证帧 JSON 解析失败 %s: %s", session.display_addr, exc)
                return False

            if data.get("password_hash") == self._password_hash:
                session.authenticated = True
                session.proto.send_json(
                    MsgType.AUTH_RSP,
                    {"success": True, "message": "认证成功"},
                    seq_id=msg.seq_id,
                )
                session.proto.socket.settimeout(None)
                self.sig_log.emit(f"认证成功: {session.display_addr}")
                logger.info("认证成功: %s", session.display_addr)
                return True
            else:
                session.proto.send_json(
                    MsgType.AUTH_RSP,
                    {"success": False, "message": "密码错误"},
                    seq_id=msg.seq_id,
                )
                logger.info("密码错误: %s", session.display_addr)
                return False

        except socket.timeout:
            logger.info("认证超时: %s", session.display_addr)
            return False

    def _dispatch(self, session: ClientSession, msg: Message):
        """将消息路由到对应的 Handler 方法，单条消息异常不影响后续处理。"""
        session.last_heartbeat = time.time()

        handler_map = {
            MsgType.CMD_REQ:           self._handlers.handle_command,
            MsgType.FILE_LIST_REQ:     self._handlers.handle_file_list,
            MsgType.FILE_UPLOAD_BEGIN: self._handlers.handle_file_upload_begin,
            MsgType.FILE_UPLOAD_CHUNK: self._handlers.handle_file_upload_chunk,
            MsgType.FILE_UPLOAD_END:   self._handlers.handle_file_upload_end,
            MsgType.FILE_DOWNLOAD_REQ: self._handlers.handle_file_download,
            MsgType.SCREENSHOT_REQ:    self._handlers.handle_screenshot,
            MsgType.SYSINFO_REQ:       self._handlers.handle_sysinfo,
            MsgType.PROC_LIST_REQ:     self._handlers.handle_process_list,
            MsgType.PROC_KILL_REQ:     self._handlers.handle_process_kill,
            MsgType.CHAT_MSG:          self._handlers.handle_chat,
            MsgType.HEARTBEAT:         self._handlers.handle_heartbeat,
            MsgType.DISCONNECT:        lambda s, m: None,
        }

        handler = handler_map.get(msg.msg_type)
        if handler:
            try:
                handler(session, msg)
            except Exception as exc:
                logger.error(
                    "处理 %s 时异常 (client=%s): %s",
                    msg.msg_type.name, session.display_addr, exc, exc_info=True,
                )
                self.sig_log.emit(
                    f"处理异常 [{msg.msg_type.name}] {session.display_addr}: {exc}"
                )
        else:
            logger.warning("未注册的消息类型: 0x%02X", int(msg.msg_type))

        if msg.msg_type == MsgType.DISCONNECT:
            self._remove_client(session)

    def _remove_client(self, session: ClientSession):
        """从连接池中移除会话，关闭 socket，通知 GUI 更新。"""
        with self._lock:
            self._clients.pop(session.display_addr, None)
        try:
            session.proto.socket.close()
        except OSError:
            pass
        self.sig_client_disconnected.emit(session.display_addr)
        self.sig_client_count.emit(self.client_count)
        self.sig_log.emit(f"断开连接: {session.display_addr}")
        logger.info("客户端断开: %s", session.display_addr)

    def _heartbeat_check_loop(self):
        """每 5 秒扫描连接池，移除超过 HEARTBEAT_TIMEOUT 秒未收到心跳的客户端。"""
        while self._running:
            time.sleep(5)
            now = time.time()
            with self._lock:
                stale = [
                    s for s in self._clients.values()
                    if s.authenticated and (now - s.last_heartbeat) > HEARTBEAT_TIMEOUT
                ]
            for session in stale:
                logger.info(
                    "心跳超时 (%.0fs): %s", now - session.last_heartbeat, session.display_addr
                )
                self.sig_log.emit(f"心跳超时: {session.display_addr}")
                self._remove_client(session)
