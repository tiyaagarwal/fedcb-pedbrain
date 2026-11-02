"""Source data and build script for every figure in the CBWA journal paper (Figs. 1-10).

Run from the repository root:   python docs/figure_sources/build_figures.py

Writes, for each figure, the plotted values as CSV (data/) and the figure as vector PDF,
SVG and 300-dpi PNG (figures/). All values are the paper's own numbers; none is read off an
image. Fig. 1 is also written as an editable one-slide PowerPoint file (needs python-pptx and
LibreOffice); Fig. 9 is relabelled from the demonstration output (see README.md).
"""
import ast
import csv
import json
import re
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATA, FIGS = HERE / "data", HERE / "figures"
DATA.mkdir(exist_ok=True)
FIGS.mkdir(exist_ok=True)

GREY, BLUE, ORANGE, GREEN, NAVY = "#9b9da3", "#2a78d6", "#eb6834", "#1baf7a", "#1f2a5a"
CLASS_COLORS = ["#4c72b0", "#dd8452", "#55a868", "#c44e52"]
plt.rcParams.update({
    "font.family": ["Liberation Serif", "DejaVu Serif", "DejaVu Sans"],
    "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": "#e3e3e3", "grid.linewidth": 0.8, "axes.axisbelow": True,
    "svg.fonttype": "none", "pdf.fonttype": 42,
})


def save(fig, name):
    for ext in ("pdf", "svg"):
        fig.savefig(FIGS / f"{name}.{ext}", bbox_inches="tight")
    fig.savefig(FIGS / f"{name}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def write_csv(name, header, rows):
    with open(DATA / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def bar_labels(ax, bars, fmt="{:.2f}"):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.012, fmt.format(b.get_height()),
                ha="center", va="bottom", fontsize=6.5, rotation=90)


def cbwa_function():
    """The CBWA weighting rule exactly as used in training (src/train_pretrained_baselines.py)."""
    src = (ROOT / "src/train_pretrained_baselines.py").read_text()
    ns = {"np": np}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name in ("wavg", "cbwa"):
            exec(compile(ast.Module([node], []), "cbwa", "exec"), ns)
    dummy = [{"w": np.zeros(1)}]
    return lambda n, f, prev=None: ns["cbwa"](dummy * len(n), n, f, prev=prev)[1]


# ---------------------------------------------------------------------------------------
HOSPITALS = [  # name, training patients, val patients, F1 FedAvg, F1 CBWA, Dice FedAvg, Dice CBWA
    ("ST", 197, 49, .694, .594, .692, .798), ("SE", 144, 36, .817, .752, .768, .901),
    ("CG", 90, 22, .414, .345, .733, .830), ("UT", 77, 19, .654, .497, .740, .858),
    ("IN", 70, 18, .637, .651, .678, .780), ("CP", 58, 14, .460, .384, .598, .656),
    ("TO", 54, 15, .470, .426, .632, .726), ("GO", 47, 11, .396, .375, .716, .831),
    ("PH", 32, 9, .542, .748, .730, .854), ("DY", 16, 5, .292, .542, .475, .555),
    ("NY", 15, 4, .556, 1.000, .735, .874), ("DU", 14, 4, .400, .857, .660, .812),
    ("BO", 11, 3, .500, .000, .697, .847), ("CH", 7, 3, .222, .222, .219, .258),
    ("TM", 7, 2, .000, .333, .718, .833), ("KC", 1, 1, .000, 1.000, .780, .892),
]
SMALL_TO_LARGE = ["KC", "TM", "CH", "BO", "DU", "NY", "DY", "PH", "GO", "TO", "CP", "IN", "UT", "CG", "SE", "ST"]


def fig02_cases(weights_of):
    n = [246, 40, 10, 2]
    rules = [("Case 1-3: size only (FedAvg)", None, NAVY),
             ("Case 4: dampened size (equal F1)", [.5] * 4, BLUE),
             ("Case 5: dampened size × F1, F1 = .40/.60/.80/.90", [.4, .6, .8, .9], GREEN),
             ("Case 6: zero-F1 hospital, F1 = .40/.60/.80/.00", [.4, .6, .8, 0], ORANGE)]
    rows, series = [], []
    for label, f1, color in rules:
        w = np.array(n) / sum(n) if f1 is None else weights_of(n, f1)
        series.append((label, w, color))
        rows.append([label] + [f"{x:.3f}" for x in w])
    write_csv("fig02a_case_weights", ["rule", "H1 (n=246)", "H2 (n=40)", "H3 (n=10)", "H4 (n=2)"], rows)

    seq = [1, 0, 1, 0, 1, 1, 0, 1, 0, 1]          # H4's validation F1 in rounds 1-10
    prev, no_mom, mom = None, [], []
    for f4 in seq:
        f = [.4, .6, .8, f4]
        no_mom.append(weights_of(n, f)[3])
        prev = weights_of(n, f, prev)
        mom.append(prev[3])
    write_csv("fig02b_momentum", ["round", "H4 validation F1", "weight without momentum", "weight with momentum m=0.7"],
              [[r + 1, seq[r], f"{no_mom[r]:.3f}", f"{mom[r]:.3f}"] for r in range(10)])

    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw={"width_ratios": [1.6, 1]})
    x = np.arange(4)
    for i, (label, w, color) in enumerate(series):
        a.bar(x + (i - 1.5) * 0.2, w, 0.2, color=color, label=label)
    a.set_xticks(x)
    a.set_xticklabels(["H1\n(n=246)", "H2\n(n=40)", "H3\n(n=10)", "H4\n(n=2)"])
    a.set_ylabel("aggregation weight")
    a.set_title("a  Weights under each case", loc="left", fontsize=9)
    a.legend(fontsize=6.5, loc="upper right")
    r = np.arange(1, 11)
    b.plot(r, no_mom, "-o", color=GREY, ms=3.5, lw=1.4, label="without momentum")
    b.plot(r, mom, "-o", color=BLUE, ms=3.5, lw=1.8, label="with momentum m = 0.7")
    b.set_xlabel("round")
    b.set_ylabel("weight of H4")
    b.set_title("b  Case 7: noisy validation score", loc="left", fontsize=9)
    b.legend(fontsize=6.5, loc="lower left")
    fig.tight_layout()
    save(fig, "fig02_cases")


