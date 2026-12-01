# 系统与 Skill 架构文档（v2.1.0）

本文档系统阐述《番茄小说工作室》的 **Agent Skill 三层渐进式披露架构**、**端到端长篇网文生产工作流**、**方法论—CLI—HTML 工作台—author-persona-skill 同源规则矩阵**，以及全部知识与工程资产的职责边界。

---

## 一、Skill 三层渐进式披露架构

为避免在长篇小说创作会话中塞入数万字规则导致上下文膨胀，项目严格遵循 Agent Skills 开放标准的 **三层渐进式披露（Progressive Disclosure）** 设计：

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Level 1 · 发现层（常驻系统上下文，~100 tokens）                           │
│  └─ SKILL.md YAML Frontmatter (name / description / compatibility)      │
│  └─ agents/openai.yaml (平台外观、默认提示词与图标映射)                   │
├─────────────────────────────────────────────────────────────────────────┤
│ Level 2 · 激活层（命中任务意图后加载，精简 ≤ 60 行）                       │
│  └─ SKILL.md 正文：核心创作观（理解→判断→转化→辨别）+ 按问题路由表          │
├─────────────────────────────────────────────────────────────────────────┤
│ Level 3 · 执行与引用层（严格按当前卡点按需加载 / 命令行黑盒执行）           │
│  ├─ references/writing/*    (6 篇通用写作与编辑方法论)                    │
│  ├─ references/craft/*      (技法库 + 拆书方法 + 6 篇完整教学范例)         │
│  ├─ references/long-form/*  (5 篇长篇组织、记忆、工作流、精修与平台参考)    │
│  ├─ assets/templates/*      (17 份按需取用的 Markdown / YAML 模板)        │
│  ├─ scripts/novel.py        (11 个只读优先 Python 标准库命令，不占上下文)  │
│  └─ index.html              (零依赖单文件 HTML 可视化编辑台)              │
└─────────────────────────────────────────────────────────────────────────┘
```

**关键架构铁律**：
1. **Skill 目录与作品目录物理隔离**：`novel.py` 硬性拦截任何指向 Skill 根目录内部的读写/初始化路径，确保作者稿件永远独立演进。
2. **只读优先、严禁破坏性盲替**：所有质量检测与审计命令（`qa`、`seam-check`、`check-voice`、`style-drift`、`audit-refs`、`verify-pack`）严格只读，不自动正则篡改原文；导出与建书强制防覆盖。
3. **人机文档分离**：`SKILL.md` 与 `references/*` 服务 AI Agent 精准路由；`README.md`、`ARCHITECTURE.md` 与 `OPTIMIZATION_PLAN.md` 服务人类作者与维护者全景理解。

---

## 二、端到端长篇创作与精修工作流

结合 2026 年番茄小说分级签约（新人完本签约通道 / Lv.2+ 双选）与「取消推荐强制保底（连载最多 3 次评估、完本仅 1 次评估）」的新生态，工作流收束为五个严密咬合的阶段：

```text
阶段 1：立项定盘          阶段 2：逐层展开          阶段 3：写章与热账沉降
┌─────────────────┐      ┌─────────────────┐      ┌──────────────────────┐
│ 创作基因四问     │ ───► │ 全书总盘(多卷)   │ ───► │ 正文写作(四拍/竖屏)   │
│ 书名+三拍简介    │      │ 卷纲(中篇骨架)   │      │ 回读接缝与关键场面     │
│ book.yaml 初始化 │      │ 幕纲(短篇)+章纲  │      │ 热账三向沉降(长线/人物)│
└─────────────────┘      └─────────────────┘      └──────────┬───────────┘
                                                             │
阶段 5：门禁交付          阶段 4：三级诊断与精修              ▼
┌─────────────────┐      ┌───────────────────────────────────────────────┐
│ export 规范 TXT │ ◄─── │ 第一轮双视角体检 → 第二轮合章提纯 → 第三轮重写  │
│ audit-refs 清零 │      │ qa/seam-check/check-voice/style-drift/盲评    │
│ verify-pack 终检│      │ HTML 工作台全景复核（文风/趋势/高亮/伏笔/溢出） │
└─────────────────┘      └───────────────────────────────────────────────┘
```

---

## 三、方法论 · CLI · HTML 工作台三端规则同源矩阵

所有在方法论文档中可机械化定位的规则，均已在 `scripts/novel.py` 与 `index.html` 中实现 **100% 同源规则校验**（134 维文风距离更与 `author-persona-skill` 误差 < 0.0005），避免文档与工具口径分裂：

| 编辑规范与方法论出处 | `scripts/novel.py` 实现 | `index.html` 工作台呈现 | 裁决边界 |
|---|---|---|---|
| 番茄后台计字口径差异（[platform.md](references/long-form/platform.md)） | `count_han` + `count_fanqie` 双口径统计 | 仪表盘双口径 KPI、趋势柱图、存稿双口径续航 | 估算口径，以平台后台为准 |
| 施工残留与空稿拦截（[workflow.md](references/long-form/workflow.md)） | `qa` / `export` / `verify-pack` 硬阻断（退出码 1） | 表格硬阻断标红 + 原文抽屉行级定位 | 硬阻断，未清理默认禁导出 |
| 残废标点与裸露粗体（[editing.md](references/writing/editing.md)） | `qa` 检出 `？。/！。/——。/拟声句号` 与 `**粗体**` | 原文抽屉行级高亮提示 | 机械线索，须人工上下文复核 |
| 感叹号高密（>12/千字）与长章零叹号（[editing.md](references/writing/editing.md)） | `qa` 双边阈值检测（严禁自动全局替换） | 感叹号密度 SVG 柱图 + `12/千字` 虚线警戒线 | 机械线索，不机械抹平高潮 |
| 竖屏防文字墙（[narrative.md](references/writing/narrative.md)） | `qa` 检出单段超 180 汉字段落并报行号 | 表格「文字墙」列计数 + 原文抽屉定位 | 手机阅读线索，舒展段可酌情保留 |
| 一/二阶 AI 腔、节拍器句长与伪钩子（[editing.md](references/writing/editing.md)） | `qa` 检出全知科普词、生理微动作标签、`rhythm_flatness` 句长均质与伪钩子 | 原文抽屉分类行号高亮 + 盲评对比器实时统计 | 根因排查入口，非机械禁词表 |
| 对话占比与节奏适配（[editing.md](references/writing/editing.md)） | `qa --rhythm` 对 `fast` 档按 `18%–50%` 双向提示（剔除行内概念引号） | 节奏分段切换器即时重算 + `18%` / `50%` 参考线 | 慢燃/稳推绝不误杀低对话章 |
| 跨章微倒带接缝验收（[narrative.md](references/writing/narrative.md)） | `seam-check` 比对上章尾 3 句与下章首 3 句实词重合 | 质检视图「跨章接缝与声线一致性」面板直达原文 | 启发式提示，须连读两章核对 |
| 人物专属自称与说话人归属（[characters.md](references/writing/characters.md)） | `check-voice` 说话人归属解析 + 锁定自称与经典混用对（识别逗号动作句） | 质检视图声线漂移提示区，点击直达对应原文行 | 严禁跨角色全局正则盲替 |
| 134 维中后期文风漂移与跨库门禁（[editing.md](references/writing/editing.md)） | `style-drift`（自动读取 `设定/style_gate.json` 或开篇 LOO 自建基线） | 文风距离 `D_HC` 趋势柱图 + 漂移归因面板 + 抽屉展示 | APS / CLI / HTML 三端一致 |
| 合章/拆章溢出旧章号清零（[memory.md](references/long-form/memory.md)） | `audit-refs --mode serialized\|complete` 连载/完本双模式扫描 | 三级大纲视图「溢出章号审计」专页（与 `book.yaml status` 同源） | 连载跳过未写大纲，完本必全清零 |
| 发布包 100% 一致性核验（[revision.md](references/long-form/revision.md)） | `verify-pack`（严格章序导出对比 + `--check-style` 可选文风门禁） | 通过 `report` JSON 或本地目录实时汇总 | 终检门禁，最终由作者拍板 |
| 按症状找技法与 6 篇范例迁移（[techniques.md](references/craft/techniques.md)） | —（文档与范例层） | 工作台「技法与范例检索」交互视图 | 迁移底层机制，严防道具污染 |
| 六维 10 分制与双稿盲评（[revision.md](references/long-form/revision.md)） | —（[review-scorecard.md](assets/templates/review-scorecard.md)） | 工作台「双稿盲评与六维评分」交互评分卡 | 连续性硬伤一票否决 |

---

## 四、全量资产清单

| 分类 | 路径 | 数量 | 核心职责 |
|---|---|---|---|
| 技能入口与配置 | `SKILL.md`、`agents/openai.yaml`、`assets/icon.svg` | 3 | Agent 发现、路由与平台外观配置 |
| 项目与架构文档 | `README.md`、`ARCHITECTURE.md`、`OPTIMIZATION_PLAN.md` | 3 | 人类使用指南、系统架构与演进账本 |
| 写作与编辑方法论 | `references/writing/*.md` | 6 | 原理、故事、人物、叙事、编辑、题材 |
| 技法与范例库 | `references/craft/*.md`、`references/craft/examples/*.md` | 9 | 九类技法、三步拆书、导读与 6 篇完整样稿 |
| 长篇与平台参考 | `references/long-form/*.md` | 5 | 作品组织、记忆、工作流、精修、平台政策 |
| 可选创作模板 | `assets/templates/*.md`、`assets/templates/book.yaml` | 17 | 定位、配置、三级大纲、记忆、借用与审稿评分卡 |
| 工程工具与测试 | `scripts/novel.py`、`tests/test_novel.py`、`tests/test_docs.py` | 3 | 11 命令 CLI + 全量功能/文档/链接/版本/JS parity 测试 |
| 可视化工作台 | `index.html` | 1 | 零依赖单文件 5 视图编辑部工作台 |
