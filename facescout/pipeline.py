"""Analysis stage: detect faces in collected assets, score against the reference, annotate."""
import os

import cv2

from . import faces as F


def analyze(db, reference_path, out_dir, threshold=0.35, log=print):
    """Detect faces in every asset that has none recorded yet; score vs. reference.

    Faces with similarity >= threshold are flagged (decision stays 'unresolved' until an
    analyst sets it). Annotated copies go to out_dir/annotated.
    """
    ref = F.reference_embedding(reference_path)
    ann_dir = os.path.join(out_dir, "annotated")
    os.makedirs(ann_dir, exist_ok=True)
    stats = {"assets": 0, "faces": 0, "flagged": 0, "no_face_assets": 0}
    rows = db.execute("SELECT id, path, filename FROM assets ORDER BY id").fetchall()
    for a in rows:
        stats["assets"] += 1
        existing = db.execute("SELECT COUNT(*) c FROM faces WHERE asset_id=?", (a["id"],)).fetchone()["c"]
        img = cv2.imread(a["path"])
        if img is None:
            continue
        found = F.detect(img) if not existing else []
        if not existing and not found:
            stats["no_face_assets"] += 1
        flagged = set()
        for i, f in enumerate(found):
            sim = F.similarity(ref, f["embedding"])
            f["label"] = f"{i}:{sim:.2f}"
            if sim >= threshold:
                flagged.add(i)
            x1, y1, x2, y2 = f["bbox"]
            db.execute(
                "INSERT OR IGNORE INTO faces(asset_id,idx,x1,y1,x2,y2,det_score,embedding,similarity) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (a["id"], i, x1, y1, x2, y2, f["det_score"], F.emb_to_blob(f["embedding"]), sim))
            stats["faces"] += 1
        if found:
            cv2.imwrite(os.path.join(ann_dir, f"{a['id']:03d}_{a['filename']}.jpg"),
                        F.annotate(img, found, flagged))
        stats["flagged"] += len(flagged)
        log(f"[analyze] {a['filename']}: {len(found)} face(s), {len(flagged)} flagged")
    db.commit()
    return stats
