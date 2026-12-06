#!/bin/bash
# 安装本地出图环境：bash setup.sh [--from <已下载的权重目录>]
# 目标根 ${PAGE_IMAGERY_HOME:-$HOME/.cache/page-imagery}：venv/（Python 3.12 + mflux）、weights/<repo 名>/、ready（就绪标记）。
# 权重按 reference/weights.json 逐个校验 sha256；重复运行只补缺、不重下已校验的文件。
set -euo pipefail

usage() { echo "用法：bash setup.sh [--from <已下载的权重目录>]" >&2; exit 1; }
FROM=""
case $# in
  0) ;;
  2) [ "$1" = "--from" ] || usage; FROM="$(cd "$2" && pwd)" ;;
  *) usage ;;
esac

if [ "$(uname -s)" != "Darwin" ] || [ "$(uname -m)" != "arm64" ]; then
  echo "本地出图只支持 Apple Silicon macOS，本机是 $(uname -s) $(uname -m)。" >&2
  exit 2
fi
command -v uv >/dev/null || { echo "需要 uv（https://docs.astral.sh/uv/）来建 Python 环境，请先安装。" >&2; exit 2; }

HERE="$(cd "$(dirname "$0")" && pwd)"
MANIFEST="$HERE/../reference/weights.json"
ROOT="${PAGE_IMAGERY_HOME:-$HOME/.cache/page-imagery}"
VENV="$ROOT/venv"
mkdir -p "$ROOT"
rm -f "$ROOT/ready"

# 1. Python 环境：版本不对就重建，mflux 钉死版本
if ! "$VENV/bin/python" -I -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' 2>/dev/null; then
  rm -rf "$VENV"
  uv venv --python 3.12 "$VENV"
fi
uv pip install --python "$VENV/bin/python" "mflux==0.24.0"
py() { "$VENV/bin/python" -I -B "$@"; }

# 2. 权重：清单吐成「路径 大小 sha256」行，下面逐个处理
REPO="$(py -c 'import json,sys; print(json.load(open(sys.argv[1]))["repo"])' "$MANIFEST")"
REV="$(py -c 'import json,sys; print(json.load(open(sys.argv[1]))["revision"])' "$MANIFEST")"
WEIGHTS="$ROOT/weights/${REPO##*/}"
BASE="${HF_ENDPOINT:-https://huggingface.co}/$REPO/resolve/$REV"

LIST="$(py -c '
import json, sys
for f in json.load(open(sys.argv[1]))["files"]:
    print(f["path"], f["size"], f["sha256"])
' "$MANIFEST")"
sha_of() { shasum -a 256 "$1" | cut -d' ' -f1; }

while read -r rel size sum; do
  dest="$WEIGHTS/$rel"
  if [ -f "$dest" ] && [ "$(sha_of "$dest")" = "$sum" ]; then
    echo "已校验 $rel"
    continue
  fi
  mkdir -p "$(dirname "$dest")"
  part="$dest.partial"
  if [ -n "$FROM" ]; then
    [ -f "$FROM/$rel" ] || { echo "导入目录缺文件：$FROM/$rel" >&2; exit 1; }
    echo "复制 $rel"
    cp "$FROM/$rel" "$part"
  else
    echo "下载 $rel（$size 字节）"
    # -C - 从已有 .partial 续传；curl 自动读取 https_proxy 等环境代理
    curl -fL --retry 5 --retry-delay 3 -C - -o "$part" "$BASE/$rel"
  fi
  got="$(sha_of "$part")"
  if [ "$got" != "$sum" ]; then
    rm -f "$part"
    echo "校验失败：$rel 期望 $sum，实际 $got；已删除，重跑本脚本重试。" >&2
    exit 1
  fi
  mv "$part" "$dest"
done <<< "$LIST"

# 3. 环境能加载 mflux 才写就绪标记
py -c 'import mflux.models.flux2.variants' >/dev/null
py -c '
import json, sys
json.dump({"repo": sys.argv[1], "revision": sys.argv[2], "weights": sys.argv[3], "mflux": "0.24.0"}, open(sys.argv[4], "w"), ensure_ascii=False)
' "$REPO" "$REV" "$WEIGHTS" "$ROOT/ready"

echo "就绪：$ROOT"
du -sh "$WEIGHTS" "$VENV"
echo "uv 缓存可用 uv cache clean 清理。"
