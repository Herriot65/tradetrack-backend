# AI trading coach

The frontend `/coach` page uses the selected journal. Chat, suggested prompts,
and arbitrary scheduled coaching instructions share one read-only agent.
Persistent coaching memory is intentionally excluded. Chat context lives only
in the open page; task instructions and execution results are stored in Django.
Previous task results are never automatically passed to the model.

## Account settings

Open Settings and find **AI Coach** below general preferences (also available
from the account menu's Settings dialog). Choose OpenAI, Gemini, or Groq, select
or type an exact model ID, paste its API key, and click **Save AI settings**.
The selection applies to all journals owned by that account and to scheduled
runs. Changes take effect on the next request without a backend restart.

Each provider's model and key are remembered independently. Leaving the key
blank retains its saved value; **Remove saved key** deletes it. An explicitly
selected provider with no saved key remains disconnected. **Use server default**
opts back into the environment configuration below. Existing users keep that
server configuration until they save their own selection.

Keys are write-only in the authenticated `/api/auth/coach-settings/` GET/PATCH
API. Responses include only provider/model metadata and whether keys exist.
Keys are encrypted in `users_aicoachsettings` using Fernet, with a key derived
from Django's deployment `SECRET_KEY`; keep that secret stable and private.
When rotating it, retain former secrets in Django `SECRET_KEY_FALLBACKS` until
credentials are replaced. A lost encryption secret requires re-entering keys.
The migration also restricts PostgreSQL browser roles from reading this table.
Keys stay out of browser storage, profile responses and provider error messages.

Apply migrations (including `users.0008_ai_coach_settings`) on deployment before
using the form. Provider/model availability, quota and billing are validated by
the provider when generating an answer; saving settings makes no paid call.

## Enable server defaults (optional)

1. Apply migrations with `python manage.py migrate`. Migration `0016` merges
   the existing coach migration with main’s rich-note migrations; databases
   that already applied coach `0014` can upgrade without recreating its tables.
2. Choose a provider in the backend's secret settings. For Groq (including
   Render's backend Environment settings):

   ```dotenv
   COACH_PROVIDER=groq
   GROQ_API_KEY=your-groq-api-key
   COACH_MODEL=qwen/qwen3.8-27b
   ```

   Save and redeploy the backend with the provider code changes included.
   Keep the real key in the backend `.env` or deployment secrets, never in a
   `VITE_` variable or source control. Chat and scheduled tasks use this same
   provider. Groq uses its OpenAI-compatible API, so no extra SDK is needed.
   The default Qwen model supports tools and up to three images, matching the
   coach's screenshot limit. Groq currently lists it as a preview model;
   availability and account model permissions can change. Thinking is disabled
   for this model so the response budget is available for visible coaching.
3. Other supported configurations:

   | Provider | `COACH_PROVIDER` | Secret variable | Default model |
   | --- | --- | --- | --- |
   | Groq | `groq` | `GROQ_API_KEY` | `qwen/qwen3.8-27b` |
   | Gemini | `gemini` | `GEMINI_API_KEY` | `gemini-3.5-flash-lite` |
   | OpenAI | `openai` | `OPENAI_API_KEY` | `gpt-4.1-mini` |

   When `COACH_PROVIDER` is absent, a configured Gemini key selects Gemini;
   otherwise OpenAI is used. Blank or absent
   `COACH_MODEL` selects the provider's default. When switching providers,
   replace or clear an existing model override to avoid sending the old
   provider's model name to the new API. Only the selected provider's key is
   used; there is no automatic fallback to another provider.
   Model overrides must support Chat Completions and function tools, plus
   image inputs when screenshots are enabled. Gemini Flash 2.5 thinking is
   disabled to reserve the response budget for visible output. Provider quotas
   and billing apply independently of consumer chat subscriptions.
4. Allow outbound HTTPS to `api.groq.com` for Groq,
   `generativelanguage.googleapis.com` for Gemini, or `api.openai.com` for
   OpenAI. Managed environments may require adding the selected domain to
   their network allowlist.
5. Restart the backend. The UI's connection status indicates whether a key is
   configured, not whether provider credentials/billing have been verified.
6. Install a cron job or platform scheduler to invoke this command every minute
   against the same production database and environment as the web service:

   ```sh
   python manage.py run_coach_tasks
   ```

   Example crontab (adjust paths to your deployment):

   ```cron
   * * * * * cd /app && /app/.venv/bin/python manage.py run_coach_tasks
   ```

No operating-system or production schedule is installed automatically. Tasks
can be saved before AI setup; attempted runs produce a visible setup error.
Results appear under Scheduled tasks → View history; email, push notifications,
and live-market integrations are not included.

## Data and execution

- JWT authentication and journal ownership are enforced before chat, task CRUD,
  run history, and manual executions. Models never receive a selectable user ID.
- `get_statistics` calls the existing `get_dashboard_summary` and journal
  break-even threshold. Statistics use all matching trades, even if the model
  only requests a sample of trade notes.
- `get_trades` reads the current structured note document, including titled
  sections, as bounded plain text. Legacy notes are used only when no rich
  document exists. It includes canonical trade status and current setup fields,
  while excluding styling and image-layout metadata. It returns up to 30 records per call, with at most eight provider
  turns and eight calls per turn. Notes are bounded; the model must acknowledge
  insufficient evidence rather than generalize beyond it. The period uses entry
  timestamps; rolling 7/30 days include today in the chosen timezone.
- Screenshot analysis is opt-in, with up to three images per response. Only
  HTTPS image URLs on the configured Supabase host are passed to the provider.
  Image evidence uses the current note-section placement when available.
  Private storage must provide URLs that the provider can actually access.
- The provider receives the prompt, selected configuration, at most twelve
  conversation messages, and tool-selected journal evidence. User data is not
  used as system instructions. Tools cannot mutate trading records.
- Only explicitly configured report sections are requested; an empty selection
  lets the coach answer the question naturally. Goals are supplied as context,
  not a persistent goal-management system.

## Scheduling semantics

Tasks are once, daily, weekly, or monthly, anchored to their start date and local
wall-clock time. Weekly tasks use the start date's weekday. Monthly tasks use its
day, clamped to month-end in shorter months. IANA timezones follow daylight-saving
changes. A nonexistent local time moves forward through the DST gap; repeated
hours run once at their first occurrence.

Production uses PostgreSQL row locks to claim executions. The schedule advances
before calling the provider, so overlapping workers cannot bill twice for the
same due execution. Missed occurrences collapse into one run with current data.
Manual execution does not advance the schedule and can run a paused task. Runs
are synchronous in the web request/command; allow up to five minutes in your
web server and reverse proxy. The checked-in `gunicorn.conf.py` sets a
330-second worker timeout (override with `GUNICORN_TIMEOUT`); the browser waits
300 seconds. The default single-process command handles up to
100 due tasks per invocation. A queue worker is a future scaling improvement.

Explicit provider HTTP 502/503/504 failures receive one retry per response,
within a 240-second generation budget. Timeouts, authentication failures, quota
failures, and invalid requests are not retried automatically.
Other failures remain visible and are not immediately retried. A process killed after
claiming a task may leave a running record; a subsequent attempt after ten
minutes marks it failed. This favors avoiding duplicate paid requests over
transparent retries. On a subsequent scheduled occurrence the task runs again.
SQLite is suitable for local development, not concurrent production scheduling.

AI generation (chat POST and Run now) is limited to 30 requests/hour/user using DRF's cache
throttle; connection checks and task management do not consume that allowance.
Each journal can hold 20 tasks. Use a shared Django cache for consistent
limits across web processes. These are guardrails, not a monthly spending cap.
Set provider budget alerts/limits before enabling broad paid usage.

## API

All routes start at `/api/journals/{journal_id}/coach/`:

| Route | Method | Purpose |
| --- | --- | --- |
| `chat/` | GET | Configuration status including provider/model (never returns the key) |
| `chat/` | POST | Instructions, output configuration, session history |
| `tasks/` | GET / POST | List or create arbitrary coaching tasks |
| `tasks/{id}/` | GET / PATCH / DELETE | Read, edit, pause, resume, or delete |
| `tasks/{id}/run/` | POST | Run now and save the result |
| `tasks/{id}/history/` | GET | Latest twenty execution results |

Deleting a task deletes its execution history. Deleting a journal cascades to
its coaching tasks. No external calendar or ChatGPT task automation is created.

## Validation

`pytest tests/test_coach.py` covers isolation, existing statistics, tool calls,
configuration, task CRUD, explicit provider errors, scheduling, and DST.
Frontend `npm run test:coach` exercises the actual page with mocked API replies;
it never makes paid AI calls. Supply `PLAYWRIGHT_MODULE` when Playwright is
installed outside the frontend package. Live model quality, billing, provider
image access and production cron wiring require validation after setup.

## Trader experience

The coach starts with six editable prompts: weekly review, session preparation,
loss analysis, risk discipline, reflection, and goal progress. Shortcuts prepare a
question for the trader to review before sending; they do not run paid requests
on click. Today, 7-day, 30-day, and custom periods are visible above the chat.

`configuration.trade_status` accepts `all`, `closed`, `WIN`, `LOSS`, `BE`, or
`OPEN`. The same server-side filter applies to trade evidence, existing
statistics, and screenshots. Status classification uses the journal's existing
break-even rules. Recorded risk percentage, risk amount, and capital basis are
available to the read-only agent for discipline questions.

The trade picker searches only the selected journal. Picking a trade clears
conflicting filters and uses its entry date in the account timezone; clearing
the selection restores the previous scope. Supporting trade citations open the
existing read-only rich-note and screenshot viewer.

Answers can be copied, simplified with an editable follow-up, or turned into a
next-step question. Conversations can be downloaded as plain text. They are not
stored in browser storage or in the database; a new-chat confirmation helps avoid
accidental loss. Downloaded files contain personal journal information.

A failed request keeps the question for retry. Stop waiting abandons the browser
request and preserves the draft; it cannot guarantee cancellation of a request
already executing at the provider, and the UI states that clearly.

Task templates cover session preparation, end-of-day reflection, weekly
discipline, and a full monthly report. Instructions remain editable. A schedule
preview shows the weekday or month-day, time, and timezone. Data/output settings
are collapsed by default. Run now opens its result immediately; task history
still provides saved results. Provider setup details are kept out of the trader
flow; administrators should follow the Enable section above.

## Conversation-driven scope

Ordinary chat treats UI filters as optional preferences. The first available
journal tool is `resolve_scope`: the model interprets the user's intent; Python
calculates dates using the server clock and the configured IANA timezone. No
journal tools are initialized for greetings or general educational answers.
After resolution, read-only evidence tools are exposed for one scope per answer.
Unresolved or invalid scope calls cannot retrieve journal records.

- Today and yesterday use local dates. Last week means the previous Monday–Sunday;
  last month means the previous calendar month. Rolling 7/30 days include today.
- Recent means the latest 10 trades, up to 30 if requested, regardless of date.
  All statuses are included unless the user asks for a status or instrument.
  Statistics and record reads use exactly the same selected subset.
- `selected` explicitly uses the UI preferences. A selected trade can be resolved
  independently of date, but is still restricted to the authenticated journal.
- `previous_scope` carries the preceding response's resolved scope for follow-ups.
  It is validated input, not trusted evidence. The server rebuilds the scope and
  always applies the authenticated journal boundary. An ambiguous change should
  produce a clarification, not an invented date range.
- Saved scheduled tasks continue to use their saved configuration unless their
  instructions explicitly choose another scope.

Responses return `scope` (or null for general conversation), including exact dates,
status, timezone and a display label. The frontend shows it with the answer and
passes it back for a follow-up. Historical assistant messages are never evidence.
Trade references are checked against IDs fetched for this response. An invalid
reference gets one correction attempt; repeated invalid references fail closed.
This validates citation membership, not every semantic claim or interpretation.
Live model quality still requires evaluation; deterministic tests use mocked
provider replies and cannot prove the model always chooses the intended scope.

Enter sends a prompt on all screen sizes. Shift+Enter adds a line; IME composition
is not submitted prematurely.
