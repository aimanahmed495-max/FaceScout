"""Self-contained HTML review report (thumbnails embedded as base64)."""
import base64
import datetime as dt
import html

import cv2

LIMITATIONS = [
    "Facial similarity is a lead for human review, NOT proof of identity. Cosine similarity "
    "from a pretrained embedding model produces false positives and false negatives.",
    "Scores depend on pose, lighting, resolution, occlusion, image compression and the chosen "
    "threshold. The threshold here is a review trigger, not a decision rule.",
    "Face detectors can miss small, blurred or partially hidden faces (silent false negatives).",
    "The collector only reads analyst-approved hosts and cannot see content outside that scope.",
    "Embedding models can perform unevenly across demographic groups; this prototype has not "
    "been audited for that.",
    "Use only consenting participants or synthetic/fixture imagery. Not for real-world "
    "identification or surveillance of private individuals.",
]


def _thumb(path, max_side=420):
    img = cv2.imread(path)
    if img is None:
        return ""
    h, w = img.shape[:2]
    s = max_side / max(h, w)
    if s < 1:
        img = cv2.resize(img, (int(w * s), int(h * s)))
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode() if ok else ""


def build_report(db, case_id, out_path, ann_dir, threshold, case_meta=None):
    case_meta = case_meta or {}
    q = db.execute("""SELECT f.id fid, f.idx, f.similarity, f.det_score, f.decision, f.note,
                             a.filename, a.sha256, a.source_url, a.page_url, a.collected_at, a.id aid
                      FROM faces f JOIN assets a ON a.id=f.asset_id
                      ORDER BY f.similarity DESC""").fetchall()
    n_assets = db.execute("SELECT COUNT(*) c FROM assets").fetchone()["c"]
    n_dups = db.execute("SELECT COUNT(*) c FROM duplicates").fetchone()["c"]
    srcs = db.execute("SELECT * FROM sources ORDER BY id").fetchall()
    cand = [r for r in q if r["similarity"] >= threshold]

    def card(r):
        import glob
        ann = glob.glob(f"{ann_dir}/{r['aid']:03d}_*")
        thumb = _thumb(ann[0]) if ann else ""
        return f"""<div class="card {html.escape(r['decision'])}">
<img src="{thumb}" alt="annotated">
<table>
<tr><th>Face id</th><td>{r['fid']} (face #{r['idx']} in image)</td></tr>
<tr><th>Similarity</th><td><b>{r['similarity']:.3f}</b> (det score {r['det_score']:.2f})</td></tr>
<tr><th>Analyst decision</th><td><b>{html.escape(r['decision'])}</b> {html.escape(r['note'])}</td></tr>
<tr><th>Original file</th><td>{html.escape(r['filename'])}</td></tr>
<tr><th>SHA-256</th><td class="mono">{r['sha256']}</td></tr>
<tr><th>Source URL</th><td class="mono">{html.escape(r['source_url'])}</td></tr>
<tr><th>Found on page</th><td class="mono">{html.escape(r['page_url'] or '')}</td></tr>
<tr><th>Collected (UTC)</th><td>{r['collected_at']}</td></tr>
</table></div>"""

    src_rows = "".join(
        f"<tr><td class='mono'>{html.escape(s['url'])}</td><td>{s['status']}</td>"
        f"<td>{html.escape(s['detail'] or '')}</td></tr>" for s in srcs)
    doc = f"""<!doctype html><meta charset="utf-8"><title>FaceScout report {html.escape(case_id)}</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#222}}
.card{{display:flex;gap:1rem;border:1px solid #ccc;border-radius:8px;padding:.75rem;margin:.75rem 0}}
.card img{{max-width:320px;max-height:320px;object-fit:contain}}
.card.review{{border-color:#2a8a2a}} .card.rejected{{opacity:.6}}
th{{text-align:left;padding-right:.75rem;vertical-align:top}} .mono{{font-family:monospace;font-size:.8rem;word-break:break-all}}
table.src td{{padding:2px 8px;font-size:.85rem}} .warn{{background:#fff4e0;border-left:4px solid #e69500;padding:.5rem 1rem}}
</style>
<h1>FaceScout review report</h1>
<p><b>Case:</b> {html.escape(case_id)} &middot; <b>Generated:</b> {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC}
&middot; <b>Hypothesis:</b> {html.escape(case_meta.get('hypothesis',''))}</p>
<div class="warn"><b>Educational prototype.</b> Fictional exercise on fixture/consented imagery.
Similarity is not proof of identity. A human analyst makes every conclusion.</div>
<h2>Summary</h2>
<ul><li>Unique assets: <b>{n_assets}</b> &middot; exact duplicates skipped: <b>{n_dups}</b></li>
<li>Faces detected: <b>{len(q)}</b> &middot; flagged for review (similarity &ge; {threshold}): <b>{len(cand)}</b></li>
<li>Sources logged: <b>{len(srcs)}</b></li></ul>
<h2>Candidates for human review</h2>
{''.join(card(r) for r in cand) or '<p>No faces met the review threshold.</p>'}
<h2>All other detected faces</h2>
{''.join(card(r) for r in q if r['similarity'] < threshold) or '<p>None.</p>'}
<h2>Source log</h2>
<table class="src"><tr><th>URL</th><th>Status</th><th>Detail</th></tr>{src_rows}</table>
<h2>Limitations</h2><ul>{''.join(f'<li>{html.escape(x)}</li>' for x in LIMITATIONS)}</ul>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    return out_path
