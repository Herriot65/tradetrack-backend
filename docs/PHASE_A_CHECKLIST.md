# Phase A implementation checklist

Statuses: Planned, In progress, Implemented, Verified, Blocked. Verified requires executed evidence. Checkpoint 2 is implemented and validated as described below; full Phase A remains incomplete.

| Checkpoint | Status | Evidence / remaining work |
|---|---|---|
| Repository status and latest-main branches | Verified | Both clean on arrival; fetched main; frontend 4891ace, backend 886fc85; dedicated feat/phase-a-foundation branches |
| Audit and regression baseline | In progress | Routes, providers, configuration API, ownership and docs inspected; further charts/data-flow audit and complete browser baseline remain |
| Existing configuration persistence contract | Verified | New test_journal_configuration.py: create/update/fresh client/foreign-user denial; no schema change |
| Frontend configuration persistence/reconciliation | Verified | Frontend unit and browser regression; backend values authoritative; explicit conflict review with recovery copy; type/currency persisted |
| Navigation and terminology | Verified | Functional routes, explicit URL scope, legacy redirects, EN/FR controls, browser refresh/history and mobile drawer acceptance pass |
| Journal management and archival | Verified | Existing cards reused at /journals; create/open/rename/configure/archive/restore/confirmed delete; PostgreSQL ownership/history and migration rehearsal pass |
| Global scope and backend aggregation | In progress | Shared scope mechanism verified; All shows unavailable, Coach requires one journal. Actual aggregation remains Planned; see GLOBAL_JOURNAL_SCOPE_CONTRACT.md |
| Personal/journal settings and import discoverability | Verified | /settings is independent of journals; journal settings retains financial/fields/MT5; provider/settings/security/session browser tests pass |
| Chart refinement | Planned | No chart changes or before/after captures yet |
| Technical consolidation | In progress | Workspace provider/API compatibility re-exports replace duplicate implementations; active consumer migration remains |
| Durable shared documentation | Implemented | Product vision, decisions, target architecture, roadmap, flows, chart guide and Notion design; backend authoritative |
| Full acceptance/regression validation | In progress | See baseline below; full end-to-end and PostgreSQL validation remain |
| Notion integration readiness | Blocked | Complete remaining Phase A acceptance before implementation; no importer added |

## Baseline, before implementation

Frontend at 4891ace: npm test passed (7 test files), production build passed. npm run lint failed in src/components/coach/CoachTradePicker.jsx:20 (react-hooks/set-state-in-effect). This same pre-existing failure remains; changed configuration files pass targeted ESLint.

Backend at 886fc85, existing /workspace/.tradetrack/venv, isolated SQLite DATABASE_URL: 239 passed, 21 failed. Failures are in test_coach.py, test_coach_scope.py and test_coach_settings.py. Tests mock client.post while current generation uses client.stream; failures include CoachUnavailable/provider error code mismatches. This identifies a likely mock/implementation mismatch, not verified production provider behavior. No paid provider calls or production database access performed. Full logs retained in /tmp/phase-a-backend-test.log for this workspace session.

## Checkpoint validation

Frontend: npm test passes 8 test files including journalConfiguration.test.js; production build passes. Targeted changed-file ESLint passes. journal-configuration-browser.mjs passes with isolated synthetic API responses: no automatic migration writes, explicit application, preserved recovery values, reload idempotence and keeping server settings. Backend new persistence/ownership test passes against isolated SQLite. PostgreSQL and real multi-device authentication are not verified; fresh API clients verify server persistence independently of browser storage.

No database/API schema changes, destructive migrations, merge or production deployment. Full Phase A acceptance is incomplete. The referenced screenshot attachments were not present in the conversation; no reference comparison is claimed.

## Draft review links

[Frontend #6](https://github.com/Herriot65/tradetrack-frontend/pull/6) · [Backend #3](https://github.com/Herriot65/tradetrack-backend/pull/3). Both target main from feat/phase-a-foundation. See backend docs/PHASE_A_CHECKPOINT_REPORT.md for the coordinated file inventory and limitations. Final browser check additionally verifies sidebar labels, sidebar Settings removal and mobile drawer controls at representative widths. Full navigation acceptance is still incomplete.

## Checkpoint 2 validation (supersedes initial-checkpoint status above)

Frontend unit suite: 41 tests across 9 files pass. Full ESLint and production build pass; the previous CoachTradePicker effect lint error is fixed. The checkpoint browser suite passes selector actions, scope persistence/history/refresh, legacy redirects, management CRUD/archive/restore, invalid settings IDs, EN/FR preference persistence, header controls and mobile navigation. The previous reconciliation browser suite passes. Adapted AI provider settings and real Django authentication/session/security browser suites pass.

Backend full isolated PostgreSQL 16 suite: 244 passed, the same 21 baseline Coach failures, with no new failing names. New archival/ownership, persistence, streamed transport and existing-data migration rehearsal tests pass. Normal migrations apply cleanly and makemigrations --check reports no changes. Targeted SQLite tests also pass. The temporary PostgreSQL container holds only synthetic test data.

An extra cloud-drafts browser check fails with “Cloud did not receive Plan from device A”; the same failure was reproduced on unchanged checkpoint-1 commit c338956 in a detached temporary worktree. It is not a new checkpoint regression; complete cloud draft browser acceptance is unverified. No draft implementation changed.

Snapshots: frontend artifacts/checkpoint-2 includes desktop/tablet/mobile management and desktop/mobile personal/journal settings. Shared details, file inventory and limitations: backend docs/CHECKPOINT_2_REPORT.md. Checkpoint 3 is ready for implementation of the proposed contracts; global aggregation remains unavailable, and existing Coach/cloud-draft regression debt remains recorded.
