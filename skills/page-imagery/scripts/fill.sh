#!/bin/bash
# 用法：bash fill.sh <页面目录> [--slot <名>]... [--reseed]
# 读 <页面目录>/slots.json，缺的图生成到 <页面目录>/images/<slot>.png；--reseed 对 --slot 指定的图换种子覆盖重做。
set -euo pipefail

[ $# -ge 1 ] && [ -d "$1" ] || { echo "用法：bash fill.sh <页面目录> [--slot <名>]... [--reseed]" >&2; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${PAGE_IMAGERY_HOME:-$HOME/.cache/page-imagery}"

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "本机是 $(uname -s) $(uname -m)，不支持本地出图（只支持 Apple Silicon macOS）。停下，不要改用在线生图。" >&2
  exit 2
fi
if [ ! -f "$ROOT/ready" ]; then
  cat >&2 <<EOF
本地出图环境还没装好（$ROOT 下没有就绪标记）。
安装需要约 8 GB 磁盘：权重 4.3 GB、运行环境 1.1 GB、uv 缓存约 2.6 GB（事后可 uv cache clean）。
先向用户说明磁盘与下载占用并取得同意后再运行：
  bash "$HERE/setup.sh"                      # 从 Hugging Face 下载
  bash "$HERE/setup.sh" --from <权重目录>    # 从本地已下载的权重导入
不要自动下载。
EOF
  exit 2
fi

PAGE="$(cd "$1" && pwd)"
shift
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
exec "$ROOT/venv/bin/python" -I -B "$HERE/gen.py" "$ROOT/ready" "$PAGE" "$@"
