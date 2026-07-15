#!/usr/bin/env bash
# 一次性安装:建 venv + 装 Playwright + 下载 Chromium
set -e
cd "$(dirname "$0")"

python3 -m venv .venv
./.venv/bin/pip install -q --upgrade pip
./.venv/bin/pip install -q -r requirements.txt
./.venv/bin/playwright install chromium

echo ""
echo "[✓] 环境就绪。"
echo "    下一步:把 X 登录 cookie 存到 secrets/x_cookies.json"
echo "    然后跑: .venv/bin/python scripts/xfetch.py \"<X链接>\""
