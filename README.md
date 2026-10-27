# FedCB-PedBrain

Class-Balance-aware Weighted Aggregation (CBWA) for federated learning on
pediatric posterior fossa brain tumor MRI, extending:

> Lee, E.H. et al. *An international study presenting a federated learning AI
> platform for pediatric brain tumors.* Nature Communications 15, 7615 (2024).
> https://doi.org/10.1038/s41467-024-51172-5

## What this is

The base paper trains a federated model across 19 hospitals to classify and
segment pediatric brain tumors, and reports that FedProx — the one technique
they tried for handling class imbalance across sites — did not improve
results. This project implements and evaluates an alternative: **CBWA**,
which combines (1) a class-balanced local training loss at each client with
(2) a server-side aggregation rule that reweights clients by a dampened
sample-count term *and* their macro-F1 on a held-out set, rather than by
sample count alone.

## Main result – pretrained I3D, 200 rounds (Phase 2)

Base paper's protocol: I3D encoder pretrained on ImageNet + Kinetics (287/287 weights loaded, all 37.9 M
parameters fine-tuned), 50 warm-up rounds on ST+SE then 150 rounds with all 16 in-network sites, Kaggle T4×2.
Both arms use the same class-balanced local loss, so **only the aggregation rule differs**.

| Metric | FedAvg (+ class-balanced loss) | CBWA | Change |
|---|---|---|---|
| In-network macro-F1 | 0.4408 | 0.5453 | +23.7% |
| In-network Dice | 0.6608 | 0.7690 | +16.4% |
| AU (external) F1 | 0.8837 | 0.8837 | tie |
| TK (external) F1 | 0.4278 | 0.4520 | +5.7% |

Single run per method. Comparison with the reviewed literature: [`results/RESULTS_pretrained200.md`](results/RESULTS_pretrained200.md).

**External segmentation (Dice, final weights):** AU 0.699 → 0.801, TK 0.623 → 0.759 (FedAvg → CBWA).

**Paired significance tests on the same patients** ([`src/significance_tests.py`](src/significance_tests.py)):
CBWA's Dice is higher at all 16 in-network hospitals (Wilcoxon p < 0.001), for 206/215 in-network and 34/36
external patients. The classification gain is **not** significant across hospitals (F1 higher at 7/16, p = 0.53;
132 vs 134 of 215 patients correct). Full numbers: [`results/SIGNIFICANCE_and_DATASET.md`](results/SIGNIFICANCE_and_DATASET.md).

**Like-for-like test against the base paper's own released models** ([`src/authors_models_eval.py`](src/authors_models_eval.py)),
same patients and evaluation code:

| Model | AU F1 | AU Dice | TK F1 | TK Dice |
|---|---|---|---|---|
| CBWA (ours) | 0.884 | 0.801 | 0.452 | 0.759 |
| Base paper, released FL model | 0.884 | 0.811 | 0.548 | 0.735 |
| Base paper, released centralised model | 1.000 | 0.937 | 1.000 | 0.936 |

CBWA's external segmentation is statistically indistinguishable from the base paper's federated model
(AU p = 0.10, TK p = 0.30). Whether AU/TK were excluded from the centralised model's training cannot be verified.

**FedProx under the full protocol** (as published: plain cross-entropy, μ = 0.01; `FEDCB_ONLY=FedProx_pretrained200`),
final round 200:

| Metric | FedAvg (+ CB loss) | FedProx | CBWA |
|---|---|---|---|
| In-network macro-F1 | 0.441 | **0.646** | 0.545 |
| In-network Dice | 0.661 | 0.717 | **0.769** |
| AU F1 / Dice | 0.884 / 0.699 | **0.933** / 0.762 | 0.884 / **0.801** |
| TK F1 / Dice | 0.428 / 0.623 | **0.731** / 0.702 | 0.452 / **0.759** |

FedProx classifies tumour types best on all three splits; CBWA segments best on all three. FedProx also uses a
different local loss, so this comparison does not isolate the aggregation rule.

## Documents

[`docs/`](docs) holds the Review-3 report, presentation and the 12-page IEEE-format journal paper (`CBWA_IEEE_Journal_Paper.pdf`, LaTeX source in [`docs/paper/`](docs/paper)). `FedCB_PedBrain_Explained.pdf` is a plain-language guide to the report and slides (source in [`docs/explainer/`](docs/explainer); rebuild with `node docs/explainer/build.js`).

## Preliminary results – from-scratch model, 50 rounds (Phase 1)

Trained on the actual FLPedBrain-processed release (18 sites, 16 in-network +
2 external hold-out: AU, TK — TU was not available in the public release).
50 rounds (20 warm-up on ST+SE, 30 full) per method, on Kaggle T4×2.

| Method  | In-net F1 | In-net Dice | AU F1 | TK F1 |
|---------|-----------|-------------|-------|-------|
| FedAvg  | 0.2135    | 0.4743      | 0.1538| 0.0955|
| FedProx | 0.3437    | 0.5695      | 0.0000| 0.1765|
| CBWA    | 0.3283    | 0.4794      | 0.0000| 0.1842|

