"""Face detection + embeddings (InsightFace buffalo_l, CPU) and cosine similarity.

Similarity is a LEAD for human review, never proof of identity.
"""
import os
import warnings

import cv2
import numpy as np

warnings.filterwarnings("ignore", category=FutureWarning)
_app = None


def get_app():
    global _app
    if _app is None:
        from insightface.app import FaceAnalysis
        _app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
        _app.prepare(ctx_id=-1, det_size=(640, 640))
    return _app


def detect(img):
    """Return list of dicts: bbox(int x1,y1,x2,y2), det_score, embedding(512 float32, L2-normed)."""
    out = []
    for f in get_app().get(img):
        x1, y1, x2, y2 = [int(v) for v in f.bbox]
        out.append({"bbox": (x1, y1, x2, y2), "det_score": float(f.det_score),
                    "embedding": f.normed_embedding.astype(np.float32)})
    return out


def detect_path(path):
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(path)
    return detect(img)


def similarity(a, b):
    """Cosine similarity of two L2-normalised embeddings."""
    return float(np.dot(a, b))


def emb_to_blob(e):
    return np.asarray(e, dtype=np.float32).tobytes()


def blob_to_emb(b):
    return np.frombuffer(b, dtype=np.float32)


def annotate(img, faces, flagged_idx=()):
    """Draw boxes: green = flagged for review, grey = other."""
    out = img.copy()
    for i, f in enumerate(faces):
        x1, y1, x2, y2 = f["bbox"]
        color = (0, 200, 0) if i in flagged_idx else (160, 160, 160)
        cv2.rectangle(out, (x1, y1), (x2, y2), color, 3)
        label = f.get("label", str(i))
        cv2.putText(out, label, (x1, max(y1 - 8, 12)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    return out


def reference_embedding(path):
    """Embedding of the largest face in the reference photo."""
    faces = detect_path(path)
    if not faces:
        raise ValueError(f"no face found in reference image {path}")
    faces.sort(key=lambda f: (f["bbox"][2] - f["bbox"][0]) * (f["bbox"][3] - f["bbox"][1]), reverse=True)
    return faces[0]["embedding"]
