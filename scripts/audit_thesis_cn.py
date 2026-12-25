#!/usr/bin/env python3
"""Generic linguistic, parenthesis, terminology, numeric-format, and style audit for Chinese engineering PhD theses (v1.6).

Calibrated empirically against 4 graduated engineering PhD LaTeX sources and 100 passed PhD PDFs (T1=36, T2=15, T3=49).
Strict mode enforces true hard-failure baselines (alien code/OS jargon, 实证/越限/p95/p99/降低X倍, >=50-CJK defensive
parentheses, objective typos, and PDF U+037E Greek question mark artifacts), while relaxing over-strict style metrics
(约为/首次/显著/极大/保守/高达/1D-4D/展示了/——, short non-enum parens, sentence length, semicolon density, and
de-density) into calm report-only warnings so authors avoid producing telegraphic low-function-word prose.

Supports LaTeX projects (.tex), Markdown (.md), plain text (.txt), optional figure sources
(--figs: Python plotting scripts, .drawio XML, standalone TikZ .tex), and optional PDF text (--pdf).
Uses only the Python 3 standard library (Python 3.6–3.12+) for source checks.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

SKIP_DIRS = {
    ".git",
    "__pycache__",
    "node_modules",
    "build",
    "dist",
    "reference-theses",
    "references",
    ".venv",
    "venv",
}

DEFAULT_BARE_ABBR: Set[str] = {
    "AI", "APF", "CBF", "CNN", "CPU", "CRLB", "CVT", "DAG", "DOB", "EKF", "ENU",
    "FEM", "FFT", "FIM", "FPGA", "GNSS", "GPU", "HOCBF", "IMU", "KKT", "KF",
    "LIDAR", "LP", "LQR", "MAP", "MILP", "MIMO", "MPC", "NED", "NLP", "ODE",
    "PDE", "PID", "PIQP", "QP", "RBF", "RL", "RMSE", "ROS", "SCI", "SGD",
    "SITL", "SLAM", "SOC", "SOCP", "SQP", "SVM", "UAV", "UGV", "USV", "UWB",
    "VIO", "ZOH",
}

FIRST_ABBR_PAT = re.compile(r"^[A-Za-z][A-Za-z0-9\-/\s']+,\s*[A-Za-z][A-Za-z0-9\-/\s]+$")

DEFAULT_BANNED_PROSE: List[Tuple[str, str, str]] = [
    ("jargon_guard", r"守卫", "改用“切换判据/激活条件/允许条件/边界约束”（百篇 1/100）"),
    ("jargon_audit", r"审计", "改用“检验/离线核查/逐帧核验/安全性验证”（百篇 0/100）"),
    ("jargon_slot", r"槽位", "改用“编队站位/过渡站位/队形节点/目标位置”（百篇 0/100）"),
    ("jargon_fallback", r"回退", "改用“退守/折返/切换至备选策略/应急改选”（百篇 2/100）"),
    ("jargon_hardgate_etc", r"硬门控|硬门|兜底|保底|可防御|叙事|护栏|伪认证", "改用正式控制/工程描述词，避免脚本与口语黑话（百篇 0/100）"),
    ("jargon_pipeline", r"流水线", "非硬件指令/总线时改用“并行调度/多阶段协同流程”"),
    ("jargon_beat_row", r"硬行|第\s*[kK]\s*拍|逐拍|单拍|下拍|当拍", "改用“硬约束/控制周期内/下一控制周期/逐控制周期”"),
    ("jargon_shizheng", r"(?<!事)实证(?!明)", "百篇独立词 0/100（排除“事实证明”）；工科改用“试验验证/定量检验/数值结果”"),
    ("grammar_reduce_times", r"(?:降低|减少|缩短|压缩)(?:了)?[^，。；！？\n]{0,20}?倍(?!增|长)", "中文病句（百篇 1/100）：数值缩小应改用“降至……的 1/X”或百分比降幅"),
    ("jargon_box_calque", r"速度盒|加速度盒|分量盒|盒约束|误差盘|状态管", "改用“幅值约束/输入饱和约束/误差有界闭球/状态演化包络”（仅支持函数推导处可留“矩形约束域”）"),
    ("jargon_colloquial", r"完扫|发车|入融|退盘|出盘|破平|留锁|快攻慢放|摊薄|拉扯|爆出|解套|破局|压垮|吞噬|托举|封堵|乐观崩塌|锁存|放行|护航|走查", "改用书面工科学术表达"),
    ("bare_filter", r"安全滤波(?!器|环节|层)", "补全中心语为“安全滤波器”或“安全优化层”"),
    ("bare_hard_soft", r"硬安全(?!约束|边界|集|集合|域|性)|软任务(?!目标|约束|代价|项|权重|梯度|控制)", "补全中心语，如“硬安全约束/软任务目标”"),
    ("homophone_typo", r"显式地|隐式地|显示方程|震荡收敛|算法震荡|上镜图", "核对“显式/显示”“振荡/震荡”“上境图/上镜图”及多余“地”字"),
    ("p95_p99", r"\bp9[59]\b", "中文正文改用“95% 分位/99% 分位”（百篇 0/100）"),
    ("date_stamp", r"202[4-9](?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])", "清理正文/图内开发日期戳"),
    ("jargon_step_telegraph", r"步间|步满足率|步距(?!离|角)|采样步(?!长|数)", "机理推导用“控制周期内/周期内/约束满足比例”；结果叙述剥离多余步/离散前缀（百篇 2/100）"),
    ("jargon_chuwei", r"(?<!最)初位", "补全为“初始位置”"),
    ("jargon_abbr_dist", r"(?:参考|避碰|安全|通信|(?<!号)机间)距(?!离)", "补全中心语为“……距离”"),
    ("jargon_zhengbi_obj", r"证毕[\u4e00-\u9fff\d]", "不带宾语，改用“证毕。”或“结论 X 得证。”"),
    ("jargon_yuexian_yuejie", r"零越限|硬越限|越限|越界", "改用“超限/违反约束/无约束超限/硬约束超限”（越限 0/100，越界 3/100）"),
    ("jargon_gate", r"(?<!新息)(?<!硬)门控", "非神经网络/注意力语境改用“事件触发/条件判断/判据/验收标准”"),
    ("jargon_target_buzz", r"靶向", "工科语境改用“面向/针对/以……为目标”（百篇 0/100）"),
    ("jargon_jiwei", r"真实机位", "改用“真实位置”"),
    ("jargon_input_box", r"输入框", "控制优化领域 box constraint 译为“幅值约束/输入饱和约束”（几何支撑推导可留“矩形约束域”）"),
    ("jargon_dup_order", r"二阶高阶", "删除重复阶次修饰，直接写作“二阶”"),
    ("jargon_os_calque", r"互斥仲裁|仲裁锁|互斥锁|流水推进", "非操作系统/数据库语境改用“互斥分配/冲突消解/分段并行推进”"),
    ("jargon_nonstandard_opt", r"箱体约束|盒式约束|对偶乘子", "优化/控制语境优先用“幅值约束/输入饱和约束/拉格朗日乘子”"),
    ("jargon_ablation_calque", r"机制对照|模块对比", "改用“对比分析/对比仿真/对比实验/灵敏度分析”"),
]

# v1.6 calibrated report-only terms (common in graduated PhD theses; never fail --mode strict)
DEFAULT_WARN_PROSE: List[Tuple[str, str, str]] = [
    ("jargon_fig_shows", r"(?:图|表)\s*[0-9A-Za-z.\-]+\s*展示了", "建议改用“如图 X 所示/图 X 给出了/如表 X 所列”（百篇 29/100，仅提醒）"),
    ("xd_shorthand", r"\b[1234]D\b", "正文建议展开为“一维/二维/三维/四维”（百篇 46/100，仅提醒）"),
    ("jargon_clearance", r"净空", "机场跑道专指除外；机间/通信/走廊建议改用“安全间距/安全裕度”"),
    ("jargon_jiaoxiang", r"角向(?!量)", "建议改用“方位角/视场角/偏航角方向”"),
    ("yuliang_legacy", r"裕量", "稳定性/可行性边界建议统一用“裕度”（能量/空间可留“余量”）"),
    ("translit_legacy", r"利普希茨|李雅普诺夫", "建议统一英文人名 Lipschitz / Lyapunov"),
    ("term_scp", r"顺序凸规划", "建议改用“序列凸规划”"),
    ("term_tube_mpc", r"管束\s*MPC", "建议改用“管道 MPC”"),
    ("term_footprint", r"足印", "建议改用“探测范围/覆盖范围”"),
    ("term_ext_class_k", r"扩展类\s*\$?(?:\\mathcal\{K\}|K(?![A-Za-z]))", "建议改用“扩展 K 类”"),
    ("term_top_view", r"顶视", "建议改用“俯视”"),
    ("term_normal_vec", r"法向向量", "建议改用“法向量”"),
    ("term_active_constr", r"起作用约束", "建议改用“有效约束”"),
    ("term_innov_gate", r"新息门控", "建议改用“新息检验门限”"),
    ("jargon_quanshu", r"全书", "博士论文正文建议改用“全文”（参考文献书名除外）"),
    ("jargon_yuankan", r"原刊", "建议改用“原文献”"),
    ("jargon_xiekong", r"协控", "建议补全为“协同控制”"),
    ("jargon_yuyu", r"余裕", "建议改用“裕度/余量”"),
    ("jargon_diezhi", r"跌至|跌落至", "建议改用“降至/下降至”"),
    ("jargon_yihuiying", r"以回应", "建议改用“以解决”"),
    ("jargon_baocuo", r"报错", "优化无解语境建议改用“无解”"),
    ("jargon_shouzhou", r"守住", "建议改用“严格满足/维持”"),
    ("jargon_weiyue", r"(?<!不)违约", "优化/约束语境建议改用“超限/违反约束”"),
    ("jargon_zero_count_buzz", r"零超限|零不可行|零断链|零碰撞|零单机故障", "建议改用客观陈述，如“未发生安全超限/未出现求解不可行”（百篇 1/100）"),
    ("jargon_ppt_slogans", r"从源头|从根源|(?<!不)厘清|天花板|前瞻化解|安全合规性", "建议改用更平实工科学术表述"),
    ("jargon_p100_calques", r"硬切换|距致退化|距致衰减|焦向目标|前向焦向|网络网格|三向物理耦合|外生给定|紧充分条件|最小二范数侵入|无偏真值|正前沿|推升|展宽|伪不可行|一次采样周期|百分制归一化", "建议检查并替换为规范工科学术搭配"),
    ("warn_first_claim", r"首次提出", "百篇“首次”达 63/100（时间首见合法），仅需核实“首次提出”确有查新依据"),
    ("warn_overclaim_full", r"全面验证", "百篇仅 4/100，建议酌情改用“系统验证/综合验证”"),
    ("warn_kernel_repeat", r"内核|\bkernel\b", "百篇出现仅 14/100 且篇中位 1 次；若高频堆砌建议按语义直译为“框架/估计器/方法”"),
    ("warn_bias_underest", r"(?:互相关|共视|重复计数)[^。；\n]{0,20}偏差|\bbias\b[^.;\n]{0,40}(?:correlation|common-ancestor|underestimat)|(?:correlation|common-ancestor)[^.;\n]{0,40}\bbias\b", "“偏差/bias”百篇 87/100 正常；但切勿把“协方差低估”误译为“偏差/bias”！"),
]

# Legacy v1.5 defensive parenthesis strict threshold (CJK chars or non-math chars)
DEFENSIVE_PAREN_LEN = 50

CONTEXT_EXEMPT_PATTERNS: Dict[str, Any] = {
    "jargon_gate": re.compile(r"LSTM|GRU|神经网络|注意力|卷积|Transformer|门控循环|门控线性", re.I),
    "jargon_target_buzz": re.compile(r"细胞|肿瘤|药物|基因|受体|治疗"),
    "jargon_input_box": re.compile(r"UI|HTML|表单|界面|网页|前端|文本框", re.I),
    "jargon_os_calque": re.compile(r"操作系统|多线程|并发编程|数据库|事务|线程|进程|内核|自旋锁", re.I),
}


def is_banned_match_exempt(tag: str, text: str, start: int, end: int) -> bool:
    """Return True when a contextual ban has a legitimate domain term nearby."""
    ctx_pat = CONTEXT_EXEMPT_PATTERNS.get(tag)
    if ctx_pat is None:
        return False
    window = text[max(0, start - 24) : min(len(text), end + 24)]
    return bool(ctx_pat.search(window))


DEFAULT_BANNED_FIGS: List[Tuple[str, str, str]] = [
    ("fig_jargon", r"守卫|审计|槽位|硬门|兜底|护栏|证书|回退|流水线|小队|下拍|裕量|余裕|速度盒|加速度盒|分量盒|盒约束|误差盘|状态管|安全滤波(?!器|环节)|净空|步间|步满足率|(?<!最)初位|足印|管束|顶视|协控|零越限|硬越限|越限|越界|真实机位", "图内标签须与正文术语同步"),
    ("jargon_gate", r"(?<!新息)(?<!硬)门控", "非神经网络/注意力语境改用“事件触发/条件判断/判据/验收标准”"),
    ("jargon_target_buzz", r"靶向", "工科语境改用“面向/针对/以……为目标”"),
    ("fig_date", r"202[4-9](?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])", "图内清理开发日期戳"),
]

_UNIT_BODY_PAT = (
    r"(?:\\(?:mathrm|text|si|unit)\s*(?:\{[A-Za-z/%0-9^]+\}|[A-Za-z]{1,4})"
    r"|(?:kB/s|MB/s|GB/s|m/s|km/h|rad/s|ms|us|ns|km|cm|mm|dm|Hz|kHz|MHz|GHz|kB|MB|GB|mV|mA|kW|kN|Pa|kPa|MPa|rad|deg|kg|mg|min|m|s|B|V|A|W|N|g|h)\b)"
    r"(?:\s*(?:\^[0-9\-]+|\^\{[0-9\-]+\}|/[A-Za-z0-9\^]+))?"
)
_UNIT_AFTER_NUM = r"(?:\\?%|(?:\s*(?:~|\\,)\s*|\s+)" + _UNIT_BODY_PAT + r")"
_INEQ_OP_PAT = r"(?:<=|>=|<|>|\\le(?![A-Za-z])|\\ge(?![A-Za-z])|\\leq(?![A-Za-z])|\\geq(?![A-Za-z])|≤|≥)"

PROSE_NUM_INEQ_UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9_.\-\\^/{=])\d+(?:\.\d+)?" + _UNIT_AFTER_NUM + r"\$?\s*" + _INEQ_OP_PAT + r"\s*\$?[+-]?\d+(?:\.\d+)?"
)
PROSE_NUM_INEQ_PURE_RE = re.compile(
    r"(?<![A-Za-z0-9_.\-\\^/{=])(?:[+-]?\d+\.\d+\$?\s*" + _INEQ_OP_PAT + r"\s*\$?[+-]?\d+(?:\.\d+)?|[+-]?\d+\$?\s*" + _INEQ_OP_PAT + r"\s*\$?[+-]?\d+\.\d+)"
)
PROSE_EN_DASH_RANGE_RE = re.compile(
    r"(?<![A-Za-z0-9_\\])([+-]?\d+(?:\{,\}\d+|\.\d+)?)\$?\s*(?<!-)(?:--|–|\\text\{--\}|\\mbox\{--\})(?!-)\s*\$?([+-]?\d+(?:\{,\}\d+|\.\d+)?)"
)
PROSE_THOUSANDS_COMMA_RE = re.compile(
    r"(?:\d+\{,\}\d{3}(?!\d)|(?<![\[({,\d.\-A-Za-z_\\])\d{1,3},\d{3}(?!\d))"
)
PROSE_DIGIT2_ABSTRACT_RE = re.compile(
    r"(?<![A-Za-z0-9_.\-−–—^/{=])2\$?\s*(?:个|项|类|种|方面|部分|问题|缺陷|因素|条件|原因|机理|阶段|层|条)"
)
PROSE_MISSING_COMMA_YOUZHI_RE = re.compile(
    r"(?<![自理路缘原事])由(?!于|来)[^，。；\n]{1,35}(?<![未已熟周众可感推认通探预获察觉得不])知(?![，。；：识名晓道悉觉情会足])"
)
PROSE_DOUBLE_NEGATIVE_VAL_RE = re.compile(
    r"(?<![A-Za-z0-9_])-[0-9]+(?:\.[0-9]+)?[^，。；\n]{0,16}的负(?:松弛|裕度|余量|误差|斜率|增益)"
)

AI_WORD_BASE_CAPS: Dict[str, int] = {
    "诱发": 2,
    "确立": 2,
    "依托": 2,
    "需要说明": 2,
    "聚焦": 2,
    "全程+全时": 2,
    "严格": 10,
    "须": 5,
    "同步": 8,
    "闭环": 18,
    "构建": 15,
}

HYPERBOLIC_CAPS: Dict[str, int] = {
    "绝对安全": 0,
    "彻底解决": 0,
    "完全消除": 1,
}

# Advisory-only hyperbole / style indicators (v1.6: common in graduated theses; never fail strict)
HYPERBOLIC_WARN_CAPS: Dict[str, int] = {
    "高达": 2,   # 16/100 graduated theses
    "约为": 0,   # 66/100 graduated theses
}


def strip_tex_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in text.splitlines())


def find_matching_parens(text: str, open_ch: str, close_ch: str) -> List[Tuple[int, int, str]]:
    res: List[Tuple[int, int, str]] = []
    stack: List[int] = []
    for idx, ch in enumerate(text):
        if ch == open_ch:
            stack.append(idx)
        elif ch == close_ch and stack:
            start = stack.pop()
            if not stack:
                res.append((start, idx + 1, text[start + 1 : idx]))
    return res


def discover_sources(target: Path) -> Tuple[List[Path], str]:
    """Discover manuscript files (.tex, .md, or .txt) cleanly."""
    if target.is_file():
        return [target], target.suffix.lower()

    if not target.is_dir():
        raise FileNotFoundError(f"Target path not found: {target}")

    # Check if directory is a LaTeX project with main.tex
    main_tex = target / "main.tex"
    if main_tex.is_file():
        raw = strip_tex_comments(main_tex.read_text(encoding="utf-8", errors="ignore"))
        inputs = re.findall(r"\\(?:input|include)\{([^}]+)\}", raw)
        ordered: List[Path] = [main_tex]
        seen = {main_tex.resolve()}
        for inc in inputs:
            cand = target / (inc if inc.endswith(".tex") else f"{inc}.tex")
            if cand.is_file():
                # Skip bibliography-only or resume-only or pure figure-tikz if inside figures*/
                norm = str(cand).replace("\\", "/")
                if "/figures" in norm and "logic" not in norm:
                    continue
                if any(part in SKIP_DIRS for part in cand.parts):
                    continue
                low_name = cand.name.lower()
                if any(k in low_name for k in ("ack", "thanks", "pub", "resume", "cover", "title", "spine", "bib", "reference")):
                    continue
                if cand.resolve() not in seen:
                    seen.add(cand.resolve())
                    ordered.append(cand)
        if len(ordered) > 1:
            return ordered, ".tex"

    # Generic recursive scan
    found: List[Path] = []
    for root, dirs, files in os.walk(target):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for fn in sorted(files):
            p = Path(root) / fn
            if p.suffix.lower() in {".tex", ".md", ".txt"}:
                if "figures" in str(p).replace("\\", "/") and p.suffix.lower() == ".tex" and "logic" not in p.name:
                    continue
                if p.stem.lower() in {"bib", "bibliography", "references"}:
                    continue
                found.append(p)
    if not found:
        raise FileNotFoundError(f"No .tex/.md/.txt files found under {target}")
    primary_ext = ".tex" if any(p.suffix.lower() == ".tex" for p in found) else found[0].suffix.lower()
    return found, primary_ext


def is_allowed_zh_paren(
    inner: str,
    seen_abbr: Set[str],
    in_symbols_abbr_block: bool,
    bare_abbr: Set[str],
) -> Tuple[bool, str]:
    s = inner.strip()
    if re.fullmatch(r"\d{1,2}", s) or re.fullmatch(r"[一二三四五六七八九十]+", s):
        return True, "enum"
    if in_symbols_abbr_block and re.fullmatch(r"[A-Za-z0-9\s\-\.\'\\,/]+", s):
        return True, "symbols_abbr"
    if s == "MM":
        return True, "math_placeholder"
    if s in bare_abbr:
        if s not in seen_abbr:
            seen_abbr.add(s)
            return True, f"first_abbr_bare:{s}"
        return False, f"repeated_abbr:{s}"
    if FIRST_ABBR_PAT.match(s) or ("," in s and re.match(r"^[A-Za-z0-9\s\-\'\\]+,\s*[A-Za-z0-9\-/]+$", s)):
        abbr = s.split(",")[-1].strip()
        if abbr not in seen_abbr:
            seen_abbr.add(abbr)
            return True, f"first_abbr:{abbr}"
        return False, f"repeated_abbr:{abbr}"
    return False, f"disallowed_zh_paren:（{s}）"


def mask_markdown_noise(raw: str) -> str:
    # Mask fenced code blocks and inline code while preserving line count
    out_lines: List[str] = []
    in_fence = False
    for ln in raw.splitlines():
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            out_lines.append("")
            continue
        if in_fence:
            out_lines.append("")
            continue
        cleaned = re.sub(r"`[^`\n]+`", " CODE ", ln)
        cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
        out_lines.append(cleaned)
    return "\n".join(out_lines)


def check_parens_and_terms(
    files: List[Path],
    base_dir: Path,
    bare_abbr: Set[str],
    banned_prose: List[Tuple[str, str, str]],
    warn_prose: Optional[List[Tuple[str, str, str]]] = None,
) -> Tuple[List[str], List[str], Dict[str, int]]:
    issues: List[str] = []
    warnings: List[str] = []
    warn_rules = warn_prose if warn_prose is not None else []
    counts: Dict[str, int] = {
        "zh_paren": 0,
        "long_defensive_zh_paren": 0,
        "half_prose_paren": 0,
        "en_abs_paren": 0,
        "caption_paren": 0,
        "algo_paren": 0,
        "prose_100_00_pct": 0,
        "cjk_slash": 0,
        "prose_emdash_collage": 0,
        "long_headings_18": 0,
        "prose_numeric_ineq": 0,
        "prose_en_dash_range": 0,
        "prose_thousands_comma": 0,
        "prose_digit2_abstract": 0,
        "prose_missing_comma_youzhi": 0,
        "prose_double_negative_val": 0,
    }
    for tag, _, _ in banned_prose:
        counts[tag] = 0
    for tag, _, _ in warn_rules:
        counts[tag] = 0

    seen_abbr: Set[str] = set()

    for fp in files:
        try:
            rel = str(fp.relative_to(base_dir))
        except ValueError:
            rel = fp.name

        raw_full = fp.read_text(encoding="utf-8", errors="ignore")
        is_tex = fp.suffix.lower() == ".tex"
        if not is_tex:
            raw_full = mask_markdown_noise(raw_full)

        in_abstract_en = False
        in_algo = False
        in_symbols_abbr = False
        math_depth = 0
        in_math_env = False
        in_tabular = False
        in_tikz = False
        in_thebibliography = False
        is_symbols_file = ("symbol" in fp.name.lower()) or ("符号" in fp.name)
        if is_tex and fp.name == "main.tex" and "\\begin{document}" in raw_full:
            doc_idx = raw_full.find("\\begin{document}")
            raw_ln_skip_until = raw_full[:doc_idx].count("\n") + 1
        else:
            raw_ln_skip_until = 0

        for lno, raw_ln in enumerate(raw_full.splitlines(), 1):
            if raw_ln_skip_until and lno <= raw_ln_skip_until:
                continue
            ln = re.sub(r"(?<!\\)%.*", "", raw_ln) if is_tex else raw_ln
            if not ln.strip():
                continue

            if is_tex:
                if "\\begin{thebibliography}" in ln:
                    in_thebibliography = True
                    continue
                if "\\end{thebibliography}" in ln:
                    in_thebibliography = False
                    continue
                if in_thebibliography or ln.lstrip().startswith("\\bibitem") or re.search(r"\\(?:bibliography|printbibliography|addbibresource)\b", ln):
                    continue
                if "\\begin{abstractEn}" in ln or "\\begin{enabstract}" in ln:
                    in_abstract_en = True
                    continue
                if "\\end{abstractEn}" in ln or "\\end{enabstract}" in ln:
                    in_abstract_en = False
                    continue
                if "\\begin{algorithm}" in ln:
                    in_algo = True
                if "\\end{algorithm}" in ln:
                    in_algo = False
                if "\\begin{tikzpicture}" in ln:
                    in_tikz = True
                if "\\end{tikzpicture}" in ln:
                    in_tikz = False
                    continue
                if re.search(r"\\begin\{(?:tabular\*?|tabularx|longtable|tblr|tabu)\}", ln):
                    in_tabular = True
                if re.search(r"\\end\{(?:tabular\*?|tabularx|longtable|tblr|tabu)\}", ln):
                    in_tabular = False
                math_opens = len(re.findall(r"\\begin\{(?:equation|align|gather|multline|flalign|alignat|cases|bmatrix|pmatrix|vmatrix|split|aligned)\*?\}", ln)) + (1 if ln.strip() == "\\[" else 0)
                math_closes = len(re.findall(r"\\end\{(?:equation|align|gather|multline|flalign|alignat|cases|bmatrix|pmatrix|vmatrix|split|aligned)\*?\}", ln)) + (1 if ln.strip() == "\\]" else 0)
                was_closing_only = math_closes > 0 and math_opens == 0 and math_depth - math_closes <= 0
                math_depth = max(0, math_depth + math_opens - math_closes)
                in_math_env = math_depth > 0
                if was_closing_only:
                    continue
                if is_symbols_file:
                    if "缩略语" in ln:
                        in_symbols_abbr = True
                    elif any(k in ln for k in ("（二）", "（三）", "（四）", "\\section")):
                        in_symbols_abbr = False
            else:
                # Markdown bibliography & English abstract detection heuristic
                if re.match(r"^#{1,3}\s*(?:参考文献|References|Bibliography)\b", ln.strip(), flags=re.I):
                    in_thebibliography = True
                    continue
                if in_thebibliography:
                    if re.match(r"^#{1,3}\s+", ln.strip()):
                        in_thebibliography = False
                    else:
                        continue
                if re.match(r"^#{1,3}\s*Abstract\b", ln.strip(), flags=re.I):
                    in_abstract_en = True
                    continue
                if in_abstract_en and re.match(r"^#{1,3}\s+[\u4e00-\u9fff]", ln.strip()):
                    in_abstract_en = False

            if in_math_env:
                continue

            # Heading length check (>=18 CJK characters; v1.6 advisory warning)
            if is_tex:
                for hm in re.finditer(r"\\(?:section|subsection|subsubsection)\*?\{([^}]*)\}", ln):
                    htext = re.sub(r"\$[^$]*\$|\\[a-zA-Z]+\{([^}]*)\}", r"\1", hm.group(1))
                    hcjk = len(re.findall(r"[\u4e00-\u9fff]", htext))
                    if hcjk >= 18:
                        counts["long_headings_18"] += 1
                        warnings.append(f"[warn:long_heading>=18] {rel}:{lno} ({hcjk}字): {htext.strip()}")
            else:
                hm = re.match(r"^(#{2,4})\s+(.+)$", ln.strip())
                if hm:
                    htext = hm.group(2)
                    hcjk = len(re.findall(r"[\u4e00-\u9fff]", htext))
                    if hcjk >= 18:
                        counts["long_headings_18"] += 1
                        warnings.append(f"[warn:long_heading>=18] {rel}:{lno} ({hcjk}字): {htext.strip()}")

            # English abstract paren & advisory bias/kernel checks
            if in_abstract_en:
                ln_nomath = re.sub(r"\$[^$]+\$", " MM ", ln)
                for _, _, inner in find_matching_parens(ln_nomath, "(", ")"):
                    s = inner.strip()
                    if re.fullmatch(r"[A-Za-z0-9\-/]{2,14}|MM", s):
                        continue
                    counts["en_abs_paren"] += 1
                    if len(s) >= DEFENSIVE_PAREN_LEN:
                        issues.append(f"[en_abs_long_paren] {rel}:{lno}: ({s})")
                    else:
                        warnings.append(f"[warn:en_abs_paren] {rel}:{lno}: ({s})")
                for tag, pat, hint in warn_rules:
                    if tag in {"warn_bias_underest", "warn_kernel_repeat"}:
                        for m in re.finditer(pat, ln_nomath, re.I):
                            counts[tag] += 1
                            warnings.append(f"[{tag}] {rel}:{lno}: {m.group(0)} ({hint})")
                continue

            # Clean syntax args before paren scanning
            ln_clean = ln
            if is_tex:
                ln_clean = re.sub(r"\\(?:cite|ref|eqref|label|autoref|pageref|includegraphics|url|href|documentclass|usepackage)\*?(?:\[[^\]]*\])?\{[^}]*\}", "", ln_clean)
                ln_clean = re.sub(r"\\cmidrule\([lr]+\)", "", ln_clean)
                ln_clean = re.sub(r"\\texorpdfstring\{[^}]*\}\{[^}]*\}", " SYM ", ln_clean)
                ln_clean = re.sub(r"\\item\[\\textnormal\{\(\d+\)\}\]", "", ln_clean)
                if in_tikz:
                    ln_clean = re.sub(r"\\(?:node|coordinate)\b[^\{]*\([A-Za-z0-9_\-:]+\)", "", ln_clean)
                    ln_clean = re.sub(r"\\draw\b[^;]*", "", ln_clean)

            ln_nomath = re.sub(r"\$[^$\n]+\$", " MM ", ln_clean)

            # 1) Full-width parentheses (v1.6: >=50 CJK/chars defensive patch parens stay strict; shorter warn only)
            for _, _, inner in find_matching_parens(ln_nomath, "（", "）"):
                ok, tag = is_allowed_zh_paren(inner, seen_abbr, in_symbols_abbr, bare_abbr)
                if not ok:
                    counts["zh_paren"] += 1
                    if in_algo:
                        counts["algo_paren"] += 1
                    if "\\caption{" in ln:
                        counts["caption_paren"] += 1
                    inner_plain = re.sub(r"\s+", "", inner)
                    if len(inner_plain) >= DEFENSIVE_PAREN_LEN:
                        counts["long_defensive_zh_paren"] += 1
                        issues.append(f"[long_defensive_zh_paren] {rel}:{lno} ({len(inner_plain)}字): （{inner[:65]}...）")
                    else:
                        warnings.append(f"[warn:{tag}] {rel}:{lno}: （{inner}） | {ln.strip()[:75]}")

            # 2) Half-width prose parentheses outside math (v1.6: >=50 strict; shorter warn only)
            is_table_row = in_tabular or (is_tex and "&" in ln and "\\\\" in ln) or (
                not is_tex and ln.strip().startswith("|") and ln.strip().endswith("|")
            )
            for _, _, inner in find_matching_parens(ln_nomath, "(", ")"):
                s = inner.strip()
                if re.fullmatch(r"[a-h][1-3]?", s) or s == "MM":
                    continue
                if re.fullmatch(r"[1-9]\d{0,1}", s):
                    continue
                if is_table_row and re.fullmatch(r"[A-Za-z/%0-9\^\-\s\\]+", s):
                    continue
                counts["half_prose_paren"] += 1
                if len(re.sub(r"\s+", "", s)) >= DEFENSIVE_PAREN_LEN:
                    counts["long_defensive_zh_paren"] += 1
                    issues.append(f"[long_defensive_half_paren] {rel}:{lno} ({len(s)}字): ({s[:65]}...)")
                else:
                    warnings.append(f"[warn:half_paren] {rel}:{lno}: ({s}) | {ln.strip()[:75]}")

            # 3) Terminology checks: strict banned_prose vs v1.6 report-only warn_rules
            ln_no_book = re.sub(r"《[^》\n]*》", "", ln_clean)
            for tag, pat, hint in banned_prose:
                if tag in {"xd_shorthand", "p95_p99"}:
                    scan_target = ln_nomath
                elif tag == "jargon_quanshu":
                    scan_target = ln_no_book
                else:
                    scan_target = ln_clean
                for m in re.finditer(pat, scan_target):
                    if is_banned_match_exempt(tag, scan_target, m.start(), m.end()):
                        continue
                    counts[tag] += 1
                    issues.append(f"[{tag}] {rel}:{lno}: {m.group(0)} ({hint}) | {ln.strip()[:75]}")

            for tag, pat, hint in warn_rules:
                if tag in {"xd_shorthand", "p95_p99"}:
                    scan_target = ln_nomath
                elif tag == "jargon_quanshu":
                    scan_target = ln_no_book
                else:
                    scan_target = ln_clean
                for m in re.finditer(pat, scan_target):
                    if is_banned_match_exempt(tag, scan_target, m.start(), m.end()):
                        continue
                    counts[tag] += 1
                    warnings.append(f"[{tag}] {rel}:{lno}: {m.group(0)} ({hint}) | {ln.strip()[:75]}")

            # 100.00% in prose (v1.6 advisory warning)
            if not is_table_row:
                for m in re.finditer(r"100\.00(?:\\?%)", ln_nomath):
                    counts["prose_100_00_pct"] += 1
                    warnings.append(f"[warn:prose_100_00_pct] {rel}:{lno}: 100.00% -> 正文建议改用 100%")

            # CJK slash and prose double-hyphen outside math & tables (v1.6 advisory warning)
            if not is_table_row and not in_algo and not is_symbols_file:
                for m in re.finditer(r"[\u4e00-\u9fff]\s*/\s*[\u4e00-\u9fff]", ln_nomath):
                    counts["cjk_slash"] += 1
                    warnings.append(f"[warn:cjk_slash] {rel}:{lno}: {m.group(0)} -> 建议用“与/或”展开")
                for m in re.finditer(r"[\u4e00-\u9fff]\s*--\s*[\u4e00-\u9fff]", ln_nomath):
                    counts["prose_emdash_collage"] += 1
                    warnings.append(f"[warn:prose_dash_collage] {rel}:{lno}: {m.group(0)} -> 建议改用句号拆句或连接词")

            # 4) Precision Chinese numeric/unit/range/count checks (outside TikZ; clear syntax bugs stay strict)
            if not in_tikz:
                cjk_cnt = len(re.findall(r"[\u4e00-\u9fff]", ln_clean))
                if cjk_cnt >= (2 if is_table_row else 4):
                    ineq_spans: List[Tuple[int, int]] = []
                    for m in PROSE_NUM_INEQ_UNIT_RE.finditer(ln_clean):
                        ineq_spans.append((m.start(), m.end()))
                        counts["prose_numeric_ineq"] += 1
                        warnings.append(f"[warn:prose_numeric_ineq] {rel}:{lno}: {m.group(0)} -> 中文正文建议改用“小于/大于/不超过/低于”")
                    for m in PROSE_NUM_INEQ_PURE_RE.finditer(ln_clean):
                        if any(not (m.end() <= s or m.start() >= e) for s, e in ineq_spans):
                            continue
                        if re.search(r"=\s*[+-]?$", ln_clean[:m.start()]):
                            continue
                        counts["prose_numeric_ineq"] += 1
                        warnings.append(f"[warn:prose_numeric_ineq] {rel}:{lno}: {m.group(0)} -> 中文正文建议改用“小于/大于/低于/不超过”")

                    for m in PROSE_EN_DASH_RANGE_RE.finditer(ln_clean):
                        try:
                            left_v = float(m.group(1).replace("{,}", ""))
                            right_v = float(m.group(2).replace("{,}", ""))
                        except ValueError:
                            continue
                        if left_v < right_v:
                            counts["prose_en_dash_range"] += 1
                            warnings.append(f"[warn:prose_en_dash_range] {rel}:{lno}: {m.group(0)} -> 正文建议用“至/到”，表格用“～”")

                    for m in PROSE_THOUSANDS_COMMA_RE.finditer(ln_clean):
                        counts["prose_thousands_comma"] += 1
                        warnings.append(f"[warn:prose_thousands_comma] {rel}:{lno}: {m.group(0)} -> 中文正文数字建议不加英文千分位逗号")

                if cjk_cnt >= 4:
                    for m in PROSE_DOUBLE_NEGATIVE_VAL_RE.finditer(ln_clean):
                        counts["prose_double_negative_val"] += 1
                        issues.append(f"[prose_double_negative_val] {rel}:{lno}: {m.group(0)} -> 负号与否定词重复，改用“量为负值的松弛/偏差”或正数表述")

                if cjk_cnt >= 4 and not is_table_row and not in_algo and not is_symbols_file:
                    for m in PROSE_MISSING_COMMA_YOUZHI_RE.finditer(ln_nomath):
                        counts["prose_missing_comma_youzhi"] += 1
                        issues.append(f"[prose_missing_comma_youzhi] {rel}:{lno}: {m.group(0)} -> “由……知”后须补逗号“，”")

                    for m in PROSE_DIGIT2_ABSTRACT_RE.finditer(ln_clean):
                        pre = ln_clean[:m.start()].rstrip()
                        if pre.endswith("$"):
                            pre = pre[:-1].rstrip()
                        if pre.endswith("~"):
                            pre = pre[:-1].rstrip()
                        if pre.endswith(("=", "第", "图", "表", "链", "式", "章", "节", "题", "步", "例", "注", "款")):
                            continue
                        if re.search(r"第\s*[0-9一二三四五六七八九十]+[、，,与和]\s*$", pre):
                            continue
                        counts["prose_digit2_abstract"] += 1
                        warnings.append(f"[warn:prose_digit2_abstract] {rel}:{lno}: {m.group(0)} -> 叙述性抽象计数 1–4 建议改用汉字“两”")

    return issues, warnings, counts


def check_style_metrics(
    files: List[Path],
    base_dir: Path,
    allow_yuewei: bool = False,
) -> Tuple[List[str], List[str], Dict[str, object]]:
    issues: List[str] = []
    warnings: List[str] = []
    texts: List[Tuple[str, str]] = []
    bold_items_body = 0

    for fp in files:
        try:
            rel = str(fp.relative_to(base_dir))
        except ValueError:
            rel = fp.name
        raw = fp.read_text(encoding="utf-8", errors="ignore")
        is_tex = fp.suffix.lower() == ".tex"
        if is_tex:
            if "symbol" in fp.name.lower() or fp.name == "main.tex":
                continue
            raw = re.sub(r"\\begin\{(?:abstractEn|enabstract|thebibliography)\}.*?\\end\{(?:abstractEn|enabstract|thebibliography)\}", "", raw, flags=re.S)
            raw = strip_tex_comments(raw)
            is_front_or_end = any(k in fp.name.lower() for k in ("abstract", "chapter1", "intro", "conclusion"))
            if not is_front_or_end:
                bold_items_body += len(re.findall(r"\\item\s*\\textbf\{", raw))
        else:
            raw = mask_markdown_noise(raw)
            raw = re.sub(r"^#{1,3}\s*(?:Abstract|参考文献|References|Bibliography)\b.*?(?=^#{1,3}\s+[\u4e00-\u9fff]|\Z)", "", raw, flags=re.I | re.S | re.M)
            bold_items_body += len(re.findall(r"^\s*[-*]\s+\*\*[^*]+\*\*[：:]", raw, flags=re.M))
        texts.append((rel, raw))

    joined = "\n".join(t for _, t in texts)
    cjk_n = len(re.findall(r"[\u4e00-\u9fff]", joined))
    scale = max(0.15, cjk_n / 65000.0) if cjk_n > 0 else 1.0

    # AI-ese & hyperbole word caps (scaled proportionally to manuscript CJK size)
    ai_caps_eval: Dict[str, Tuple[int, int]] = {}
    for w, base_cap in AI_WORD_BASE_CAPS.items():
        if w == "全程+全时":
            cnt = joined.count("全程") + joined.count("全时")
        else:
            cnt = joined.count(w)
        scaled_cap = max(1 if base_cap <= 2 else 2, math.ceil(base_cap * scale))
        ai_caps_eval[w] = (cnt, scaled_cap)
        if cnt > scaled_cap:
            warnings.append(f"[warn:ai_cap] '{w}' = {cnt} > scaled cap {scaled_cap} (cjk={cjk_n})")

    hyper_eval: Dict[str, Tuple[int, int]] = {}
    for w, base_cap in HYPERBOLIC_CAPS.items():
        cnt = joined.count(w)
        scaled_cap = 0 if base_cap == 0 else max(1, math.ceil(base_cap * scale))
        hyper_eval[w] = (cnt, scaled_cap)
        if cnt > scaled_cap:
            issues.append(f"[hyperbole_cap] '{w}' = {cnt} > cap {scaled_cap}")
    for w, base_cap in HYPERBOLIC_WARN_CAPS.items():
        if w == "约为" and allow_yuewei:
            continue
        cnt = joined.count(w)
        scaled_cap = 0 if base_cap == 0 else max(1, math.ceil(base_cap * scale))
        hyper_eval[w] = (cnt, scaled_cap)
        if cnt > scaled_cap:
            warnings.append(f"[warn:hyperbole_soft] '{w}' = {cnt} (百篇常见；仅作风格提醒)")

    # Density metrics (per 10k CJK)
    denom_10k = max(cjk_n, 1) / 10000.0
    colon_per_10k = joined.count("：") / denom_10k
    semi_per_10k = joined.count("；") / denom_10k
    de_per_10k = joined.count("的") / denom_10k
    bei_per_10k = joined.count("被") / denom_10k
    keyi_per_10k = joined.count("可以") / denom_10k
    jinxing_per_10k = joined.count("进行") / denom_10k

    bold_cap = max(1, math.ceil(6 * scale))
    if bold_items_body > bold_cap:
        warnings.append(f"[warn:bold_report_items] {bold_items_body} > cap {bold_cap} (主干章节尽量少用加粗列表)")

    if cjk_n >= 800:
        if colon_per_10k > 30.0:
            warnings.append(f"[warn:colon_density] {colon_per_10k:.2f}/10k > 30.0/10k")
        if semi_per_10k > 20.0:
            warnings.append(f"[warn:high_semi] {semi_per_10k:.2f}/10k > 20.0/10k (百篇 39% > 20，仅提醒)")
        # v1.6: Relax hard floor on 的/可以/进行; benchmark against 100-thesis median de=378.3/10k
        if de_per_10k < 250.0:
            warnings.append(f"[warn:low_de_telegraph] '的' = {de_per_10k:.2f}/10k (百篇中位 378.3/10k，警惕过度压缩电报腔)")
        if de_per_10k > 500.0:
            warnings.append(f"[warn:high_de_overload] '的' = {de_per_10k:.2f}/10k > 500.0/10k (疑似机械硬塞“的”或长定语链)")
        if bei_per_10k > 15.0:
            warnings.append(f"[warn:excess_bei_passive] '被' = {bei_per_10k:.2f}/10k > 15.0/10k (被动机翻句偏多)")
    if cjk_n >= 3000:
        if keyi_per_10k < 4.5:
            warnings.append(f"[warn:low_keyi] '可以' = {keyi_per_10k:.2f}/10k < 4.5/10k (4 学长实测 25.6–36.5/10k，勿刻意回避)")
        if jinxing_per_10k < 5.0:
            warnings.append(f"[warn:low_jinxing] '进行' = {jinxing_per_10k:.2f}/10k < 5.0/10k (4 学长实测 13.3–29.8/10k，勿刻意回避)")

    # Sentence lengths, comma-free clauses, continuous noun chains, single-sentence paragraphs
    sent_lengths: List[int] = []
    sent_ge_100: List[Tuple[str, int, str]] = []
    sent_ge_110: List[Tuple[str, int, str]] = []
    clauses_ge_35: List[Tuple[str, int, str]] = []
    clauses_ge_40: List[Tuple[str, int, str]] = []
    noun_chains_16: List[Tuple[str, str]] = []
    total_paras = 0
    single_sent_paras = 0
    starved_paras: List[Tuple[str, float, str]] = []

    for rel, raw in texts:
        t = re.sub(
            r"\\begin\{(?:tabular\*?|tabularx|longtable|tblr|tabu|array|equation\*?|align\*?|gather\*?|multline\*?|algorithm\*?|tikzpicture)\}.*?\\end\{(?:tabular\*?|tabularx|longtable|tblr|tabu|array|equation\*?|align\*?|gather\*?|multline\*?|algorithm\*?|tikzpicture)\}",
            "。",
            raw,
            flags=re.S,
        )
        t = re.sub(r"\\\[.*?\\\]", "。", t, flags=re.S)
        t = re.sub(r"\$[^$\n]+\$", " M ", t)
        t = re.sub(r"\\(?:chapter|section|subsection|subsubsection)\*?\{[^}]*\}", "。", t)
        t = re.sub(r"\\(?:cite|ref|eqref|label|autoref|pageref|includegraphics|url|href)\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?", "", t)
        t = re.sub(r"\\(?:caption|footnote)\{([^{}]*)\}", r"。\1。", t)
        for _ in range(2):
            t = re.sub(r"\\(?:textbf|textit|emph|underline|textrm|text)\{([^{}]*)\}", r"\1", t)
        t = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})?", "", t)
        # Strip Markdown and residual LaTeX table rows
        t = "\n".join(
            ln for ln in t.splitlines()
            if not (ln.strip().startswith("|") and ln.strip().endswith("|"))
            and not ("&" in ln and "\\\\" in ln)
        )

        for seg in re.findall(r"[\u4e00-\u9fff]{16,}", t):
            if not any(f in seg for f in ("的", "与", "和", "或", "在", "是", "了", "对", "由", "将", "向", "并", "可", "及", "为")):
                noun_chains_16.append((rel, seg))

        for para in re.split(r"\n\s*\n", t):
            pcjk = len(re.findall(r"[\u4e00-\u9fff]", para))
            if pcjk >= 40:
                total_paras += 1
                p_sents = [s for s in re.split(r"[。！？]", para) if len(re.findall(r"[\u4e00-\u9fff]", s)) >= 5]
                if len(p_sents) <= 1:
                    single_sent_paras += 1
            if pcjk >= 160:
                p_de_10k = para.count("的") / (pcjk / 10000.0)
                if p_de_10k < 120.0:
                    starved_paras.append((rel, round(p_de_10k, 1), re.sub(r"\s+", "", para)[:45]))

        for s in re.split(r"[。！？\n]", t):
            c = len(re.findall(r"[\u4e00-\u9fff]", s))
            if c >= 5:
                sent_lengths.append(c)
            if c >= 100:
                sent_ge_100.append((rel, c, s.strip()[:70]))
            if c >= 110:
                sent_ge_110.append((rel, c, s.strip()[:70]))

        for cl in re.split(r"[，。；：！？\n]", t):
            cc = len(re.findall(r"[\u4e00-\u9fff]", cl))
            if cc >= 35:
                clauses_ge_35.append((rel, cc, cl.strip()[:70]))
            if cc >= 40:
                clauses_ge_40.append((rel, cc, cl.strip()[:70]))

    avg_sent = sum(sent_lengths) / max(len(sent_lengths), 1)
    ge100_cap = max(1, math.ceil(8 * scale))
    clauses_40_cap = max(2, math.ceil(15 * scale))
    nc_cap = max(1, math.ceil(5 * scale))
    single_para_pct = (single_sent_paras / max(total_paras, 1)) * 100.0

    if len(sent_ge_110) > 0:
        warnings.append(f"[warn:sent_ge_110] {len(sent_ge_110)} sentences >= 110 CJK (百篇 100/100 均含，仅提醒可读性)")
    if len(sent_ge_100) > ge100_cap:
        warnings.append(f"[warn:sent_ge_100] {len(sent_ge_100)} sentences >= 100 CJK > ref {ge100_cap} (百篇中位 37 句，仅提醒)")
    if len(clauses_ge_40) > clauses_40_cap:
        warnings.append(f"[warn:clauses_ge_40] {len(clauses_ge_40)} comma-free clauses >= 40 CJK > ref {clauses_40_cap} (百篇中位 64 处，仅提醒)")
    if sent_lengths and avg_sent > 68.0:
        warnings.append(f"[warn:avg_sent] {avg_sent:.1f} > 68.0 CJK")
    if len(noun_chains_16) > nc_cap:
        warnings.append(f"[warn:noun_chains_16] {len(noun_chains_16)} >=16-CJK noun chains > ref {nc_cap} (4 学长 24–75 处，仅提醒)")
    if total_paras >= 5 and single_para_pct > 22.0:
        warnings.append(f"[warn:single_sent_para] {single_sent_paras}/{total_paras} ({single_para_pct:.1f}%) > 22.0% (存在较多单句成段)")
    if len(starved_paras) > 5:
        warnings.append(f"[warn:starved_paras] {len(starved_paras)} long paras (>=160 CJK) have <120 de/10k (百篇中位仅 1 段，警惕电报压缩腔)")

    metrics: Dict[str, object] = {
        "cjk_n": cjk_n,
        "avg_sent": round(avg_sent, 2),
        "sent_ge_100": len(sent_ge_100),
        "sent_ge_110": len(sent_ge_110),
        "clauses_ge_35": len(clauses_ge_35),
        "clauses_ge_40": len(clauses_ge_40),
        "noun_chains_16": len(noun_chains_16),
        "single_sent_para": f"{single_sent_paras}/{total_paras} ({single_para_pct:.1f}%)",
        "starved_paras": len(starved_paras),
        "starved_para_samples": starved_paras[:8],
        "de_per_10k": round(de_per_10k, 2),
        "semi_per_10k": round(semi_per_10k, 2),
        "colon_per_10k": round(colon_per_10k, 2),
        "bei_per_10k": round(bei_per_10k, 2),
        "keyi_per_10k": round(keyi_per_10k, 2),
        "jinxing_per_10k": round(jinxing_per_10k, 2),
        "bold_items_body": bold_items_body,
        "ai_caps": ai_caps_eval,
        "hyperbole_caps": hyper_eval,
        "sent_ge_100_samples": sent_ge_100[:8],
        "clauses_ge_40_samples": clauses_ge_40[:8],
        "noun_chain_samples": noun_chains_16[:8],
    }
    return issues, warnings, metrics


def check_figure_sources(fig_paths: List[Path], banned_figs: List[Tuple[str, str, str]]) -> List[str]:
    issues: List[str] = []
    expanded: List[Path] = []
    for p in fig_paths:
        if p.is_file():
            expanded.append(p)
        elif p.is_dir():
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for fn in sorted(files):
                    fp = Path(root) / fn
                    if fp.suffix.lower() in {".py", ".drawio", ".tex"}:
                        expanded.append(fp)

    for fp in expanded:
        ext = fp.suffix.lower()
        if ext == ".drawio":
            try:
                tree = ET.parse(fp)
                for cell in tree.getroot().iter("mxCell"):
                    val = re.sub(r"<[^>]+>", " ", cell.attrib.get("value", "")).strip()
                    if not val:
                        continue
                    for tag, pat, hint in banned_figs:
                        for m in re.finditer(pat, val):
                            if is_banned_match_exempt(tag, val, m.start(), m.end()):
                                continue
                            issues.append(f"[fig:{tag}] {fp.name}: {m.group(0)} ({hint}) | {val[:70]}")
                    for _, _, inner in find_matching_parens(val, "（", "）"):
                        if not re.fullmatch(r"\d{1,2}|[a-h]", inner.strip()):
                            issues.append(f"[fig:zh_paren] {fp.name}: （{inner}） | {val[:70]}")
            except ET.ParseError as exc:
                issues.append(f"[fig:parse_error] {fp.name}: {exc}")
            continue

        raw = fp.read_text(encoding="utf-8", errors="ignore")
        in_docstr = False
        for lno, ln in enumerate(raw.splitlines(), 1):
            s = ln.strip()
            if not s or s.startswith("#") or s.startswith("%"):
                continue
            if ext == ".py":
                if s.startswith('"""') or s.startswith("'''"):
                    if s.count('"""') == 1 or s.count("'''") == 1:
                        in_docstr = not in_docstr
                    continue
                if in_docstr:
                    if '"""' in s or "'''" in s:
                        in_docstr = False
                    continue
                if any(tok in s for tok in ("Path(", "savefig", "out_pdf", "SRC", "DIR", ".json", ".csv", ".pdf", ".png", "assets", "evidence", "archive")):
                    continue
                lits = re.findall(r"""(?:"[^"\n]*"|'[^'\n]*')""", s)
                target = " ".join(lits)
                if not target:
                    continue
            else:
                target = re.sub(r"(?<!\\)%.*", "", s)

            for tag, pat, hint in banned_figs:
                for m in re.finditer(pat, target):
                    if is_banned_match_exempt(tag, target, m.start(), m.end()):
                        continue
                    issues.append(f"[fig:{tag}] {fp.name}:{lno}: {m.group(0)} ({hint}) | {target[:75]}")
            for _, _, inner in find_matching_parens(target, "（", "）"):
                if not re.fullmatch(r"\d{1,2}|[a-h]", inner.strip()):
                    issues.append(f"[fig:zh_paren] {fp.name}:{lno}: （{inner}） | {target[:75]}")
    return issues


