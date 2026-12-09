# Architecture

```
 CASE HYPOTHESIS + ANALYST DORKS
              |
     APPROVED SEED URLS + HOST ALLOWLIST
              |
   collect.py  crawl (depth<=2), robots.txt check, rate limit, log every fetch -> sources
              |
   image links -> download -> decode check -> SHA-256 (hashing.py)
              |                    \
          new asset                 duplicate -> duplicates table
        (assets: url, page, filename, sha256, timestamp)
              |
   faces.py / pipeline.py   InsightFace buffalo_l (CPU): bbox, det score, 512-d embedding
              |
   cosine similarity vs. reference embedding; flag >= threshold (default 0.35)
              |
   SQLite (faces: similarity, decision, note)  <-- analyst: review / rejected / unresolved
              |
   report.py   self-contained HTML: previews, provenance, decisions, source log, limitations
```

## Design decisions
- **Scope control first.** Only allowlisted hosts are fetched; anything else is logged as
  `blocked_host` and never downloaded. robots.txt is honored; fetches are rate limited.
- **Provenance on every record.** Source URL, the page it was found on, original filename,
  SHA-256 and UTC collection time are stored for each retained asset.
- **Dedupe by content hash.** Identical bytes from different URLs yield one asset; the extra URLs
  are kept in `duplicates` so nothing is silently lost.
- **Similarity is a review trigger.** Nothing is "identified". The default status of every face is
  `unresolved` until a person decides.
- **SQLite only.** The assignment allows skipping EyeOfWeb (Option 1); the Python module (Option 2)
  keeps one portable store with the required evidence fields.

## Database tables
`sources` (every fetch + outcome), `assets` (unique images + provenance), `duplicates`,
`faces` (bbox, score, embedding, similarity, decision, note).

## Acceptance tests (tests/test_acceptance.py) — all passing
| # | Test | Result |
|---|---|---|
| 1 | Source inventory: 10 seeds, successes and failures logged | pass |
| 2 | Directory discovery: finds photos not listed in the seed search result | pass |
| 3 | Deduplication: one asset per SHA-256 | pass |
| 4 | Group photo: multiple faces detected | pass |
| 5 | Provenance: URL, filename, SHA-256, timestamp on every asset | pass |
| 6 | Human review: review / rejected / unresolved recorded; invalid value rejected | pass |
| 7 | Report: preview, source reference, limitations | pass |
| 8 | Offline repeatability: second run yields the same hashes | pass |
| 9 | Scope: out-of-scope host never downloaded | pass |
| 10 | Staged target variant flagged; a different face is not | pass |

## EyeOfWeb (Option 1) decision
Not integrated. Its documented stack (crawler, PostgreSQL, Milvus) is heavy relative to the
timeline and its crawler must be kept off for this assignment. Option 2 was built instead.
That is a "no-go" on EyeOfWeb based on its documented requirements; it was not deployed or tested.