def fig03_dataset():
    sites = [("ST", "train", 197, 49, 31, 59, 72, 84), ("SE", "train", 144, 36, 31, 36, 78, 35),
             ("CG", "train", 90, 22, 7, 54, 44, 7), ("UT", "train", 77, 19, 13, 15, 31, 37),
             ("IN", "train", 70, 18, 4, 13, 45, 26), ("CP", "train", 58, 14, 17, 0, 33, 22),
             ("TO", "train", 54, 15, 18, 0, 48, 3), ("GO", "train", 47, 11, 16, 12, 20, 10),
             ("PH", "train", 32, 9, 8, 13, 13, 7), ("DY", "train", 16, 5, 3, 3, 10, 5),
             ("NY", "train", 15, 4, 4, 8, 7, 0), ("DU", "train", 14, 4, 0, 0, 18, 0),
             ("BO", "train", 11, 3, 0, 0, 14, 0), ("CH", "train", 7, 3, 0, 4, 2, 4),
             ("TM", "train", 7, 2, 0, 0, 3, 6), ("KC", "train", 1, 1, 0, 0, 2, 0),
             ("AU", "external", 0, 24, 0, 24, 0, 0), ("TK", "external", 0, 12, 2, 1, 7, 2)]
    write_csv("fig03_dataset", ["hospital", "role", "train", "val_or_test", "EP", "DIPG", "MB", "PA"], sites)
    names = [s[0] + (" (ext.)" if s[1] == "external" else "") for s in sites]
    counts = np.array([s[4:] for s in sites], float)
    frac = counts / counts.sum(1, keepdims=True)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(3.5, 3.3), sharey=True, gridspec_kw={"width_ratios": [1.1, 1]})
    y = np.arange(len(sites))[::-1]
    for ax, data, xlabel in ((a1, counts, "patients"), (a2, frac, "fraction")):
        left = np.zeros(len(sites))
        for c, (lab, col) in enumerate(zip(["EP", "DIPG", "MB", "PA"], CLASS_COLORS)):
            ax.barh(y, data[:, c], left=left, color=col, height=0.75, label=lab)
            left += data[:, c]
        ax.set_xlabel(xlabel)
        ax.grid(False)
        ax.axhline(1.5, color="k", lw=0.6, ls="--")
    a1.set_yticks(y)
    a1.set_yticklabels(names, fontsize=7)
    a1.set_title("a  Patients", loc="left", fontsize=8)
    a2.set_title("b  Case mix", loc="left", fontsize=8)
    a2.set_xlim(0, 1)
    a1.legend(loc="center right", fontsize=6.5, handlelength=1)
    fig.tight_layout()
    save(fig, "fig03_dataset")


