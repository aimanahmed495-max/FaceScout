# Case worksheet — FS-2026-001 (fictional exercise)

| Field | Value |
|---|---|
| Case ID | FS-2026-001 |
| Scenario | A professor is reported missing after a public campus event (fictional). |
| Hypothesis | The professor may appear in group photos from a campus event, in galleries that are linked from a directory page but whose individual photos were never returned by the search query. |
| Date window | Three-day event period (instructor-specified) |
| Likely sources | Campus event pages, public club galleries, instructor-authorized directory listing |
| Success criterion | Find and document staged target images in a permitted test corpus, with provenance, and hand candidates to a human reviewer. |

## Candidate dorks (DRAFT — analyst to refine and own these)
These are illustrative and are only to be run against sources the instructor has authorized.
In this prototype the search step is simulated by a fixture page (`search_results.html`) that lists
directory pages only.

1. `intitle:"index of" "homecoming" (jpg OR jpeg OR png) site:.edu` — open directory listings of event photos
2. `site:.edu inurl:gallery ("open house" OR "awards") 2026` — gallery pages for named events
3. `intitle:"index of" (IMG_ OR DSC_) "event" site:.edu` — camera-style filenames in listings
4. `site:.edu ("faculty reception" OR "awards night") "photos" filetype:html` — event recap pages
5. `inurl:/gallery/ intext:"parent directory" "2026"` — generic directory-listing pattern

**Key test (from the assignment):** a directory page can be discovered by a dork while the photos
inside it are *not* individually indexed. FaceScout must follow the directory page and enumerate
the images itself rather than assuming absent-from-search means absent-from-the-site.

## Source-selection rationale
- Approve a host only if the instructor authorized it or it is clearly public and permitted.
- Prefer pages that list many images (directory listings, galleries) over single posts.
- Record every decision (approved / blocked / failed) in the `sources` table.

## Analyst vs. software
| Analyst | FaceScout |
|---|---|
| Hypothesis, dates, venues, dorks | Imports approved seed URLs and case ID |
| Approves each site and scope | Enumerates links and images on approved hosts only |
| Judges relevance of leads | Hashes, dedupes, stores provenance |
| Reviews candidate photos, concludes | Detects faces, scores vs. reference, builds report |
| Documents uncertainty, seeks corroboration | Exports reviewable evidence with limitations |
