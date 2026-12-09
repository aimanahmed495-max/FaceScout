"""Small threshold analysis: how do same-face vs different-face similarity scores behave?

Positives: each face crop vs augmented copies of itself (flip, downscale, heavy JPEG, darker,
blur, small rotation). Negatives: crops of different faces. This is a SMALL fixture-based
sanity check, not a benchmark. It exists to justify the review threshold and to show false
positives / false negatives honestly.
"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from facescout import faces as F  # noqa: E402
from fixtures.make_fixtures import _crop  # noqa: E402


def augment(img):
    h, w = img.shape[:2]
    rot = cv2.warpAffine(img, cv2.getRotationMatrix2D((w / 2, h / 2), 15, 1.0), (w, h))
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 25])
    jpeg = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    return {
        "flip": cv2.flip(img, 1),
        "downscale_0.5": cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA),
        "jpeg_q25": jpeg,
        "darker": np.clip(img.astype(np.int16) - 60, 0, 255).astype(np.uint8),
        "blur": cv2.GaussianBlur(img, (9, 9), 0),
        "rotate_15": rot,
    }


def main(out_dir="output"):
    from insightface.data import get_image
    group = get_image("t1")
    base = sorted(F.detect(group), key=lambda f: f["bbox"][0])
    crops = [_crop(group, f["bbox"]) for f in base]
    ref_embs = []
    for c in crops:
        d = F.detect(c)
        d.sort(key=lambda f: (f["bbox"][2] - f["bbox"][0]) * (f["bbox"][3] - f["bbox"][1]), reverse=True)
        ref_embs.append(d[0]["embedding"] if d else None)

    pos, neg, missed = [], [], 0
    total_aug = 0
    for i, c in enumerate(crops):
        if ref_embs[i] is None:
            continue
        for name, a in augment(c).items():
            total_aug += 1
            d = F.detect(a)
            if not d:
                missed += 1
                continue
            d.sort(key=lambda f: (f["bbox"][2] - f["bbox"][0]) * (f["bbox"][3] - f["bbox"][1]), reverse=True)
            pos.append(F.similarity(ref_embs[i], d[0]["embedding"]))
        for j in range(len(crops)):
            if j != i and ref_embs[j] is not None:
                neg.append(F.similarity(ref_embs[i], ref_embs[j]))

    pos, neg = np.array(pos), np.array(neg)
    rows = []
    for t in (0.20, 0.25, 0.30, 0.35, 0.40, 0.50):
        tp = int((pos >= t).sum())
        fn = int((pos < t).sum()) + missed
        fp = int((neg >= t).sum())
        tn = int((neg < t).sum())
        rows.append({"threshold": t, "true_pos": tp, "false_neg": fn, "false_pos": fp, "true_neg": tn,
                     "recall": round(tp / max(tp + fn, 1), 3),
                     "false_pos_rate": round(fp / max(fp + tn, 1), 3)})
    result = {
        "faces_used": len([e for e in ref_embs if e is not None]),
        "positive_pairs_scored": len(pos), "augmentations_with_no_detection": missed,
        "negative_pairs": len(neg),
        "pos_similarity": {"min": float(pos.min()), "mean": float(pos.mean()), "max": float(pos.max())},
        "neg_similarity": {"min": float(neg.min()), "mean": float(neg.mean()), "max": float(neg.max())},
        "thresholds": rows,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "evaluation.json"), "w") as f:
        json.dump(result, f, indent=2)
    md = ["| threshold | TP | FN | FP | TN | recall | false-positive rate |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['threshold']:.2f} | {r['true_pos']} | {r['false_neg']} | {r['false_pos']} | {r['true_neg']} | "
           f"{r['recall']} | {r['false_pos_rate']} |" for r in rows]
    with open(os.path.join(out_dir, "evaluation.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "thresholds"}, indent=2))
    print("\n".join(md))


if __name__ == "__main__":
    main()
