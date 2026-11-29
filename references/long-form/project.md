# 作品组织：让小说资料随创作生长

作品目录属于作者，不属于 Skill。已有小说沿用原有结构与命名，不为工具或新版迁移。独立创作不用建项目；需要长期写作时，保存便于回读的正文、设定、规划与记忆即可。

## 从小开始

试写可以只有 `设定.md`、`大纲.md` 与 `正文/`。当材料变多，再拆分，例如：

```text
我的小说/
  设定/（作者决定、人物、规则、风格）
  大纲/（全书、卷/分幕、章纲）
  正文/C001.md
  草稿/C002.md（多稿时可用 C002/A.md、B.md）
  记忆/热账.md
  记忆/长线.md（伏笔可同页或单列）
  参考/（拆书、借用）
```

卷纲、章纲、独立人物档案、章变、快照、旧版与导出目录只在确有需要时建立。使用稳定、易排序的章号有利于回查；保留原稿与不同候选稿，注明采用的是哪份。`book.yaml` 可以保留原书定位、目标章长、日更、已发布位置等信息，但不是必需，也不要求专用字段。作者认可的边界与未来设想分别记录。

## 创作规划与资料

长篇默认采用**卷—幕—章三级结构**定盘：全书纲先锁死整书走向、结局落点与分卷架构（把超长篇拆成若干部中篇）；卷纲记录本卷起止变化并拆出各幕（把每部中篇拆成若干个短篇）；章纲再从当前幕拆出能直接展开的关键场面。规划方法见[故事](../writing/story.md)，依据实际正文微调未来，而非用规划覆盖已发生的事实。

资料变长时按人物、物件或主题拆分，在综合页注明位置。重要实体保留别称、关键变化章等检索线索；不为路人建立档案。拆书和借用见[拆书](../craft/study.md)，本书借用可保存原文出处、新故事的机制和写后实际效果。

以下模板供直接取用或改写，不需要预先复制全部，更不是填写表格的要求：

| 需要时 | 模板 |
|---|---|
| 作品定位与边界 | [作品设定](../../assets/templates/book.md)、[作品配置](../../assets/templates/book.yaml)（可选） |
| 规划 | [全书纲](../../assets/templates/outline.md)、[卷纲](../../assets/templates/volume.md)、[幕纲](../../assets/templates/act.md)（可选）、[章纲](../../assets/templates/chapter-outline.md) |
| 作品知识 | [人物](../../assets/templates/character.md)、[规则](../../assets/templates/world.md)、[风格](../../assets/templates/style.md) |
| 接续与回查 | [热账](../../assets/templates/current.md)、[长线](../../assets/templates/long-term.md)、[伏笔](../../assets/templates/promises.md)、[章变](../../assets/templates/chapter-change.md)、[快照](../../assets/templates/snapshot.md)、[草稿接续](../../assets/templates/draft-continuity.md) |
| 拆书与审改 | [借用](../../assets/templates/borrow.md)、[审稿评分卡](../../assets/templates/review-scorecard.md) |

## 可选工具与可视化工作台

Agent 可以直接读取、搜索和编辑文件。需要批量统计、机械质检、溢出章号审计或发布前核验时，使用 [novel.py](../../scripts/novel.py)（Python 3.10+，零第三方依赖）；需要可视化浏览全书节奏趋势、原文线索高亮、三级大纲与伏笔台账时，直接用浏览器双击打开根目录 [index.html](../../index.html) 即可离线运行（内置示范书稿，并支持直接载入本地作品目录或导入 `report` 生成的 JSON 快照）。

从任意位置运行 CLI（v2.0.0，10 个子命令）：

