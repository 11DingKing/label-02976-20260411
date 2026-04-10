# -*- coding: utf-8 -*-
"""
请求处理器集合 — 解析客户端请求并执行对应操作后回传结果。

每个 handle_* 方法对应一种 MsgType，由 ServerCore._dispatch 调用。
方法内部的异常应被捕获并以错误响应发回客户端，避免向上冒泡中断连接循环。
"""

import os
import time
import subprocess
import platform
import logging
from typing import TYPE_CHECKING, Dict

from ..common.protocol import Protocol, MsgType, Message
from ..common.utils import (
    get_system_info, get_process_list, take_screenshot,
    list_directory, kill_process,
)
from ..common.constants import CHUNK_SIZE

if TYPE_CHECKING:
    from .server_core import ClientSession, ServerCore

logger = logging.getLogger(__name__)


def _is_safe_path(path: str) -> bool:
    """
    检查路径是否在当前用户主目录范围内，防止目录遍历攻击。
    path 必须已经过 os.path.realpath 解析，消除符号链接和 .. 段。
    主目录以外的路径（如 /etc、/var）均返回 False。
    """
    home = os.path.expanduser("~")
    resolved = os.path.realpath(path)
    try:
        resolved.startswith(os.path.realpath(home))
        # 用 relpath 检测是否需要向上跳出 home
        rel = os.path.relpath(resolved, os.path.realpath(home))
        return not rel.startswith("..")
    except ValueError:
        # Windows 上跨盘符时 relpath 抛 ValueError
        return False


def _send_error(session: "ClientSession", msg_type: MsgType,
                seq_id: int, message: str) -> None:
    """向客户端回传统一格式的错误响应，忽略发送时的 IO 异常。"""
    try:
        session.proto.send_json(
            msg_type, {"success": False, "error": message}, seq_id=seq_id
        )
    except OSError:
        pass


