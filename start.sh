#!/bin/bash
set -e
cd "$(dirname "$0")"

export LANG=zh_CN.UTF-8
export LC_ALL=zh_CN.UTF-8

# =====================================================
# 版本要求配置
# =====================================================
REQUIRED_PYTHON_VERSION="3.11.0"
TARGET_PYTHON_VERSION="3.12"
REQUIRED_PIP_VERSION="23.0.0"
APP_NAME="RemoteForge"
VENV_DIR="backend-app/.venv"
# =====================================================

echo "============================================"
echo "  $APP_NAME - 一键启动脚本"
echo "  版本管理 + 自动升级"
echo "============================================"
echo ""

command_exists() {
    command -v "$1" >/dev/null 2>&1
}

version_gte() {
    local v1=$(echo "$1" | sed 's/^v//' | sed 's/[^0-9.]//g')
    local v2=$(echo "$2" | sed 's/^v//' | sed 's/[^0-9.]//g')
    if [[ "$(printf '%s\n%s' "$v2" "$v1" | sort -V | head -n1)" == "$v2" ]]; then
        return 0
    else
        return 1
    fi
}

print_ok() { echo "  ✓ $1"; }
print_fail() { echo "  ✗ $1"; }
print_info() { echo "  → $1"; }
print_warn() { echo "  ⚠️  $1"; }

# =====================================================
# Step 0: macOS 检测 Homebrew
# =====================================================
install_homebrew() {
    if [[ "$OSTYPE" != "darwin"* ]]; then
        return 0
    fi
    echo "[0/3] 检测包管理器 Homebrew..."
    if command_exists brew; then
        print_ok "Homebrew 已安装"
        return 0
    fi
    print_fail "Homebrew 未安装"
    print_info "正在安装 Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    if [[ -f "/opt/homebrew/bin/brew" ]]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
    elif [[ -f "/usr/local/bin/brew" ]]; then
        eval "$(/usr/local/bin/brew shellenv)"
    fi
    print_ok "Homebrew 安装完成"
}

# =====================================================
# Step 1: 检测/安装 Python
# =====================================================
install_or_upgrade_python() {
    echo "[1/3] 检测 Python 环境..."

    local python_cmd=""
    local current_version=""

    if command_exists python3; then
        python_cmd="python3"
    elif command_exists python; then
        python_cmd="python"
    fi

    if [[ -n "$python_cmd" ]]; then
        current_version=$($python_cmd --version 2>&1 | awk '{print $2}')
        if version_gte "$current_version" "$REQUIRED_PYTHON_VERSION"; then
            print_ok "Python $current_version 已安装（满足 >= $REQUIRED_PYTHON_VERSION）"
        else
            print_warn "Python $current_version 版本过低（需要 >= $REQUIRED_PYTHON_VERSION）"
            python_cmd=""
        fi
    else
        print_fail "Python 未安装"
    fi

    if [[ -z "$python_cmd" ]]; then
        print_info "正在安装 Python $TARGET_PYTHON_VERSION..."
        if [[ "$OSTYPE" == "darwin"* ]]; then
            install_homebrew
            brew install python@$TARGET_PYTHON_VERSION
            brew link --overwrite python@$TARGET_PYTHON_VERSION 2>/dev/null || true
            python_cmd="python$TARGET_PYTHON_VERSION"
        elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
            if command_exists apt-get; then
                sudo apt-get update
                sudo apt-get install -y python${TARGET_PYTHON_VERSION} python${TARGET_PYTHON_VERSION}-pip python${TARGET_PYTHON_VERSION}-venv
                python_cmd="python${TARGET_PYTHON_VERSION}"
            fi
        fi
        print_ok "Python 安装完成"
    fi

    # 创建/激活虚拟环境
    echo ""
    echo "     配置 Python 虚拟环境..."
    if [[ ! -d "$VENV_DIR" ]]; then
        print_info "创建虚拟环境: $VENV_DIR"
        $python_cmd -m venv "$VENV_DIR"
        print_ok "虚拟环境创建完成"
    else
        print_ok "虚拟环境已存在: $VENV_DIR"
    fi

    print_info "激活虚拟环境..."
    source "$VENV_DIR/bin/activate"
    print_ok "虚拟环境已激活"

    # 升级 pip
    local venv_pip="$VENV_DIR/bin/pip"
    local pip_version=$($venv_pip --version | awk '{print $2}')
    if ! version_gte "$pip_version" "$REQUIRED_PIP_VERSION"; then
        print_info "升级 pip..."
        $venv_pip install --upgrade pip -q
    fi
    print_ok "pip 已就绪"
}

# =====================================================
# Step 2: 安装项目依赖
# =====================================================
install_dependencies() {
    echo ""
    echo "[2/3] 安装项目依赖..."
    local venv_pip="$VENV_DIR/bin/pip"
    local req_file="backend-app/requirements.txt"

    if [[ -f "$req_file" ]]; then
        local needs_install=true
        if [[ -f "$VENV_DIR/.requirements.hash" ]]; then
            local current_hash=$(md5sum "$req_file" 2>/dev/null || md5 -q "$req_file" 2>/dev/null)
            local saved_hash=$(cat "$VENV_DIR/.requirements.hash")
            if [[ "$current_hash" == "$saved_hash" ]]; then
                print_ok "依赖已安装且为最新"
                needs_install=false
            fi
        fi

        if $needs_install; then
            $venv_pip install -r "$req_file" -q
            md5sum "$req_file" 2>/dev/null > "$VENV_DIR/.requirements.hash" || \
            md5 -q "$req_file" 2>/dev/null > "$VENV_DIR/.requirements.hash"
            print_ok "依赖安装完成（已隔离在虚拟环境）"
        fi
    fi
}

# =====================================================
# Step 3: 启动应用
# =====================================================
start_app() {
    echo ""
    echo "[3/3] 启动应用..."
    echo ""
    echo "=========================================="
    echo "  请选择要启动的组件:"
    echo "  1) 被控端 (Server)"
    echo "  2) 控制端 (Client)"
    echo "  3) 同时启动两端 (开发调试)"
    echo "=========================================="
    echo ""
    read -p "请输入选项 (1/2/3): " choice

    local py_bin="../$VENV_DIR/bin/python"
    cd backend-app

    case $choice in
        1)
            echo ""
            echo "正在启动被控端..."
            "$py_bin" run_server.py
            ;;
        2)
            echo ""
            echo "正在启动控制端..."
            "$py_bin" run_client.py
            ;;
        3)
            echo ""
            echo "正在同时启动两端..."
            "$py_bin" run_server.py &
            sleep 1
            "$py_bin" run_client.py
            ;;
        *)
            echo "无效选项，默认启动控制端..."
            "$py_bin" run_client.py
            ;;
    esac
}

# =====================================================
# 主流程
# =====================================================
main() {
    install_or_upgrade_python
    install_dependencies
    start_app
}

main
