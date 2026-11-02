# Results

Single run per method, real FLPedBrain-processed data, 50 rounds
(20 warm-up on ST+SE, 30 full across all 16 in-network sites), Kaggle T4×2.

## Headline table

| Method  | In-net F1 | In-net Dice | AU F1  | AU Worst | TK F1  | TK Worst |
|---------|-----------|-------------|--------|----------|--------|----------|
| FedAvg  | 0.2135    | 0.4743      | 0.1538 | 0.1538   | 0.0955 | 0.0000   |
| FedProx | 0.3437    | 0.5695      | 0.0000 | 0.0000   | 0.1765 | 0.0000   |
| CBWA    | 0.3283    | 0.4794      | 0.0000 | 0.0000   | 0.1842 | 0.0000   |

**TK Worst-class F1 = 0.0000 for all three methods is an artifact, not a
finding.** TK has exactly 1 DIPG patient in this split. A single-sample
class's F1 is close to a coin flip and cannot meaningfully separate methods;
it landed on the wrong side of that flip for every method in every recorded
round. Don't read anything into this column as reported here.

## What the headline numbers say

Both FedProx and CBWA clearly and substantially beat plain FedAvg on
in-network validation (F1 +61% and +54% respectively) and on Dice. This
reproduces the base paper's own finding that plain FedAvg struggles under
real class imbalance — three of the sixteen in-network sites (BO, DU, KC)
hold only Medulloblastoma cases, with nothing else.

On TK — the harder, genuinely multi-class external site (4 of 5 classes
present) — CBWA edges out FedProx (0.1842 vs 0.1765) and both clearly beat
FedAvg. This is the comparison closest to the proposal's actual thesis.

## The AU anomaly: what actually happened

AU contains only DIPG patients (24 of them). Both FedProx and CBWA scored
exactly 0.0000 there — worse than FedAvg's 0.1538. Taken at face value this
looks like a full reversal of the story above. It isn't, once you look past
the argmax.

`scripts/diagnose_external_site.py` loads each method's saved weights and
records, for every AU patient, the model's full probability distribution
across all 5 classes — not just which class won.

| Method  | Argmax winner            | Mean P(DIPG), the true class |
|---------|---------------------------|-------------------------------|
| FedAvg  | Mixed: MB 13, PA 9, DIPG 2| 0.247                          |
| FedProx | MB 23, PA 1, DIPG 0        | **0.116**                      |
| CBWA    | MB 23, PA 1, DIPG 0        | **0.219**                      |

Both FedProx and CBWA lose the argmax race to MB on AU — neither "wins" this
site on the reported metric. But CBWA retains nearly twice the probability
mass on the true class that FedProx does, and comes close to matching
FedAvg's untouched baseline (0.219 vs 0.247), while FedProx crushes it well
below baseline (0.116).

### A hypothesis, stated as a hypothesis

DIPG is concentrated at a few in-network sites: ST, CG and SE hold 149 of the
217 in-network DIPG cases (10 of the 16 sites hold any). FedProx's
proximal penalty pulls every client's local update back toward the current
global average each round — a mechanism that, by construction, damps
whatever is distinctive about a minority-holding site's update, which is
exactly the DIPG signal. CBWA's local loss explicitly up-weights DIPG
*before* that homogenizing pressure is applied server-side, so more of the
signal likely survives aggregation even when it isn't enough to flip the
final argmax on this particular external site.

This reading is consistent with — and offers a mechanistic explanation for —
the base paper's own observation that FedProx did not help under their class
imbalance. It is a hypothesis, not a proven mechanism; confirming it would
need either a gradient-level analysis of the proximal term's effect on
minority-class parameters, or an ablation removing CBWA's local-loss
reweighting while keeping its aggregation rule (isolating which of the two
components is doing the work here).

## Honest caveats

- **One run per method.** No paired significance testing has been done. The
  proposal's own protocol calls for it (matching the base paper's Table 3
  approach); that remains open work.
- **50 rounds, not 200.** Chosen for GPU-quota reasons. CBWA's Dice was still
  visibly climbing at round 50 (0.22 → 0.48 → 0.44 across the last several
  eval points, noisy but trending up) — more rounds might change the
  in-network Dice comparison specifically.
- **No augmentation, slimmed decoder, batch size 1.** Applied identically
  across all three methods, so the *relative* comparison should hold, but
  absolute numbers are not comparable to the base paper's Tables 3/4.
- **TU is missing entirely** from the public release; the external
  evaluation here covers 2 of the paper's 3 designated hold-out sites.
- **KC's validation set is 1 patient.** Any per-site metric involving KC
  alone should be read as noise, not signal.

## Suggested next steps

1. Run each method 2-3 more times (different seeds) to get real variance
   estimates and enable the paired t-test the proposal promises.
2. Ablate CBWA's two components separately against AU specifically: does the
   local-loss reweighting alone recover the DIPG probability mass, or does
   the aggregation weighting matter too?
3. If GPU budget allows, a longer run (closer to 200 rounds) to see whether
   CBWA's still-climbing in-network Dice trend continues to close or exceed
   FedProx's lead.
4. Request TU and the NormalControl cohort from the paper's authors to
   complete the external evaluation protocol as originally designed.
