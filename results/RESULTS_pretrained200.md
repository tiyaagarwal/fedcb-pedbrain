# Results – pretrained I3D, 200 rounds (Phase 2)

Single run per method, real FLPedBrain-processed data (16 in-network hospitals, external AU and TK),
I3D encoder pretrained on ImageNet + Kinetics with all 37.9 M parameters fine-tuned, 50 warm-up rounds
(ST, SE) + 150 rounds with all 16 sites, Kaggle T4×2. Both arms use the same class-balanced local loss
(effective-number class weights, Cui et al. 2019), so the comparison isolates the aggregation rule.

## Headline table (round 200)

| Metric | FedAvg (+ class-balanced loss) | CBWA | Change |
|---|---|---|---|
| In-network macro-F1 | 0.4408 | 0.5453 | +0.1045 (+23.7%) |
| In-network Dice | 0.6608 | 0.7690 | +0.1082 (+16.4%) |
| AU (external) F1 | 0.8837 | 0.8837 | tie |
| AU worst-class F1 | 0.8837 | 0.8837 | tie |
| TK (external) F1 | 0.4278 | 0.4520 | +0.0242 (+5.7%) |
| TK worst-class F1 | 0.0000 | 0.0000 | – (TK's rarest class has 1 patient) |

CBWA at round 180 (last log with external Dice): in-network F1 0.5429, Dice 0.7682; AU Dice 0.8066; TK Dice 0.7605.

## Comparison with the reviewed literature (reported results, each paper's own setting)

| Paper | Data / task | Reported result | Gain over FedAvg-type baseline |
|---|---|---|---|
| McMahan 2017 (FedAvg) | MNIST, CIFAR-10, Shakespeare | 2.8×–95.3× fewer rounds than FedSGD (non-IID) | – (the baseline) |
| Li 2020 (FedProx) | MNIST, FEMNIST, Shakespeare, Sent140 | +22% absolute accuracy (highly heterogeneous) | +22 points; none on pediatric data (Lee 2024) |
| Lee 2024 (base paper) | FLPedBrain, 19 hospitals, cls + seg | FL F1 0.856 vs centralised 0.877; external Dice 0.818–0.860 | – (FedAvg) |
| Cui 2019 (CB loss) | Long-tailed CIFAR-10 (imbalance 100) | Top-1 error 29.64% → 25.43% | −14% relative error |
| Chowdhury 2024 (FedSat) | CIFAR-10 / CIFAR-100 label skew | CIFAR-10 accuracy 84.02% → 90.70% | +8.0% relative |
| Wu 2023 (FedIIC) | ISIC 2019, ICH, Real (medical) | F1 54.3 → 78.1; 77.4 → 84.7; 44.5 → 51.6 | +9.5% to +43.7% relative F1 |
| Sheller 2020 | BraTS, 10 institutions, segmentation | FL Dice 0.857 vs centralised 0.862 | FL = 99.4% of centralised |
| **CBWA (ours)** | FLPedBrain, 16 + 2 hospitals, cls + seg | F1 0.441 → 0.545; Dice 0.661 → 0.769 | **+23.7% F1, +16.4% Dice** |

These are not head-to-head numbers: every paper uses its own dataset and metric. The closest like-for-like
comparison is external segmentation against the base paper on the same two hospitals: CBWA (round 180)
Dice 0.807 on AU and 0.761 on TK vs 0.845 and 0.818 for the base paper's federated model – close, but
not better, and trained on 16 rather than 19 hospitals without the normal-control cohort.

Head-to-head runs of FedAvg (plain CE), FedProx, FedSat, FedIIC and Sheller et al.'s centralised / CIIL /
IIL baselines on FLPedBrain are implemented in `src/train_pretrained_baselines.py` and queued.
