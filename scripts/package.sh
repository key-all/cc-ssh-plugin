#!/bin/bash
# CC SSH Plugin - Package Script (Linux/macOS)
# 打包脚本：构建前端 + 验证 + 生成 ZIP 包
# 用法: ./scripts/package.sh [--skip-install]

set -e

SKIP_INSTALL=false
if [[ "$1" == "--skip-install" ]]; then
    SKIP_INSTALL=true
fi

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "=============================="
echo "  CC SSH Plugin - Package"
echo "=============================="
echo ""

# 1. 读取 plugin.json 获取版本号
PLUGIN_JSON="$ROOT_DIR/plugin.json"
if [[ ! -f "$PLUGIN_JSON" ]]; then
    echo "ERROR: plugin.json not found at $PLUGIN_JSON"
    exit 1
fi

VERSION=$(python3 -c "import json; print(json.load(open('$PLUGIN_JSON'))['version'])" 2>/dev/null || \
          python -c "import json; print(json.load(open('$PLUGIN_JSON'))['version'])")
if [[ -z "$VERSION" ]]; then
    echo "ERROR: version not found in plugin.json"
    exit 1
fi

echo "[1/5] Version: $VERSION"

# 2. 验证 entry.frontend
FRONTEND_ENTRY=$(python3 -c "import json; print(json.load(open('$PLUGIN_JSON'))['entry']['frontend'])" 2>/dev/null || \
                 python -c "import json; print(json.load(open('$PLUGIN_JSON'))['entry']['frontend'])")
if [[ "$FRONTEND_ENTRY" != "ui/dist/index.js" ]]; then
    echo "ERROR: entry.frontend must be 'ui/dist/index.js', got '$FRONTEND_ENTRY'"
    exit 1
fi
echo "[2/5] entry.frontend validated: $FRONTEND_ENTRY"

# 3. 构建前端
UI_DIR="$ROOT_DIR/ui"
if [[ ! -d "$UI_DIR" ]]; then
    echo "ERROR: ui/ directory not found"
    exit 1
fi

echo "[3/5] Building frontend..."

cd "$UI_DIR"

if [[ "$SKIP_INSTALL" == false ]]; then
    echo "  > Installing dependencies (npm ci)..."
    npm ci || npm install || { echo "ERROR: npm install failed"; exit 1; }
fi

echo "  > Running webpack build..."
npm run build || { echo "ERROR: Frontend build failed"; exit 1; }

cd "$ROOT_DIR"
echo "  > Frontend build completed"

# 4. 验证构建产物
DIST_INDEX="$UI_DIR/dist/index.js"
if [[ ! -f "$DIST_INDEX" ]]; then
    echo "ERROR: Build output not found: $DIST_INDEX"
    exit 1
fi
echo "[4/5] Build output verified: ui/dist/index.js"

# 5. 创建 ZIP 包
DIST_DIR="$ROOT_DIR/dist"
mkdir -p "$DIST_DIR"

ZIP_NAME="qwenpaw-remote-plugin-${VERSION}.zip"
ZIP_PATH="$DIST_DIR/$ZIP_NAME"

echo "[5/5] Creating package: $ZIP_NAME"

# 删除旧包
rm -f "$ZIP_PATH"

# 创建 ZIP（ZIP 根目录直接包含 plugin.json）
cd "$ROOT_DIR"
zip -r "$ZIP_PATH" \
    plugin.json \
    requirements.txt \
    remote/__init__.py \
    remote/plugin.py \
    remote/ssh_manager.py \
    remote/config.py \
    remote/command_handler.py \
    ui/dist/index.js

echo ""
echo "=============================="
echo "  Package created: dist/$ZIP_NAME"
echo "  Size: $(du -h "$ZIP_PATH" | cut -f1)"
echo "=============================="