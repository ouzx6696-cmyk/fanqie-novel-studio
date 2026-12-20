# 番茄小说工作室（Fanqie Novel Studio · v2.1.0）

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)

专业中文网文创作、长篇精修与编辑工作台，面向番茄小说生态（擅长快爽，同时完整支持稳推、慢燃、叠档与多视角长篇）。项目由 **渐进式披露 AI Agent Skill 知识库**、**零依赖 Python CLI 机械门禁工具**、**17 份按需创作模板** 与 **零依赖单文件 HTML 可视化编辑台** 四部分构成。

---

## 核心能力一览

| 维度 | 核心能力 | 入口 |
|---|---|---|
| **AI 创作与编辑 Skill** | 遵循「理解→判断→转化→辨别」，覆盖创作基因、卷—幕—章三级结构、黄金三章、一/二阶去 AI 腔、四拍快爽反杀、反表层模仿机制迁移与三轮长篇精修 | [SKILL.md](SKILL.md) |
| **零依赖 CLI 门禁工具** | 11 个只读优先子命令：双口径字数、高密叹号/文字墙/AI 腔与句长节奏均质线索、跨章接缝微倒带、对话级声线漂移、134 维 `style-drift` 文风偏移、连载/完本双模式溢出审计、发布包一致核验与 JSON 快照导出 | [scripts/novel.py](scripts/novel.py) |
| **单文件 HTML 工作台** | 纯白现代轻量编辑部界面，双击离线即开；内置 5 大核心视图（全景路线图 / 质检仪表盘 / 三级大纲与记忆 / 技法与范例检索 / 双稿盲评与六维评分） | [index.html](index.html) |
| **系统架构与优化蓝图** | 完整阐述 Skill 三层架构、长篇全链路工作流、三端规则同源矩阵与全量优化落地账本 | [ARCHITECTURE.md](ARCHITECTURE.md) · [OPTIMIZATION_PLAN.md](OPTIMIZATION_PLAN.md) |

---

## 快速上手

### 1. 作为 AI Agent Skill 使用
将本仓库目录注册至支持 Agent Skills 开放标准的环境（如 Codex / Claude Code / Cursor 等）。Agent 会通过 [SKILL.md](SKILL.md) 的三层渐进式披露机制按当前创作问题按需读取对应方法论与范例，不污染上下文窗口。

### 2. 打开 HTML 可视化工作台
无需安装 Node 或构建工具，直接在现代浏览器中双击打开根目录 [index.html](index.html) 即可离线运行：
- 开箱内置《死炉开锋》长篇示范书稿，可直接体验全部 5 大视图与原文高亮定位；
- 点击顶栏 **「载入作品目录」** 选择本地小说文件夹，实时解析 UTF-8 / GB18030 正文、大纲、热账与伏笔；
- 或点击侧栏 **「导入 JSON 快照」** 载入 `novel.py report` 生成的结构化报告。

### 3. 运行 Python CLI 辅助工具（Python 3.10+，零第三方依赖；Windows 下请用 `python` 或实际解释器路径）
```bash
# 按需初始化新书目录（minimal 极简试写 / standard 标准长篇，绝不覆盖已有文件）
python3 scripts/novel.py -C 我的小说 init --profile standard --title 书名 --rhythm fast

# 双口径字数统计与存稿续航推演（纯汉字 + 番茄口径估算）
python3 scripts/novel.py -C 我的小说 stats --published C020 --daily 4000

# 增强机械质检（含高密叹号、竖屏文字墙、二阶AI腔、句长均质、伪钩子与节奏自适应对话比）
python3 scripts/novel.py -C 我的小说 qa --brief --rhythm fast

# 跨章接缝微倒带扫描 & 人物专属自称漂移核查 & 134维文风漂移监测
python3 scripts/novel.py -C 我的小说 seam-check
python3 scripts/novel.py -C 我的小说 check-voice
python3 scripts/novel.py -C 我的小说 style-drift

# 可选联动 author-persona-skill：在彼端执行 aps.py export-pack <out_dir>/style_profile.json --format fanqie --out-dir 我的小说
# 将自动生成 设定/风格.md、参考/借用.md 与 设定/style_gate.json 供 style-drift 自动读取

# 连载期（默认跳过大纲/伏笔未来计划）与完本全量溢出审计 & 发布包 100% 一致性门禁
python3 scripts/novel.py -C 我的小说 audit-refs
python3 scripts/novel.py -C 我的小说 audit-refs --mode complete
python3 scripts/novel.py -C 我的小说 export --out 导出/成稿.txt
python3 scripts/novel.py -C 我的小说 verify-pack --exported 导出/成稿.txt --check-style

# 导出 v2 结构化快照供 HTML 工作台载入
python3 scripts/novel.py -C 我的小说 report --out 导出/workbench-report.json
```

---

## 文档导航

- **架构总览**：[ARCHITECTURE.md](ARCHITECTURE.md) — Skill 三层渐进式架构、端到端工作流、三端规则同源矩阵与完整资产目录。
- **全面优化计划**：[OPTIMIZATION_PLAN.md](OPTIMIZATION_PLAN.md) — 全量诊断结论、2026 平台新规对齐与 P0/P1/P2 优化台账。
- **创作方法论**：[创作原理](references/writing/principles.md) · [故事构建](references/writing/story.md) · [人物规则](references/writing/characters.md) · [叙事正文](references/writing/narrative.md) · [审改去AI腔](references/writing/editing.md) · [题材契约](references/writing/genres.md)
- **技法与范例**：[技法库](references/craft/techniques.md) · [拆书迁移](references/craft/study.md) · [六篇范例导读](references/craft/examples/examples-guide.md)
- **长篇运营**：[作品组织与工具](references/long-form/project.md) · [创作记忆](references/long-form/memory.md) · [长篇工作流](references/long-form/workflow.md) · [长篇精修](references/long-form/revision.md) · [平台参考](references/long-form/platform.md)

---

## 质量验证

运行全量回归测试（含 CLI 功能测试、全库 Markdown 链接完整性校验、Skill Schema 校验与 HTML 内联脚本语法检查）：

```bash
python3 -m unittest discover -s tests -v
```

---

## 许可证

本项目自 2026-12-20 起按 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE) 提供。该许可证属于 **source-available（源代码可用）** 许可证，而非 OSI 认可的开源许可证；此前已发布的版本仍按其发布时随附的许可证提供。相关内容与引用来源见 [NOTICE.md](NOTICE.md)。
