# 项目设计文档 - RemoteForge 远程控制系统

## 1. 系统架构

```mermaid
flowchart TD
    subgraph Client["控制端 (Client)"]
        CG[PySide6 GUI]
        CC[ClientCore 网络层]
        CG --> CC
    end

    subgraph Server["被控端 (Server)"]
        SG[PySide6 GUI]
        SC[ServerCore 网络层]
        HM[Handler 模块组]
        SG --> SC
        SC --> HM
    end

    CC <-->|自定义 RCTP 协议<br/>TCP Socket| SC

    subgraph Handlers["Handler 模块"]
        H1[认证处理器]
        H2[命令执行器]
        H3[文件传输器]
        H4[屏幕截图器]
        H5[系统信息采集]
        H6[进程管理器]
        H7[聊天通信器]
    end

    HM --> H1
    HM --> H2
    HM --> H3
    HM --> H4
    HM --> H5
    HM --> H6
    HM --> H7
```

## 2. 数据模型

本项目为纯前端桌面应用（无数据库），数据在运行时通过 TCP Socket 在客户端与服务端之间传递。

### 核心数据结构

| 数据结构 | 用途 | 字段 |
|----------|------|------|
| Message | 协议消息帧 | magic, msg_type, seq_id, length, payload |
| AuthPayload | 认证请求/响应 | password_hash / success, message |
| FileInfo | 文件列表项 | name, size, is_dir, modified_time |
| ProcessInfo | 进程信息 | pid, name, cpu_percent, memory_mb, status |
| SystemInfo | 系统信息 | os, hostname, cpu, memory, disk, network, uptime |

### 自定义协议 RCTP (Remote Control Transfer Protocol)

```
┌──────────┬──────────┬──────────┬──────────┬──────────────────┐
│ MAGIC    │ TYPE     │ SEQ_ID   │ LENGTH   │ PAYLOAD          │
│ 4 bytes  │ 1 byte   │ 4 bytes  │ 4 bytes  │ LENGTH bytes     │
│ "RCTP"   │ MsgType  │ uint32   │ uint32   │ JSON/Binary      │
└──────────┴──────────┴──────────┴──────────┴──────────────────┘
Header = 13 bytes
```

## 3. 接口清单

### 消息类型（协议接口）

| 类型码 | 名称 | 方向 | 描述 |
|--------|------|------|------|
| 0x01 | AUTH_REQ | Client→Server | 认证请求，携带密码哈希 |
| 0x02 | AUTH_RSP | Server→Client | 认证响应，返回成功/失败 |
| 0x10 | CMD_REQ | Client→Server | 执行远程命令 |
| 0x11 | CMD_RSP | Server→Client | 命令执行结果 |
| 0x20 | FILE_LIST_REQ | Client→Server | 请求目录文件列表 |
| 0x21 | FILE_LIST_RSP | Server→Client | 文件列表数据 |
| 0x22 | FILE_UPLOAD_BEGIN | Client→Server | 文件上传开始 |
| 0x23 | FILE_UPLOAD_CHUNK | Client→Server | 文件分块数据 |
| 0x24 | FILE_UPLOAD_END | Client→Server | 文件上传结束 |
| 0x25 | FILE_DOWNLOAD_REQ | Client→Server | 文件下载请求 |
| 0x26 | FILE_DOWNLOAD_BEGIN | Server→Client | 文件下载开始 |
| 0x27 | FILE_DOWNLOAD_CHUNK | Server→Client | 文件分块数据 |
| 0x28 | FILE_DOWNLOAD_END | Server→Client | 文件下载结束 |
| 0x30 | SCREENSHOT_REQ | Client→Server | 请求截图 |
| 0x31 | SCREENSHOT_RSP | Server→Client | 截图数据(PNG) |
| 0x40 | SYSINFO_REQ | Client→Server | 请求系统信息 |
| 0x41 | SYSINFO_RSP | Server→Client | 系统信息JSON |
| 0x50 | PROC_LIST_REQ | Client→Server | 请求进程列表 |
| 0x51 | PROC_LIST_RSP | Server→Client | 进程列表JSON |
| 0x52 | PROC_KILL_REQ | Client→Server | 终止进程 |
| 0x53 | PROC_KILL_RSP | Server→Client | 终止结果 |
| 0x60 | CHAT_MSG | 双向 | 聊天消息 |
| 0xF0 | HEARTBEAT | Client→Server | 心跳包 |
| 0xF1 | HEARTBEAT_ACK | Server→Client | 心跳应答 |
| 0xFF | DISCONNECT | 双向 | 断开连接 |

## 4. 页面清单

### 被控端（Server）界面

| 页面/面板 | 功能描述 |
|-----------|----------|
| 主控台 | 显示服务器运行状态、监听端口、连接数 |
| 连接管理面板 | 已连接客户端列表（IP、连接时间、认证状态） |
| 活动日志面板 | 实时显示所有操作日志（命令执行、文件传输、截图等） |
| 设置面板 | 配置监听端口、认证密码、自启动选项 |

### 控制端（Client）界面

