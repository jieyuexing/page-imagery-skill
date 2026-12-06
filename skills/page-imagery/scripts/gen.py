"""按 slots.json 用 FLUX.2 klein 4B（4bit）逐个出图，一次调用只加载一次模型。
用法：gen.py <就绪标记> <页面目录> [--slot <名>]... [--reseed]
输出 <页面目录>/images/<slot>.png，所用种子记在 images/.page-imagery.json。"""
import argparse
import json
import os
import re
import secrets
import sys
import time
import zlib
from pathlib import Path

SIZES = {"16:9": (1280, 720), "4:3": (1024, 768), "1:1": (1024, 1024), "3:4": (768, 1024)}
SLOT_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
STEPS = 4
RECORD = ".page-imagery.json"


def fail(message):
    print(message, file=sys.stderr)
    sys.exit(1)


def load_slots(page):
    path = page / "slots.json"
    if not path.is_file():
        fail(f"缺少 {path}")
    try:
        slots = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"slots.json 不是合法 JSON：{error}")
    if not isinstance(slots, list) or not slots:
        fail("slots.json 必须是非空数组")
    seen = set()
    for i, s in enumerate(slots):
        if not isinstance(s, dict):
            fail(f"slots.json 第 {i + 1} 项不是对象")
        name = s.get("slot")
        if not isinstance(name, str) or not SLOT_NAME.match(name):
            fail(f"slots.json 第 {i + 1} 项 slot 名不合法：{name!r}（只用小写字母、数字和短横线）")
        if name in seen:
            fail(f"slot 名重复：{name}")
        seen.add(name)
        if s.get("aspect") not in SIZES:
            fail(f"{name} 的 aspect 只能是 {'、'.join(SIZES)}，实际 {s.get('aspect')!r}")
        if not isinstance(s.get("prompt"), str) or not s["prompt"].strip():
            fail(f"{name} 缺少 prompt")
        if "expect_text" in s and (not isinstance(s["expect_text"], str) or not s["expect_text"].strip()):
            fail(f"{name} 的 expect_text 必须是非空字符串")
    return slots


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ready")
    parser.add_argument("page")
    parser.add_argument("--slot", action="append", default=[])
    parser.add_argument("--reseed", action="store_true")
    args = parser.parse_args()

    page = Path(args.page).resolve()
    slots = load_slots(page)
    names = [s["slot"] for s in slots]
    unknown = [n for n in args.slot if n not in names]
    if unknown:
        fail(f"slots.json 里没有：{'、'.join(unknown)}")
    if args.reseed and not args.slot:
        fail("--reseed 会覆盖已有图片，需用 --slot 指明要重做哪几张")

    out = page / "images"
    out.mkdir(exist_ok=True)
    record_path = out / RECORD
    record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.is_file() else {}

    targets = [s for s in slots if not args.slot or s["slot"] in args.slot]
    todo = []
    for s in targets:
        exists = (out / f"{s['slot']}.png").is_file()
        if exists and not args.reseed:
            note = "，提示词已改，需重做请加 --slot {} --reseed".format(s["slot"]) if record.get(s["slot"], {}).get("prompt") not in (None, s["prompt"]) else ""
            print(f"跳过（已存在）{s['slot']}{note}")
        else:
            todo.append(s)
    if not todo:
        return

    from mflux.models.common.config.model_config import AVAILABLE_MODELS
    from mflux.models.flux2.variants import Flux2Klein

    weights = json.loads(Path(args.ready).read_text(encoding="utf-8"))["weights"]
    t0 = time.time()
    model = Flux2Klein(model_config=AVAILABLE_MODELS["flux2-klein-4b"], quantize=None, model_path=weights)
    print(f"模型加载 {time.time() - t0:.1f}s", flush=True)

    for s in todo:
        name = s["slot"]
        old = record.get(name, {}).get("seed")
        seed = zlib.crc32(name.encode()) % 10**6
        if args.reseed:
            seed = secrets.randbelow(10**6)
            while seed == old:
                seed = secrets.randbelow(10**6)
        w, h = SIZES[s["aspect"]]
        t = time.time()
        image = model.generate_image(seed=seed, prompt=s["prompt"], width=w, height=h, guidance=1.0,
                                     num_inference_steps=STEPS, scheduler="flow_match_euler_discrete")
        # 先写临时名再改名，中断时不会留下被当成“已存在”的半张图
        partial = out / f".{name}.partial.png"
        image.save(path=partial, overwrite=True)
        os.replace(partial, out / f"{name}.png")
        record[name] = {"seed": seed, "aspect": s["aspect"], "prompt": s["prompt"]}
        record_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{name}\t{s['aspect']}\t{w}x{h}\tseed={seed}\t{time.time() - t:.1f}s", flush=True)


if __name__ == "__main__":
    main()
