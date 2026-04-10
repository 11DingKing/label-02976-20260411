# -*- coding: utf-8 -*-
"""
控制端（Client）网络核心 — 连接管理、认证、心跳、消息收发。

架构说明：
- connect_to    在独立线程中完成 TCP 连接和认证握手。
- _recv_loop    认证成功后持续接收消息并调用 _dispatch 路由。
- _heartbeat_loop  定期发送 HEARTBEAT 帧维持连接活性。
- 所有 GUI 通知通过 Qt Signal 从后台线程安全地投递给主线程。
"""

import os
import socket
import threading
import time
import logging
from typing import Optional

from PySide6.QtCore import QObject, Signal

from ..common.protocol import Protocol, MsgType, Message
from ..common.constants import HEARTBEAT_INTERVAL, CHUNK_SIZE, DEFAULT_PORT
from ..common.utils import hash_password

logger = logging.getLogger(__name__)


class ClientCore(QObject):
    """
    控制端网络引擎。
    所有网络操作在后台线程运行，通过 Qt Signal 通知 GUI。
    """

    sig_connected = Signal()
    sig_disconnected = Signal(str)              # reason
    sig_auth_result = Signal(bool, str)         # success, message
    sig_cmd_result = Signal(str, int, str)      # output, return_code, command
    sig_file_list = Signal(str, list)           # path, items
    sig_file_progress = Signal(str, int, int)   # filename, current, total
    sig_file_download_begin = Signal(str, int)  # filename, size
    sig_file_download_end = Signal(bool, str)   # success, message
    sig_file_upload_end = Signal(bool, str)     # success, message
    sig_screenshot = Signal(bytes)              # png data
    sig_sysinfo = Signal(dict)
    sig_process_list = Signal(list)
    sig_process_kill_result = Signal(bool, str)
    sig_chat_received = Signal(str)
    sig_error = Signal(str)
    sig_log = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._proto: Optional[Protocol] = None
        self._connected = False
        self._recv_thread: Optional[threading.Thread] = None
        self._heartbeat_thread: Optional[threading.Thread] = None
        # 文件下载中间状态，由 _dispatch 在接收线程内独占访问
        self._download_file: Optional[object] = None
        self._download_info: dict = {}

    @property
    def is_connected(self) -> bool:
        return self._connected

    # ------------------------------------------------------------------ #
    #  连接管理                                                            #
    # ------------------------------------------------------------------ #

    def connect_to(self, host: str, port: int, password: str):
        """在后台线程中建立 TCP 连接并完成认证握手。"""
        threading.Thread(
            target=self._do_connect,
            args=(host, port, password),
            name="rctp-connect",
            daemon=True,
        ).start()

    def _do_connect(self, host: str, port: int, password: str):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((host, port))
            sock.settimeout(None)
            self._proto = Protocol(sock)
            self._connected = True
            self.sig_connected.emit()
            self.sig_log.emit(f"已连接到 {host}:{port}")
            logger.info("TCP 连接成功: %s:%d", host, port)

            pw_hash = hash_password(password)
            self._proto.send_json(MsgType.AUTH_REQ, {"password_hash": pw_hash})

            msg = self._proto.recv_message()
            if msg and msg.msg_type == MsgType.AUTH_RSP:
                try:
                    data = Protocol.decode_json(msg.payload)
                except ValueError as exc:
                    logger.error("认证响应解析失败: %s", exc)
                    self.sig_auth_result.emit(False, "认证响应格式异常")
                    self.disconnect("认证响应格式异常")
                    return

                success = data.get("success", False)
                message = data.get("message", "")
                self.sig_auth_result.emit(success, message)
                if not success:
                    logger.info("认证失败: %s", message)
                    self.disconnect("认证失败")
                    return
            else:
                self.sig_auth_result.emit(False, "认证响应异常")
                self.disconnect("认证响应异常")
                return

            logger.info("认证成功，启动收发线程")

            self._recv_thread = threading.Thread(
                target=self._recv_loop, name="rctp-recv", daemon=True
            )
            self._recv_thread.start()

            self._heartbeat_thread = threading.Thread(
                target=self._heartbeat_loop, name="rctp-heartbeat", daemon=True
            )
            self._heartbeat_thread.start()

        except socket.timeout:
            logger.warning("连接超时: %s:%d", host, port)
            self.sig_error.emit("连接超时")
            self._connected = False
        except ConnectionRefusedError:
            logger.warning("连接被拒绝: %s:%d", host, port)
            self.sig_error.emit("连接被拒绝，请检查目标地址和端口")
            self._connected = False
        except OSError as exc:
            logger.error("连接失败: %s", exc)
            self.sig_error.emit(f"连接失败: {exc}")
            self._connected = False

    def disconnect(self, reason: str = "主动断开"):
        """断开连接并通知 GUI，重复调用无效。"""
        if not self._connected:
            return
        self._connected = False
        if self._proto:
            try:
                self._proto.close()
            except OSError:
                pass
        logger.info("已断开连接: %s", reason)
        self.sig_disconnected.emit(reason)
        self.sig_log.emit(f"已断开: {reason}")

    # ------------------------------------------------------------------ #
    #  请求发送                                                            #
    # ------------------------------------------------------------------ #

    def send_command(self, command: str, cwd: str = ""):
        if not self._connected:
            return
        payload = {"command": command}
        if cwd:
            payload["cwd"] = cwd
        self._proto.send_json(MsgType.CMD_REQ, payload)

    def request_file_list(self, path: str):
        if not self._connected:
            return
        self._proto.send_json(MsgType.FILE_LIST_REQ, {"path": path})

    def upload_file(self, local_path: str, remote_dir: str):
        """在后台线程中分块上传本地文件。"""
        threading.Thread(
            target=self._do_upload,
            args=(local_path, remote_dir),
            name="rctp-upload",
            daemon=True,
        ).start()

    def _do_upload(self, local_path: str, remote_dir: str):
        if not self._connected:
            return
        if not os.path.isfile(local_path):
            self.sig_error.emit(f"本地文件不存在: {local_path}")
            return

        filename = os.path.basename(local_path)
        file_size = os.path.getsize(local_path)

        try:
            self._proto.send_json(MsgType.FILE_UPLOAD_BEGIN, {
                "filename":  filename,
                "dest_dir":  remote_dir,
                "file_size": file_size,
            })

            sent = 0
            with open(local_path, "rb") as f:
                while self._connected:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    self._proto.send_message(MsgType.FILE_UPLOAD_CHUNK, chunk)
                    sent += len(chunk)
                    self.sig_file_progress.emit(filename, sent, file_size)

            self._proto.send_message(MsgType.FILE_UPLOAD_END)
            self.sig_log.emit(f"文件上传完成: {filename}")
            logger.info("上传完成: %s (%d bytes)", filename, sent)

        except OSError as exc:
            logger.error("上传失败 %s: %s", filename, exc)
            self.sig_error.emit(f"上传失败: {exc}")

    def request_download(self, remote_path: str, local_dir: str):
        """请求下载远程文件，下载状态暂存于 _download_info。"""
        if not self._connected:
            return
        self._download_info = {"local_dir": local_dir, "received": 0}
        self._proto.send_json(MsgType.FILE_DOWNLOAD_REQ, {"path": remote_path})

    def request_screenshot(self):
        if not self._connected:
            return
        self._proto.send_message(MsgType.SCREENSHOT_REQ)

    def request_sysinfo(self):
        if not self._connected:
            return
        self._proto.send_message(MsgType.SYSINFO_REQ)

    def request_process_list(self):
        if not self._connected:
            return
        self._proto.send_message(MsgType.PROC_LIST_REQ)

    def kill_process(self, pid: int):
        if not self._connected:
            return
        self._proto.send_json(MsgType.PROC_KILL_REQ, {"pid": pid})

    def send_chat(self, text: str):
        if not self._connected:
            return
        self._proto.send_json(MsgType.CHAT_MSG, {"message": text, "from": "client"})

    # ------------------------------------------------------------------ #
    #  接收与分发                                                          #
    # ------------------------------------------------------------------ #

    def _recv_loop(self):
        """消息接收主循环，连接断开或发生异常时退出并触发 disconnect。"""
        while self._connected:
            try:
                msg = self._proto.recv_message()
            except Exception as exc:
                logger.error("接收消息时发生异常: %s", exc, exc_info=True)
                break
            if msg is None:
                break
            self._dispatch(msg)

        if self._connected:
            self.disconnect("连接中断")

    def _dispatch(self, msg: Message):
        """
        将收到的消息路由到对应的处理逻辑。
        单条消息的解析异常不中断接收循环，仅记录日志。
        """
        try:
            if msg.msg_type == MsgType.CMD_RSP:
                data = Protocol.decode_json(msg.payload)
                self.sig_cmd_result.emit(
                    data.get("output", ""),
                    data.get("return_code", -1),
                    data.get("command", ""),
                )

            elif msg.msg_type == MsgType.FILE_LIST_RSP:
                data = Protocol.decode_json(msg.payload)
                self.sig_file_list.emit(
                    data.get("path", ""), data.get("items", [])
                )

            elif msg.msg_type == MsgType.FILE_DOWNLOAD_BEGIN:
                data = Protocol.decode_json(msg.payload)
                filename = data.get("filename", "download")
                file_size = data.get("file_size", 0)
                self._download_info.update({
                    "filename":  filename,
                    "file_size": file_size,
                    "received":  0,
                })
                local_path = os.path.join(
                    self._download_info.get("local_dir", "."), filename
                )
                try:
                    self._download_file = open(local_path, "wb")
                except OSError as exc:
                    logger.error("下载：无法创建本地文件 %s: %s", local_path, exc)
                    self.sig_error.emit(f"下载失败，无法写入: {exc}")
                    self._download_file = None
                    return
                self.sig_file_download_begin.emit(filename, file_size)

            elif msg.msg_type == MsgType.FILE_DOWNLOAD_CHUNK:
                if self._download_file:
                    try:
                        self._download_file.write(msg.payload)
                        self._download_info["received"] += len(msg.payload)
                        self.sig_file_progress.emit(
                            self._download_info.get("filename", ""),
                            self._download_info["received"],
                            self._download_info.get("file_size", 0),
                        )
                    except OSError as exc:
                        logger.error("下载：写入分块失败: %s", exc)
                        self.sig_error.emit(f"下载写入失败: {exc}")
                        self._download_file.close()
                        self._download_file = None

            elif msg.msg_type == MsgType.FILE_DOWNLOAD_END:
                if self._download_file:
                    self._download_file.close()
                    self._download_file = None
                data = Protocol.decode_json(msg.payload)
                self.sig_file_download_end.emit(
                    data.get("success", False),
                    data.get("message", data.get("filename", "")),
                )

            elif msg.msg_type == MsgType.FILE_UPLOAD_END:
                data = Protocol.decode_json(msg.payload)
                self.sig_file_upload_end.emit(
                    data.get("success", False),
                    data.get("message", ""),
                )

            elif msg.msg_type == MsgType.SCREENSHOT_RSP:
                # 截图成功时 payload 为 PNG 二进制；失败时为 JSON 错误帧
                try:
                    err = Protocol.decode_json(msg.payload)
                    self.sig_error.emit(err.get("error", "截图失败"))
                except ValueError:
                    # 无法解析为 JSON，视为合法 PNG 数据
                    self.sig_screenshot.emit(msg.payload)

            elif msg.msg_type == MsgType.SYSINFO_RSP:
                data = Protocol.decode_json(msg.payload)
                self.sig_sysinfo.emit(data)

            elif msg.msg_type == MsgType.PROC_LIST_RSP:
                data = Protocol.decode_json(msg.payload)
                self.sig_process_list.emit(data.get("processes", []))

            elif msg.msg_type == MsgType.PROC_KILL_RSP:
                data = Protocol.decode_json(msg.payload)
                self.sig_process_kill_result.emit(
                    data.get("success", False),
                    data.get("message", ""),
                )

            elif msg.msg_type == MsgType.CHAT_MSG:
                data = Protocol.decode_json(msg.payload)
                self.sig_chat_received.emit(data.get("message", ""))

            elif msg.msg_type == MsgType.HEARTBEAT_ACK:
                logger.debug("HEARTBEAT_ACK 收到")

            elif msg.msg_type == MsgType.DISCONNECT:
                self.disconnect("服务端主动断开")

            else:
                logger.warning("收到未处理的消息类型: 0x%02X", int(msg.msg_type))

        except ValueError as exc:
            # Protocol.decode_json 抛出的解析错误
            logger.error("消息 %s 解析失败: %s", msg.msg_type.name, exc)
        except Exception as exc:
            logger.error(
                "消息 %s 处理异常: %s", msg.msg_type.name, exc, exc_info=True
            )

    def _heartbeat_loop(self):
        """每隔 HEARTBEAT_INTERVAL 秒发送一次心跳帧，维持服务端活性检测。"""
        while self._connected:
            time.sleep(HEARTBEAT_INTERVAL)
            if not self._connected:
                break
            try:
                self._proto.send_message(MsgType.HEARTBEAT)
            except OSError as exc:
                logger.warning("心跳发送失败，连接可能已断开: %s", exc)
                break
