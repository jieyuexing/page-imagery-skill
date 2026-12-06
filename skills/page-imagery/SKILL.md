---
name: page-imagery
description: 做落地页、展示页并要用本机模型生成配套照片，或给已有页面的占位图生成、替换、重做照片时使用：按图片位清单在本机用 FLUX.2 klein 出图，带避免画面出字的提示词规则、文字与品牌兜底和 OCR、多模态、人工三道闸门。画图解与流程图、录屏归档外部网页、用户已有现成照片或只做纯工具界面时不触发。
metadata:
  version: 0.1.1
---

# 页面配图（page-imagery）

本 Skill 只负责“图片位 → 合适的照片”。页面本身可由任何方式做出；若同时使用前端设计 Skill `impeccable`（pbakaus/impeccable，可选），让它走 code-led 路线（不用它的生图与 comp 环节）；其他自带配图步骤的设计 Skill 同理跳过它们的配图，图片按下面的合同留成图片位，再回到本 Skill 出图。实测依据见 `reference/evidence.md`。

下文 `<skill-base-dir>` 指本 `SKILL.md` 所在的绝对目录（按运行时报告的路径解析）；命令一律写成 `"<skill-base-dir>/scripts/..."`，cwd 保持在用户项目。

## 图片位合同

- 页面里：`<img src="images/<slot>.png" data-slot="<slot>" alt="...">`，`<slot>` 只用小写字母、数字和短横线。
- 同目录 `slots.json` 是提示词的唯一真源：

```json
[{"slot": "hero", "aspect": "16:9", "prompt": "...", "expect_text": "ALDER & SPINE"}]
```

`aspect` 取 `16:9`、`4:3`、`1:1`、`3:4`（分别出 1280×720、1024×768、1024×1024、768×1024，页面用 `object-fit: cover` 适配其他比例）。`expect_text` 可选，只在图里确实要一句字时写。

## 写提示词

本机模型是 4 步蒸馏模型，没有负向提示：写 “no text / no legible text” 不起作用，不要依赖。

- 不安排带字物件：招牌、门口立牌、黑板、菜单、海报、路牌门牌、标签卡、书脊特写、朝外的书封都会被画上乱码。
- 必须出现时让它当主体并写成空白（“a plain dark slate with nothing on it”）。主体多半照做，但顺带入画的书封、相框、书脊仍常带小字。
- 不描述文字内容：“poster announcing a reading night” 必然写出（且常拼错）标题。
- 同一页提示词末尾挂同一句风格句，与页面配色一致。示例：

```text
Wide exterior photograph of a small corner bookshop at blue hour, deep bottle green timber shopfront with warm-lit windows, the sign board above the windows is blank painted wood, damp pavement reflecting the light. Shot on 35mm color negative film, muted saturation, gentle film grain.
```

## 页面需要文字或品牌时

1. 文字放 HTML：店名、标题、价格用页面文字和 CSS 叠在图上。
2. Logo 与真实品牌素材不让模型画：生成留空的招牌或区域，用 CSS 把用户提供的 SVG/PNG 叠上去。没有素材就问用户要或不放，不编造。
3. 照片里确需一句大字（如店招）：在该图片位写 `expect_text`，提示词写 `the sign board reads "ALDER & SPINE" in large gold serif letters`，只写一句、要大、提示词里别再出现其他词句。大号店招实测写对率高，海报类低；过不了闸门就退回第 1 条。

## 生成

```bash
bash "<skill-base-dir>/scripts/fill.sh" <页面目录>                      # 缺的图全部生成，已存在的跳过
bash "<skill-base-dir>/scripts/fill.sh" <页面目录> --slot hero --slot cafe --reseed   # 指定图换种子覆盖重做
```

`fill.sh` 先检查本机：
- 不是 Apple Silicon macOS：直接说明本机不支持本地出图，停下。
- 是 Apple Silicon 但没装好：说明需要约 8 GB 磁盘（权重 4.3 GB、运行环境 1.1 GB、uv 缓存约 2.6 GB，事后可 `uv cache clean`），先向用户说明磁盘与下载占用并取得同意后再跑 `bash "<skill-base-dir>/scripts/setup.sh"`（或 `--from <已下载的权重目录>` 从本地导入）；安装钉死 `mflux==0.24.0` 与权重 revision，并逐个校验权重文件哈希（Python 传递依赖不锁）。不要自动下载。

单张通常 11–30 秒；一次调用只加载一次模型，所以重做多张时把 `--slot` 写在同一次调用里。

## 三道闸门（每张图都过）

1. **OCR**：`python3 -B "<skill-base-dir>/scripts/check.py" <页面目录>` 用 macOS Vision 识别（首跑需 `swiftc`，编译到缓存目录）。没有 `expect_text` 的图读出任何字即不合格；有 `expect_text` 的图读出的字必须恰好拼成它，多一个、少一个都不合格。OCR 抓不到糊字，读出 0 不等于干净。
2. **多模态预筛**：把每张原图单张、原尺寸交给能看图的模型（可交给子 Agent），只问：“原图上除了 `expect_text` 那句以外，任何物件上有没有字母、数字或成片的伪字形？”回答有就不合格。宁严勿松：误报只多一次重做，漏判会上线。
3. **人工确认**：装了 inline-brief（jieyuexing/inline-brief-skill）就用它的 `<ib-picker>` 把全部图片连同前两道的结论给用户过目，用户勾选要重做的；没装就直接把图连同结论给用户看。picker 有整页 6 MiB 的图片上限，所以放 `check.py --previews <预览目录>`（放在 picker 源码同目录） 生成的预览图（900 宽 JPEG），每项附原图绝对路径供放大核对。图片位少于 2 个时直接把图给用户看。

前两道不合格的图用 `--reseed` 重做后从第 1 道重新过，最多 3 轮；3 轮仍不合格就删掉提示词里的带字物件再做一轮，再不行就带着不合格标记交给第 3 道由用户定。

## 边界

- 只在装好权重的 Apple Silicon Mac 上出图，不自行改用在线生图服务；用户明确要改用在线服务时，那不属于本 Skill 的流程，由用户自己决定用哪家。
- 不生成真实名人或特定真人的肖像，不生成他人品牌或冒充真实店铺的照片。
