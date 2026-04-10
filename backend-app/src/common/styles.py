# -*- coding: utf-8 -*-
"""
设计令牌 (Design Tokens) 与 QSS 样式表 — 遵循 frontend-master 设计红线。

色彩体系: 赛博科技感暗色主题
视觉分层: 背景层(#0D1117) → 内容层(#161B22) → 强调层(#58A6FF)
"""

# ────────────────────────────────────────────────────────────
#  Design Tokens
# ────────────────────────────────────────────────────────────

COLOR_BG_BASE      = "#0D1117"
COLOR_BG_SURFACE   = "#161B22"
COLOR_BG_ELEVATED  = "#1C2333"
COLOR_BORDER       = "#30363D"
COLOR_BORDER_FOCUS = "#58A6FF"

COLOR_PRIMARY      = "#58A6FF"
COLOR_SECONDARY    = "#7C3AED"
COLOR_ACCENT       = "#F78166"
COLOR_SUCCESS      = "#3FB950"
COLOR_WARNING      = "#D29922"
COLOR_ERROR        = "#F85149"

COLOR_TEXT_PRIMARY   = "#C9D1D9"
COLOR_TEXT_SECONDARY = "#8B949E"
COLOR_TEXT_MUTED     = "#6E7681"
COLOR_TEXT_ON_PRIMARY = "#FFFFFF"

FONT_FAMILY = "'JetBrains Mono', 'Noto Sans SC', 'Source Han Sans SC', 'Microsoft YaHei', sans-serif"
FONT_MONO   = "'JetBrains Mono', 'Consolas', 'Courier New', monospace"

RADIUS_SM = "4px"
RADIUS_MD = "6px"
RADIUS_LG = "8px"

# ────────────────────────────────────────────────────────────
#  全局 QSS 样式表
# ────────────────────────────────────────────────────────────

