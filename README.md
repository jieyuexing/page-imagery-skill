# page-imagery-skill

**Local, text-safe photos for landing pages — an agent skill for Claude Code / Codex.** Mark image slots in your page, list prompts in `slots.json`, and the skill generates every photo on your own Mac with FLUX.2 klein, then runs each image through three gates (OCR, a vision-model check, and human review) so garbled text and fake logos do not ship.

> Unofficial community skill. Not affiliated with or endorsed by Anthropic, OpenAI or Black Forest Labs.

[中文说明](README.zh-CN.md) · [Skill](skills/page-imagery/SKILL.md) · [Test evidence](skills/page-imagery/reference/evidence.md)

## Before you install

- **Apple Silicon macOS only.** On any other machine the scripts stop and say so; they never fall back to an online image service.
- **About 8 GB on first setup:** weights 4.3 GB, Python runtime 1.1 GB, uv cache about 2.6 GB (removable afterwards with `uv cache clean`). Nothing downloads until you run `setup.sh` yourself; the skill tells the agent to ask you first.
- **Weights:** [FLUX.2 klein 4B, 4-bit MLX build](https://huggingface.co/mlx-community/FLUX.2-Klein-4B-4bit) (Apache-2.0). `setup.sh` pins the repository revision and checks the SHA-256 of every weight file against [`reference/weights.json`](skills/page-imagery/reference/weights.json); it also pins `mflux==0.24.0`. Python transitive dependencies are not locked.
- **Needs:** [uv](https://docs.astral.sh/uv/) for the runtime, and Xcode Command Line Tools (`swiftc`) for the first OCR run.
- **Language:** `SKILL.md` and the script messages are written in Chinese; prompts for the image model are in English.

## Three gates

1. **OCR** (`scripts/check.py`, macOS Vision): an image without `expect_text` fails if any text is read; an image with `expect_text` must read exactly that sentence. OCR misses blurry pseudo-text, so a clean OCR result is not proof.
2. **Vision-model check:** each original image is shown to a model that can see images, asking only whether any object carries letters, digits or pseudo-glyphs. Strict by design: a false alarm costs one re-roll, a miss ships.
3. **Human review:** you see every image with the first two verdicts and pick the ones to redo. With [inline-brief](https://github.com/jieyuexing/inline-brief-skill) installed this is an `<ib-picker>` board; otherwise the agent shows the images directly.

In our tests the prompt rules mattered more than any gate. Adding "no legible text, no logos" changed nothing (0/15 whole images clean). Describing the sign or board itself as blank mostly worked for that object, but other props in the frame still picked up text (1/15 whole images clean). One large line written as `the sign board reads "..."` spelled the sign right 3/3, though a sidewalk stand in the same frames still carried garbled text. See [evidence](skills/page-imagery/reference/evidence.md).

## Install

```bash
npx skills add jieyuexing/page-imagery-skill
```

That uses the [`npx skills`](https://github.com/vercel-labs/skills) CLI (tested with 1.10.1): it only copies the skill files into the project's `.agents/skills/page-imagery/`, symlinks `.claude/skills/page-imagery/` to it, and writes `skills-lock.json`. It does not run `setup.sh` or download any weights. Or copy the whole `skills/page-imagery/` directory into the skill directory your agent reads:

- Claude Code: `.claude/skills/page-imagery/` or `~/.claude/skills/page-imagery/`
- Codex: `.agents/skills/page-imagery/` in the project (`agents/openai.yaml` carries the Codex display name)

Start a new agent session afterwards. The first time it needs to generate, the agent will explain the 8 GB setup and wait for your go-ahead before running `bash <skill-dir>/scripts/setup.sh` (or `--from <dir>` to import weights you already downloaded). Everything is installed under `~/.cache/page-imagery` (override with `PAGE_IMAGERY_HOME`).

## How it works

```html
<img src="images/hero.png" data-slot="hero" alt="Bookshop at blue hour">
```

```json
[{"slot": "hero", "aspect": "16:9", "prompt": "Wide exterior photograph of a small corner bookshop ..."}]
```

```bash
bash <skill-dir>/scripts/fill.sh <page-dir>                         # generate missing images
bash <skill-dir>/scripts/fill.sh <page-dir> --slot hero --reseed    # redo one with a new seed
python3 -B <skill-dir>/scripts/check.py <page-dir>                  # OCR gate, exit 0 = all pass
```

Each image takes about 11–30 s on an M3 Max. Shop names, prices and logos go into HTML/CSS on top of the photo, not into the model.

## Limits

- No portraits of real people, no third-party brands, no photos posing as a real shop.
- Does not call online image services.

## License

MIT for this repository. The model weights are downloaded separately under their own Apache-2.0 license.
