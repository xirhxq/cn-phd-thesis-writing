# cn-phd-thesis-writing

面向中文工学博士学位论文的写作、体检与去机翻/AI 味润色技能，配套零外部依赖 Python 自动化体检脚本 [`audit_thesis_cn.py`](scripts/audit_thesis_cn.py)。

## 核心能力（v1.5 百篇与同门实证校准）

- **严苛“零禁用括号”清零**：只保留数学/坐标/区间/公式号、表头单位、子图编号 `(a)(b)`、条款 `（1）` 与全文首次英文全称缩写定义，其余正文、题注、表注、算法、图内与英文摘要非缩写括号一键排查清零。
- **摆脱机翻腔、OS/软件腔、步字黑话、零计数战报词与电报压缩体**：识别并替换高频代码/金融/ML/OS 移植黑话、百篇语料实证 `df<=2/100` 生造词及非标准工科译名（`守卫`、`审计`、`槽位`、`兜底`、`回退`、`流水线`、`速度盒`、`箱体约束`、`对偶乘子`、`互斥仲裁`/`互斥锁`、`流水推进`、`机制对照`/`模块对比`、`暂存站位`、`并发调度`、`净空`、`初位`、`参考距`、`步间`、`步满足率`、`步距`、`顺序凸规划`、`管束 MPC`、`足印`、`起作用约束`、`余裕`、`协控`、`违约`、`越限`、`真实机位`、`零超限`/`零不可行`、`从源头`/`厘清`、`输入框`、`硬切换`、非神经网络语境`门控`与工科`靶向`等；多线程/数据库等语境自动豁免），按 4 篇实证对照恢复自然汉语虚词节奏（`的` 上限放宽至 `480/万字`、增设 `>=160` 字低虚词干瘪段提醒），落实“机理定义讲离散，结果叙述去离散化”，破除无逗号超长分句、分号串联与“单句成段”。
- **模板原生版式保护、双范式章构选型与“先统计再拍板”流程**：严禁静默覆写学校官方 LaTeX 模板参数（默认行距、字号、`symbols` 环境、列表 `\itemsep`、浮动体比例与 `\sloppy`），主要符号表只录核心主符号并清零幽灵缩略语，支持“英文摘要略长于中文摘要”主流规范、全篇 1-indexed 实体编号统一、跨章验证节层级对称与“先语料统计、再逐项拍板”改稿流程；支持“同构模型设独立建模底座章 vs. 跨阶多模型五章渐进演进”双范式选择，严格核查`绪论`与`正文`标题对齐、无生命主语与语义写反，并配套七条防失真与母语出声朗读终检守则。
- **国标数字、区间与句法微纪律**：自动核查中文正文英文区间连字符（`--`/`–`，正文改`至`/`到`、表格改`～`）、英文千分位逗号、数值与单位直连比较符（`<`/`>`/`\le`/`\ge`）、`1–4` 抽象计数阿拉伯数字混用、`由……知`缺逗号以及负号叠加否定词冗余（如`$-0.014$ 的负松弛`）。
- **拒绝防御式技术膨胀**：严格保持原稿算法、假设条件、实验数据与结论强度，不靠堆砌免责套话应付审查。
- **通用跨学科自动化体检**：支持 `.tex`（兼容嵌套数学环境深度跟踪、`equation`/`align` 内嵌 `cases`、多章结构、符号表、算法伪代码与章节逻辑图）、`.md` / `.txt`（Word 可转存后检测）、绘图脚本/DrawIO 标签与导出 PDF 文本层，并按文本汉字量自适应门槛。

## 安装方法

直接克隆仓库（或下载整目录复制）到对应 AI 工具的技能发现目录下即可生效：

```bash
# Antigravity / Codex（全局生效）
git clone https://github.com/xirhxq/cn-phd-thesis-writing.git ~/.agents/skills/cn-phd-thesis-writing

# Claude Code（全局生效）
git clone https://github.com/xirhxq/cn-phd-thesis-writing.git ~/.claude/skills/cn-phd-thesis-writing
```

- **仅在单篇论文仓库生效**：克隆至 `<你的论文仓库>/.agents/skills/cn-phd-thesis-writing/`
- **Cursor**：克隆或复制至 `<项目根目录>/.cursor/skills/cn-phd-thesis-writing/` 或个人规则目录

## 快速上手对话示例

