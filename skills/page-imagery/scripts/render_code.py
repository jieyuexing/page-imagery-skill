"""代码画渲染：python3 -B render_code.py <画面.html> <宽> <高> <输出.png> [--square <方形图.png>]
用无头 Chrome 按 宽×高、缩放 1 截图两次，解码后逐像素比较；尺寸不对或两次不一致即不合格。
--square 另存中央正方形（边长取宽高中较小者），只在需要另裁 1:1 的用途（如公众号封面）用来核对安全区。
两次都先渲到临时目录，核验合格才写入输出文件；不合格或出错时不动已有文件。
Chrome 路径：设了 PAGE_IMAGERY_CHROME 就只用它；否则找 macOS 默认安装位置，再找 PATH 里的 Chrome/Chromium。
退出码：0 合格，1 尺寸不对或两次渲染不一致，2 工具或输入错误。只用标准库，可用系统 python3 运行。"""
import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

MAC_CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]
PATH_CHROMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def error(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def executable(path):
    return os.path.isfile(path) and os.access(path, os.X_OK)


def find_chrome():
    configured = os.environ.get("PAGE_IMAGERY_CHROME")
    if configured:
        if not executable(configured):
            error(f"PAGE_IMAGERY_CHROME 指向的文件不存在或不可执行：{configured}")
        return configured
    for path in MAC_CHROMES:
        if executable(path):
            return path
    for name in PATH_CHROMES:
        found = shutil.which(name)
        if found:
            return found
    error("找不到 Chrome 或 Chromium：请安装，或用环境变量 PAGE_IMAGERY_CHROME 指定可执行文件路径。")


def render(chrome, html, width, height, target, workdir):
    profile = tempfile.mkdtemp(prefix="profile-", dir=workdir)
    command = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
               "--no-first-run", "--no-default-browser-check", f"--user-data-dir={profile}",
               f"--window-size={width},{height}", f"--screenshot={target}", html.as_uri()]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        error(f"Chrome 渲染超过 120 秒未结束：{html}")
    except OSError as failure:
        error(f"无法启动 Chrome（{chrome}）：{failure}")
    if done.returncode != 0 or not target.is_file():
        error(f"Chrome 渲染失败（退出码 {done.returncode}）：\n{done.stderr.strip()}")


def read_png(path):
    """解码 Chrome 截图：8 位 RGB/RGBA、非隔行。返回 (宽, 高, 每像素字节数, 反滤波后的像素行列表)。"""
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        error(f"不是 PNG 文件：{path}")
    pos, header, idat = len(PNG_SIGNATURE), None, []
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat.append(body)
        pos += 12 + length
    width, height, depth, color, _, _, interlace = header
    if depth != 8 or color not in (2, 6) or interlace:
        error(f"只支持 8 位 RGB/RGBA 非隔行 PNG：{path}")
    bpp = 3 if color == 2 else 4
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat))
    rows, previous = [], bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        kind, row = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        if kind == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 255
        elif kind == 2:
            row = bytearray((a + b) & 255 for a, b in zip(row, previous))
        elif kind == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + previous[i]) >> 1)) & 255
        elif kind == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b, c = previous[i], previous[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        elif kind != 0:
            error(f"PNG 行滤波类型未知（{kind}）：{path}")
        rows.append(row)
        previous = row
    return width, height, bpp, rows


def encode_png(width, height, bpp, rows):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    header = struct.pack(">IIBBBBB", width, height, 8, 2 if bpp == 3 else 6, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\x00" + bytes(row) for row in rows), 9)
    return PNG_SIGNATURE + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


def publish(data, target):
    """先写到目标同目录的临时名，再原子改名，避免留下半截文件。"""
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.parent / f".{target.name}.{os.getpid()}.tmp"
    temporary.write_bytes(data)
    os.replace(temporary, target)


def png_size(path):
    data = path.read_bytes()[:24]
    if not data.startswith(PNG_SIGNATURE):
        error(f"不是 PNG 文件：{path}")
    return struct.unpack(">II", data[16:24])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("html", type=Path)
    parser.add_argument("width", type=int)
    parser.add_argument("height", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--square", type=Path, help="另存中央正方形裁切图")
    args = parser.parse_args()
    html = args.html.resolve()
    if not html.is_file():
        error(f"找不到 HTML 文件：{html}")
    if args.width <= 0 or args.height <= 0:
        error("宽和高必须是正整数。")
    output = args.output.resolve()
    square_target = args.square.resolve() if args.square else None
    chrome = find_chrome()

    with tempfile.TemporaryDirectory(prefix="page-imagery-render-") as workdir:
        first, second = Path(workdir) / "first.png", Path(workdir) / "second.png"
        render(chrome, html, args.width, args.height, first, workdir)
        render(chrome, html, args.width, args.height, second, workdir)
        image = first.read_bytes()
        size = png_size(first)
        if image == second.read_bytes():
            differing = 0
        else:
            first_png, second_png = read_png(first), read_png(second)
            if first_png[:3] != second_png[:3]:
                differing = -1
            else:
                bpp = first_png[2]
                differing = sum(1 for a, b in zip(first_png[3], second_png[3]) if a != b
                                for i in range(0, len(a), bpp) if a[i:i + bpp] != b[i:i + bpp])
        size_ok = size == (args.width, args.height)
        square = None
        if square_target and size_ok and differing == 0:
            width, height, bpp, rows = read_png(first)
            side = min(width, height)
            left, top = (width - side) // 2, (height - side) // 2
            square = (side, encode_png(side, side, bpp, [row[left * bpp:(left + side) * bpp] for row in rows[top:top + side]]))

    print(f"截图尺寸：{size[0]}×{size[1]}" + ("" if size_ok else f"，要求 {args.width}×{args.height}，尺寸不对"))
    if differing == 0:
        print("两次渲染逐像素一致。")
    elif differing < 0:
        print("两次渲染尺寸或像素格式不同，不一致。")
    else:
        print(f"两次渲染不一致：{differing} 个像素不同。检查 Math.random、Date、动画、定时器和异步加载。")
    if not (size_ok and differing == 0):
        print("不合格，未写入输出文件。")
        sys.exit(1)

    publish(image, output)
    print(f"已写入：{output}")
    if square:
        publish(square[1], square_target)
        print(f"中央正方形：{square_target}（{square[0]}×{square[0]}）")


if __name__ == "__main__":
    main()
