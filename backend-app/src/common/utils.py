# -*- coding: utf-8 -*-
"""
公用工具函数 — 系统信息采集、进程管理、屏幕截图、密码哈希等。
"""

import hashlib
import io
import os
import platform
import time
import logging
from typing import List, Dict, Any

import psutil

logger = logging.getLogger(__name__)

# Windows 使用 C:\，POSIX 使用 /
_DISK_ROOT = os.path.splitdrive(os.path.abspath(__file__))[0] + os.sep \
    if platform.system() == "Windows" else "/"


def hash_password(password: str) -> str:
    """对密码做 SHA-256 哈希，返回十六进制字符串。"""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def format_size(size_bytes: int) -> str:
    """将字节数转为人类可读格式（B / KB / MB / GB / TB / PB）。"""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def get_system_info() -> Dict[str, Any]:
    """
    采集当前系统的硬件与运行时信息。
    各 psutil 调用均有独立保护，单项失败不影响其他字段。
    """
    cpu_freq = None
    try:
        cpu_freq = psutil.cpu_freq()
    except Exception:
        pass

    try:
        mem = psutil.virtual_memory()
        mem_total = format_size(mem.total)
        mem_used = format_size(mem.used)
        mem_percent = mem.percent
    except Exception:
        mem_total = mem_used = "N/A"
        mem_percent = 0

    try:
        disk = psutil.disk_usage(_DISK_ROOT)
        disk_total = format_size(disk.total)
        disk_used = format_size(disk.used)
        disk_percent = disk.percent
    except Exception as exc:
        logger.warning("磁盘信息采集失败: %s", exc)
        disk_total = disk_used = "N/A"
        disk_percent = 0

    try:
        net = psutil.net_if_addrs()
        net_addrs: Dict[str, str] = {}
        for iface, addrs in net.items():
            for addr in addrs:
                if addr.family.name == "AF_INET":
                    net_addrs[iface] = addr.address
    except Exception:
        net_addrs = {}

    try:
        boot = psutil.boot_time()
        uptime_sec = int(time.time() - boot)
        hours, remainder = divmod(uptime_sec, 3600)
        minutes, seconds = divmod(remainder, 60)
        uptime_str = f"{hours}h {minutes}m {seconds}s"
    except Exception:
        uptime_str = "N/A"

    try:
        cpu_percent = psutil.cpu_percent(interval=0.5)
    except Exception:
        cpu_percent = 0

    return {
        "os": f"{platform.system()} {platform.release()}",
        "hostname": platform.node(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
        "cpu_model": platform.processor() or "N/A",
        "cpu_cores_physical": psutil.cpu_count(logical=False),
        "cpu_cores_logical": psutil.cpu_count(logical=True),
        "cpu_freq_mhz": round(cpu_freq.current, 1) if cpu_freq else 0,
        "cpu_percent": cpu_percent,
        "memory_total": mem_total,
        "memory_used": mem_used,
        "memory_percent": mem_percent,
        "disk_total": disk_total,
        "disk_used": disk_used,
        "disk_percent": disk_percent,
        "network_interfaces": net_addrs,
        "uptime": uptime_str,
    }


def get_process_list() -> List[Dict[str, Any]]:
    """
    获取当前运行中的进程列表，按 CPU 占用率降序排列。
    访问受限或进程已退出时跳过该条目。
    """
    procs = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent",
                                      "memory_info", "status", "username"]):
        try:
            info = proc.info
            mem_mb = (
                round(info["memory_info"].rss / (1024 * 1024), 1)
                if info.get("memory_info") else 0
            )
            procs.append({
                "pid":         info["pid"],
                "name":        info["name"] or "N/A",
                "cpu_percent": info.get("cpu_percent", 0) or 0,
                "memory_mb":   mem_mb,
                "status":      info.get("status", "unknown"),
                "username":    info.get("username", "N/A") or "N/A",
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
        except Exception as exc:
            logger.debug("跳过进程 %s: %s", proc.pid, exc)
            continue

    procs.sort(key=lambda p: p["cpu_percent"], reverse=True)
    logger.debug("进程列表采集完成，共 %d 条", len(procs))
    return procs


def take_screenshot() -> bytes:
    """
    截取当前屏幕，返回 PNG 字节流；截图失败时返回空字节。
    Linux 无显示服务器（headless）时会截图失败，属于预期行为。
    """
    try:
        from PIL import ImageGrab
        img = ImageGrab.grab()
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        data = buf.getvalue()
        logger.debug("截图成功，大小: %s", format_size(len(data)))
        return data
    except Exception as exc:
        logger.error("截图失败: %s", exc, exc_info=True)
        return b""


def list_directory(path: str) -> List[Dict[str, Any]]:
    """
    列出指定目录的文件与子目录，无权限访问的条目以零填充而非丢弃。
    返回列表：目录优先，同类按文件名不区分大小写排序。
    """
    items = []
    try:
        for entry in os.scandir(path):
            try:
                stat = entry.stat()
                items.append({
                    "name":     entry.name,
                    "is_dir":   entry.is_dir(),
                    "size":     stat.st_size if not entry.is_dir() else 0,
                    "modified": int(stat.st_mtime),
                })
            except (PermissionError, OSError):
                items.append({
                    "name":     entry.name,
                    "is_dir":   entry.is_dir(),
                    "size":     0,
                    "modified": 0,
                })
    except PermissionError:
        logger.warning("无权限访问目录: %s", path)
    except FileNotFoundError:
        logger.warning("目录不存在: %s", path)
    except OSError as exc:
        logger.error("列目录失败 %s: %s", path, exc)

    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return items


def kill_process(pid: int) -> Dict[str, Any]:
    """
    终止指定 PID 的进程。先发 SIGTERM，若 5 秒内未退出则升级为 SIGKILL。
    返回包含 success 和 message 字段的结果字典。
    """
    try:
        proc = psutil.Process(pid)
        name = proc.name()
        proc.terminate()
        proc.wait(timeout=5)
        logger.info("进程 %s (PID %d) 已终止", name, pid)
        return {"success": True, "message": f"进程 {name} (PID {pid}) 已终止"}
    except psutil.NoSuchProcess:
        return {"success": False, "message": f"进程 PID {pid} 不存在"}
    except psutil.AccessDenied:
        return {"success": False, "message": f"无权限终止进程 PID {pid}"}
    except psutil.TimeoutExpired:
        try:
            psutil.Process(pid).kill()
            logger.info("进程 PID %d 已强制终止 (SIGKILL)", pid)
            return {"success": True, "message": f"进程 PID {pid} 已强制终止"}
        except psutil.NoSuchProcess:
            # SIGTERM 后进程已退出，竞态情况视为成功
            return {"success": True, "message": f"进程 PID {pid} 已退出"}
        except Exception as exc:
            logger.error("强制终止 PID %d 失败: %s", pid, exc)
            return {"success": False, "message": f"强制终止失败: {exc}"}
    except Exception as exc:
        logger.error("终止进程 PID %d 时发生未知错误: %s", pid, exc, exc_info=True)
        return {"success": False, "message": str(exc)}
