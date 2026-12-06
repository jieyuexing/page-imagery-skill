---
name: page-imagery
description: 做文章或仓库的封面、分享卡、OG 图、题图，或给落地页、展示页配照片（含替换、重做已有页面的占位照片）时使用。要照片感的在本机用 FLUX.2 klein 出图，带避免画面出字的提示词规则、文字与品牌兜底和 OCR、多模态、人工三道闸门；封面、分享卡、OG 图这类不需要照片感的抽象画面用单文件 HTML 的 Canvas 或 SVG 纯代码画，无头 Chrome 截图出 PNG，再人工看图。画架构图、示意图、流程图、图解或数据图表，录屏归档外部网页，用户已有现成图片，或只做纯工具界面时不触发。
metadata:
  version: 0.2.0
---

# 页面配图（page-imagery）

本 Skill 只负责“页面或文章里的图片位 → 合适的图”，按画面选路线：

| 画面 | 路线 | 做法 |
| --- | --- | --- |
| 要照片感：实景、物件、空间氛围 | 照片路线（FLUX） | 本机 FLUX.2 klein 出图，每张过 OCR、多模态、人工三道闸门 |
| 不要照片感：封面、分享卡、OG 图、题图等抽象图形、光效、几何排版 | 代码画 | 单文件 HTML 用 Canvas 2D 或内联 SVG 画，文字由代码排版，无头 Chrome 截图，人工看图 |

拿不准时：画面要像真实拍到的东西就走照片路线；画面要带标题文字，或只靠色块、线条、光效表达就走代码画。代码画不下载模型权重，只要本机有 Chrome 或 Chromium。

页面本身可由任何方式做出；若同时使用前端设计 Skill `impeccable`（pbakaus/impeccable，可选），让它走 code-led 路线（不用它的生图与 comp 环节）；其他自带配图步骤的设计 Skill 同理跳过它们的配图，图片按下面的合同留成图片位，再回到本 Skill 出图。实测依据见 `reference/evidence.md`。

下文 `<skill-base-dir>` 指本 `SKILL.md` 所在的绝对目录（按运行时报告的路径解析）；命令一律写成 `"<skill-base-dir>/scripts/..."`，cwd 保持在用户项目。

## 照片路线（FLUX）

### 图片位合同

- 页面里：`<img src="images/<slot>.png" data-slot="<slot>" alt="...">`，`<slot>` 只用小写字母、数字和短横线。
- 同目录 `slots.json` 是提示词的唯一真源：

```json
[{"slot": "hero", "aspect": "16:9", "prompt": "...", "expect_text": "ALDER & SPINE"}]
```

`aspect` 取 `16:9`、`4:3`、`1:1`、`3:4`（分别出 1280×720、1024×768、1024×1024、768×1024，页面用 `object-fit: cover` 适配其他比例）。`expect_text` 可选，只在图里确实要一句字时写。

### 写提示词

本机模型是 4 步蒸馏模型，没有负向提示：写 “no text / no legible text” 不起作用，不要依赖。

- 不安排带字物件：招牌、门口立牌、黑板、菜单、海报、路牌门牌、标签卡、书脊特写、朝外的书封都会被画上乱码。
- 必须出现时让它当主体并写成空白（“a plain dark slate with nothing on it”）。主体多半照做，但顺带入画的书封、相框、书脊仍常带小字。
- 不描述文字内容：“poster announcing a reading night” 必然写出（且常拼错）标题。
- 同一页提示词末尾挂同一句风格句，与页面配色一致。示例：

```text
Wide exterior photograph of a small corner bookshop at blue hour, deep bottle green timber shopfront with warm-lit windows, the sign board above the windows is blank painted wood, damp pavement reflecting the light. Shot on 35mm color negative film, muted saturation, gentle film grain.
```

### 页面需要文字或品牌时

1. 文字放 HTML：店名、标题、价格用页面文字和 CSS 叠在图上。
2. Logo 与真实品牌素材不让模型画：生成留空的招牌或区域，用 CSS 把用户提供的 SVG/PNG 叠上去。没有素材就问用户要或不放，不编造。
3. 照片里确需一句大字（如店招）：在该图片位写 `expect_text`，提示词写 `the sign board reads "ALDER & SPINE" in large gold serif letters`，只写一句、要大、提示词里别再出现其他词句。大号店招实测写对率高，海报类低；过不了闸门就退回第 1 条。

### 生成

```bash
bash "<skill-base-dir>/scripts/fill.sh" <页面目录>                      # 缺的图全部生成，已存在的跳过
bash "<skill-base-dir>/scripts/fill.sh" <页面目录> --slot hero --slot cafe --reseed   # 指定图换种子覆盖重做
```

