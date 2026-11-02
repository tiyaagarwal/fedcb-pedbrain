"""Figures added for the 12-page journal version of the CBWA paper.

All numbers come from files in this repository:
  * dataset composition  -> results/SIGNIFICANCE_and_DATASET.md (patients per hospital)
  * Phase 1 curves       -> results/kaggle_output/all_results.json
  * per-class F1         -> per-class table of the paper (significance_tests.py output)

Run from the repository root:  python docs/paper/figures/make_figures.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent

GREY, BLUE, ORANGE, GREEN = "#9b9b9b", "#2a78d6", "#ef6c3a", "#27ae7a"
CLASS_COLORS = ["#4c72b0", "#dd8452", "#55a868", "#c44e52"]
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False})

# ---------------------------------------------------------------- dataset composition
SITES = [  # hospital, role, train, val, EP, DIPG, MB, PA
    ("ST", "in", 197, 49, 31, 59, 72, 84), ("SE", "in", 144, 36, 31, 36, 78, 35),
    ("CG", "in", 90, 22, 7, 54, 44, 7), ("UT", "in", 77, 19, 13, 15, 31, 37),
    ("IN", "in", 70, 18, 4, 13, 45, 26), ("CP", "in", 58, 14, 17, 0, 33, 22),
    ("TO", "in", 54, 15, 18, 0, 48, 3), ("GO", "in", 47, 11, 16, 12, 20, 10),
    ("PH", "in", 32, 9, 8, 13, 13, 7), ("DY", "in", 16, 5, 3, 3, 10, 5),
    ("NY", "in", 15, 4, 4, 8, 7, 0), ("DU", "in", 14, 4, 0, 0, 18, 0),
    ("BO", "in", 11, 3, 0, 0, 14, 0), ("CH", "in", 7, 3, 0, 4, 2, 4),
    ("TM", "in", 7, 2, 0, 0, 3, 6), ("KC", "in", 1, 1, 0, 0, 2, 0),
    ("AU", "ext", 0, 24, 0, 24, 0, 0), ("TK", "ext", 0, 12, 2, 1, 7, 2),
]
names = [s[0] + (" (ext.)" if s[1] == "ext" else "") for s in SITES]
counts = np.array([s[4:] for s in SITES], float)
frac = counts / counts.sum(1, keepdims=True)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(3.5, 3.3), sharey=True,
                             gridspec_kw={"width_ratios": [1.1, 1]})
y = np.arange(len(SITES))[::-1]
for ax, data, xlabel in ((a1, counts, "patients"), (a2, frac, "fraction")):
    left = np.zeros(len(SITES))
    for c, (lab, col) in enumerate(zip(["EP", "DIPG", "MB", "PA"], CLASS_COLORS)):
        ax.barh(y, data[:, c], left=left, color=col, height=0.75, label=lab)
        left += data[:, c]
    ax.set_xlabel(xlabel)
a1.set_yticks(y)
a1.set_yticklabels(names)
a1.set_title("a  Patients", loc="left", fontsize=8)
a2.set_title("b  Case mix", loc="left", fontsize=8)
a2.set_xlim(0, 1)
a1.legend(ncol=1, loc="center right", fontsize=6.5, handlelength=1)
for ax in (a1, a2):
    ax.axhline(1.5, color="k", lw=0.6, ls="--")
fig.tight_layout()
fig.savefig(OUT / "fig_dataset.png", dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- Phase 1 training curves
hist = json.loads((ROOT / "results/kaggle_output/all_results.json").read_text())
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.4))
for ax, key, title in zip(axes, ["in_net_f1", "in_net_dice", "TK_f1"],
                          ["a  In-network macro-F1", "b  In-network Dice", "c  TK (external) macro-F1"]):
    for m, col in (("FedAvg", GREY), ("FedProx", ORANGE), ("CBWA", BLUE)):
        pts = [(r["round"], r[key]) for r in hist[m] if key in r]
        ax.plot(*zip(*pts), "-o", ms=3, lw=1.4, color=col, label=m)
    ax.axvline(20, color="k", lw=0.6, ls="--")
    ax.set_title(title, loc="left", fontsize=9)
    ax.set_xlabel("round")
    ax.set_xlim(0, 51)
axes[0].set_ylabel("score")
axes[1].legend(fontsize=8, loc="upper left")
fig.tight_layout()
fig.savefig(OUT / "fig_phase1_curves.png", dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- per-class F1 (Phase 2)
classes = ["EP", "DIPG", "MB", "PA"]
f1 = {("In-network", "FedAvg"): [0.531, 0.779, 0.650, 0.509],
      ("In-network", "CBWA"): [0.400, 0.759, 0.682, 0.509],
      ("External", "FedAvg"): [0.000, 0.870, 0.545, 0.364],
      ("External", "CBWA"): [0.000, 0.889, 0.400, 0.308]}
fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.1), sharey=True)
x = np.arange(4)
for ax, split, tag in zip(axes, ["In-network", "External"], ["a", "b"]):
    for i, (m, col) in enumerate((("FedAvg", GREY), ("CBWA", BLUE))):
        v = f1[(split, m)]
        bars = ax.bar(x + (i - 0.5) * 0.38, v, 0.38, color=col, label=m)
        for b_, val in zip(bars, v):
            ax.text(b_.get_x() + b_.get_width() / 2, val + 0.015, f"{val:.2f}",
                    ha="center", va="bottom", fontsize=5.5, rotation=90)
    ax.set_xticks(x)
    ax.set_xticklabels(classes)
    ax.set_ylim(0, 1.08)
    ax.set_title(f"{tag}  {split} (n={'215' if split == 'In-network' else '36'})",
                 loc="left", fontsize=7.5)
axes[0].set_ylabel("per-class F1")
axes[0].legend(fontsize=6.5, loc="upper left")
fig.tight_layout()
fig.savefig(OUT / "fig_per_class.png", dpi=300)
plt.close(fig)
print("figures written to", OUT)
