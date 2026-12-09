# AI-assisted development log

AI agent used: Claude. Full chat transcripts are submitted separately as evidence.

## Project selection (design conversation)
- Compared the four options (CyberCareer Intel, FaceScout, Govt Contractor HotList, Research
  option) against my goals. Constraints I supplied: I already have a job-search workflow, so a
  job aggregator would duplicate it; my CV experience is industrial defect detection, and I
  wanted to broaden into face detection, embeddings and similarity retrieval.
- Chose FaceScout (Face Recognition elective track). Final due date: Dec 9.
- Questioned parts of the AI's advice (e.g. asked why EyeOfWeb was called a "no-go" at all);
  the answer was that it was a prediction from its documented requirements, not a tested result,
  so the write-up states it that way.

## Build (requirements I set, AI generated, tested)
- Requirements: Option 2 stack (Python, OpenCV, NumPy, InsightFace, ONNX Runtime), approved-host
  allowlist, provenance fields, dedupe, human-review states, HTML report, offline tests.
- The AI generated the modules; the acceptance tests ran against a local fixture site, and the
  repo was then cloned fresh from GitHub and tested again (10/10 passing).

## Corrections made after testing
- A clumsy conditional expression in the fixture builder was rewritten as plain statements
  before the first run.
- Regenerating the report dropped the case hypothesis (the `report` command did not read case
  metadata); fixed by saving `case.json` at run time and loading it for later reports.
- The first threshold evaluation looked perfect; documented why it is optimistic rather than
  reporting it as a result (docs/04).
- Shipped test images were replaced with a generator, because the bundled sample photo should
  not be presented as consented test data (docs/03).
- Synthetic-face download was blocked in the AI's workspace, so the demo used my own photos instead.

## Demo run on consented photos
- Test images: three photos of me, one of which includes a friend who agreed to be included.
  One photo was the reference; two were the "event photos".
- Result: my face was flagged in both event photos (similarity 0.80 and 0.77) and the friend's
  face was not (0.02). I recorded decisions in the report (review / review / rejected).
- This is a small, same-person-across-photos sanity check on 3 faces, not a benchmark.

## Verification results
- 10/10 acceptance tests pass on the fixture corpus: 10 sources logged (including 2 failed
  fetches and 2 blocked out-of-scope hosts), 3 duplicate images skipped, 10 faces detected.
- Ethics and consent rules are in docs/03; limitations are in every report and in docs/04.
