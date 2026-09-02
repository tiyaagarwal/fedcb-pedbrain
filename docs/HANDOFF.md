# Handoff

For anyone picking this project up. Read this before the code.

## The short version

We implemented and ran a class-imbalance-aware federated aggregation method
(CBWA) against FedAvg and FedProx baselines on the real FLPedBrain-processed
dataset. It clearly beats FedAvg. Against FedProx it's roughly tied on the
in-network metric and slightly ahead on the harder external site (TK), with
one genuine anomaly at the other external site (AU) that turned out to have
a coherent, defensible explanation once we looked past the top-line number
— see `results/RESULTS.md`.

This is real, working, tested code and real experimental results — not a
synthetic proof-of-concept. It ran end-to-end on Kaggle's free T4×2 tier.

## What took the most time (so you don't repeat it)

**The dataset schema was undocumented and had to be reverse-engineered.**
Site files are `.npy`, not pickles, named `{SITE}_data_uint8_train.npy`, and
contain a dict with keys `xs_uint8`, `ys_uint8`, `label_classes`,
`label_classes_plane`. Volumes are `(N, 256, 256, 64)` — **depth is the last
axis**, not the first; the training code transposes this. `label_classes`
uses raw integer codes with no documented mapping; we recovered
`{1: EP, 2: DIPG, 3: MB, 4: PA}` by matching per-class patient counts against
the paper's published cohort totals (all four ratios landed within
0.73–0.75 of the paper's totals, and independently matched the paper's own
consistent table ordering — see the label-mapping discussion if you need to
re-derive this for a different data release).

**Model memory required real surgery.** The paper's ~101M-parameter model
with `ConvTranspose3d` decoder OOMs on a free T4 at any usable batch size,
and separately produces off-by-one depth mismatches at 64-frame input
(`ConvTranspose3d` output size is input-parity-dependent). Fixed by:
switching the decoder to `F.interpolate` + conv (exact target size, no
mismatch), halving channel widths throughout (~47M params), gradient
checkpointing on the encoder, fp16 autocast, and batch size 1.

**Free-tier compute is the real bottleneck, not the code.** Colab's free
compute-unit allowance runs out in well under an hour at this model's cost.
Kaggle gives 30 GPU-hours/week with 9-hour sessions and — critically —
**interactive sessions have a 1-hour idle timeout that deletes
`/kaggle/working`**. Two things make this survivable: `src/train.py`
checkpoints every 5 rounds and auto-resumes, and it auto-skips any
experiment whose `_results.json` already exists (without this, a session
restart after one experiment finished would silently redo it from scratch —
this bug cost about an hour before we caught it).

**"Save & Run All" (Kaggle's true background/detached mode) does not work
out of the box** — it starts from a completely fresh container with none of
the manually-downloaded data, and will fail immediately unless every setup
step (login, download, preprocess) is also captured as notebook cells that
re-run top to bottom. We did not get to fixing this; the working run was
done in an interactive session kept alive with `caffeinate` (Mac) / disabled
sleep (Windows) rather than true background execution. **Fixing this properly
is probably the single highest-value next step** if you want overnight runs
without babysitting a laptop.

## Reproducing this

1. Get HuggingFace access to `edhlee/FLPedBrain-processed` (gated, needs
   manual approval from the authors — can take a few days, request it first)
2. On Kaggle: GPU T4×2, internet on, phone-verified account
3. `scripts/00_probe_one_file.py` first — downloads one 17MB file to confirm
   the schema before committing to the full 9.5GB pull
4. `scripts/preprocess.py` then `scripts/build_federation_real.py` — builds
   `processed/{site}/{volumes,masks,meta}.{npy,npy,json}` and
   `processed/federation.json` (per-site train/val splits + class weights)
5. `src/train.py` — edit the four path constants at the top if not running
   from `/kaggle/working/`, otherwise runs as-is

## What's genuinely still open

- Statistical replication (multiple seeds, paired significance testing —
  see `results/RESULTS.md` for exactly what's needed)
- The AU-anomaly hypothesis is plausible but unconfirmed — see the ablation
  suggested in `results/RESULTS.md`
- TU (third external hold-out site) and the NormalControl cohort require a
  direct request to the paper's authors; not in the public HF release
- Commit/background-mode Kaggle execution (see above)
- The paper write-up itself
- Patent track is separate and contingent on further validation — needs an
  actual patent attorney, not something code produces
