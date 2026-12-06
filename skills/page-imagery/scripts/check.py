"""OCR 闸门：python3 -B check.py <页面目录> [--previews <目录>]
无 expect_text 的图读出任何字即不合格；有 expect_text 的图读出的字按阅读顺序拼接后须与它完全相等（只统一大小写、压缩空白）。
退出码：0 全部合格，1 有不合格，2 工具或输入错误。只用标准库，可用系统 python3 运行。"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("PAGE_IMAGERY_HOME") or Path.home() / ".cache" / "page-imagery")
PREVIEW_WIDTH = 900


def error(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def ocr_binary():
    """按源码哈希缓存编译好的 OCR 程序；源码变了才重编，先编到临时名再原子改名。"""
    source = HERE / "ocr.swift"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    bin_dir = HOME / "bin"
    binary = bin_dir / f"ocr-{digest}"
    if binary.is_file():
        return binary
    found = subprocess.run(["xcrun", "--find", "swiftc"], capture_output=True, text=True)
    if found.returncode != 0:
        error("首次运行要编译 OCR 程序，需要 swiftc：请先安装 Xcode Command Line Tools（xcode-select --install）。")
    bin_dir.mkdir(parents=True, exist_ok=True)
    temporary = bin_dir / f".ocr-{digest}.{os.getpid()}"
    built = subprocess.run(["xcrun", "swiftc", "-O", str(source), "-o", str(temporary)], capture_output=True, text=True)
    if built.returncode != 0:
        temporary.unlink(missing_ok=True)
        error("编译 OCR 程序失败：\n" + built.stderr)
    os.replace(temporary, binary)
    for old in bin_dir.glob("ocr-*"):
        if old != binary:
            old.unlink()
    return binary


def reading_order(texts):
    """Vision 坐标原点在左下：自上而下分行（竖直中心落在本行首块范围内算同一行），行内自左而右。"""
    lines = []
    for t in sorted(texts, key=lambda t: -(t["y"] + t["h"])):
        center = t["y"] + t["h"] / 2
        if lines and lines[-1][0]["y"] <= center <= lines[-1][0]["y"] + lines[-1][0]["h"]:
            lines[-1].append(t)
        else:
            lines.append([t])
    return " ".join(t["text"] for line in lines for t in sorted(line, key=lambda t: t["x"]))


def normalize(text):
    return " ".join(text.casefold().split())


def make_previews(rows, directory):
    directory.mkdir(parents=True, exist_ok=True)
    for row in rows:
        if not row["exists"]:
            continue
        source = row["original"]
        width = int(subprocess.run(["sips", "-g", "pixelWidth", source], capture_output=True, text=True, check=True).stdout.split()[-1])
        resize = ["--resampleWidth", str(PREVIEW_WIDTH)] if width > PREVIEW_WIDTH else []
        target = directory / f"{row['slot']}.jpg"
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "80", *resize, source, "--out", str(target)],
                       capture_output=True, check=True)
        row["preview"] = target.name
    manifest = [{k: row.get(k) for k in ("slot", "preview", "original", "expect_text", "ocr_text", "ocr_pass", "reason")} for row in rows]
    (directory / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("page")
    parser.add_argument("--previews")
    args = parser.parse_args()

    page = Path(args.page).resolve()
    try:
        slots = json.loads((page / "slots.json").read_text(encoding="utf-8"))
        rows = [{"slot": s["slot"], "expect_text": s.get("expect_text"), "original": str(page / "images" / f"{s['slot']}.png")} for s in slots]
    except (OSError, ValueError, TypeError, KeyError) as problem:
        error(f"读不了 {page / 'slots.json'}：{problem}")
    for row in rows:
        row["exists"] = Path(row["original"]).is_file()

    present = [row for row in rows if row["exists"]]
    if present:
        run = subprocess.run([str(ocr_binary()), *(row["original"] for row in present)], capture_output=True, text=True)
        if run.returncode != 0:
            error("OCR 失败：" + run.stderr.strip())
        results = {}
        for line in run.stdout.splitlines():
            item = json.loads(line)
            results[item["file"]] = item["texts"]
        if set(results) != {row["original"] for row in present}:
            error("OCR 输出与图片清单对不上")
        for row in present:
            row["ocr_text"] = reading_order(results[row["original"]])

    failed = False
    for row in rows:
        expect = row["expect_text"]
        if not row["exists"]:
            row["ocr_pass"], row["reason"] = False, "缺图"
        elif expect is None:
            row["ocr_pass"] = row["ocr_text"] == ""
            row["reason"] = "" if row["ocr_pass"] else "不该有字却读出了字"
        else:
            row["ocr_pass"] = normalize(row["ocr_text"]) == normalize(expect)
            row["reason"] = "" if row["ocr_pass"] else "读出的字与 expect_text 不一致"
        failed = failed or not row["ocr_pass"]
        verdict = "合格" if row["ocr_pass"] else f"不合格（{row['reason']}）"
        seen = row.get("ocr_text") or "（无）"
        wanted = f"\t期望：{expect}" if expect is not None else ""
        print(f"{row['slot']}\t{verdict}\t读出：{seen}{wanted}")

    if args.previews:
        make_previews(rows, Path(args.previews).resolve())
        print(f"预览与 manifest.json 已写到 {Path(args.previews).resolve()}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
