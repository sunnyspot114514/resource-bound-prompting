"""Build the README figures in PNG and editable SVG from the public tables."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import PercentFormatter

from analyze import ROOT, read

OUT = ROOT / "figures"
INK = "#1e293b"
MUTED = "#52637a"
LINE = "#e2e8f0"
TEAL = "#0f766e"
BLUE = "#4f91ea"
AMBER = "#f6bb3c"
PURPLE = "#7c3aed"
GRAY = "#cbd5e1"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "text.color": INK,
        "axes.labelcolor": MUTED,
        "axes.spines.left": False,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.spines.bottom": False,
        "axes.axisbelow": True,
        "ytick.color": INK,
        "xtick.color": MUTED,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "svg.fonttype": "none",
        "svg.hashsalt": "resource-bound-prompting",
        "axes.titleweight": "bold",
    }
)


def records(n, kind):
    return read(ROOT / "results" / f"round{n}" / (kind + ".csv"))


def lookup(n):
    scores = {(x["model"], x["task"], x["arm"]): x for x in records(n, "scores")}
    comparisons = {
        (x["model"], x["task"], x["contrast"]): x for x in records(n, "comparisons")
    }
    return scores, comparisons


def heading(fig, num, title, desc):
    fig.text(
        0.055, 0.954, num.upper(), fontsize=10.5, weight="bold", color=TEAL, va="top"
    )
    fig.text(0.055, 0.902, title, fontsize=22.5, weight="bold", va="top")
    fig.text(0.055, 0.824, desc, fontsize=11.3, color=MUTED, va="top")


def save(fig, name, foot):
    fig.text(0.055, 0.045, foot, fontsize=9.6, color=MUTED, va="bottom")
    OUT.mkdir(exist_ok=True)
    fig.savefig(OUT / (name + ".png"), dpi=170)
    svg = OUT / (name + ".svg")
    fig.savefig(svg, metadata={"Date": None})
    body = svg.read_text(encoding="utf8").splitlines()
    svg.write_text(
        "\n".join(line.rstrip() for line in body) + "\n", encoding="utf8", newline="\n"
    )
    plt.close(fig)


def rounds():
    fig = plt.figure(figsize=(13.6, 6.6))
    heading(
        fig,
        "01  /  Paired prompt comparison",
        "How often did each prompt solve the problem?",
        "Each bar shows correct responses as a share of all model–question pairs in that round.",
    )
    for j, (round_id, models) in enumerate([(1, 4), (2, 2)]):
        scores, comp = lookup(round_id)
        ax = fig.add_axes([0.117 + 0.485 * j, 0.205, 0.32, 0.42])
        for i, (arm, color) in enumerate(zip("ABC", [BLUE, AMBER, TEAL])):
            row = scores["all", "all", arm]
            val = float(row["accuracy_pct"])
            ax.barh(2 - i, val, height=0.53, color=color)
            ax.text(
                val - 2.3,
                2 - i,
                f"{val:.1f}%",
                va="center",
                ha="right",
                fontsize=12,
                color=INK if arm == "B" else "white",
                weight="bold",
            )
            ax.text(
                102,
                2 - i,
                f"{row['correct']}/{row['n']}",
                fontsize=10.5,
                ha="left",
                va="center",
            )
        ax.set(
            yticks=[2, 1, 0],
            yticklabels=["A   Basic", "B   General", "C   Bounds"],
            xlim=(0, 100),
            ylim=(-0.56, 2.56),
        )
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.xaxis.set_major_formatter(PercentFormatter(decimals=0))
        ax.grid(axis="x", color=LINE)
        ax.tick_params(axis="y", pad=8)
        ax.tick_params(axis="x", pad=8, labelsize=10)
        m = comp["all", "all", "CB"]
        fig.text(
            0.055 + 0.485 * j,
            0.704,
            f"Round {round_id}    /    {models} models × 60 questions",
            fontsize=13.5,
            weight="bold",
        )
        fig.text(
            0.055 + 0.485 * j,
            0.65,
            f"C vs. B    {float(m['delta_pp']):+.2f} pp     ·     {m['gains']} gains, {m['losses']} losses",
            color=TEAL,
            fontsize=11,
        )
    save(
        fig,
        "01_rounds",
        "A, B and C are identical across rounds. The task mix, participating models and output limits differ between rounds.",
    )


def tasks():
    _scores, cmps = lookup(2)
    tags = ["switch_cost", "jugs", "colors", "packing", "cover"]
    labels = [
        "Coupled switches",
        "Exact jug states",
        "Color transitions",
        "Resource allocation",
        "Coverage triplets",
    ]
    fig = plt.figure(figsize=(13.6, 6.9))
    heading(
        fig,
        "02  /  Round 2 by task",
        "Eight of nine net gains came from coupled switches",
        "B and C are paired on the same questions. A gain is a B miss that C solved. A loss is the reverse.",
    )
    ax = fig.add_axes([0.227, 0.19, 0.42, 0.5])
    ax.set_xlim(-3, 9)
    ax.set_ylim(-0.55, 4.55)
    ax.set_yticks(range(4, -1, -1), labels)
    ax.tick_params(axis="y", labelsize=12, pad=14)
    ax.set_xticks([-2, 0, 2, 4, 6, 8])
    ax.axvline(0, color=MUTED, linewidth=1.1)
    ax.grid(axis="x", color=LINE)
    ax.tick_params(axis="x", pad=8)
    for i, t in enumerate(tags):
        y = 4 - i
        x = cmps["all", t, "CB"]
        for v, col in ((int(x["gains"]), TEAL), (-int(x["losses"]), AMBER)):
            if v:
                ax.barh(y, v, height=0.48, color=col)
                ax.text(
                    v + (0.22 if v > 0 else -0.22),
                    y,
                    f"{v:+d}",
                    ha="left" if v > 0 else "right",
                    va="center",
                    weight="bold",
                )
        if not int(x["gains"]) and not int(x["losses"]):
            ax.scatter([0], [y], s=38, color=MUTED, zorder=5)
        for xpos, txt in zip(
            [0.716, 0.812, 0.918],
            [
                x["second"] + "/" + x["n"],
                x["first"] + "/" + x["n"],
                f"{int(x['net']):+d}" if int(x["net"]) else "0",
            ],
        ):
            fig.text(
                xpos,
                0.19 + 0.5 * ((y + 0.55) / 5.1),
                txt,
                ha="center",
                va="center",
                fontsize=12,
                weight="bold" if xpos > 0.9 else "normal",
            )
    for xpos, title, color in [
        (0.26, "Losses", MUTED),
        (0.485, "Gains", TEAL),
        (0.716, "B solved", INK),
        (0.812, "C solved", INK),
        (0.918, "Net", INK),
    ]:
        fig.text(xpos, 0.717, title, ha="center", weight="bold", color=color)
    save(
        fig,
        "02_tasks",
        "Counts combine the two models. A task with no change can still have very high accuracy. The three bottom rows were at ceiling for B and C.",
    )


def ablation():
    _, comparisons = lookup(2)
    fig = plt.figure(figsize=(13.6, 7.6))
    heading(
        fig,
        "03  /  Round 2 contrasts",
        "Which parts of the prompt mattered?",
        "First prompt minus second, in percentage points. The intervals resample matched questions and preserve each triplet.",
    )
    ax = fig.add_axes([0.348, 0.16, 0.377, 0.54])
    ks = ["CB", "CA", "CD", "CE", "CF", "GC"]
    labels = [
        "C − B    General control",
        "C − A    Basic instruction",
        "C − D    Dependency cue",
        "C − E    Composition cue",
        "C − F    Bound block",
        "G − C    Paper-based rewrite",
    ]
    ax.axvline(0, color="#8192a4", ls="--", lw=1.3)
    ax.set_xlim(-10, 14)
    ax.set_ylim(-0.65, 5.65)
    ax.set_yticks(range(5, -1, -1), labels)
    ax.tick_params(axis="y", pad=12, labelsize=11.5)
    ax.tick_params(axis="x", pad=10)
    ax.set_xticks([-10, -5, 0, 5, 10])
    ax.grid(axis="x", color=LINE)
    for i, k in enumerate(ks):
        r = comparisons["all", "all", k]
        y = 5 - i
        a, b, x = [float(r[v]) for v in ("low_pp", "high_pp", "delta_pp")]
        col = TEAL if i == 0 else PURPLE if i == 5 else BLUE if i == 1 else "#5e7085"
        ax.plot([a, b], [y, y], lw=3, color=col, solid_capstyle="round")
        ax.scatter(
            [x], [y], s=94, color=col, edgecolors="white", linewidths=1.5, zorder=4
        )
        yy = 0.16 + 0.54 * (y + 0.65) / 6.3
        fig.text(
            0.779,
            yy,
            f"{x:+.2f}",
            fontsize=11.8,
            weight="bold",
            color=col,
            va="center",
            ha="center",
        )
        fig.text(
            0.896, yy, f"[{a:+.2f}, {b:+.2f}]", fontsize=11.1, ha="center", va="center"
        )
    for y in (1.5, 2.5, 3.5):
        ax.axhspan(y - 1, y, color="#f5f7fa", zorder=-2)
    fig.text(0.779, 0.723, "Δ pp", ha="center", weight="bold")
    fig.text(0.896, 0.723, "95% interval", ha="center", weight="bold")
    save(
        fig,
        "03_ablations",
        "Shading marks the three cue replacements. Positive values favor the first prompt. Each comparison uses the same 120 pairs in 48 clusters.",
    )


def truncation():
    scores, _ = lookup(2)
    fig = plt.figure(figsize=(13.6, 7.7))
    heading(
        fig,
        "04  /  Output budget",
        "What happened before the 8,192-token limit?",
        "Each row contains 60 answers. The right column reports how many responses hit the cap without returning an answer.",
    )
    cols = [TEAL, AMBER, GRAY]
    fig.legend(
        handles=[
            Patch(facecolor=c, label=l)
            for c, l in zip(cols, ["Correct", "Incorrect final answer", "Truncated"])
        ],
        ncol=3,
        loc="upper left",
        bbox_to_anchor=(0.046, 0.782),
        frameon=False,
        handlelength=1.4,
    )
    for j, (model, title) in enumerate(
        [("astra", "GPT-6.3 Astra"), ("deepseek", "DeepSeek V4.1 Flash 1214")]
    ):
        x = 0.085 + 0.475 * j
        fig.text(x, 0.664, title, weight="bold", fontsize=13)
        ax = fig.add_axes([x, 0.152, 0.347, 0.478])
        ax.set_xlim(0, 60)
        ax.set_ylim(-0.56, 6.56)
        ax.set_yticks(range(6, -1, -1), list("ABCDEFG"))
        ax.set_xticks([0, 15, 30, 45, 60])
        ax.tick_params(pad=8)
        ax.grid(axis="x", color=LINE)
        for i, arm in enumerate("ABCDEFG"):
            r = scores[model, "all", arm]
            right, cut = int(r["correct"]), int(r["truncated"])
            y = 6 - i
            left = 0
            for num, c in zip([right, 60 - right - cut, cut], cols):
                ax.barh(y, num, left=left, height=0.61, color=c)
                if num >= 4:
                    ax.text(
                        left + num / 2,
                        y,
                        str(num),
                        color="white" if c == TEAL else INK,
                        ha="center",
                        va="center",
                        weight="bold",
                        fontsize=10.2,
                    )
                left += num
            ax.text(62, y, str(cut), va="center", ha="left", color=MUTED)
        ax.text(
            62,
            7.05,
            "Cut",
            weight="bold",
            color=MUTED,
            ha="left",
            va="center",
            fontsize=10,
        )
    save(
        fig,
        "04_budget",
        "DeepSeek hit the cap on 148 of 420 responses. All 36 pairs with complete B and C answers tied. Astra had no truncations.",
    )


if __name__ == "__main__":
    rounds()
    tasks()
    ablation()
    truncation()
