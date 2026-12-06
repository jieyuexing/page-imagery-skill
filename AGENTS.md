# AGENTS.md - using and installing page-imagery

Guidance for coding agents that install or use this repository. Humans: see [README.md](README.md).

`page-imagery` is an agent skill with two routes. Photo route: fill a web page's image slots with photos generated locally by FLUX.2 klein 4B (4-bit, MLX) and check every image through three gates (OCR, a vision-model check, human review); Apple Silicon macOS only. Code route: draw covers, share cards and OG images as one HTML file (Canvas 2D or inline SVG), render them with headless Chrome, and review them by eye; needs only Chrome or Chromium and python3.

## Install

`npx skills add jieyuexing/page-imagery-skill` installs it for supported agents. Or:

1. Copy `skills/page-imagery/` (the whole directory) into the skill directory your agent reads:
   - Claude Code: `.claude/skills/page-imagery/` or `~/.claude/skills/page-imagery/`
   - Codex: `.agents/skills/page-imagery/` in the project
2. Read `skills/page-imagery/SKILL.md`; it is the entry point (written in Chinese).
3. Do not run `scripts/setup.sh` on your own: it needs about 8 GB of disk and downloads 4.3 GB of weights. Tell the user the cost and wait for consent.

## Use

Photo route:

1. Put `<img src="images/<slot>.png" data-slot="<slot>" alt="...">` in the page and list every slot in `<page-dir>/slots.json` (`slot`, `aspect`, `prompt`, optional `expect_text`).
2. Follow the prompt rules in `SKILL.md`: never rely on "no text", never ask for signs, menus or posters unless they are the subject and blank.
3. Generate: `bash <skill-dir>/scripts/fill.sh <page-dir>`; redo with `--slot <name> --reseed` in one call.
4. Gate 1: `python3 -B <skill-dir>/scripts/check.py <page-dir>` (exit 0 all pass, 1 some fail, 2 tool or input error).
5. Gate 2: show each original image to a vision-capable model and ask only whether any object carries letters, digits or pseudo-glyphs.
6. Gate 3: show all images with the verdicts to the user (`check.py --previews <dir>` writes 900 px JPEG previews and a manifest).

Code route (covers, share cards, OG images; see the "代码画" section of `SKILL.md`):

1. One HTML file, plain JS, no external resources, system fonts, fixed-seed random numbers, title line breaks written in code. Start from `skills/page-imagery/examples/code-cover.html`.
2. Render and check: `python3 -B <skill-dir>/scripts/render_code.py <file.html> <width> <height> <out.png> [--square <square.png>]` (exit 0 pass, 1 wrong size or two renders differ, 2 tool or input error). Use `--square` only for sizes that also need a 1:1 crop (the WeChat cover). Nothing is written on failure. `PAGE_IMAGERY_CHROME` overrides the browser path.
3. Never list code-drawn images in `slots.json` or run `fill.sh` / `check.py` on them. Look at the image, a 900 px JPEG preview and (if made) the square crop with an image-reading tool or a vision-capable subagent: line breaks, typos, pseudo-text, relevance to the topic, readability. Draw 2–3 directions, at most 3 revision rounds each, then let the user pick.

## Hard rules

- Never fall back to an online image service, and never download weights without the user's consent.
- Text, prices and logos go into HTML/CSS, not into the generated photo. Never invent a brand asset.
- No portraits of real people, no third-party brands, no photos posing as a real shop.

## Repository layout

```
skills/page-imagery/   SKILL.md, agents/openai.yaml, examples/code-cover.html, reference/ (evidence.md, weights.json), scripts/ (setup.sh, fill.sh, gen.py, check.py, ocr.swift, render_code.py)
```

## Develop

- Syntax checks: `bash -n skills/page-imagery/scripts/*.sh` and `python3 -B -m py_compile skills/page-imagery/scripts/*.py`.
- Gate check on a real page: `python3 -B skills/page-imagery/scripts/check.py <page-dir>`.
- Code route smoke test: `python3 -B skills/page-imagery/scripts/render_code.py skills/page-imagery/examples/code-cover.html 1800 766 <out-dir>/cover.png --square <out-dir>/square.png` must exit 0; the same file with `Math.random` in place of the seeded generator must exit 1. Keep outputs outside the repository.
- Changing the model or weights: update `reference/weights.json` (revision, size and sha256 of every file) and the sizes quoted in `SKILL.md`, `scripts/fill.sh`, this file and both READMEs together.
- Release: bump `metadata.version` in `SKILL.md` and tag `vX.Y.Z`.

## 中文摘要

用 `npx skills add jieyuexing/page-imagery-skill` 安装，或把 `skills/page-imagery/` 整个目录复制到 Agent 的 skill 目录，先读 `SKILL.md`。两条路线：照片路线只支持 Apple Silicon macOS，首装约 8 GB，未经用户同意不跑 `setup.sh`；按图片位清单用 `fill.sh` 出图，每张过 OCR（`check.py`）、多模态预筛、人工确认三道闸门；文字与品牌放 HTML，不让模型画。代码画用于封面、分享卡、OG 图：单文件 HTML 用 Canvas 或 SVG 画，`render_code.py` 渲染两次核对逐像素一致和尺寸，再人工看图，出 2–3 个方向由用户挑。