`fill.sh` 先检查本机：
- 不是 Apple Silicon macOS：直接说明本机不支持本地出图，停下。
- 是 Apple Silicon 但没装好：说明需要约 8 GB 磁盘（权重 4.3 GB、运行环境 1.1 GB、uv 缓存约 2.6 GB，事后可 `uv cache clean`），先向用户说明磁盘与下载占用并取得同意后再跑 `bash "<skill-base-dir>/scripts/setup.sh"`（或 `--from <已下载的权重目录>` 从本地导入）；安装钉死 `mflux==0.24.0` 与权重 revision，并逐个校验权重文件哈希（Python 传递依赖不锁）。不要自动下载。

单张通常 11–30 秒；一次调用只加载一次模型，所以重做多张时把 `--slot` 写在同一次调用里。

### 三道闸门（照片路线每张图都过）

1. **OCR**：`python3 -B "<skill-base-dir>/scripts/check.py" <页面目录>` 用 macOS Vision 识别（首跑需 `swiftc`，编译到缓存目录）。没有 `expect_text` 的图读出任何字即不合格；有 `expect_text` 的图读出的字必须恰好拼成它，多一个、少一个都不合格。OCR 抓不到糊字，读出 0 不等于干净。
2. **多模态预筛**：把每张原图单张、原尺寸交给能看图的模型（可交给子 Agent），只问：“原图上除了 `expect_text` 那句以外，任何物件上有没有字母、数字或成片的伪字形？”回答有就不合格。宁严勿松：误报只多一次重做，漏判会上线。
3. **人工确认**：装了 inline-brief（jieyuexing/inline-brief-skill）就用它的 `<ib-picker>` 把全部图片连同前两道的结论给用户过目，用户勾选要重做的；没装就直接把图连同结论给用户看。picker 有整页 6 MiB 的图片上限，所以放 `check.py --previews <预览目录>`（放在 picker 源码同目录） 生成的预览图（900 宽 JPEG），每项附原图绝对路径供放大核对。图片位少于 2 个时直接把图给用户看。

前两道不合格的图用 `--reseed` 重做后从第 1 道重新过，最多 3 轮；3 轮仍不合格就删掉提示词里的带字物件再做一轮，再不行就带着不合格标记交给第 3 道由用户定。

## 代码画

### 步骤

1. 定用途和尺寸（见尺寸预设），写一句“这张图表达什么”，把标题按语义断好行。
2. 建工作目录：用户指定了就用，没指定就用 `<用户项目>/.page-imagery-work/<图名>/`。每个方向的 HTML、渲染图、方形图和预览都放这里。
3. 从示例复制出 2–3 个方向的 HTML，主图形或构图要不同，不能只是同一张换配色。
4. 每个方向用 `render_code.py` 渲染校验，再出 900 宽 JPEG 预览。
5. 用读图工具逐张打开原图、预览，需要 1:1 的用途再加方形图，按“看图自查”六项看。也可以交给能看图的子 Agent，每张单独看。有问题就改 HTML 重渲，每个方向最多改 3 轮。
6. 把全部方向连同自查结论交给用户挑（见“方向与轮次”）。
7. 交付选中方向的 PNG 和它的 HTML 源文件（以后改字可重渲），然后删掉整个工作目录，不提交进用户仓库。

代码画的产出不登记进 `slots.json`，也不跑 `fill.sh`、`check.py`：登记进去会被 `fill.sh` 当成照片图片位（缺图时用 FLUX 生成，`--reseed` 时覆盖），`check.py` 也会把标题文字判成不合格。页面里引用代码画的图时，`<img>` 不加 `data-slot`。

### 文件约束

- 一张图一个 `.html` 文件，原生 JS；不引外部脚本、样式表、字体和图片（没有 `<script src>`、`<link>`、`@import` 和外链 `url()`），断网也能画出来。用户提供的 Logo 只能内联（内联 SVG 或 data URI），不编造品牌素材。
- 字体只用系统字体，写成按平台回退的字体栈，如 `"PingFang SC", "Noto Sans CJK SC", sans-serif`。
- 随机数只用固定种子的伪随机函数（示例里的 mulberry32）；不用 `Math.random`、`Date`、`performance.now`、CSS 动画、定时器和 `requestAnimationFrame`，脚本在页面加载时同步画完。
- 画布与页面同宽高，`html, body` 设 `margin: 0; overflow: hidden`；文件里的宽高与渲染命令一致。
- 标题断行在代码里按语义写成行数组（如 `['听见', '潮汐的节奏']`），不交给宽度自动折行；用 `measureText` 量最长一行，放不进安全区就缩字号，不改断行。
- 主图形从“这张图表达什么”那句话里来；换个标题也成立的通用图形（增长曲线、星空、随机几何）不算切题。

