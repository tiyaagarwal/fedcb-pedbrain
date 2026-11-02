# Journal paper source

LaTeX (IEEEtran journal, A4) source of `docs/CBWA_IEEE_Journal_Paper.pdf` (12 pages).

```
python docs/paper/figures/make_figures.py   # regenerates fig_dataset, fig_phase1_curves, fig_per_class
cd docs/paper && latexmk -pdf main.tex && cp main.pdf ../CBWA_IEEE_Journal_Paper.pdf
```

An editable Word version in IEEE two-column layout, `docs/CBWA_IEEE_Journal_Paper.docx`, is generated from the same
source (after the LaTeX build, which provides the numbering): `python docs/paper/to_docx.py` (needs pandoc).

Table VII includes the final 200-round FedProx results (in-network F1 0.646 / Dice 0.717, AU 0.933 / 0.762, TK 0.731 / 0.702), as saved in `results/fedprox_pretrained200_final.json`.
