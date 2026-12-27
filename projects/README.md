# projects

Longer-lived pieces of work: paper replications, empirical studies, code, and notes that do not fit in a single skill or tool.

This repository is public, so keep secrets, personal data, copyrighted paper PDFs, and licensed/raw datasets out of this tree.

## Research Tracks

- `quant-strategies/` — Quantitative trading strategies, alpha signals, and portfolio construction.
- `assets-investment/` — Dynamic portfolio choice, macro/Fed-rate asset pricing, technology-wave valuation, ETF/demand-system flows, and dynamic trading.
- `dynamic-corp-finance/` — Dynamic corporate finance models, structural estimation, and empirical tests.

## Per-Paper Study Layout

Place each replication in its own lowercase hyphenated folder under its track:

```text
projects/<track>/<year-authors-short-name>/
├── README.md      # Citation, key ideas, benchmark results, and caveats (optional for medium/low-value papers)
├── papers/        # Gitignored: source PDF, converted Markdown, and formula sheets
└── scripts/       # Git-tracked: original English-only Python replication and verification scripts
```

- Directory names use lowercase hyphens (`<year>-<authors>-<short-name>`, e.g. `1994-leland-capital-structure`); Python modules inside `scripts/` use underscores (e.g. `leland_1994.py`). This is the single folder-name pattern for every track and for the backup layout below.
- Promote shared helpers to `tools/` via the Rule of Two.
- Keep `projects/**/papers/` gitignored; never place copyrighted paper text, proprietary author code, or review chatter inside tracked `scripts/`.

## Paper Replication Workflow (v1.0)

Standard dual-agent workflow (Owner + Antigravity + Grok) for reading, converting, and numerically replicating papers:

1. **Source acquisition (Owner):** Download and save the original paper PDF to a designated local folder. If no PDF is available, Antigravity proceeds from internal knowledge in Step 3 and marks the notes `[UNVERIFIED — FROM MEMORY]`.
2. **Scaffold study folder (Antigravity):** Create `projects/<track>/<year-authors-short-name>/` with `papers/` (gitignored) and `scripts/` (tracked) subdirectories.
3. **Study notes & numerical replication (Antigravity):**
   - Read the PDF (or recall from memory if unavailable). Before coding, record in the formula reference file a short target list: the equations to replicate, the benchmark tables and figures, the parameter values, and the numerical tolerances the verification checks must meet.
   - Write an English formula & key-ideas reference Markdown file in `papers/`.
   - Write a self-verifying English-only Python replication script in `scripts/`.
4. **Full-text Markdown conversion (Grok):** The owner instructs Grok to convert the original PDF into Markdown files in Grok's WIP directory, following the Markdown Conversion Standard below.
5. **Audit Grok's conversion (Antigravity):** Compare Grok's Markdown output against the original PDF (or, if no PDF is available, against the source used in Step 1), not only against Antigravity's own formula notes. If issues are found, write `REVIEW_BY_AG.md` in Grok's WIP directory so Grok can revise. *(Steps 5 and 6 may run in parallel.)*
6. **Audit Antigravity's study & code (Grok):** The owner points Grok to the study directory to review `papers/` and `scripts/`. Grok checks the formula notes and the script against the original PDF (or, if no PDF is available, against the source used in Step 1), and against Grok's Markdown conversion once approved. Grok writes `REVIEW_BY_GROK.md` inside `papers/` (keeping Git clean). Antigravity applies valid fixes; for any disputed point, Antigravity notifies the owner or appends a response to `REVIEW_BY_GROK.md`. *(Steps 5 and 6 may run in parallel.)*
7. **Cross-review protocol & convergence:**
   - Tag findings as `[BLOCKER]` (math/formula/code error), `[MINOR]` (LaTeX/formatting), `[PAPER-ERRATA]` (typo in the original paper), or `[ALREADY-FIXED]` (a correct finding that the latest revision has already resolved). An `[ALREADY-FIXED]` item does not by itself require `STATUS: CHANGES_REQUESTED`.
   - End each review with `STATUS: CHANGES_REQUESTED` or `STATUS: APPROVED`.
   - `STATUS: APPROVED` means the reviewer checked the revised files against the original PDF (or the source used in Step 1). After one agent revises its own files, the other agent re-checks the revision; an agent does not approve its own revision.
   - Repeat Steps 5–6 until both agents approve, capped at **2 revision rounds**; escalate any remaining disagreement to the owner to adjudicate.
   - Re-run the replication script's full verification suite after any code revisions.
8. **Consolidate approved outputs & clean up reviews (Antigravity):** Copy Grok's approved Markdown conversions into `papers/` (and only clean, original, non-copyrighted helper scripts—if any—into `scripts/`). Do not copy `REVIEW_BY_AG.md` into `papers/`, and delete `REVIEW_BY_GROK.md` (and any temporary review reports) once both agents have approved. No review report should be left in the study folder or uploaded.
9. **Document & sync roadmap (Antigravity):** Write a study-level `README.md` (optional for medium/low-value papers at Antigravity's discretion) and add a one-line entry to the track's master `README.md`. Do not mention review procedures, review reports, or internal cross-review artifacts in any study `README.md`.
10. **Backup (Antigravity):** Back up the full study folder (`papers/`, `scripts/`, and `README.md`, with no review reports included) to the private Google Drive mirror under `Apollo-Research/papers/<track>/<year-authors-short-name>/`.

## Markdown Conversion Standard

Grok's full-text conversion, and Antigravity's audit of it, follow these rules:

- Paraphrase the body prose. Do not reproduce long passages of the paper verbatim.
- Transcribe faithfully: section headings, equation numbers, formulas, table numbers and table contents, figure captions and panel labels, bibliographic reference entries, and footnotes.
- Keep every display formula—including `aligned`, `cases`, and matrix environments and the opening/closing `$$`—on a single line (splitting a display formula across lines causes rendering errors in our Markdown viewer).
- Escape a literal currency dollar sign as `\$`.
- Write notes about printed slips in the original paper in italics, as erratum notes, separate from the paper's own text.
- Do not put internal process notes in the conversion.
- When a review of the conversion is correct, revise the Markdown itself, not only the written reply.

## Review File Names

- Antigravity's review of Grok's conversion: `REVIEW_BY_AG.md`.
- Grok's review of Antigravity's study and code: `REVIEW_BY_GROK.md`.
- Earlier studies may retain legacy review filenames; all new reviews use the names above.

## Data & Paper Backup Conventions

- **Raw PDFs & data backups:** Stored privately in Google Drive under a mirrored `Apollo-Research/` layout (`papers/<track>/<year-authors-short-name>/`, `data/raw/`, `data/processed/`, `outputs/`). Do not commit Drive links or IDs to this repository.
- **Local working cache:** Store fast local copies in `data/research/` (gitignored) or `$RESEARCH_DATA_DIR`.
- **Exchange holidays:** Always read via `load_confirmed()` from `tools/exchange_calendar` (see `AGENTS.md`).
