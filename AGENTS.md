# Agent instructions

Read docs/PHASE_A_CHECKLIST.md before changes. Global metric definitions are authoritative in backend docs/GLOBAL_API.md; read docs/CHECKPOINT_3_REPORT.md there for current validation and limits. Preserve those definitions during chart work. Current Checkpoint 4 scope/evidence is authoritative in frontend docs/CHECKPOINT_4_EQUITY_CORRECTION.md; the supplied reference applies to equity only, and the added monthly bars must not be reintroduced; follow backend docs/CHART_DESIGN_GUIDELINES.md. Keep Coach, cloud-draft and legacy theme-fixture debt visible for Checkpoint 5. Shared product decisions are authoritative in Herriot65/tradetrack-backend docs/PRODUCT_VISION.md, PRODUCT_DECISIONS.md, ARCHITECTURE_V2.md, DEVELOPMENT_ROADMAP.md, USER_FLOWS.md, CHART_DESIGN_GUIDELINES.md and integrations/NOTION_IMPORT.md. Frontend agents follow docs/PRODUCT_DOCUMENTATION.md to that source. Existing design and feature docs supply implementation detail; resolve contradictions against the shared decisions.

Journal remains the central entity. Preserve history, financial calculations, authentication, drafts, notes, screenshots, custom fields, imports and Coach. Do not implement Notion or other deferred functionality in Phase A. Do not fabricate financial data or aggregate incompatible currencies/percentages.

Use dedicated feat/phase-a-foundation branches based on latest main. Preserve unrelated work. Never commit/push directly to main. Use focused checkpoint commits and draft PRs targeting main. Do not merge or deploy without explicit user approval.

Run applicable tests, lint/build and browser checks. Mark Verified only with executed validation. Record failures and distinguish targets from implemented behavior. No destructive production migrations.