**Both FedProx and CBWA clearly outperform plain FedAvg** on in-network
validation and on TK (the more diverse external site — 4 classes present).
CBWA edges out FedProx on TK specifically.

**AU is a genuine anomaly, not a clean win for anyone.** AU contains only
DIPG cases. Both FedProx and CBWA fail to correctly classify any of them
(argmax lands on MB instead), while FedAvg gets 2/24 right. A follow-up
probability-level diagnostic (`scripts/diagnose_external_site.py`) found
FedProx suppresses the true class's probability mass far more than CBWA does
(mean P(DIPG) = 0.116 for FedProx vs 0.219 for CBWA vs 0.247 for FedAvg) —
see [`results/RESULTS.md`](results/RESULTS.md) for the full analysis and the
mechanistic hypothesis this suggests.

**This is one run per method.** The proposal's own protocol calls for paired
significance testing across multiple runs; that has not been done here yet.
Read the numbers above as a first real-data signal, not a final claim.

## Known deviations from the base paper's protocol

(The 50-round and slimmed-decoder points below apply to Phase 1; Phase 2 uses the base paper's
pretrained encoder and full 200-round protocol.)

Disclosed explicitly rather than buried, since they affect how comparable
these numbers are to the paper's own Tables 3/4:

- **50 rounds (20 warm-up + 30 full), not 200.** Chosen to fit available free
  GPU quota. Matches the scale of this proposal's own synthetic
  proof-of-concept (40 rounds).
- **No data augmentation.** CPU-bound 3D augmentation was the primary
  throughput bottleneck; removed equally for all three methods, so the
  FedAvg/FedProx/CBWA comparison stays fair even though absolute numbers
  won't match the paper's.
- **Slimmed decoder** (~47M params vs the paper's ~101M) to fit a 15GB T4.
  Same architecture shape, narrower channel widths throughout.
- **Batch size 1**, gradient checkpointing, fp16 autocast — required to fit
  3D 64×256×256 volumes in memory alongside the above.
- **NormalControl class is absent** — the public release doesn't include the
  paper's normal-control cohort, so this is effectively a 4-class problem
  (EP, DIPG, MB, PA) despite the 5-way output head.
- **Only 2 of 3 external hold-out sites** (AU, TK) — TU was not in the public
  HuggingFace release and would need to be requested from the paper's
  authors directly.

## Repo structure

```
src/
  data/         preprocessing pipeline — schema discovery, volume extraction,
                patient-level splits, class weights (see src/data/*.py)
  fl_core/      the actual contribution — aggregation.py (FedAvg/FedProx/CBWA)
                and losses.py (class-balanced loss + masked Dice)
  train.py      Phase 1 training script (from-scratch model), tested end-to-end on Kaggle T4×2
  train_pretrained_baselines.py  Phase 2: pretrained I3D, CBWA + published baselines
                (FedAvg, FedProx, FedSat, FedIIC, centralised, CIIL, IIL), checkpoint/resume
  demo_inference.py  live demo: predictions + segmentation overlays + CBWA vs FedAvg weights
tests/
  test_cbwa.py                  unit tests for the CBWA weighting rule
  make_mock_federation.py       tiny fake federation for CPU smoke tests of the scripts
scripts/
  00_probe_one_file.py         inspect dataset schema from one small file
  preprocess.py                 build canonical per-site volumes + labels
  build_federation_real.py      patient-level train/val split + class weights
  diagnose_external_site.py     per-class probability diagnostic (used for AU)
results/
  RESULTS.md    full write-up of the run above, including the AU diagnostic
docs/
  HANDOFF.md    for anyone picking this up — what's done, what's next
```

## Running it

Tested and working on Kaggle (GPU T4×2, internet on). Colab free tier's
~40 min compute-unit limit is not sufficient for a full run — see
`docs/HANDOFF.md` for the reasoning and Kaggle-specific setup steps.

1. `scripts/00_probe_one_file.py` — confirm the dataset schema before a full
   9.5GB download
2. `scripts/preprocess.py` + `scripts/build_federation_real.py` — build
   `processed/` and `processed/federation.json`
3. `src/train.py` — runs all three experiments (FedAvg → FedProx → CBWA),
   checkpoints to disk every 5 rounds, auto-resumes and auto-skips completed
   experiments on restart

Dataset: [`edhlee/FLPedBrain-processed`](https://huggingface.co/datasets/edhlee/FLPedBrain-processed)
(gated, requires HuggingFace approval). Base repo:
[`edhlee/FLPedBrain`](https://github.com/edhlee/FLPedBrain).

## License

MIT — see `LICENSE`. Note this project depends on the FLPedBrain dataset,
which is separately gated by HuggingFace/the original authors, and on the
`edhlee/FLPedBrain` repository for the base model architecture.

## Team

Tiya Agarwal (23BCE0033), Abhishek Goyal (23BCT0125), Varsha (23BDS0221) – guide: Dr. Sangeetha S, SCOPE, VIT.

Note: `train_pretrained_baselines.py` and `demo_inference.py` import `PedBrainNetPretrained` from
`model_pretrained.py`, which currently lives only in the Kaggle notebook's `FLPedBrain/FLPedBrain-PyTorch/src/`.
Copy it into `src/` to make the repository self-contained.
