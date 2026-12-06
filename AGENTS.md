# AGENTS.md - using and installing page-imagery

Guidance for coding agents that install or use this repository. Humans: see [README.md](README.md).

`page-imagery` is an agent skill that fills a web page's image slots with photos generated locally by FLUX.2 klein 4B (4-bit, MLX) and checks every image through three gates: OCR, a vision-model check, and human review. Apple Silicon macOS only.

## Install

`npx skills add jieyuexing/page-imagery-skill` installs it for supported agents. Or:

1. Copy `skills/page-imagery/` (the whole directory) into the skill directory your agent reads:
   - Claude Code: `.claude/skills/page-imagery/` or `~/.claude/skills/page-imagery/`
   - Codex: `.agents/skills/page-imagery/` in the project
2. Read `skills/page-imagery/SKILL.md`; it is the entry point (written in Chinese).
3. Do not run `scripts/setup.sh` on your own: it needs about 8 GB of disk and downloads 4.3 GB of weights. Tell the user the cost and wait for consent.

## Use

1. Put `<img src="images/<slot>.png" data-slot="<slot>" alt="...">` in the page and list every slot in `<page-dir>/slots.json` (`slot`, `aspect`, `prompt`, optional `expect_text`).
2. Follow the prompt rules in `SKILL.md`: never rely on "no text", never ask for signs, menus or posters unless they are the subject and blank.
3. Generate: `bash <skill-dir>/scripts/fill.sh <page-dir>`; redo with `--slot <name> --reseed` in one call.
4. Gate 1: `python3 -B <skill-dir>/scripts/check.py <page-dir>` (exit 0 all pass, 1 some fail, 2 tool or input error).
5. Gate 2: show each original image to a vision-capable model and ask only whether any object carries letters, digits or pseudo-glyphs.
6. Gate 3: show all images with the verdicts to the user (`check.py --previews <dir>` writes 900 px JPEG previews and a manifest).

## Hard rules

- Never fall back to an online image service, and never download weights without the user's consent.
- Text, prices and logos go into HTML/CSS, not into the generated photo. Never invent a brand asset.
- No portraits of real people, no third-party brands, no photos posing as a real shop.

## Repository layout

```
skills/page-imagery/   SKILL.md, agents/openai.yaml, reference/ (evidence.md, weights.json), scripts/ (setup.sh, fill.sh, gen.py, check.py, ocr.swift)
```

## Develop

- Syntax checks: `bash -n skills/page-imagery/scripts/*.sh` and `python3 -B -m py_compile skills/page-imagery/scripts/*.py`.
- Gate check on a real page: `python3 -B skills/page-imagery/scripts/check.py <page-dir>`.
- Changing the model or weights: update `reference/weights.json` (revision, size and sha256 of every file) and the sizes quoted in `SKILL.md`, `scripts/fill.sh`, this file and both READMEs together.
- Release: bump `metadata.version` in `SKILL.md` and tag `vX.Y.Z`.

## 中文摘要

用 `npx skills add jieyuexing/page-imagery-skill` 安装，或把 `skills/page-imagery/` 整个目录复制到 Agent 的 skill 目录，先读 `SKILL.md`。只支持 Apple Silicon macOS；首装约 8 GB，未经用户同意不跑 `setup.sh`。按图片位清单用 `fill.sh` 出图，每张过 OCR（`check.py`）、多模态预筛、人工确认三道闸门；文字与品牌放 HTML，不让模型画。
