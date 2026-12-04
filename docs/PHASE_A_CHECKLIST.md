# Phase A implementation checklist

Statuses: Planned, In progress, Implemented, Verified, Blocked. Verified requires executed evidence. This is an initial checkpoint, not Phase A completion.

| Checkpoint | Status | Evidence / remaining work |
|---|---|---|
| Repository status and latest-main branches | Verified | Both clean on arrival; fetched main; frontend 4891ace, backend 886fc85; dedicated feat/phase-a-foundation branches |
| Audit and regression baseline | In progress | Routes, providers, configuration API, ownership and docs inspected; further charts/data-flow audit and complete browser baseline remain |
| Existing configuration persistence contract | Verified | New test_journal_configuration.py: create/update/fresh client/foreign-user denial; no schema change |
| Frontend configuration persistence/reconciliation | Verified | Frontend unit and browser regression; backend values authoritative; explicit conflict review with recovery copy; type/currency persisted |
| Navigation and terminology | In progress | Initial labels/sidebar simplification in frontend; full EN/FR audit, routes and browser navigation acceptance remain |
| Journal management and archival | Planned | Dedicated management route, archive/restore and contextual actions remain |
| Global scope and backend aggregation | Planned | Do not treat existing dashboard journal cards as aggregated performance |
| Personal/journal settings and import discoverability | Planned | Existing behavior retained; new route organization not implemented |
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