| 页面/标签 | 功能描述 |
|-----------|----------|
| 连接栏 | 输入目标 IP/端口/密码，连接/断开按钮 |
| 命令执行 Tab | 远程命令输入与输出终端模拟器 |
| 文件管理 Tab | 远程文件浏览、上传、下载、进度条 |
| 屏幕截图 Tab | 实时截图查看、自动刷新、保存本地 |
| 系统信息 Tab | CPU/内存/磁盘/网络信息仪表盘 |
| 进程管理 Tab | 远程进程列表、搜索过滤、终止进程 |
| 即时通信 Tab | 简易聊天面板，支持双向文字通信 |

## 5. 示例数据规划

本项目为纯前端桌面应用，使用内置 Mock 数据供首次运行时展示。

- **系统信息模块**：预置一组典型系统信息 Mock 数据（CPU i7-12700K, 32GB RAM, 512GB SSD 等）
- **进程列表模块**：预置 8 条典型进程 Mock 数据（python, chrome, explorer, svchost 等）
- **文件列表模块**：预置 6 条典型文件/目录 Mock 数据（Documents/, Desktop/, config.txt 等）
- **命令执行模块**：预置 3 条历史命令 Mock（whoami, ipconfig, systeminfo）
- **聊天模块**：预置 3 条欢迎消息

Mock 数据在各 Tab 的初始化代码中内联注入，打开即有内容。

## 6. 前端设计规范（PySide6 桌面应用适配）

### 6.1 设计方向
- 美学风格：赛博科技感 (Cyber-Tech) — 深色主题、霓虹强调色、终端质感
- 设计关键词：暗夜操控、精密仪表、科技利落、信息密集、专业工具
- 情绪参考：类似 VS Code Dark、Hyper Terminal、Grafana Dark 的专业工具美感

### 6.2 色彩体系
- **主色 (Primary)**：`#58A6FF` — 天际蓝，用于主要按钮、选中态、重要信息
- **辅色 (Secondary)**：`#7C3AED` — 星空紫，用于标签、次要操作
- **强调色 (Accent)**：`#F78166` — 琥珀橙，用于警示、高亮、通知徽标
- **成功色 (Success)**：`#3FB950` — 翠绿
- **警告色 (Warning)**：`#D29922` — 琥珀金
- **错误色 (Error)**：`#F85149` — 珊瑚红
- **信息色 (Info)**：`#58A6FF` — 同主色

中性色阶梯（基于 GitHub Dark）：
- 50: `#F0F6FC` / 100: `#C9D1D9` / 200: `#B1BAC4`
- 300: `#8B949E` / 400: `#6E7681` / 500: `#484F58`
- 600: `#30363D` / 700: `#21262D` / 800: `#161B22`
- 900: `#0D1117` / 950: `#010409`

60-30-10 法则：60% 深色背景 (#0D1117) / 30% 内容卡片 (#161B22) / 10% 强调色 (#58A6FF)

### 6.3 字体体系
- **标题字体**：JetBrains Mono（科技感等宽字体，用于标题和标签）
- **正文字体**：Noto Sans SC / Source Han Sans（中文内容）+ JetBrains Mono（英文/数字）
- **终端字体**：JetBrains Mono（命令输入输出）
- 字号阶梯：xs(11px) / sm(12px) / base(13px) / lg(14px) / xl(16px) / 2xl(20px) / 3xl(24px)
- 行高：正文 1.5 / 标题 1.2
- 字重：Regular(400) / Medium(500) / Bold(700)

### 6.4 间距与布局
- 基准单位：4px
- 间距阶梯：4 / 8 / 12 / 16 / 24 / 32
- 主布局：左侧导航(固定宽度) + 右侧内容区(自适应)
- 内容卡片内边距：16px
- 卡片间距：12px

### 6.5 组件规范
- 圆角：sm(4px) / md(6px) / lg(8px) / xl(12px)
- 卡片：背景 #161B22，边框 1px solid #30363D，圆角 8px
- 按钮：高度 32px，圆角 6px，hover 亮度提升 10%
- 输入框：背景 #0D1117，边框 #30363D，focus 边框 #58A6FF
- 标签页：底部指示线 2px #58A6FF

### 6.6 动效规范
- 过渡时长：快(100ms) / 中(200ms) / 慢(350ms)
- 缓动函数：QEasingCurve.OutCubic（大部分过渡）/ QEasingCurve.InOutQuart（页面切换）
- 页面级：Tab 切换淡入淡出，窗口首次显示缩放入场
- 区块级：日志条目滑入，列表项交错入场
- 元素级：按钮 hover 颜色过渡，输入框 focus 边框动画，进度条平滑动画

### 6.7 平台适配说明
- 目标平台：Windows / macOS / Linux 桌面环境
- 使用 PySide6 (Qt 6) 确保跨平台一致性
- QSS 样式表统一主题，遵循 Qt QSS 子部件完整声明规范
- 窗口最小尺寸：1024×680，支持窗口缩放
- macOS 适配：原生标题栏，系统菜单栏
- 高 DPI 支持：通过 Qt 自动 DPI 缩放

### 6.8 图片与媒体资源清单
- 本项目为工具型桌面应用，主要使用 SVG 图标而非图片
- 图标来源：通过 QSS/QPainter 绘制几何图标（无需外部图片资源）
- 应用图标：在代码中通过 QPainter 动态生成（远程控制主题，蓝色调）
