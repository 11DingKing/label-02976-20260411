# RemoteForge — 远程控制系统

基于 Python + PySide6 的跨平台远程控制桌面应用，包含被控端（Server）和控制端（Client），支持远程命令执行、文件传输、屏幕截图、系统信息采集、进程管理、即时通信六大功能模块。

## 1. How to Run

### 快速启动（推荐）

**Linux / macOS:**
```bash
chmod +x start.sh
./start.sh
```

**Windows:**
```bash
start.bat
```

### 手动启动

```bash
cd backend-app

# 创建虚拟环境（首次）
python3 -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate.bat     # Windows

# 安装依赖
pip install -r requirements.txt

# 启动被控端
python run_server.py

# 启动控制端（新终端窗口）
python run_client.py
```

### 使用步骤

1. 先在被控端机器上启动 `run_server.py`，设置监听端口和认证密码，点击「启动服务」
2. 在控制端机器上启动 `run_client.py`，输入被控端 IP、端口和密码，点击「连接」
3. 连接成功后通过六个功能标签页进行远程操作

## 2. Services

| 组件 | 说明 | 默认端口 |
|------|------|----------|
| 被控端 (Server) | 运行在被控机器上，接收并执行远程指令 | 29847 |
| 控制端 (Client) | 运行在控制机器上，发送指令并查看结果 | — |

> 通信协议: RCTP（Remote Control Transfer Protocol），基于 TCP Socket 的自定义二进制协议，固定 13 字节头 + 变长 payload，支持粘包处理和大文件分块传输。

## 3. 测试账号

本项目使用密码认证机制（非用户名密码体系）：

| 项目 | 默认值 | 说明 |
|------|--------|------|
| 认证密码 | remoteforge | 被控端和控制端需使用相同密码 |
| 监听端口 | 29847 | 可在被控端界面修改 |

## 4. 题目内容

python制作远程控制程序

## 5. 项目结构

```
label-02976/
├── backend-app/                # 主应用目录
│   ├── src/
│   │   ├── common/              # 公共模块
│   │   │   ├── protocol.py      # RCTP 自定义二进制协议
│   │   │   ├── constants.py     # 全局常量
│   │   │   ├── utils.py         # 工具函数（截图/系统信息/进程管理）
│   │   │   └── styles.py        # QSS 设计令牌与样式表
│   │   ├── server/              # 被控端
│   │   │   ├── server_core.py   # 服务端网络引擎（多客户端/心跳）
│   │   │   ├── handlers.py      # 请求处理器集合
│   │   │   └── main_window.py   # 被控端 GUI
│   │   └── client/              # 控制端
│   │       ├── client_core.py   # 客户端网络引擎
│   │       ├── main_window.py   # 控制端主窗口
│   │       └── tabs/            # 功能标签页
│   │           ├── command_tab.py    # 命令执行
│   │           ├── file_tab.py       # 文件管理
│   │           ├── screenshot_tab.py # 屏幕截图
│   │           ├── sysinfo_tab.py    # 系统信息
│   │           ├── process_tab.py    # 进程管理
│   │           └── chat_tab.py       # 即时通信
│   ├── run_server.py            # 被控端入口
│   ├── run_client.py            # 控制端入口
│   └── requirements.txt         # Python 依赖
├── docs/
│   └── project_design.md        # 项目设计文档
├── start.sh                     # Linux/macOS 一键启动脚本
├── start.bat                    # Windows 一键启动脚本
├── README.md                    # 本文件
└── .gitignore
```

## 6. 功能清单

### 核心功能
- [x] **连接认证**: SHA-256 密码哈希认证，超时自动断开
- [x] **远程命令执行**: 实时终端模拟，支持命令历史和滚动输出
- [x] **文件管理**: 远程目录浏览、文件上传、文件下载，支持分块传输和进度显示
- [x] **屏幕截图**: 远程桌面截图查看，支持自动定时刷新和本地保存
- [x] **系统信息**: CPU/内存/磁盘/网络实时仪表盘
- [x] **进程管理**: 远程进程列表、搜索过滤、终止进程
- [x] **即时通信**: 双向文字聊天

### 网络架构
- [x] **RCTP 自定义协议**: 固定头 + 长度字段，解决粘包问题
- [x] **大文件分块传输**: 64KB 分块 + 进度反馈
- [x] **多客户端并发**: threading 多线程处理
- [x] **心跳检测**: 15 秒间隔心跳 + 45 秒超时断连
- [x] **线程安全发送**: 发送锁保护避免并发写入混乱

### GUI 品质
- [x] **暗色主题**: 赛博科技感设计系统 (Design Tokens + QSS)
- [x] **视觉分层**: 背景层 → 内容层 → 强调层
- [x] **交互反馈**: Toast 通知、按钮状态、进度条
- [x] **跨平台**: Windows / macOS / Linux

## 7. 开发与数据说明

本项目各功能标签页在未连接状态下显示内置 Mock 数据，用于演示界面布局和交互效果：
- **数据来源**: 各 Tab 模块内的内联常量数据
- **用途**: 开发调试、界面预览
- **生产环境**: 连接被控端后将自动获取真实远程数据，替代 Mock 数据

## 编码说明

本项目所有文件使用 UTF-8 编码，确保中文正常显示：
- 源代码: UTF-8 without BOM，文件头 `# -*- coding: utf-8 -*-`
- 启动脚本: `start.sh` 设置 `LANG=zh_CN.UTF-8`，`start.bat` 设置 `chcp 65001`
