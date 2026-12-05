Latest follow-up: [softer equity flow and desaturated green](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/review/equity-soft/README.md). Short series now use monotone X; dense series retain linear segments. The 1.5px outline is subdued to 48% opacity, and all financial contracts remain unchanged. This supersedes earlier midpoint-cubic/full-opacity rendering descriptions below.

# Checkpoint 4 — visualization delivery

Current rendering adds a 1.5px outline, linear segments above 60 plotted observations, total R/exact R drawdown subtitle and date labels at actual point positions to the user-supplied fixed-frame gradient: [latest report](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_ROUNDED_EQUITY.md). Original neighboring panels remain restored; no monthly bar is added. Financial definitions are unchanged.

**Current scope: equity only.** The erroneously added monthly bar feature has been removed and original neighboring panels restored. [Latest correction and review evidence](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_EQUITY_CORRECTION.md). Earlier monthly-bar revision details are superseded.

Current visual status: the product owner rejected the initial chart treatment. See [the subsequent reference-alignment revision](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_VISUAL_REVISION.md). Product visual acceptance remains open; the earlier technical verification was not visual approval.

The complete implementation report and published screenshot evidence live in [frontend docs/CHECKPOINT_4_REPORT.md](https://github.com/Herriot65/tradetrack-frontend/blob/feat/phase-a-foundation/docs/CHECKPOINT_4_REPORT.md), next to the chart code and reproducible browser suites. This is the authoritative Checkpoint 4 delivery record; avoid duplicating it here.

Shared chart standards remain authoritative in this repository’s [CHART_DESIGN_GUIDELINES.md](CHART_DESIGN_GUIDELINES.md). [GLOBAL_API.md](GLOBAL_API.md) and all financial definitions remain unchanged. No backend API/model/migration/calculation changes were needed.

Full isolated PostgreSQL rerun: 253 passes and the same 21 legacy Coach failures. Nine targeted global tests pass. Fresh query counts: 6 for both 1-row and 30-row trade pages, 6 summary, 11 Analytics. Final built frontend → real Django/PostgreSQL workflow passes without API mocks. Existing Coach/cloud-draft debt and the baseline-reproduced legacy theme fixture failure remain visible for Checkpoint 5. Both existing draft PRs remain unmerged and undeployed.
