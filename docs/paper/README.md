# Journal paper source

LaTeX (IEEEtran journal, A4) source of `docs/CBWA_IEEE_Journal_Paper.pdf` (12 pages).

```
python docs/paper/figures/make_figures.py   # regenerates fig_dataset, fig_phase1_curves, fig_per_class
cd docs/paper && latexmk -pdf main.tex && cp main.pdf ../CBWA_IEEE_Journal_Paper.pdf
```

The FedProx column of Table VII reads *running* while the 200-round FedProx run continues on Kaggle;
replace `\pending` in `main.tex` with its final numbers when `FedProx_pretrained200_results.json` is ready.