def fig04_final_scores():
    metrics = ["In-net F1", "In-net Dice", "AU F1", "AU Dice", "TK F1", "TK Dice"]
    vals = {"FedAvg (+ CB loss)": [.4408, .6608, .8837, .6993, .4278, .6228],
            "FedProx": [.6462, .7169, .9333, .7624, .7310, .7016],
            "CBWA (ours)": [.5453, .7690, .8837, .8012, .4520, .7590]}
    write_csv("fig04_final_scores", ["metric"] + list(vals), [[m] + [vals[k][i] for k in vals] for i, m in enumerate(metrics)])
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    x = np.arange(len(metrics))
    for i, (k, color) in enumerate(zip(vals, (GREY, ORANGE, BLUE))):
        bar_labels(ax, ax.bar(x + (i - 1) * 0.26, vals[k], 0.26, color=color, label=k))
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("score")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.13), fontsize=8)
    fig.tight_layout()
    save(fig, "fig04_final_scores")


def fig05_dice_per_hospital():
    by = {h[0]: h for h in HOSPITALS}
    rows = [[s, by[s][1], by[s][2], by[s][5], by[s][6]] for s in SMALL_TO_LARGE]
    write_csv("fig05_dice_per_hospital", ["hospital", "train_patients", "val_patients", "dice_fedavg", "dice_cbwa"], rows)
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    x = np.arange(len(rows))
    fa, cb = [r[3] for r in rows], [r[4] for r in rows]
    ax.vlines(x, fa, cb, color="#d0d0d0", lw=2.5, zorder=1)
    ax.scatter(x, fa, s=28, color=GREY, label="FedAvg", zorder=2)
    ax.scatter(x, cb, s=28, color=BLUE, label="CBWA", zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels(SMALL_TO_LARGE)
    ax.set_xlabel("hospital (smallest → largest training set)")
    ax.set_ylabel("mean Dice")
    ax.legend(loc="lower right")
    fig.tight_layout()
    save(fig, "fig05_dice_per_hospital")


def fig06_per_class():
    f1 = {("In-network", "FedAvg"): [.531, .779, .650, .509], ("In-network", "CBWA"): [.400, .759, .682, .509],
          ("External", "FedAvg"): [.000, .870, .545, .364], ("External", "CBWA"): [.000, .889, .400, .308]}
    write_csv("fig06_per_class", ["split", "model", "EP", "DIPG", "MB", "PA"], [[s, m] + v for (s, m), v in f1.items()])
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.1), sharey=True)
    x = np.arange(4)
    for ax, split, tag in zip(axes, ["In-network", "External"], ["a", "b"]):
        for i, (m, color) in enumerate((("FedAvg", GREY), ("CBWA", BLUE))):
            bars = ax.bar(x + (i - 0.5) * 0.38, f1[(split, m)], 0.38, color=color, label=m)
            for b_, val in zip(bars, f1[(split, m)]):
                ax.text(b_.get_x() + b_.get_width() / 2, val + 0.015, f"{val:.2f}", ha="center",
                        va="bottom", fontsize=5.5, rotation=90)
        ax.set_xticks(x)
        ax.set_xticklabels(["EP", "DIPG", "MB", "PA"])
        ax.set_ylim(0, 1.08)
        ax.set_title(f"{tag}  {split} (n={'215' if split == 'In-network' else '36'})", loc="left", fontsize=7.5)
    axes[0].set_ylabel("per-class F1")
    fig.legend(*axes[0].get_legend_handles_labels(), ncol=2, loc="upper center",
               bbox_to_anchor=(0.5, 1.08), fontsize=7)
    fig.tight_layout()
    save(fig, "fig06_per_class")


