# page-imagery-skill

**给落地页配本机生成、不带乱码字的照片——面向 Claude Code / Codex 的 Agent Skill。** 在页面里标好图片位，把提示词写进 `slots.json`，本 Skill 在你自己的 Mac 上用 FLUX.2 klein 出全部照片，再让每张图过三道闸门（OCR、多模态模型、人工确认），不让乱码字和假 Logo 上线。

> 非官方社区 Skill，与 Anthropic、OpenAI、Black Forest Labs 无隶属或背书关系。

[English](README.md) · [Skill](skills/page-imagery/SKILL.md) · [实测依据](skills/page-imagery/reference/evidence.md)

## 安装前先看

- **只支持 Apple Silicon macOS。** 其他机器上脚本直接说明不支持并停下，不会改用在线生图服务。
- **首装约 8 GB 磁盘：** 权重 4.3 GB、Python 运行环境 1.1 GB、uv 缓存约 2.6 GB（事后可 `uv cache clean`）。你自己运行 `setup.sh` 之前不会下载任何东西；Skill 要求 Agent 先征得你同意。
- **权重：** [FLUX.2 klein 4B 的 4-bit MLX 版](https://huggingface.co/mlx-community/FLUX.2-Klein-4B-4bit)（Apache-2.0）。`setup.sh` 钉死仓库 revision，并按 [`reference/weights.json`](skills/page-imagery/reference/weights.json) 逐个校验权重文件 SHA-256；`mflux` 钉 `0.24.0`，Python 传递依赖不锁。
- **依赖：** 建运行环境要 [uv](https://docs.astral.sh/uv/)；首次 OCR 要 Xcode Command Line Tools（`swiftc`）。
- **语言：** `SKILL.md` 与脚本提示是中文，给生图模型的提示词是英文。

## 三道闸门

1. **OCR**（`scripts/check.py`，macOS Vision）：没写 `expect_text` 的图读出任何字即不合格；写了的图读出的字必须恰好是那一句。OCR 抓不到糊字，读出 0 不等于干净。
2. **多模态预筛：** 把每张原图交给能看图的模型，只问任何物件上有没有字母、数字或成片的伪字形。宁严勿松：误报只多一次重做，漏判会上线。
3. **人工确认：** 你看全部图片和前两道结论，勾选要重做的。装了 [inline-brief](https://github.com/jieyuexing/inline-brief-skill) 时用它的 `<ib-picker>` 选型板，没装就由 Agent 直接把图给你看。

实测里提示词写法比闸门更关键：只加 “no legible text, no logos” 不起作用（整图无字 0/15）；把招牌、黑板等主体写成空白，主体大多照做，但同画面的其他物件仍出字（整图无字 1/15）；只写一句大号店招 `the sign board reads "..."` 时店招 3/3 写对，但同画面的门口立牌仍有乱码。详见[实测依据](skills/page-imagery/reference/evidence.md)。

## 安装

```bash
npx skills add jieyuexing/page-imagery-skill
```

这用的是 [`npx skills`](https://github.com/vercel-labs/skills) CLI（1.10.1 实测）：它只把 Skill 文件复制到项目的 `.agents/skills/page-imagery/`，给 `.claude/skills/page-imagery/` 建软链，并写一个 `skills-lock.json`；不会运行 `setup.sh`，也不下载权重。也可以把 `skills/page-imagery/` 整个目录复制到 Agent 读取的 skill 目录：

- Claude Code：`.claude/skills/page-imagery/` 或 `~/.claude/skills/page-imagery/`
- Codex：项目里的 `.agents/skills/page-imagery/`（`agents/openai.yaml` 提供 Codex 显示名）

装完新开一个 Agent 会话。第一次要出图时，Agent 会说明约 8 GB 的安装占用，等你同意后再运行 `bash <skill-dir>/scripts/setup.sh`（已下载过权重可用 `--from <目录>` 导入）。全部装在 `~/.cache/page-imagery`（可用 `PAGE_IMAGERY_HOME` 改位置）。

## 用法

```html
<img src="images/hero.png" data-slot="hero" alt="傍晚的街角书店">
```

```json
[{"slot": "hero", "aspect": "16:9", "prompt": "Wide exterior photograph of a small corner bookshop ..."}]
```

```bash
bash <skill-dir>/scripts/fill.sh <页面目录>                          # 生成缺的图
bash <skill-dir>/scripts/fill.sh <页面目录> --slot hero --reseed     # 换种子重做一张
python3 -B <skill-dir>/scripts/check.py <页面目录>                   # OCR 闸门，退出码 0 为全部合格
```

M3 Max 上单张约 11–30 秒。店名、价格、Logo 用 HTML/CSS 叠在照片上，不交给模型画。

## 边界

- 不生成真实人物肖像、他人品牌或冒充真实店铺的照片。
- 不调用在线生图服务。

## 许可

本仓 MIT。模型权重单独下载，遵循其自身的 Apache-2.0 许可。
