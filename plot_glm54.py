"""A matched view of the two GLM-5.4 runs, separate from the primary experiments."""

from matplotlib.patches import Patch

from plot import BLUE, INK, LINE, TEAL, heading, plt, save


def draw(tables):
    scores = {
        (r["route"], r["arm"]): r for r in tables["usage"] if r["phase"] == "test"
    }
    fig = plt.figure(figsize=(13.6, 7.5))
    heading(
        fig,
        "05  /  GLM-5.4 supplement",
        "Same questions, two ways to call GLM-5.4",
        "Each route used all seven prompts on the same 60 questions. Every count is out of 60.",
    )
    fig.legend(
        handles=[
            Patch(color=BLUE, label="Claude Code client"),
            Patch(color=TEAL, label="Direct Chat Completions"),
        ],
        frameon=False,
        ncol=2,
        loc="upper left",
        bbox_to_anchor=(0.045, 0.781),
        handlelength=1.4,
    )
    names = [
        "A   Basic",
        "B   General",
        "C   Bounds",
        "D   Dependency cue replaced",
        "E   Composition cue replaced",
        "F   Bound block replaced",
        "G   Rewrite",
    ]
    for j, (key, title) in enumerate(
        [("correct", "Correct answers"), ("truncated", "Output limit reached")]
    ):
        x = 0.268 + 0.365 * j
        ax = fig.add_axes([x, 0.16, 0.295, 0.454])
        ax.set_xlim(0, 60)
        ax.set_ylim(-0.57, 6.57)
        ax.set_xticks(range(0, 61, 10))
        ax.tick_params(axis="x", pad=8, labelsize=10)
        ax.grid(axis="x", color=LINE)
        ax.set_yticks(range(6, -1, -1), names if j == 0 else [""] * 7)
        ax.tick_params(axis="y", pad=13, labelsize=11.5)
        fig.text(x, 0.655, title, fontsize=13, weight="bold", color=INK)
        for i, a in enumerate("ABCDEFG"):
            for route, color, offset in (
                ("claude_code", BLUE, 0.169),
                ("direct", TEAL, -0.169),
            ):
                n = scores[route, a][key]
                ax.barh(6 - i + offset, n, height=0.27, color=color)
                ax.text(
                    n + 0.85,
                    6 - i + offset,
                    str(n),
                    va="center",
                    color=INK,
                    fontsize=10.2,
                )
    save(
        fig,
        "05_glm54_routes",
        "Each route ran once per item and prompt, at different times. Request format and client-added context changed together.",
    )
