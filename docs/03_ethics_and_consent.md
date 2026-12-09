# Ethics, consent and legal constraints

## Rules this project follows
- **Consent or synthetic only.** Facial comparison runs only on images of people who consented,
  or on synthetic images. No real-world identification, no private individuals, no minors.
- **Scope.** Only analyst-approved hosts are read. No authentication bypass, no CAPTCHA or
  anti-bot circumvention, robots.txt respected, requests rate limited.
- **Human in the loop.** Software never concludes. Every candidate needs analyst review and
  independent corroboration (event records, other photos, witnesses).
- **Minimize and protect data.** Embeddings and images stay local; the `output/` folder holds
  biometric-derived data and should be deleted when the exercise ends.
- **Transparency about error.** The report states limitations on every run.

## Why similarity is not proof of identity
Embedding similarity measures how alike two face crops look to a model. Look-alikes, family
members, pose, lighting and compression all move the score. A high score is a reason to look,
not a reason to conclude. Misuse (misidentification, stalking, harassment) is the main harm.

## Legal context (general information, not legal advice)
Rules differ by jurisdiction. Examples: Illinois' Biometric Information Privacy Act (BIPA)
requires informed written consent before collecting face geometry; the EU GDPR treats biometric
data used for unique identification as a special category with strict conditions. Always confirm
consent and applicable law before using any real person's images.

## Status of the images in this repository
- The repository does **not** ship test images or face output.
- `fixtures/make_fixtures.py` builds an offline *development* corpus from a sample photo bundled
  with the `insightface` package, solely to exercise detection, dedupe and provenance code
  during development and automated tests. Nobody is identified from it.
- For the real demonstration, replace that corpus with instructor-supplied consented images or
  synthetic images, and a staged reference photo (see README, "Run it").
