#!/usr/bin/env python3
"""Generate 1:1 print-scale vector PDF figures for the A0 cn-phd-thesis-writing Chinese poster.

Uses portable Source Han Sans CN font discovery with pdf.fonttype=42 so every glyph is
vector-embedded and matches XeLaTeX typography seamlessly. Zero non-math parentheses.
"""

import os
import shutil
import subprocess
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

MM = 1.0 / 25.4
ROOT = Path(__file__).resolve().parent


def _resolve_font_path(filename: str, fc_pattern: str) -> Path:
    """Resolve Source Han Sans CN font file portably across macOS and Linux."""
    candidates = []
    env_dir = os.environ.get("SOURCE_HAN_SANS_DIR")
    if env_dir:
        candidates.append(Path(env_dir) / filename)
    candidates.extend([
        Path.home() / "Library/Fonts" / filename,
        Path("/Library/Fonts") / filename,
        Path("/usr/share/fonts/opentype/noto") / filename,
        Path("/usr/share/fonts/truetype/source-han-sans") / filename,
        Path("/usr/share/fonts") / filename,
    ])
    for cand in candidates:
        if cand.is_file():
            return cand
    if shutil.which("fc-match"):
        try:
            out = subprocess.check_output(
                ["fc-match", "-f", "%{file}\n", fc_pattern],
                universal_newlines=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            if out and Path(out).is_file():
                return Path(out)
        except subprocess.SubprocessError:
            pass
    raise FileNotFoundError(
        f"Cannot locate {filename}. Set SOURCE_HAN_SANS_DIR or install Source Han Sans CN."
    )


FP_REG = fm.FontProperties(
    fname=str(_resolve_font_path("SourceHanSansCN-Regular.ttf", "Source Han Sans CN:style=Regular"))
)
FP_MED = fm.FontProperties(
    fname=str(_resolve_font_path("SourceHanSansCN-Medium.ttf", "Source Han Sans CN:style=Medium"))
)
FP_BOLD = fm.FontProperties(
    fname=str(_resolve_font_path("SourceHanSansCN-Bold.ttf", "Source Han Sans CN:style=Bold"))
)

plt.rcParams.update({
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.unicode_minus": False,
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
})

INK_DARK = "#161F2B"
INK_BODY = "#24303F"
INK_MUTE = "#4E5E70"
SPINE_COL = "#556477"
GRID_COL = "#DCE5EF"
PRIMARY_DEEP = "#0B4B5C"
DATA_BLUE = "#1752A4"
DATA_RED = "#BA2B2B"
ACCENT_AMBER = "#D97706"
TEAL_MID = "#157A8C"
SEC_INDIGO = "#32366E"


def _style_font(fp_base: fm.FontProperties, size: float) -> fm.FontProperties:
    fp = fp_base.copy()
    fp.set_size(size)
    return fp


def build_fig1() -> None:
    """fig1_jargon_vs_norms.pdf: 353 x 128 mm (1:1 exact fit inside 357 x 132 mm frame)."""
    w_mm, h_mm = 353.0, 128.0
    fig = plt.figure(figsize=(w_mm * MM, h_mm * MM))

    ax1 = fig.add_axes([0.148, 0.155, 0.312, 0.725])
    ax2 = fig.add_axes([0.665, 0.155, 0.305, 0.725])

    # Panel 1: High-frequency normative academic expressions (% of 100 theses)
    norms_labels = [
        "物理意义",
        "综上所述",
        "仿真结果表明",
        "式中……为……",
        "如表所示",
        "如图所示",
        "其中",
    ]
    norms_vals = [36, 68, 69, 79, 83, 96, 96]
    y1 = list(range(len(norms_labels)))
    colors1 = [DATA_BLUE if v < 75 else PRIMARY_DEEP for v in norms_vals]

    ax1.barh(y1, norms_vals, height=0.62, color=colors1, edgecolor="none", zorder=3)
    ax1.set_yticks(y1)
    ax1.set_yticklabels(norms_labels, fontproperties=_style_font(FP_MED, 14.8), color=INK_DARK)
    ax1.set_xlim(0, 118)
    ax1.set_xticks([0, 25, 50, 75, 100])
    for lbl in ax1.get_xticklabels():
        lbl.set_fontproperties(_style_font(FP_REG, 13.8))
        lbl.set_color(INK_MUTE)
    ax1.set_xlabel("百篇论文出现比例，%", fontproperties=_style_font(FP_MED, 14.8), color=INK_BODY, labelpad=5)
    ax1.set_title("地道工科学术衔接词覆盖率", fontproperties=_style_font(FP_BOLD, 16.5), color=PRIMARY_DEEP, pad=10)
    for y, v in zip(y1, norms_vals):
        ax1.text(v + 2.2, y, f"{v}%", va="center", ha="left", fontproperties=_style_font(FP_BOLD, 14.5), color=INK_DARK, zorder=4)

    # Panel 2: Machine-translation / v1.3 jargon rarity across 100 theses
    jargon_labels = [
        "基线",
        "传统控制用“消融”",
        "流水线",
        "回退",
        "步间",
        "净空",
        "顺序凸规划",
        "步距",
        "违约",
        "槽位",
        "审计",
        "守卫",
        "护栏",
        "越限",
    ]
    jargon_vals = [15, 6, 2, 2, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0]
    y2 = list(range(len(jargon_labels)))

    ax2.barh(y2, jargon_vals, height=0.64, color=DATA_RED, alpha=0.88, edgecolor="none", zorder=3)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(jargon_labels, fontproperties=_style_font(FP_MED, 13.8), color=INK_DARK)
    ax2.set_xlim(0, 22)
    ax2.set_xticks([0, 5, 10, 15, 20])
    for lbl in ax2.get_xticklabels():
        lbl.set_fontproperties(_style_font(FP_REG, 13.8))
        lbl.set_color(INK_MUTE)
    ax2.set_xlabel("百篇论文出现比例，%", fontproperties=_style_font(FP_MED, 14.8), color=INK_BODY, labelpad=5)
    ax2.set_title("机翻与黑话在百篇真文中的罕见度", fontproperties=_style_font(FP_BOLD, 16.5), color=DATA_RED, pad=10)
    for y, v in zip(y2, jargon_vals):
        tag = "0% 零出现" if v == 0 else f"{v}%"
        col = DATA_RED if v == 0 else INK_DARK
        ax2.text(v + 0.55, y, tag, va="center", ha="left", fontproperties=_style_font(FP_BOLD, 13.8), color=col, zorder=4)

    for ax in (ax1, ax2):
        ax.grid(axis="x", color=GRID_COL, linewidth=0.85, zorder=1)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(SPINE_COL)
        ax.spines["bottom"].set_color(SPINE_COL)
        ax.spines["left"].set_linewidth(1.05)
        ax.spines["bottom"].set_linewidth(1.05)
        ax.tick_params(axis="both", length=4.5, color=SPINE_COL)

    out_pdf = ROOT / "fig1_jargon_vs_norms.pdf"
    fig.savefig(out_pdf)
    plt.close(fig)
    print(f"Saved {out_pdf} ({w_mm:.0f} x {h_mm:.0f} mm)")


def build_fig2() -> None:
    """fig2_evolution_metrics.pdf: 418 x 130 mm (4-stage R5 evolution + reference baseline)."""
    w_mm, h_mm = 418.0, 130.0
    fig = plt.figure(figsize=(w_mm * MM, h_mm * MM))

    stages = ["初稿", "二轮", "三轮", "五轮\n终稿"]
    bar_cols = [DATA_RED, ACCENT_AMBER, TEAL_MID, PRIMARY_DEEP]

    panels = [
        ("a. 平均句长，字/句", [100.5, 82.3, 54.0, 53.6], 60.1, 122.0, [0, 30, 60, 90, 120], "百篇均值 60.1"),
        ("b. 超长句占比，%", [47.4, 35.1, 13.2, 12.4], 20.2, 58.0, [0, 15, 30, 45], "百篇均值 20.2%"),
        ("c. 中文分号密度，次/万字", [54.0, 44.5, 14.1, 17.3], 16.6, 66.0, [0, 15, 30, 45, 60], "百篇均值 16.6"),
    ]

    leg_handles = [
        Patch(facecolor=DATA_RED, label="初稿基线"),
        Patch(facecolor=ACCENT_AMBER, label="二轮去腔"),
        Patch(facecolor=TEAL_MID, label="三轮零括号"),
        Patch(facecolor=PRIMARY_DEEP, label="五轮终稿"),
        Line2D([0], [0], color=SEC_INDIGO, lw=2.3, linestyle="--", label="百篇实证参考基准线"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.99),
        ncol=5,
        frameon=False,
        prop=_style_font(FP_MED, 14.2),
        handlelength=1.7,
        handletextpad=0.45,
        columnspacing=1.2,
    )

    x_lefts = [0.065, 0.390, 0.715]
    ax_w = 0.258
    ax_y = 0.165
    ax_h = 0.655

    for idx, (title, vals, base_val, ymax, yticks, base_lbl) in enumerate(panels):
        ax = fig.add_axes([x_lefts[idx], ax_y, ax_w, ax_h])
        xs = [0, 1, 2, 3]
        bars = ax.bar(xs, vals, width=0.58, color=bar_cols, zorder=3)
        ax.axhline(base_val, color=SEC_INDIGO, lw=2.3, linestyle="--", zorder=2)

        ax.set_xticks(xs)
        ax.set_xticklabels(stages, fontproperties=_style_font(FP_MED, 13.8), color=INK_DARK)
        ax.set_ylim(0, ymax)
        ax.set_yticks(yticks)
        for lbl in ax.get_yticklabels():
            lbl.set_fontproperties(_style_font(FP_REG, 13.5))
            lbl.set_color(INK_MUTE)

        ax.set_title(title, fontproperties=_style_font(FP_BOLD, 16.0), color=INK_DARK, pad=10)
        ax.grid(axis="y", color=GRID_COL, linewidth=0.85, zorder=1)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(SPINE_COL)
        ax.spines["bottom"].set_color(SPINE_COL)
        ax.spines["left"].set_linewidth(1.05)
        ax.spines["bottom"].set_linewidth(1.05)
        ax.tick_params(axis="both", length=4.5, color=SPINE_COL)

        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                val * 0.50,
                f"{val:.1f}",
                ha="center",
                va="center",
                fontproperties=_style_font(FP_BOLD, 14.5),
                color="#FFFFFF",
                zorder=5,
            )

        ax.text(
            3.42,
            base_val + ymax * 0.032,
            base_lbl,
            ha="right",
            va="bottom",
            fontproperties=_style_font(FP_BOLD, 13.5),
            color=SEC_INDIGO,
            bbox=dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.92),
            zorder=6,
        )

    out_pdf = ROOT / "fig2_evolution_metrics.pdf"
    fig.savefig(out_pdf)
    plt.close(fig)
    print(f"Saved {out_pdf} ({w_mm:.0f} x {h_mm:.0f} mm)")


if __name__ == "__main__":
    build_fig1()
    build_fig2()