def check_pdf_text(pdf_path: Path, banned_prose: List[Tuple[str, str, str]]) -> List[str]:
    issues: List[str] = []
    if not pdf_path.is_file():
        return [f"[pdf_missing] {pdf_path}"]

    text = ""
    if shutil.which("pdftotext"):
        try:
            text = subprocess.check_output(["pdftotext", str(pdf_path), "-"], universal_newlines=True, stderr=subprocess.DEVNULL)
        except subprocess.SubprocessError:
            text = ""
    if not text:
        try:
            import pypdf  # type: ignore

            reader = pypdf.PdfReader(str(pdf_path))
            text = "\x0c".join(p.extract_text() or "" for p in reader.pages)
        except Exception as exc:  # noqa: BLE001
            return [f"[pdf_extract_unavailable] Need pdftotext or pypdf to audit PDF ({exc})"]

    pages = text.split("\x0c")
    for pno, page_txt in enumerate(pages, 1):
        # Stop scanning after References / Bibliography heading if present on later pages
        if pno > max(3, int(len(pages) * 0.7)) and re.search(r"^\s*参\s*考\s*文\s*献\s*$", page_txt, flags=re.M):
            break
        # v1.6 strict: U+037E Greek question mark in extracted PDF text (macOS TimesNewRomanPSMT ToUnicode GID bug)
        if "\u037e" in page_txt:
            gcnt = page_txt.count("\u037e")
            issues.append(f"[pdf:greek_semicolon_u037e] P{pno}: {gcnt}x U+037E (希腊问号映射缺陷，破坏检索切词；建议用 accsupp ActualText={{;}} 修复)")
        flat = re.sub(r"([\u4e00-\u9fff])[ \t]*\n[ \t]*([\u4e00-\u9fff])", r"\1\2", page_txt).replace("\n", " ")
        flat_no_book = re.sub(r"《[^》]*》", "", flat)
        for tag, pat, _ in banned_prose:
            if tag in {"xd_shorthand", "homophone_typo"}:
                continue
            target_txt = flat_no_book if tag == "jargon_quanshu" else flat
            for m in re.finditer(pat, target_txt):
                if is_banned_match_exempt(tag, target_txt, m.start(), m.end()):
                    continue
                issues.append(f"[pdf:{tag}] P{pno}: {m.group(0)}")
    return issues