- **只体检诊断（不改原文）**：
  > 请用 `cn-phd-thesis-writing` 对我这篇第 3 章（`chapters/chapter3.tex`）做一次纯语言与括号体检，运行审计脚本后按 P0/P1/P2 给出修改建议清单，先不要改文件。
- **分章/全文深度润色**：
  > 请按 `cn-phd-thesis-writing` 规范润色 `chapters/chapter2.tex`，先把我课题的专有术语与物理例外列给我确认，再开始改写并跑通 `audit_thesis_cn.py` 严格核查。
- **按范式起草新章节**：
  > 我准备写第 4 章实验对比与小结，请先加载 `cn-phd-thesis-writing` 的 `section-patterns.md` 帮我搭好论证节奏，并用自然白话工科短句直接起草。

## 命令行独立运行体检脚本

脚本仅使用 Python 3 标准库（Python >= 3.6），无需安装任何第三方依赖：

```bash
# 1. 扫描整个 LaTeX 论文目录（自动跳过 .git / build / reference-theses）
python3 scripts/audit_thesis_cn.py /path/to/your-thesis --show-samples

# 2. 扫描单个 Markdown / 纯文本章节（如 Word 导出稿），采用按字数自适应比例门槛
python3 scripts/audit_thesis_cn.py chapter3.md --mode strict --show-samples

# 3. 挂载本课题自定义词表（见下方 JSON 示例），同时检查绘图脚本与导出的 PDF 文本层
python3 scripts/audit_thesis_cn.py /path/to/your-thesis \
  --terms custom_terms.json \
  --figs /path/to/your-thesis/figures \
  --pdf /path/to/your-thesis/main.pdf \
  --show-samples
```

### `custom_terms.json` 示例

每个研究方向可自定义禁用旧词（如实验阶段别名、口语简称）、白名单缩写（免报英文全称扩展）与严格禁词正则：

```json
{
  "allowed_bare_abbr": ["MPC", "PID", "EKF", "SLAM", "ROS", "FPGA"],
  "banned_regex": {
    "legacy_shorthand": "测试代号A|临时平台名|旧简称",
    "unit_jargon": "内测版|老版本"
  },
  "preferred_terms": {
    "实验小车": "无人地面平台",
    "跑飞": "发散失稳"
  }
}
```

## 目录结构

```text
cn-phd-thesis-writing/
├── SKILL.md                              # 核心流程、零禁用括号规范与验收标准
├── README.md                             # 安装、CLI 使用说明与学术海报速览
├── scripts/
│   └── audit_thesis_cn.py                # 零依赖中文工学学位论文语言、格式与句法体检脚本
├── references/
│   ├── punctuation-and-syntax.md         # 零禁用括号、标点/数字微纪律与自然白话句法拆解范式
│   ├── terminology-and-collocations.md   # 机翻/黑话替换、AI词频率与英汉规范搭配词库
│   ├── section-patterns.md               # 题名/摘要/绪论/公式/图表/假设/小结/结论写法
│   └── anti-regression-guardrails.md     # 拆括号与润色防失真六大保真守则
└── examples/
    └── poster/                           # A0 思源黑体全矢量中文学术海报、预览图与可移植源码
```

## 学术海报速览（A0 思源黑体全矢量）

基于本技能在百篇中文工学博士学位论文与多轮全文润色实践中的实证统计，仓库内置出版级 A0 竖版全矢量中文学术展板（全篇采用思源黑体 CN、1:1 物理尺度矢量图、零禁用括号与零空洞排版）：

- **印刷级 A0 矢量 PDF**：[`examples/poster/cn-phd-thesis-writing-poster-A0.pdf`](examples/poster/cn-phd-thesis-writing-poster-A0.pdf)
- **高清预览图**：[`examples/poster/cn-phd-thesis-writing-poster-A0-preview.png`](examples/poster/cn-phd-thesis-writing-poster-A0-preview.png)
- **可移植 XeLaTeX 源码**：[`examples/poster/src/cn_phd_thesis_poster.tex`](examples/poster/src/cn_phd_thesis_poster.tex)（配套矢量图脚本 [`examples/poster/figures/build_poster_figures.py`](examples/poster/figures/build_poster_figures.py)）

<p align="center">
  <img src="examples/poster/cn-phd-thesis-writing-poster-A0-preview.png" alt="cn-phd-thesis-writing A0 中文学术海报预览" width="720"/>
</p>
