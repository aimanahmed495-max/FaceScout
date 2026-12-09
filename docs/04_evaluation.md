# Threshold sanity check (eval/evaluate.py)

**Setup.** Six face crops from a development sample photo. Positives: each crop vs. six
augmented copies of itself (mirror, 0.5x downscale, JPEG quality 25, darker, blur, 15-degree
rotation) = 36 pairs. Negatives: each crop vs. the other five faces = 30 pairs.

| threshold | TP | FN | FP | TN | recall | false-positive rate |
|---|---|---|---|---|---|---|
| 0.20 | 36 | 0 | 2 | 28 | 1.0 | 0.067 |
| 0.25 | 36 | 0 | 0 | 30 | 1.0 | 0.0 |
| 0.30 | 36 | 0 | 0 | 30 | 1.0 | 0.0 |
| 0.35 | 36 | 0 | 0 | 30 | 1.0 | 0.0 |
| 0.40 | 36 | 0 | 0 | 30 | 1.0 | 0.0 |
| 0.50 | 36 | 0 | 0 | 30 | 1.0 | 0.0 |

Same-face similarity ranged 0.88–0.99 (mean 0.96); different-face similarity ranged −0.07–0.21
(mean 0.03). Default review threshold: **0.35**, chosen to sit well above the highest
different-face score observed (0.21) while leaving margin below the lowest same-face score.

## Why this is optimistic (read before trusting the numbers)
- Positives are augmentations of the *same photo*, which is much easier than matching a person
  across different photos, poses, ages and lighting. Real cross-photo recall will be lower and
  real false-positive rates higher.
- Only six identities and 66 pairs: this is a sanity check, not a benchmark, and gives no
  confidence interval for real-world use.
- No demographic breakdown was possible; embedding models can perform unevenly across groups.
- Detection failures (silent false negatives) were not observed here but happen on small,
  blurred or occluded faces.

**Next step for a stronger evaluation:** a labelled set of consenting volunteers photographed
across sessions, with scores reported per pair type and a ROC curve.