GLOBAL_QSS = f"""
/* ═══ 全局基础 ═══ */
QWidget {{
    background-color: {COLOR_BG_BASE};
    color: {COLOR_TEXT_PRIMARY};
    font-family: {FONT_FAMILY};
    font-size: 13px;
}}

QMainWindow {{
    background-color: {COLOR_BG_BASE};
}}

/* ═══ 标签 ═══ */
QLabel {{
    background: transparent;
    color: {COLOR_TEXT_PRIMARY};
    padding: 0;
}}

QLabel[class="heading"] {{
    font-size: 16px;
    font-weight: 700;
    color: {COLOR_TEXT_PRIMARY};
}}

QLabel[class="secondary"] {{
    color: {COLOR_TEXT_SECONDARY};
    font-size: 12px;
}}

/* ═══ 按钮 ═══ */
QPushButton {{
    background-color: {COLOR_PRIMARY};
    color: {COLOR_TEXT_ON_PRIMARY};
    border: none;
    border-radius: {RADIUS_MD};
    padding: 6px 16px;
    font-weight: 600;
    font-size: 13px;
    min-height: 28px;
}}

QPushButton:hover {{
    background-color: #79B8FF;
}}

QPushButton:pressed {{
    background-color: #3D8BFD;
}}

QPushButton:disabled {{
    background-color: {COLOR_BG_ELEVATED};
    color: {COLOR_TEXT_MUTED};
}}

QPushButton[class="danger"] {{
    background-color: {COLOR_ERROR};
}}

QPushButton[class="danger"]:hover {{
    background-color: #FF6E6E;
}}

QPushButton[class="secondary"] {{
    background-color: {COLOR_BG_ELEVATED};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
}}

QPushButton[class="secondary"]:hover {{
    background-color: #252D3A;
    border-color: {COLOR_TEXT_MUTED};
}}

/* ═══ 输入框 ═══ */
QLineEdit {{
    background-color: {COLOR_BG_BASE};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_MD};
    padding: 6px 10px;
    font-size: 13px;
    min-height: 28px;
    selection-background-color: {COLOR_PRIMARY};
}}

QLineEdit:focus {{
    border-color: {COLOR_BORDER_FOCUS};
}}

QLineEdit:disabled {{
    background-color: {COLOR_BG_ELEVATED};
    color: {COLOR_TEXT_MUTED};
}}

/* ═══ 文本编辑区 ═══ */
QTextEdit, QPlainTextEdit {{
    background-color: {COLOR_BG_BASE};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_LG};
    padding: 8px;
    font-family: {FONT_MONO};
    font-size: 13px;
    selection-background-color: {COLOR_PRIMARY};
}}

QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {COLOR_BORDER_FOCUS};
}}

/* ═══ Tab 控件 — 完整子部件声明 ═══ */
QTabWidget::pane {{
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_LG};
    background-color: {COLOR_BG_SURFACE};
    top: -1px;
}}

QTabWidget::tab-bar {{
    alignment: left;
}}

QTabBar::tab {{
    background-color: transparent;
    color: {COLOR_TEXT_SECONDARY};
    padding: 8px 18px;
    border: none;
    border-bottom: 2px solid transparent;
    font-size: 13px;
    font-weight: 500;
    min-width: 80px;
}}

QTabBar::tab:selected {{
    color: {COLOR_PRIMARY};
    border-bottom: 2px solid {COLOR_PRIMARY};
}}

QTabBar::tab:hover:!selected {{
    color: {COLOR_TEXT_PRIMARY};
    background-color: rgba(88, 166, 255, 0.06);
}}

QTabBar::tear {{
    width: 0;
}}

QTabBar::scroller {{
    width: 32px;
}}

/* ═══ 表格 ═══ */
QTableWidget {{
    background-color: {COLOR_BG_SURFACE};
    alternate-background-color: {COLOR_BG_ELEVATED};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_LG};
    gridline-color: {COLOR_BORDER};
    font-size: 12px;
}}

QTableWidget::item {{
    padding: 4px 8px;
}}

QTableWidget::item:selected {{
    background-color: rgba(88, 166, 255, 0.15);
    color: {COLOR_PRIMARY};
}}

QHeaderView {{
    background-color: {COLOR_BG_SURFACE};
}}

QHeaderView::section {{
    background-color: {COLOR_BG_ELEVATED};
    color: {COLOR_TEXT_SECONDARY};
    border: none;
    border-bottom: 1px solid {COLOR_BORDER};
    border-right: 1px solid {COLOR_BORDER};
    padding: 6px 8px;
    font-weight: 600;
    font-size: 12px;
}}

QHeaderView::down-arrow {{
    width: 10px;
    height: 10px;
    subcontrol-position: center right;
    subcontrol-origin: padding;
}}

QHeaderView::up-arrow {{
    width: 10px;
    height: 10px;
    subcontrol-position: center right;
    subcontrol-origin: padding;
}}

/* ═══ 滚动条 — 完整子部件声明 ═══ */
QScrollBar:vertical {{
    background: {COLOR_BG_BASE};
    width: 8px;
    border-radius: 4px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background: {COLOR_TEXT_MUTED};
    min-height: 30px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical:hover {{
    background: {COLOR_TEXT_SECONDARY};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
    background: none;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: none;
}}

QScrollBar:horizontal {{
    background: {COLOR_BG_BASE};
    height: 8px;
    border-radius: 4px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background: {COLOR_TEXT_MUTED};
    min-width: 30px;
    border-radius: 4px;
}}

QScrollBar::handle:horizontal:hover {{
    background: {COLOR_TEXT_SECONDARY};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
    background: none;
}}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: none;
}}

/* ═══ 进度条 ═══ */
QProgressBar {{
    background-color: {COLOR_BG_ELEVATED};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_SM};
    text-align: center;
    color: {COLOR_TEXT_PRIMARY};
    font-size: 11px;
    min-height: 18px;
    max-height: 18px;
}}

QProgressBar::chunk {{
    background-color: {COLOR_PRIMARY};
    border-radius: 3px;
}}

/* ═══ ComboBox — 完整子部件声明 ═══ */
QComboBox {{
    background-color: {COLOR_BG_BASE};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_MD};
    padding: 5px 10px;
    min-height: 28px;
    font-size: 13px;
}}

QComboBox:focus {{
    border-color: {COLOR_BORDER_FOCUS};
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid {COLOR_BORDER};
    border-top-right-radius: {RADIUS_MD};
    border-bottom-right-radius: {RADIUS_MD};
}}

QComboBox::down-arrow {{
    width: 10px;
    height: 10px;
}}

QComboBox QAbstractItemView {{
    background-color: {COLOR_BG_SURFACE};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    selection-background-color: rgba(88, 166, 255, 0.15);
    selection-color: {COLOR_PRIMARY};
    padding: 4px;
}}

/* ═══ CheckBox — 完整子部件声明 ═══ */
QCheckBox {{
    color: {COLOR_TEXT_PRIMARY};
    spacing: 8px;
    font-size: 13px;
}}

QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {COLOR_BORDER};
    border-radius: 3px;
    background: {COLOR_BG_BASE};
}}

QCheckBox::indicator:unchecked {{
    background: {COLOR_BG_BASE};
}}

QCheckBox::indicator:checked {{
    background: {COLOR_PRIMARY};
    border-color: {COLOR_PRIMARY};
}}

QCheckBox::indicator:indeterminate {{
    background: {COLOR_TEXT_MUTED};
    border-color: {COLOR_TEXT_MUTED};
}}

/* ═══ SpinBox — 完整子部件声明 ═══ */
QSpinBox {{
    background-color: {COLOR_BG_BASE};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_MD};
    padding: 4px 8px;
    font-size: 13px;
    min-height: 28px;
}}

QSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid {COLOR_BORDER};
    border-top-right-radius: {RADIUS_MD};
}}

QSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 20px;
    border-left: 1px solid {COLOR_BORDER};
    border-bottom-right-radius: {RADIUS_MD};
}}

QSpinBox::up-arrow {{
    width: 8px;
    height: 8px;
}}

QSpinBox::down-arrow {{
    width: 8px;
    height: 8px;
}}

/* ═══ 分组框 ═══ */
QGroupBox {{
    background-color: {COLOR_BG_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_LG};
    margin-top: 16px;
    padding: 16px 12px 12px 12px;
    font-size: 13px;
    font-weight: 600;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 8px;
    color: {COLOR_TEXT_SECONDARY};
}}

/* ═══ 分割器 ═══ */
QSplitter::handle {{
    background-color: {COLOR_BORDER};
}}

QSplitter::handle:horizontal {{
    width: 1px;
}}

QSplitter::handle:vertical {{
    height: 1px;
}}

/* ═══ 状态栏 ═══ */
QStatusBar {{
    background-color: {COLOR_BG_SURFACE};
    color: {COLOR_TEXT_SECONDARY};
    border-top: 1px solid {COLOR_BORDER};
    font-size: 12px;
}}

/* ═══ 工具提示 ═══ */
QToolTip {{
    background-color: {COLOR_BG_ELEVATED};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_SM};
    padding: 4px 8px;
    font-size: 12px;
}}

/* ═══ 菜单 ═══ */
QMenuBar {{
    background-color: {COLOR_BG_SURFACE};
    color: {COLOR_TEXT_PRIMARY};
    border-bottom: 1px solid {COLOR_BORDER};
}}

QMenuBar::item:selected {{
    background-color: rgba(88, 166, 255, 0.1);
}}

QMenu {{
    background-color: {COLOR_BG_SURFACE};
    color: {COLOR_TEXT_PRIMARY};
    border: 1px solid {COLOR_BORDER};
    border-radius: {RADIUS_MD};
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 24px 6px 12px;
    border-radius: {RADIUS_SM};
}}

QMenu::item:selected {{
    background-color: rgba(88, 166, 255, 0.15);
    color: {COLOR_PRIMARY};
}}

QMenu::separator {{
    height: 1px;
    background: {COLOR_BORDER};
    margin: 4px 8px;
}}
"""