def fig07_reference_models():
    models = {"FedAvg (ours)": (GREY, .884, .699, .428, .623), "CBWA (ours)": (BLUE, .884, .801, .452, .759),
              "Reference FL": (ORANGE, .884, .811, .548, .735), "Reference centralised": (GREEN, 1.0, .937, 1.0, .936)}
    write_csv("fig07_reference_models", ["model", "AU_F1", "AU_Dice", "TK_F1", "TK_Dice"],
              [[k] + list(v[1:]) for k, v in models.items()])
    fig, (d, f) = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    x = np.arange(2)
    for i, (k, (color, auf, aud, tkf, tkd)) in enumerate(models.items()):
        bar_labels(d, d.bar(x + (i - 1.5) * 0.2, [aud, tkd], 0.2, color=color, label=k))
        bar_labels(f, f.bar(x + (i - 1.5) * 0.2, [auf, tkf], 0.2, color=color))
    for ax, title in ((d, "Dice"), (f, "macro-F1")):
        ax.set_xticks(x)
        ax.set_xticklabels(["AU", "TK"])
        ax.set_title(title, fontsize=9)
        ax.set_ylim(0, 1.15)
    d.set_ylabel("score")
    fig.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.06), fontsize=8)
    fig.tight_layout()
    save(fig, "fig07_reference_models")


def fig08_weights(weights_of):
    by = {h[0]: h for h in HOSPITALS}
    n = [by[s][1] for s in SMALL_TO_LARGE]
    f1 = [by[s][4] for s in SMALL_TO_LARGE]                 # final CBWA model's validation macro-F1
    fedavg = np.array(n) / sum(n)
    cbwa = weights_of(n, f1)                                 # one CBWA step: sqrt(n)*(F1+0.05), floor 0.01
    write_csv("fig08_weights", ["hospital", "train_patients", "cbwa_val_macro_f1", "weight_fedavg", "weight_cbwa"],
              [[s, n[i], f1[i], f"{fedavg[i]:.3f}", f"{cbwa[i]:.3f}"] for i, s in enumerate(SMALL_TO_LARGE)])
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    x = np.arange(len(n))
    ax.bar(x - 0.2, fedavg, 0.4, color=GREY, label="FedAvg (patient count)")
    ax.bar(x + 0.2, cbwa, 0.4, color=BLUE, label="CBWA")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{s}\n{k}" for s, k in zip(SMALL_TO_LARGE, n)], fontsize=7.5)
    ax.set_xlabel("hospital and number of training patients")
    ax.set_ylabel("aggregation weight")
    ax.legend(loc="upper left")
    fig.tight_layout()
    save(fig, "fig08_weights")


def fig09_qualitative():
    """Relabels the demonstration output: patient numbers, tick/cross marks, 'tumor'."""
    src = np.asarray(Image.open(ROOT / "docs/paper/figures/fig_qualitative.png").convert("RGB"))
    cols = [(12, 136), (169, 294), (327, 451), (484, 609)]
    rows_y = [(19, 143), (164, 288)]
    patients = [  # (true type, [(model, predicted, probability, Dice)])
        ("PA", [("CBWA", "PA", 0.99, 0.869), ("FedAvg", "PA", 0.64, 0.724)]),
        ("MB", [("CBWA", "MB", 1.00, 0.850), ("FedAvg", "PA", 0.79, 0.727)]),
    ]
    write_csv("fig09_qualitative", ["patient", "true_type", "model", "predicted_type", "probability", "dice", "correct"],
              [[f"Patient {i + 1}", t, m, p, pr, d, p == t] for i, (t, preds) in enumerate(patients)
               for m, p, pr, d in preds])
    headers = ["MRI (axial slice)", "Expert tumor outline", "CBWA prediction", "FedAvg prediction"]
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 4.3))
    for r, (y0, y1) in enumerate(rows_y):
        true, preds = patients[r]
        for c, (x0, x1) in enumerate(cols):
            ax = axes[r, c]
            ax.imshow(src[y0:y1, x0:x1])
            ax.set_xticks([])
            ax.set_yticks([])
            ax.grid(False)
            for s in ax.spines.values():
                s.set_visible(False)
            if r == 0:
                ax.set_title(headers[c], fontsize=8.5)
            if c == 0:
                ax.set_ylabel(f"Patient {r + 1}\ntrue type: {true}\naxial slice {(28, 26)[r]}", fontsize=8.5)
            if c >= 2:
                model, pred, prob, dsc = preds[c - 2]
                ok = pred == true
                mark = "✓ correct" if ok else "✗ wrong"
                ax.set_xlabel(f"{pred} {mark} (p = {prob:.2f})\nDice {dsc:.3f}", fontsize=8,
                              color="#146c2e" if ok else "#a3221c")
    fig.tight_layout()
    save(fig, "fig09_qualitative")