def load_custom_terms(
    terms_path: Optional[Path],
) -> Tuple[Set[str], List[Tuple[str, str, str]], List[Tuple[str, str, str]]]:
    bare = set(DEFAULT_BARE_ABBR)
    banned_prose = list(DEFAULT_BANNED_PROSE)
    banned_figs = list(DEFAULT_BANNED_FIGS)
    if not terms_path:
        return bare, banned_prose, banned_figs

    data = json.loads(terms_path.read_text(encoding="utf-8"))
    for abbr in data.get("allowed_bare_abbr", []):
        bare.add(str(abbr).strip())
    for tag, pat in data.get("banned_regex", {}).items():
        banned_prose.append((f"custom_{tag}", str(pat), "自定义禁词清单"))
        banned_figs.append((f"custom_{tag}", str(pat), "自定义图件禁词清单"))
    for bad, good in data.get("preferred_terms", {}).items():
        pat = re.escape(str(bad))
        banned_prose.append((f"prefer_{bad}", pat, f"建议改用“{good}”"))
        banned_figs.append((f"prefer_{bad}", pat, f"图内建议改用“{good}”"))
    return bare, banned_prose, banned_figs


def main() -> int:
    parser = argparse.ArgumentParser(description="Generic Chinese Engineering PhD Thesis Language & Style Auditor")
    parser.add_argument("target", help="Path to a .tex/.md/.txt file or a thesis workspace directory")
    parser.add_argument("--terms", type=Path, default=None, help="Optional JSON file with custom banned/preferred terms")
    parser.add_argument("--figs", type=Path, action="append", default=[], help="Optional figure source dir or file (.py/.drawio/.tex)")
    parser.add_argument("--pdf", type=Path, default=None, help="Optional compiled PDF to scan rendered text & figure labels")
    parser.add_argument("--mode", choices=["strict", "report"], default="strict", help="strict exits non-zero on issues; report always exits 0")
    parser.add_argument("--allow-yuewei", action="store_true", help="Do not flag '约为' if allowed by your thesis template")
    parser.add_argument("--show-samples", action="store_true", help="Print detailed violation lines")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON output")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    base_dir = target if target.is_dir() else target.parent
    files, _ = discover_sources(target)
    bare_abbr, banned_prose, banned_figs = load_custom_terms(args.terms)

    pt_issues, pt_warnings, pt_counts = check_parens_and_terms(files, base_dir, bare_abbr, banned_prose, DEFAULT_WARN_PROSE)
    st_issues, st_warnings, metrics = check_style_metrics(files, base_dir, allow_yuewei=args.allow_yuewei)
    fig_issues = check_figure_sources(args.figs, banned_figs) if args.figs else []
    pdf_issues = check_pdf_text(args.pdf, banned_prose) if args.pdf else []

    total = len(pt_issues) + len(st_issues) + len(fig_issues) + len(pdf_issues)
    total_warnings = len(pt_warnings) + len(st_warnings)

    if args.json:
        payload = {
            "version": "1.6",
            "files": [str(f) for f in files],
            "total_issues": total,
            "total_warnings": total_warnings,
            "paren_and_term_counts": pt_counts,
            "metrics": metrics,
            "issues": {
                "parens_and_terms": pt_issues,
                "style": st_issues,
                "figures": fig_issues,
                "pdf": pdf_issues,
            },
            "warnings": {
                "parens_and_terms": pt_warnings,
                "style": st_warnings,
            },
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"=== FILES SCANNED ({len(files)}) [v1.6] ===")
        print(", ".join(f.name for f in files))
        print("=== PARENS & FORMAT COUNTS ===")
        print({k: pt_counts[k] for k in ("zh_paren", "long_defensive_zh_paren", "half_prose_paren", "en_abs_paren", "caption_paren", "algo_paren", "prose_100_00_pct", "cjk_slash", "prose_emdash_collage", "long_headings_18", "prose_numeric_ineq", "prose_en_dash_range", "prose_thousands_comma", "prose_digit2_abstract", "prose_missing_comma_youzhi", "prose_double_negative_val")})
        print("=== STYLE & FLOW METRICS ===")
        for k in ("cjk_n", "avg_sent", "sent_ge_100", "sent_ge_110", "clauses_ge_35", "clauses_ge_40", "noun_chains_16", "single_sent_para", "starved_paras", "de_per_10k", "semi_per_10k", "colon_per_10k", "bei_per_10k", "keyi_per_10k", "jinxing_per_10k", "bold_items_body"):
            print(f"  {k}: {metrics[k]}")
        print(f"  ai_caps: {metrics['ai_caps']}")
        print(f"  hyperbole_caps: {metrics['hyperbole_caps']}")
        if args.figs:
            print(f"=== FIGURE ISSUES: {len(fig_issues)} ===")
        if args.pdf:
            print(f"=== PDF ISSUES: {len(pdf_issues)} ===")
        if args.show_samples:
            for grp_name, grp in (("PARENS/TERMS (STRICT)", pt_issues), ("STYLE (STRICT)", st_issues), ("FIGURES (STRICT)", fig_issues), ("PDF (STRICT)", pdf_issues)):
                if grp:
                    print(f"\n--- {grp_name} ({len(grp)}) ---")
                    for item in grp[:40]:
                        print(" ", item)
            for grp_name, grp in (("ADVISORIES: TERMS/PARENS (REPORT ONLY)", pt_warnings), ("ADVISORIES: STYLE (REPORT ONLY)", st_warnings)):
                if grp:
                    print(f"\n--- {grp_name} ({len(grp)}) ---")
                    for item in grp[:40]:
                        print(" ", item)
            if metrics["sent_ge_100_samples"]:
                print("\n--- LONG SENTENCES (>=100 CJK, ADVISORY) ---")
                for rel, c, snip in metrics["sent_ge_100_samples"]:  # type: ignore[misc]
                    print(f"  {rel} ({c}字): {snip}...")
            if metrics["clauses_ge_40_samples"]:
                print("\n--- LONG CLAUSES (>=40 CJK, ADVISORY) ---")
                for rel, c, snip in metrics["clauses_ge_40_samples"]:  # type: ignore[misc]
                    print(f"  {rel} ({c}字): {snip}...")
            if metrics["noun_chain_samples"]:
                print("\n--- LONG NOUN CHAINS (>=16 CJK, ADVISORY) ---")
                for rel, seg in metrics["noun_chain_samples"]:  # type: ignore[misc]
                    print(f"  {rel}: {seg}")
            if metrics.get("starved_para_samples"):
                print("\n--- FUNCTION-WORD-STARVED LONG PARAS (>=160 CJK, <120 de/10k, ADVISORY) ---")
                for rel, d10k, snip in metrics["starved_para_samples"]:  # type: ignore[misc]
                    print(f"  {rel} (de={d10k}/10k): {snip}...")
        print(f"\nTOTAL_ISSUES={total} (paren_term={len(pt_issues)}, style={len(st_issues)}, fig={len(fig_issues)}, pdf={len(pdf_issues)}) | TOTAL_WARNINGS={total_warnings}")

    if args.mode == "strict" and total > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