最小示例：`<skill-base-dir>/examples/code-cover.html`（公众号封面，演示固定种子、系统字体、语义断行和安全区）。复制到工作目录再改，不在 Skill 目录里改。

### 尺寸预设

| 用途 | 宽×高 | 要求 |
| --- | --- | --- |
| 公众号封面（2.35:1） | 1800×766 | 标题和主体放进中央 766×766 安全区：公众号后台发文时还要另裁一张 1:1 封面。渲染时加 `--square` |
| OG 图 | 1200×630 | 主体居中，文字不贴边；不要求 1:1 安全区，不加 `--square` |
| X 卡片 | 1200×675 | 同 OG 图 |

OG 图和 X 卡片是常用参考尺寸，本仓只实测过 1800×766。

### 渲染与校验

```bash
python3 -B "<skill-base-dir>/scripts/render_code.py" <画面.html> 1800 766 <输出.png> --square <方形图.png>   # 公众号封面
python3 -B "<skill-base-dir>/scripts/render_code.py" <画面.html> 1200 630 <输出.png>                        # OG 图
sips -s format jpeg -s formatOptions 80 --resampleWidth 900 <输出.png> --out <预览.jpg>                      # macOS：900 宽预览
```

`render_code.py` 用无头 Chrome（缩放固定为 1）把同一文件截图两次，都先放在临时目录，解码后逐像素比较，并核对尺寸。合格才写入 `<输出.png>`；带 `--square` 时再另存中央正方形（边长取宽高中较小者）。不合格或出错时不写、也不覆盖已有文件。退出码：0 合格，1 尺寸不对或两次不一致，2 工具或输入错误。只用 python3 标准库，不装别的。

Chrome 路径先读环境变量 `PAGE_IMAGERY_CHROME`（设了就只用它，必须是可执行文件），再找 macOS 默认安装位置，再找 PATH 里的 `google-chrome`、`google-chrome-stable`、`chromium`、`chromium-browser`。都找不到就报错退出，不改用别的渲染方式。

900 宽预览一图两用：查缩略图是否可读，也给 `<ib-picker>` 用。picker 有整页 6 MiB 的图片上限，放预览 JPEG，不放原尺寸 PNG。非 macOS 没有 `sips`，用读图工具按约一半尺寸查看代替。

两次对比拦不住这些情况，所以人工看图不能省：
- 粗粒度的 `Date`：两次渲染落在同一分钟里，画面相同。
- 延迟触发的定时器：两次都在触发前截图。
- JS 报错：两次都是白屏或半截画面。
- 外链资源：两次都缺。
- 文件里的画布尺寸和命令宽高不一致：比如按 1800×766 画的文件用 1200×630 渲染，脚本只核对截图尺寸，不会报。

两次一致只说明在本机、这个 Chrome 版本上可复现；换机器或升级 Chrome 后，字体和抗锯齿可能不同，交付以本机渲染的 PNG 为准。实测只在 macOS 上跑过。

### 看图自查（每张都过）

脚本通过只说明画面稳定、尺寸对，不说明画面对。逐项看：

1. **断行**：每行是完整的意思，没有把一个词或词组拆到两行（“听见潮 / 汐的节奏”不合格）。
2. **错字**：没有错字、缺字方框，没有回退成别的字体。
3. **伪文字**：除了自己写的标题和副标题，画面上没有像字的纹样。
4. **切题**：主图形能从“这张图表达什么”那句话推出来，不是通用背景。
5. **安全区与遮挡**：文字没有被线条、图形压住，也不贴边；需要 1:1 的用途在方形图里标题和主体完整。
6. **缩略图**：900 宽预览里仍能一眼读出标题。

### 方向与轮次

- 每个方向自查后最多改 3 轮，每轮只改一两处，记下改了什么；3 轮仍有问题就带着问题交给用户。
- 最后把全部方向连同自查结论给用户挑：装了 inline-brief 就用 `<ib-picker>`（放 900 宽 JPEG 预览，每项附原图绝对路径），没装就直接给图。自查会漏（实测里错误断行和不切题的主图形都是人工看图才发现的），所以用户确认这一步不省。

## 边界

- 照片只在装好权重的 Apple Silicon Mac 上出，不自行改用在线生图服务；用户明确要改用在线服务时，那不属于本 Skill 的流程，由用户自己决定用哪家。
- 两条路线都不生成真实名人或特定真人的肖像，不生成他人品牌或冒充真实店铺的图；代码画同样不画他人 Logo 和商标。
