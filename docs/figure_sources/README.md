# Figure source files – CBWA journal paper

Every figure of the paper (Figs. 1–10), with the exact values it plots.

```
python docs/figure_sources/build_figures.py      # from the repository root
```

| Figure | Data (`data/`) | Figure files (`figures/`) | How it is made |
|---|---|---|---|
| 1 Framework overview | – | `fig01_overview.pptx` (editable), `.pdf`, `.svg`, `.png` | Slide 9 of the Review-3 deck, cropped to the diagram; “tumour” → “tumor” |
| 2 Case-wise weights | `fig02a_case_weights.csv`, `fig02b_momentum.csv` | `fig02_cases.*` | CBWA rule from `src/train_pretrained_baselines.py` run on the four-hospital example |
| 3 Federation composition | `fig03_dataset.csv` | `fig03_dataset.*` | Patients per hospital and tumor type |
| 4 Final scores | `fig04_final_scores.csv` | `fig04_final_scores.*` | Round-200 results (Table VII) |
| 5 Dice per hospital | `fig05_dice_per_hospital.csv` | `fig05_dice_per_hospital.*` | Per-hospital results (Table IX) |
| 6 Per-class F1 | `fig06_per_class.csv` | `fig06_per_class.*` | Table X |
| 7 Reference models | `fig07_reference_models.csv` | `fig07_reference_models.*` | Table XI (without FedProx, as published) |
| 8 Hospital weights | `fig08_weights.csv` | `fig08_weights.*` | CBWA rule on the final model's per-hospital validation F1 |
| 9 Qualitative results | `fig09_qualitative.csv` | `fig09_qualitative.*` | Demonstration output relabelled (Patient 1/2, ✓/✗, “tumor”) |
| 10 Phase 1 curves | `fig10_phase1_per_round.csv` | `fig10_phase1_curves.*` | Logged per-round scores, `results/kaggle_output/all_results.json` |

PDF and SVG are vector files with editable text; PNG is 300 dpi.

**Fig. 9** reuses the demonstration's original image panels (about 124 px each) with new labels.
A full-resolution version with the same labels, plus the axial slice number of each patient, is
produced by `src/demo_inference.py` (section 4b) on Kaggle, where the gated data and trained models are.