def fig10_phase1_curves():
    hist = json.loads((ROOT / "results/kaggle_output/all_results.json").read_text())
    keys = ["in_net_f1", "in_net_dice", "in_net_acc", "AU_f1", "AU_dice", "TK_f1", "TK_dice"]
    rows = [[m, r["round"], r["warmup"]] + [f"{r[k]:.4f}" for k in keys]
            for m in ("FedAvg", "FedProx", "CBWA") for r in hist[m] if "in_net_f1" in r]
    write_csv("fig10_phase1_per_round", ["method", "round", "warmup"] + keys, rows)
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.4))
    panels = [("in_net_f1", "a  In-network macro-F1"), ("in_net_dice", "b  In-network Dice"), ("TK_f1", "c  TK (external) macro-F1")]
    for ax, (key, title) in zip(axes, panels):
        for m, color in (("FedAvg", GREY), ("FedProx", ORANGE), ("CBWA", BLUE)):
            pts = [(r["round"], r[key]) for r in hist[m] if key in r]
            ax.plot(*zip(*pts), "-o", ms=3, lw=1.4, color=color, label=m)
        ax.axvline(20, color="k", lw=0.6, ls="--")
        ax.set_title(title, loc="left", fontsize=9)
        ax.set_xlabel("round")
        ax.set_xlim(0, 51)
    axes[0].set_ylabel("score")
    axes[1].legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    save(fig, "fig10_phase1_curves")


def fig01_overview():
    """Editable one-slide PowerPoint of the framework diagram (from slide 9 of the Review-3 deck)."""
    from pptx import Presentation
    from pptx.util import Emu
    p = Presentation(str(ROOT / "docs/FedCB_PedBrain_Review3.pptx"))
    ids = p.slides._sldIdLst
    for i, sid in reversed(list(enumerate(list(ids)))):
        if i != 8:
            p.part.drop_rel(sid.rId)
            ids.remove(sid)
    slide = p.slides[0]
    for shape in list(slide.shapes):                      # drop slide title, date, footer, number
        if shape.is_placeholder:
            shape._element.getparent().remove(shape._element)
    for shape in slide.shapes:                            # US spelling, as in the paper
        if shape.has_text_frame:
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    run.text = re.sub(r"tumour", "tumor", run.text)
    shapes = list(slide.shapes)
    left = min(s.left for s in shapes)
    top = min(s.top for s in shapes)
    right = max(s.left + s.width for s in shapes)
    bottom = max(s.top + s.height for s in shapes)
    pad = Emu(91440)                                      # 0.1 inch
    for s in shapes:
        s.left, s.top = s.left - left + pad, s.top - top + pad
    p.slide_width, p.slide_height = right - left + 2 * pad, bottom - top + 2 * pad
    out = FIGS / "fig01_overview.pptx"
    p.save(str(out))
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(FIGS), str(out)],
                   check=True, capture_output=True)
    subprocess.run(["pdftocairo", "-svg", str(FIGS / "fig01_overview.pdf"), str(FIGS / "fig01_overview.svg")], check=True)
    subprocess.run(["pdftoppm", "-png", "-r", "300", "-singlefile", str(FIGS / "fig01_overview.pdf"),
                    str(FIGS / "fig01_overview")], check=True)


if __name__ == "__main__":
    weights_of = cbwa_function()
    fig01_overview()
    fig02_cases(weights_of)
    fig03_dataset()
    fig04_final_scores()
    fig05_dice_per_hospital()
    fig06_per_class()
    fig07_reference_models()
    fig08_weights(weights_of)
    fig09_qualitative()
    fig10_phase1_curves()
    print("wrote", sorted(p.name for p in FIGS.iterdir()))
