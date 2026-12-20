# 番茄小说工作室

**面向番茄小说的中文网文创作、长篇精修与编辑工作台。**

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](scripts/novel.py)
[![Version 2.1.0](https://img.shields.io/badge/Version-2.1.0-2ea44f.svg)](SKILL.md)
[![Offline HTML](https://img.shields.io/badge/HTML-Offline%20Workbench-E34F26.svg)](index.html)

一个可交给 AI Agent 使用的中文网文创作 Skill，也是一套开箱即用的离线工作台。覆盖从脑洞、立项、卷—幕—章三级大纲，到黄金三章、正文续写、去 AI 腔、双稿盲评、合章与长篇精修的创作链路。Python CLI 与单文件 HTML 工作台均为零第三方依赖。

## 核心能力

| 模块                    | 能做什么                                                                                                                                                      | 入口                                                                              |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| **AI 创作与编辑 Skill** | 按「理解 → 判断 → 转化 → 辨别」工作，覆盖创作基因、三级结构、黄金三章、去 AI 腔、双稿盲评、拆书、合章与长篇精修                                               | [SKILL.md](SKILL.md)                                                              |
| **Python 质量工具**     | 11 个只读优先子命令：双口径字数、文字墙 / AI 腔 / 句长节奏线索、跨章接缝微倒带、声线漂移、134 维文风偏移、连载 / 完本溢出审计、发布包一致核验与 JSON 快照导出 | [scripts/novel.py](scripts/novel.py)                                              |
| **离线 HTML 工作台**    | 全景路线图 / 质检仪表盘 / 三级大纲与记忆 / 技法与范例检索 / 双稿盲评与六维评分，浏览器双击即开                                                                | [index.html](index.html)                                                          |
| **模板与文档**          | 17 份按需创作模板、创作方法、范例、系统架构与优化记录                                                                                                         | [ARCHITECTURE.md](ARCHITECTURE.md) · [OPTIMIZATION_PLAN.md](OPTIMIZATION_PLAN.md) |

## 快速开始

### 1. 作为 AI Agent Skill 使用

将仓库目录加载到支持 Agent Skills 的环境（如 Codex、Claude Code、Cursor）。Agent 会从 [SKILL.md](SKILL.md) 进入，按当前问题只读取需要的方法与范例：

```bash
git clone https://github.com/ouzx6696-cmyk/fanqie-novel-studio.git
```

### 2. 打开离线 HTML 工作台

无需安装 Node 或构建工具，直接在现代浏览器中打开 [index.html](index.html) 即可离线使用：

- 内置《死炉开锋》示范书稿，可直接体验 5 大视图与原文高亮定位；
- 点击「载入作品目录」读取本地小说文件夹（UTF-8 / GB18030），或导入 `novel.py report` 生成的 JSON 快照。

### 3. 运行 Python CLI

需要 Python 3.10+，无第三方依赖：

```bash
# 初始化作品
python3 scripts/novel.py -C 我的小说 init --profile standard --title 书名 --rhythm fast

# 字数、质检、文风漂移与导出
python3 scripts/novel.py -C 我的小说 stats --published C020 --daily 4000
python3 scripts/novel.py -C 我的小说 qa --brief --rhythm fast
python3 scripts/novel.py -C 我的小说 style-drift
python3 scripts/novel.py -C 我的小说 export --out 导出/成稿.txt
```

Windows 下使用 `python` 或实际解释器路径；其余子命令与参数见 `python3 scripts/novel.py --help`。

需要把既有作品的风格约束带入本书，可配合 [author-persona-skill](https://github.com/ouzx6696-cmyk/author-persona-skill) 的 `export-pack --format fanqie`，生成 `设定/风格.md`、`参考/借用.md` 与 `设定/style_gate.json`。

## 文档

- [SKILL.md](SKILL.md) — Agent 主入口：任务路由、写作流程与交付边界。
- [ARCHITECTURE.md](ARCHITECTURE.md) — 三层架构、端到端工作流、三端规则同源矩阵与资产目录。
- [OPTIMIZATION_PLAN.md](OPTIMIZATION_PLAN.md) — 诊断结论、平台规则对齐与优化台账。
- **创作方法**：[创作原理](references/writing/principles.md) · [故事构建](references/writing/story.md) · [人物规则](references/writing/characters.md) · [叙事正文](references/writing/narrative.md) · [审改去 AI 腔](references/writing/editing.md) · [题材契约](references/writing/genres.md)
- **技法与范例**：[技法库](references/craft/techniques.md) · [拆书迁移](references/craft/study.md) · [范例导读](references/craft/examples/examples-guide.md)
- **长篇运营**：[作品组织](references/long-form/project.md) · [创作记忆](references/long-form/memory.md) · [长篇工作流](references/long-form/workflow.md) · [长篇精修](references/long-form/revision.md) · [平台参考](references/long-form/platform.md)

## 开发与验证

```bash
python3 -m unittest discover -s tests -v
```

测试覆盖 CLI 功能、全库 Markdown 链接完整性、Skill Schema 与 HTML 内联脚本语法。

## 相关项目

需要从既有作品中提炼可复用的风格契约？搭配 [author-persona-skill](https://github.com/ouzx6696-cmyk/author-persona-skill) 使用。

## 许可证

本项目自 2026-12-20 起按 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE) 提供。该许可证属于 **source-available（源代码可用）** 许可证，而非 OSI 认可的开源许可证；此前已发布的版本仍按其发布时随附的许可证提供。相关内容与引用来源见 [NOTICE.md](NOTICE.md)。
