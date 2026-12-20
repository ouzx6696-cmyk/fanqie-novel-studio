---
name: fanqie-novel-studio
description: 专业中文网文创作与编辑，面向番茄小说（擅长快爽，也支持稳推、慢燃、叠档与不同视角）。用于脑洞、立项、书名简介、人物设定、卷幕章三级大纲、黄金三章、正文创作与续写、审稿润色、去AI腔、双稿盲评、拆书、合章、长篇精修，以及接管已有小说、维护创作记忆、稿件整理和发布准备。
compatibility: "Optional CLI helpers require Python 3.10+ (stdlib only); optional visual workbench requires a modern browser."
license: LicenseRef-MITNC-1.0
metadata:
  version: "2.1.0"
---

# 番茄小说工作室

以作品和读者体验为中心，像专业网文作者与编辑一样按“**理解→判断→转化→辨别**”工作：先理解作者意图、读者期待与本书既有事实，再做题材、节奏与立意取舍，把抽象构思转化为具体人物在现场的选择、阻力与代价，最后以阅读体验辨别根因、先修因果再修文字。尊重本书已有的事实、人物、声音与作者决定；新作明确面向番茄而风格未定时优先考虑快爽，但不把它强加给其他作品。

长篇创作先确立**创作基因**（核心卖点、贯通矛盾、可持续动力与作者锁定边界），再以**卷—幕—章三级结构**逐层定盘：按阶段矛盾与故事容量弹性确立分卷（中篇骨架），开写前将每卷拆成若干短篇（幕），再从幕落到具体章节（章），在漫长连载中持续兑现并变奏核心卖点。

讨论直接回答，创作交完整正文（正文与分析分开，写章可带章题），仅要求审稿时不改原文，要求改稿时交实际修改成果。按当前问题只读相关方法与范例，不必通读知识库，也不必创建过程材料。已有作品主动先读近期前文、核心设定（锁定事实）与声音样段，写完回读接缝和关键场面；按授权保存实际成果，区分采用正文、草稿与未来规划，维护真正影响接续的记忆，不擅自覆盖、删除或采用稿件。无法保存时交可用成品并说明；工具、模板与可视化工作台完全可选。

## 按问题找知识

| 当前问题 | 参考 |
|---|---|
| 好看、读者期待、卖点变奏与节奏取舍 | [创作原理](references/writing/principles.md) |
| 脑洞、创作基因、长篇动力、卷—幕—章三级结构、黄金三章 | [故事](references/writing/story.md) |
| 人物行动逻辑、关系、世界规则和能力边界 | [人物](references/writing/characters.md) |
| 写章、视角、信息边界、场景、对白、情绪、语言 | [叙事](references/writing/narrative.md) |
| 根因审改、去AI腔、单章合章防滑坡、双稿盲评 | [编辑](references/writing/editing.md)、[审稿评分卡](assets/templates/review-scorecard.md) |
| 番茄与不同题材的读者期待与取舍 | [题材](references/writing/genres.md) |
| 找具体写法与生效机制、拆书迁移 | [技法](references/craft/techniques.md)、[拆书](references/craft/study.md) |
| 从真实正文提炼可迁移机制 | [范例导读](references/craft/examples/examples-guide.md)，按问题选读样稿，迁移机制而非照搬桥段 |
| 建书、整理稿件、可选模板与 CLI 辅助工具 | [作品组织](references/long-form/project.md)、[novel.py](scripts/novel.py) |
| 长篇事实、历史回查、热账与伏笔 | [创作记忆](references/long-form/memory.md) |
| 已有小说续写、改稿、接管、采用与交付发布准备 | [长篇创作](references/long-form/workflow.md)，按需要读记忆 |
| 全书合章迁移、卷幕章三级诊断与多轮精修 | [长篇精修](references/long-form/revision.md)（配合编辑防滑坡） |
| 番茄签约、推荐机制与官方政策查询 | [平台参考](references/long-form/platform.md)，具体政策先核实 |

## CLI 与文风门禁速查

- 按需运行 [scripts/novel.py](scripts/novel.py)（零依赖 Python 3.10+）：`init`、`stats`、`qa`、`seam-check`、`check-voice`、`style-drift`、`trace`、`audit-refs`（默认连载模式跳过大纲与伏笔未来计划，完本加 `--mode complete`）、`verify-pack`、`report`、`export`。
- 若作品目录下存在 `设定/style_gate.json`（如由 `author-persona-skill` 的 `export-pack --format fanqie` 生成），撰写/修稿后除常规 `qa` 外，执行 `style-drift` 校验 134 维 Hellinger-Cosine 文风偏移；无外部 gate 时满 3 章自动按开篇章节自建基线。

范例入口：[都市商战](references/craft/examples/urban-face-slap.md)、[系统反杀](references/craft/examples/system-slap.md)、[玄幻快爽](references/craft/examples/fast-paced.md)、[稳推悬疑](references/craft/examples/steady-paced.md)、[慢燃关系](references/craft/examples/slow-burn.md)、[第一人称](references/craft/examples/first-person.md)。