class RequestHandlers:
    """各协议消息类型的处理器，一个 ServerCore 实例持有一个 RequestHandlers。"""

    def __init__(self, server: "ServerCore"):
        self._server = server
        # key: session.display_addr，value: 正在上传中的文件状态
        self._upload_buffers: Dict[str, dict] = {}

    # ------------------------------------------------------------------ #
    #  命令执行                                                            #
    # ------------------------------------------------------------------ #

    def handle_command(self, session: "ClientSession", msg: Message):
        """在被控端执行 shell 命令并将 stdout/stderr 回传给控制端。"""
        try:
            data = Protocol.decode_json(msg.payload)
        except ValueError as exc:
            logger.warning("[命令] 解析请求失败 %s: %s", session.display_addr, exc)
            _send_error(session, MsgType.CMD_RSP, msg.seq_id, f"请求格式错误: {exc}")
            return

        command = data.get("command", "").strip()
        if not command:
            _send_error(session, MsgType.CMD_RSP, msg.seq_id, "命令不能为空")
            return

        self._server.sig_log.emit(f"[命令] {session.display_addr}: {command}")

        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                timeout=30,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=data.get("cwd") or None,
                env={**os.environ, "LANG": "zh_CN.UTF-8"},
            )
            output = result.stdout + result.stderr
            logger.debug("[命令] 返回码=%d 输出长度=%d", result.returncode, len(output))
            session.proto.send_json(
                MsgType.CMD_RSP,
                {"output": output, "return_code": result.returncode, "command": command},
                seq_id=msg.seq_id,
            )
        except subprocess.TimeoutExpired:
            logger.warning("[命令] 执行超时: %s", command)
            session.proto.send_json(
                MsgType.CMD_RSP,
                {"output": "命令执行超时（30秒）", "return_code": -1, "command": command},
                seq_id=msg.seq_id,
            )
        except Exception as exc:
            logger.error("[命令] 执行异常 %s: %s", command, exc, exc_info=True)
            session.proto.send_json(
                MsgType.CMD_RSP,
                {"output": f"执行错误: {exc}", "return_code": -1, "command": command},
                seq_id=msg.seq_id,
            )

    # ------------------------------------------------------------------ #
    #  文件管理                                                            #
    # ------------------------------------------------------------------ #

    def handle_file_list(self, session: "ClientSession", msg: Message):
        """列出远程目录内容，路径不安全时返回空列表并附带错误信息。"""
        try:
            data = Protocol.decode_json(msg.payload)
        except ValueError as exc:
            logger.warning("[文件列表] 解析失败 %s: %s", session.display_addr, exc)
            _send_error(session, MsgType.FILE_LIST_RSP, msg.seq_id, str(exc))
            return

        path = os.path.realpath(data.get("path", os.path.expanduser("~")))
        self._server.sig_log.emit(f"[文件列表] {session.display_addr}: {path}")

        if not _is_safe_path(path):
            logger.warning("[文件列表] 路径拒绝 %s: %s", session.display_addr, path)
            session.proto.send_json(
                MsgType.FILE_LIST_RSP,
                {"path": path, "items": [], "error": "路径访问被拒绝"},
                seq_id=msg.seq_id,
            )
            return

        items = list_directory(path)
        session.proto.send_json(
            MsgType.FILE_LIST_RSP,
            {"path": path, "items": items},
            seq_id=msg.seq_id,
        )

    def handle_file_upload_begin(self, session: "ClientSession", msg: Message):
        """
        初始化文件上传会话，打开目标文件句柄。
        若目标路径无写权限或磁盘满，发回错误响应并不建立缓冲区。
        """
        try:
            data = Protocol.decode_json(msg.payload)
        except ValueError as exc:
            logger.warning("[上传开始] 解析失败 %s: %s", session.display_addr, exc)
            return

        filename = data.get("filename", "")
        dest_dir = data.get("dest_dir", os.path.expanduser("~"))
        file_size = data.get("file_size", 0)

        # 去除路径分隔符防止跨目录写入
        safe_filename = os.path.basename(filename)
        if not safe_filename:
            logger.warning("[上传开始] 文件名非法: %r", filename)
            return

        dest_path = os.path.join(dest_dir, safe_filename)

        try:
            fh = open(dest_path, "wb")
        except OSError as exc:
            logger.error("[上传开始] 无法创建目标文件 %s: %s", dest_path, exc)
            self._server.sig_log.emit(
                f"[上传失败] {session.display_addr}: 无法写入 {dest_path} — {exc}"
            )
            session.proto.send_json(
                MsgType.FILE_UPLOAD_END,
                {"success": False, "error": f"目标文件不可写: {exc}"},
                seq_id=msg.seq_id,
            )
            return

        self._upload_buffers[session.display_addr] = {
            "path":     dest_path,
            "size":     file_size,
            "received": 0,
            "file":     fh,
        }
        self._server.sig_log.emit(
            f"[上传开始] {session.display_addr}: {safe_filename} ({file_size} bytes)"
        )

    def handle_file_upload_chunk(self, session: "ClientSession", msg: Message):
        """将分块数据追加写入上传缓冲区对应的文件句柄。"""
        buf = self._upload_buffers.get(session.display_addr)
        if not buf:
            logger.debug("[上传分块] 无对应缓冲区，忽略: %s", session.display_addr)
            return
        try:
            buf["file"].write(msg.payload)
            buf["received"] += len(msg.payload)
        except OSError as exc:
            logger.error("[上传分块] 写入失败 %s: %s", buf["path"], exc)
            # 关闭并清理，后续 END 帧会收到空缓冲区，自然结束
            try:
                buf["file"].close()
            except OSError:
                pass
            self._upload_buffers.pop(session.display_addr, None)

    def handle_file_upload_end(self, session: "ClientSession", msg: Message):
        """关闭文件句柄，向客户端回报上传是否完整。"""
        buf = self._upload_buffers.pop(session.display_addr, None)
        if not buf:
            logger.debug("[上传结束] 无对应缓冲区: %s", session.display_addr)
            return

        try:
            buf["file"].close()
        except OSError as exc:
            logger.warning("[上传结束] 关闭文件句柄失败: %s", exc)

        success = buf["received"] >= buf["size"]
        if not success:
            logger.warning(
                "[上传结束] 数据不完整: 收到 %d / 预期 %d bytes",
                buf["received"], buf["size"],
            )

        session.proto.send_json(
            MsgType.FILE_UPLOAD_END,
            {
                "success": success,
                "path":    buf["path"],
                "message": "上传完成" if success else "上传不完整",
            },
            seq_id=msg.seq_id,
        )
        self._server.sig_log.emit(
            f"[上传{'完成' if success else '不完整'}] {session.display_addr}: {buf['path']}"
        )

    def handle_file_download(self, session: "ClientSession", msg: Message):
        """将本地文件分块发送给控制端，先发 BEGIN 元信息帧，再发 CHUNK 流，最后发 END 帧。"""
        try:
            data = Protocol.decode_json(msg.payload)
        except ValueError as exc:
            logger.warning("[下载] 解析失败 %s: %s", session.display_addr, exc)
            _send_error(session, MsgType.FILE_DOWNLOAD_END, msg.seq_id, str(exc))
            return

        file_path = os.path.realpath(data.get("path", ""))
        self._server.sig_log.emit(f"[下载] {session.display_addr}: {file_path}")

        if not _is_safe_path(file_path):
            logger.warning("[下载] 路径拒绝 %s: %s", session.display_addr, file_path)
            session.proto.send_json(
                MsgType.FILE_DOWNLOAD_END,
                {"success": False, "message": "路径访问被拒绝"},
                seq_id=msg.seq_id,
            )
            return

        if not os.path.isfile(file_path):
            session.proto.send_json(
                MsgType.FILE_DOWNLOAD_END,
                {"success": False, "message": f"文件不存在: {file_path}"},
                seq_id=msg.seq_id,
            )
            return

        file_size = os.path.getsize(file_path)
        filename = os.path.basename(file_path)

        session.proto.send_json(
            MsgType.FILE_DOWNLOAD_BEGIN,
            {"filename": filename, "file_size": file_size},
            seq_id=msg.seq_id,
        )

        try:
            with open(file_path, "rb") as f:
                sent = 0
                while True:
                    chunk = f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    session.proto.send_message(
                        MsgType.FILE_DOWNLOAD_CHUNK, chunk, seq_id=msg.seq_id
                    )
                    sent += len(chunk)

            logger.debug("[下载] 完成 %s，发送 %d bytes", filename, sent)
            session.proto.send_json(
                MsgType.FILE_DOWNLOAD_END,
                {"success": True, "filename": filename, "file_size": file_size},
                seq_id=msg.seq_id,
            )
        except OSError as exc:
            logger.error("[下载] 读取/发送失败 %s: %s", file_path, exc)
            session.proto.send_json(
                MsgType.FILE_DOWNLOAD_END,
                {"success": False, "message": f"传输中断: {exc}"},
                seq_id=msg.seq_id,
            )

    # ------------------------------------------------------------------ #
    #  屏幕截图                                                            #
    # ------------------------------------------------------------------ #

    def handle_screenshot(self, session: "ClientSession", msg: Message):
        """截取被控端屏幕并回传 PNG 数据；无显示服务器时返回错误帧。"""
        self._server.sig_log.emit(f"[截图] {session.display_addr}")
        png_data = take_screenshot()
        if png_data:
            logger.debug("[截图] 大小: %d bytes", len(png_data))
            session.proto.send_message(
                MsgType.SCREENSHOT_RSP, png_data, seq_id=msg.seq_id
            )
        else:
            session.proto.send_json(
                MsgType.SCREENSHOT_RSP,
                {"error": "截图失败，可能无显示服务器"},
                seq_id=msg.seq_id,
            )

    # ------------------------------------------------------------------ #
    #  系统信息 / 进程管理                                                 #
    # ------------------------------------------------------------------ #

    def handle_sysinfo(self, session: "ClientSession", msg: Message):
        """采集系统信息并回传，采集失败时返回包含 error 字段的响应。"""
        self._server.sig_log.emit(f"[系统信息] {session.display_addr}")
        try:
            info = get_system_info()
        except Exception as exc:
            logger.error("[系统信息] 采集失败: %s", exc, exc_info=True)
            info = {"error": str(exc)}
        session.proto.send_json(MsgType.SYSINFO_RSP, info, seq_id=msg.seq_id)

    def handle_process_list(self, session: "ClientSession", msg: Message):
        """获取进程列表并回传。"""
        self._server.sig_log.emit(f"[进程列表] {session.display_addr}")
        try:
            procs = get_process_list()
        except Exception as exc:
            logger.error("[进程列表] 采集失败: %s", exc, exc_info=True)
            procs = []
        session.proto.send_json(
            MsgType.PROC_LIST_RSP, {"processes": procs}, seq_id=msg.seq_id
        )

    def handle_process_kill(self, session: "ClientSession", msg: Message):
        """终止指定 PID 的进程，并将操作结果回传。"""
        try:
            data = Protocol.decode_json(msg.payload)
        except ValueError as exc:
            logger.warning("[终止进程] 解析失败 %s: %s", session.display_addr, exc)
            _send_error(session, MsgType.PROC_KILL_RSP, msg.seq_id, str(exc))
            return

        pid = data.get("pid", 0)
        self._server.sig_log.emit(f"[终止进程] {session.display_addr}: PID {pid}")
        result = kill_process(pid)
        session.proto.send_json(MsgType.PROC_KILL_RSP, result, seq_id=msg.seq_id)

    # ------------------------------------------------------------------ #
    #  即时通信 / 心跳                                                     #
    # ------------------------------------------------------------------ #

    def handle_chat(self, session: "ClientSession", msg: Message):
        """接收控制端聊天消息，转发至 GUI 展示并写入日志。"""
        try:
            data = Protocol.decode_json(msg.payload)
        except ValueError as exc:
            logger.warning("[聊天] 解析失败 %s: %s", session.display_addr, exc)
            return

        text = data.get("message", "")
        self._server.sig_chat_received.emit(session.display_addr, text)
        self._server.sig_log.emit(f"[聊天] {session.display_addr}: {text}")

    def handle_heartbeat(self, session: "ClientSession", msg: Message):
        """更新会话心跳时间戳并回送 ACK，维持连接活性检测。"""
        session.last_heartbeat = time.time()
        try:
            session.proto.send_message(MsgType.HEARTBEAT_ACK, seq_id=msg.seq_id)
        except OSError:
            pass
