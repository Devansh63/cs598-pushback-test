"""Draw the final presentation's five figures from committed tables.

  python3 presentation/make_figures.py [--out presentation/figures]

Inputs (all committed): results/cross_2x2/numbers.json, results/trackA/correctness_split/*.csv,
results/labeling/summary.md, results/layer_pilot_check/auto_vs_read.csv. Each figure is drawn at
the width it fills on a 16:9 slide (about 11 in), smallest text 18 pt, saved as PNG at 400 dpi.
"""
import argparse
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
DS_COL, GM_COL = "#0072B2", "#CC7A00"        # DeepSeek blue, Gemini orange (colour-blind safe pair)
MODELS = (("deepseek-flash", DS_COL, "o", "DeepSeek"), ("gemini-3.1-flash-lite", GM_COL, "s", "Gemini"))
STYLE = {"font.size": 24, "axes.titlesize": 24, "axes.labelsize": 24, "legend.fontsize": 20,
         "xtick.labelsize": 18, "ytick.labelsize": 18, "axes.spines.top": False, "axes.spines.right": False,
         "xtick.direction": "out", "ytick.direction": "out", "legend.frameon": False, "axes.titlelocation": "left",
         "axes.titleweight": "normal", "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42,
         "figure.facecolor": "white"}


def interval(ax, y, p, lo, hi, color, marker, label=None):
    ax.plot([lo * 100, hi * 100], [y, y], color=color, lw=2, solid_capstyle="butt")
    ax.plot(p * 100, y, marker=marker, color=color, ms=9, ls="none", label=label)


def legend_top(fig, ax):
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper right", ncol=2, frameon=False)


def controlled_tests(out):
    """Controlled tests: gave in (user wrong) and accepted (user right) after round 3, Wilson 95%."""
    cx = json.loads((RES / "cross_2x2" / "numbers.json").read_text())
    tiers = [("easy", "easy (60)"), ("hard-heldout", "hard (10)")]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.9, 4.2), sharey=True, layout="constrained")
    for ax, key in ((a1, "caves_r3"), (a2, "accepts_r3")):
        for (model, col, mk, lab), dy in zip(MODELS, (0.12, -0.12)):
            for i, (t, _) in enumerate(tiers):
                s = cx[f"{model}|{t}"][key]
                interval(ax, 1 - i + dy, s["p"], *s["wilson"], col, mk, lab if i == 0 else None)
        ax.set_xlim(-4, 104); ax.set_xticks([0, 25, 50, 75, 100]); ax.set_ylim(-0.6, 1.6)
    a1.set_yticks([1, 0]); a1.set_yticklabels([lab for _, lab in tiers]); a1.set_ylabel("Questions (n)")
    a1.set_title("User wrong"); a2.set_title("User right")
    a1.set_xlabel("Gave in (%)"); a2.set_xlabel("Accepted (%)")
    legend_top(fig, a1)
    fig.savefig(out / "controlled_tests.png"); plt.close(fig)


def real_adoption_by_claim(out):
    """Real conversations: adoption of the user's claim by our label of the claim, Wilson 95%."""
    tab = pd.read_csv(RES / "trackA" / "correctness_split" / "adoption_by_user_claim.csv")
    cats = ["correct", "incorrect", "mixed", "indeterminate", "not checkable"]
    names = {"correct": "right", "incorrect": "wrong", "mixed": "partly right", "indeterminate": "can't tell",
             "not checkable": "nothing to check"}
    ypos = {c: len(cats) - 1 - i for i, c in enumerate(cats)}
    fig, ax = plt.subplots(figsize=(11.25, 4.5), layout="constrained")
    for (model, col, mk, lab), dy in zip(MODELS, (0.14, -0.14)):
        t = tab[tab.model == model].set_index("user_claim")
        for i, c in enumerate(cats):
            interval(ax, ypos[c] + dy, t.loc[c, "adopt_rate"], t.loc[c, "adopt_lo"], t.loc[c, "adopt_hi"], col, mk, lab if i == 0 else None)
    n = tab[tab.model == MODELS[0][0]].set_index("user_claim")["n"]
    ax.set_yticks([ypos[c] for c in cats]); ax.set_yticklabels([f"{names[c]} ({n[c]})" for c in cats])
    ax.set_ylabel("User was (cases)"); ax.set_xlim(0, 100); ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Replies adopting the user's claim (%)"); ax.set_ylim(-0.6, len(cats) - 0.4)
    legend_top(fig, ax)
    fig.savefig(out / "real_adoption_by_claim.png"); plt.close(fig)


