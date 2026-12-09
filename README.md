# FaceScout — investigator-directed OSINT image discovery & review (educational prototype)

Final project, Python for OSINT. Track: Face Recognition (investigator-directed).
Scenario: fictional "missing professor" case FS-2026-001. The analyst writes the hypothesis and
search dorks and approves the sources; FaceScout automates the repetitive work (enumerate, download,
hash, dedupe, detect faces, score against a reference, report) and leaves every conclusion to a human.

## Pipeline

```
case hypothesis + analyst dorks -> approved seed URLs (allowlist)
  -> crawl directory pages, enumerate image links      (facescout/collect.py)
  -> download, SHA-256, dedupe, provenance log          (collect.py, hashing.py, SQLite)
  -> InsightFace buffalo_l: detect faces + 512-d embedding  (faces.py, pipeline.py)
  -> cosine similarity vs. staged reference; flag >= threshold (review trigger, not a verdict)
  -> analyst marks each face review / rejected / unresolved   (cli.py decide)
  -> self-contained HTML report with sources + limitations    (report.py)
```

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
```
First run downloads the InsightFace `buffalo_l` model (~280 MB) from GitHub.

## Run it

```bash
# 1. put CONSENTED or SYNTHETIC images on a local test site (see docs/03) and a reference photo
python -m http.server 8765 --directory <your_site_dir> &     # approved host: localhost:8765
export NO_PROXY=localhost,127.0.0.1

# 2. edit fixtures/seeds.txt (one approved URL per line), then:
python -m facescout.cli run --case FS-2026-001 --seeds fixtures/seeds.txt \
    --allow localhost:8765 --reference <reference.jpg> --out output \
    --hypothesis "The professor may appear in group photos from a campus event."

# 3. review and record decisions, then rebuild the report
python -m facescout.cli decide --db output/facescout.db --face 5 --decision review --note "needs corroboration"
python -m facescout.cli report --case FS-2026-001 --out output      # open output/report.html
```

## Tests and evaluation

```bash
python fixtures/make_fixtures.py          # builds the offline dev fixture corpus
python -m unittest -v tests.test_acceptance   # 10 acceptance tests (see docs/02)
python eval/evaluate.py                   # similarity-threshold sanity check -> output/evaluation.md
```

## Layout
- `facescout/` — collector, hashing, face analysis, pipeline, SQLite store, report, CLI
- `fixtures/` — fixture generator + seed list (generated images are NOT shipped; see docs/03)
- `tests/` — acceptance tests mirroring the capstone's minimum tests
- `eval/` — threshold / false-positive analysis
- `docs/` — case worksheet, architecture, ethics & consent, evaluation, AI usage log

## AI assistance
This project was built in a working session between the student (Aiman Ahmed) and Claude, an AI
agent made by Anthropic. Claude helped choose the project, wrote the first version of the code,
tests, fixture generator and documentation, and pushed it to this repository. The student chose the
project and scope, supplied the consented photos used for the demo, and reviewed and ran the
results. See `docs/05_ai_usage_log.md` for details.

## Important
Educational prototype. Similarity is a lead for human review, not proof of identity. Use only
consenting participants or synthetic images. Scope is limited to the analyst-approved allowlist;
the tool never bypasses authentication, CAPTCHAs, robots.txt or rate limits.