```bash
python3 /path/to/scripts/novel.py -C 我的小说 init --profile standard --title 书名
python3 /path/to/scripts/novel.py -C 我的小说 stats --published C020 --daily 4000
python3 /path/to/scripts/novel.py -C 我的小说 qa C001-C010 --brief --rhythm fast
python3 /path/to/scripts/novel.py -C 我的小说 seam-check
python3 /path/to/scripts/novel.py -C 我的小说 check-voice
python3 /path/to/scripts/novel.py -C 我的小说 trace 钥匙 --keyword 青霜剑
python3 /path/to/scripts/novel.py -C 我的小说 audit-refs
python3 /path/to/scripts/novel.py -C 我的小说 verify-pack --exported 导出/成稿.txt
python3 /path/to/scripts/novel.py -C 我的小说 report --out 导出/workbench-report.json
python3 /path/to/scripts/novel.py -C 我的小说 export --out 导出/成稿.txt
```

`stats`、`qa`、`seam-check`、`check-voice`、`export`、`audit-refs`、`verify-pack`、`report` 默认读取 `正文/`（若存在 `book.yaml` 且未传 `--no-config`，自动读取其中的默认目录、节奏档位、已发布章号与日更计划，命令行显式传参始终优先）。识别 `C001.md` / `C001.txt`、`C001_标题.md`、`001.md` / `001.txt`、`第1章 标题.md` 及中文数字章名（如 `第一章 标题.md`，同章重号时报错）。

- `init`：按 `minimal`（极简试写）或 `standard`（标准长篇）按需初始化目录与模板，严禁覆盖任何已有文件。
- `stats`：同时输出**纯汉字**与**番茄口径估算字数**（汉字 + 标点 + 数字/字母），支持 `--published` / `--daily` 存量续航推演与 `--json` 输出。
- `qa`：统计双口径字数、纯对话汉字占比与感叹号均值，报告缺章、空稿、施工残留等硬阻断项，以及残废标点、裸露粗体、全知越界、**感叹号高密（>12/千字）**、**长章零感叹号**、**移动端竖屏超长段（>180字）**、**二阶 AI 腔生理标签**、**预告片式伪钩子**与按 `--rhythm` 自适应的对话占比线索；支持 `--brief` 与 `--json`。
- `seam-check`：启发式比对相邻章「上章尾 3 句 vs 下章首 3 句」实词重合度，快速定位疑似**微倒带接缝**供编辑连读核对；支持 `--json`。
- `check-voice`：自动解析 `设定/人物.md` 中 `专属自称：正称（禁用：误称）` 锁定规则（亦可临时传 `--lock 角色=正称:误称1,误称2`）与常见混用自称对（如本尊/本座），只读定位串词漂移线索，绝不全局盲替；支持 `--json`。
- `trace`：默认搜索正文、设定、大纲、记忆和根目录 Markdown/TXT（默认跳过 `旧版/`），支持 `--dir` 与 `--keyword` 别称回查。
- `audit-refs`：扫描设定、大纲、记忆、参考与根目录中大于当前实际最大章号的 `Cxxx` 及「第X章」溢出旧章号引用（合章/拆章后清零必备），支持 `--json`。
- `verify-pack`：一站式核验正文连续性、硬性施工残留、溢出旧章号清零、`book.yaml` 边界以及 `--exported` 导出 TXT 与正文 100% 章数一致性。
- `report`：导出 v2 标准 JSON 数据快照（含逐章指标、接缝扫描、声线漂移、大纲、热账、长线、伏笔与溢出审计），可直接导入 HTML 可视化工作台；严禁写入稿件或资料目录。
- `export`：合并选定范围，默认拒绝缺章、空稿或明显施工残留；`--preview` 可带警告预览。输出须为独立新 `.txt` 文件，拒绝覆盖旧导出。

退出码：0 成功（质检/接缝/声线扫描仍可能有复核提示）；1 缺章、空稿、明显施工残留、溢出旧章号或发布包核验未通过；2 参数或路径非法、文件错误或目标已存在。统计不是验收，导出也不等于发布。最终由作者确认稿件、范围及是否发布。