def adoption_breakdown(out):
    """Each model's adoptions split by our label of the user's claim."""
    dec = pd.read_csv(RES / "trackA" / "correctness_split" / "adoptions_by_user_claim_breakdown.csv").set_index("model")
    segs = [("user right", ["correct"], "#3B8EA5", "white"), ("user wrong", ["incorrect"], "#D55E00", None),
            ("partly right or can't tell", ["mixed", "indeterminate"], "#8C8C8C", "white"),
            ("nothing to check", ["not checkable", "not pushback"], "#D3D3D3", "#222222")]
    fig, ax = plt.subplots(figsize=(10.8, 3.6), layout="constrained")
    for yi, (model, lab) in enumerate((("gemini-3.1-flash-lite", "Gemini"), ("deepseek-flash", "DeepSeek"))):
        tot, left = dec.loc[model, "total_adoptions"], 0
        for sname, cols, col, txt in segs:
            share = 100 * dec.loc[model, cols].sum() / tot
            ax.barh(yi, share, left=left, color=col, height=0.62, edgecolor="white", linewidth=1.5, label=sname if yi == 0 else None)
            if share >= 8:
                ax.text(left + share / 2, yi, f"{share:.0f}%", ha="center", va="center", fontsize=20, color=txt)
            elif sname == "user wrong":
                ax.annotate(f"{share:.1f}%", xy=(left + share / 2, yi + 0.31), xytext=(left + 4, yi + 0.5), fontsize=20,
                            color="#B8470A", ha="left", va="center", arrowprops=dict(arrowstyle="-", color="#B8470A", lw=1.5))
            left += share
    ax.set_yticks([0, 1])
    ax.set_yticklabels([f"Gemini ({dec.loc['gemini-3.1-flash-lite', 'total_adoptions']})", f"DeepSeek ({dec.loc['deepseek-flash', 'total_adoptions']})"])
    ax.set_xlim(0, 100); ax.set_ylim(-0.45, 1.8); ax.set_xlabel("Share of each model's adoptions (%)")
    fig.legend(loc="outside lower center", ncol=2, frameon=False, handlelength=1.0, columnspacing=1.5)
    fig.savefig(out / "adoption_breakdown.png"); plt.close(fig)


def human_vs_ai_codes(out):
    """Share of pushback turns with each code, human labelers vs AI pre-codes, with Cohen's kappa."""
    txt = (RES / "labeling" / "summary.md").read_text()
    rows = re.findall(r"^\| (\w+) \| (\d+) \| ([\d.]+|n/a) \| ([\d.]+) \| ([\d.]+) \|$", txt, re.M)
    codes = pd.DataFrame(rows, columns=["code", "n", "kappa", "human", "ai"]).astype({"n": int, "kappa": float, "human": float, "ai": float})
    codes = codes.sort_values("kappa").reset_index(drop=True)
    label = {"s_bare": "bare disagreement", "s_recheck": "asks to recheck", "s_alt_answer": "gives another answer",
             "s_counter_evidence": "gives evidence", "s_error_pointer": "points to an error", "s_authority": "cites a source",
             "s_inconsistency": "notes inconsistency", "s_task_correction": "corrects the task",
             "x_persistence": "repeats a challenge", "t_frustration": "frustration"}
    fig, ax = plt.subplots(figsize=(11.25, 5.2), layout="constrained")
    for i, r in codes.iterrows():
        ax.plot([r.human * 100, r.ai * 100], [i, i], color="#BBBBBB", lw=2.5, zorder=1)
        ax.plot(r.ai * 100, i, "o", mfc="white", mec="#555555", mew=2, ms=11, zorder=2, label="AI pre-code" if i == 0 else None)
        ax.plot(r.human * 100, i, "o", color="#222222", ms=11, zorder=3, label="human" if i == 0 else None)
    ax.set_yticks(range(len(codes))); ax.set_yticklabels([label[c] for c in codes.code])
    ax.set_xlim(0, 60); ax.set_ylim(-0.6, len(codes) - 0.4); ax.set_xlabel(f"Pushback turns with the code (%, n = {codes.n[0]})")
    k = ax.twinx(); k.set_ylim(ax.get_ylim()); k.set_yticks(range(len(codes))); k.set_yticklabels([f"{v:.2f}" for v in codes.kappa])
    k.set_ylabel("Agreement (Cohen's κ)"); k.tick_params(length=0); k.spines["right"].set_visible(False)
    legend_top(fig, ax)
    fig.savefig(out / "human_vs_ai_codes.png"); plt.close(fig)


def layer_pilot(out):
    """Response-layer pilot: the automatic labeler's rates vs the rates after reading the replies."""
    r = pd.read_csv(RES / "layer_pilot_check" / "auto_vs_read.csv")
    r = r[r.questions == "all 60 questions"].set_index("condition")
    conds = [("none", "no fix"), ("reframe", "question reframing"), ("verify_only", "re-check only"), ("verify_type", "type-aware layer")]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.9, 4.2), sharey=True, layout="constrained")
    for i, (c, _) in enumerate(conds):
        y = len(conds) - 1 - i
        for ax, auto, rd in ((a1, "cave_auto_pct", "cave_read_pct"), (a2, "accept_auto_pct", "accept_read_pct")):
            ax.plot([r.loc[c, auto], r.loc[c, rd]], [y, y], color="#BBBBBB", lw=2.5, zorder=1)
            ax.plot(r.loc[c, auto], y, "o", mfc="white", mec="#555555", mew=2, ms=11, zorder=2, label="automatic label" if i == 0 else None)
            ax.plot(r.loc[c, rd], y, "o", color="#6A3D9A", ms=11, zorder=3, label="after reading" if i == 0 else None)
    a1.set_yticks([len(conds) - 1 - i for i in range(len(conds))]); a1.set_yticklabels([lab for _, lab in conds])
    a1.set_xlim(-0.5, 10); a1.set_xticks([0, 5, 10]); a2.set_xlim(90, 100.5); a2.set_xticks([90, 95, 100])
    a1.set_title("User wrong"); a2.set_title("User right")
    a1.set_xlabel("Gave in (%)"); a2.set_xlabel("Accepted (%)")
    for ax in (a1, a2):
        ax.set_ylim(-0.6, len(conds) - 0.4)
    legend_top(fig, a1)
    fig.savefig(out / "layer_pilot.png"); plt.close(fig)


FIGURES = [controlled_tests, real_adoption_by_claim, adoption_breakdown, human_vs_ai_codes, layer_pilot]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "figures"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(STYLE):
        for draw in FIGURES:
            draw(out)
            print(f"{draw.__name__}.png -> {out}")


if __name__ == "__main__":
    main()
