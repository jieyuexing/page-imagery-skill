# page-imagery-skill

**给文章和落地页本机出图、拒绝乱码字——面向 Claude Code / Codex 的 Agent Skill。** 一套 Skill 两条路线：

1. **代码画封面 / OG 图 / 分享卡（零下载，装完就能用）：** 封面、题图、分享卡用单个自包含 HTML 文件（Canvas 2D 或内联 SVG）纯代码绘制，无头 Chrome 连续渲染两次逐像素核对稳定性，再人工看图。只需 Chrome/Chromium + Python 3 标准库，不下载任何权重。
2. **本机出照片（可选，仅 Apple Silicon macOS）：** 在页面标好图片位并把提示词写进 `slots.json`，用本机 FLUX.2 klein 4B 生成（需确认后下载约 8 GB），再过三道闸门（OCR、多模态模型、人工确认），不让乱码字和假 Logo 上线。

> 非官方社区 Skill，与 Anthropic、OpenAI、Black Forest Labs 无隶属或背书关系。

[English](README.md) · [Skill](skills/page-imagery/SKILL.md) · [实测依据](skills/page-imagery/reference/evidence.md)

![由 scripts/render_code.py 从 examples/code-cover.html 零下载渲染出的 1800x766 封面样例](docs/images/code-cover-demo.png)

<sub>由 [`skills/page-imagery/examples/code-cover.html`](skills/page-imagery/examples/code-cover.html) 经 `render_code.py` 直接渲染（1800×766 宽幅 + 766×766 中央正方形，零外链资源，两次无头 Chrome 渲染逐像素一致）。</sub>

## 安装前先看

- **代码画：** 只要 Chrome 或 Chromium 和 python3（标准库），不下载任何东西；实测只在 macOS 上跑过。
- **照片路线只支持 Apple Silicon macOS。** 其他机器上脚本直接说明不支持并停下，不会改用在线生图服务。
- **照片路线首装约 8 GB 磁盘：** 权重 4.3 GB、Python 运行环境 1.1 GB、uv 缓存约 2.6 GB（事后可 `uv cache clean`）。你自己运行 `setup.sh` 之前不会下载任何东西；Skill 要求 Agent 先征得你同意。
- **照片路线权重：** [FLUX.2 klein 4B 的 4-bit MLX 版](https://huggingface.co/mlx-community/FLUX.2-Klein-4B-4bit)（Apache-2.0）。`setup.sh` 钉死仓库 revision，并按 [`reference/weights.json`](skills/page-imagery/reference/weights.json) 逐个校验权重文件 SHA-256；`mflux` 钉 `0.24.0`，Python 传递依赖不锁。
- **照片路线依赖：** 建运行环境要 [uv](https://docs.astral.sh/uv/)；首次 OCR 要 Xcode Command Line Tools（`swiftc`）。
- **语言（两条路线通用）：** `SKILL.md` 与脚本提示是中文，给生图模型的提示词是英文。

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

## 代码画封面

```bash
python3 -B <skill-dir>/scripts/render_code.py cover.html 1800 766 cover.png --square cover-square.png
```

脚本用无头 Chrome（缩放固定为 1）把同一文件截图两次，先放在临时目录，逐像素比较并核对尺寸；合格才写入输出文件，带 `--square` 时再另存中央正方形。不合格时不覆盖已有文件。退出码 0 为合格，1 为尺寸不对或两次不一致，2 为工具或输入错误。可用 `PAGE_IMAGERY_CHROME` 指定浏览器可执行文件，否则先找 macOS 默认安装位置，再找 `PATH`。

- **文件约束：** 单个 HTML 文件、原生 JS，不引外部脚本、样式、字体和图片；只用系统字体；随机数用固定种子，不用 `Math.random`、`Date`、动画和定时器。标题断行在代码里写死，不交给自动折行。
- **尺寸预设：** 公众号封面 1800×766（2.35:1），标题和主体放进中央 766×766，因为公众号后台发文时还要另裁一张 1:1 封面（只有这一项加 `--square`）；OG 图 1200×630；X 卡片 1200×675。OG 图和 X 卡片是常用参考尺寸，本仓只实测过 1800×766。
- **示例：** [`examples/code-cover.html`](skills/page-imagery/examples/code-cover.html)。

脚本通过只说明画面稳定，不说明画面对。一次 3 方案的封面实测里，出图的 Agent 自查 3 个全过，人工看图却在其中一个方向发现两处问题：标题断行把词组拆到两行，主图形看着像增长曲线、和主题无关。所以 Agent 先出 2–3 个方向，每个最多改 3 轮，最后由你挑。两次对比也拦不住粗粒度的 `Date`、延迟触发的定时器、JS 报错导致的白屏和外链资源。两次一致只对同一台机器、同一 Chrome 版本成立；换机器或升级 Chrome 后，字体和抗锯齿可能不同。

## 边界

- 不生成真实人物肖像、他人品牌或冒充真实店铺的照片。
- 不调用在线生图服务。

## 许可

本仓 MIT。模型权重单独下载，遵循其自身的 Apache-2.0 许可。
