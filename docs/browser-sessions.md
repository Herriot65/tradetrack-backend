# Browser session security

Access JWTs expire after 15 minutes and are kept in frontend memory. The refresh
JWT is a host-only HttpOnly, Secure, SameSite=Lax cookie scoped to /api/auth/.
Auth responses never include the refresh token in JSON. Browser API requests use
a same-origin /api proxy to avoid reliance on third-party cookies.

Every refresh rotates the refresh JWT and blacklists its predecessor. Refresh
requires the current JWT ID stored in AuthSession. A refresh extends the expiry
by seven days, capped at 30 days from the original login. Access requests check
the session record, expiry, active user and password hash, so logout, password
changes and account disabling invalidate outstanding access tokens immediately.

Remember me is opt-in for both password and Google login. Without it the cookie
has no persistent expiry; browsers normally discard it when the browsing session
ends. Browser session-restore features may preserve session cookies. Server-side
seven-day and 30-day limits apply regardless of browser behavior. With Remember
me the cookie persists until the current seven-day expiry, capped at 30 days.

All cookie-based auth mutations require Django CSRF validation, including login,
refresh and logout. GET /api/auth/csrf/ supplies the masked token and sets a
separate HttpOnly CSRF cookie. Login rotates the CSRF secret. Origin/Referer
validation also applies. CORS does not grant arbitrary vercel.app tenants access.
Web Locks serialize cookie rotation across tabs in supported browsers; old-token
replay is rejected by the server even in clients without Web Locks.

Logout works without an unexpired access token. It deletes the session and cookie.
All tabs on the frontend origin clear their in-memory login when notified. If
logout fails while offline, a local non-secret flag blocks session restoration;
the next startup, online or visibility check retries server revocation first.
A stolen token can remain valid until the server receives that revocation, or the
session expires. No browser can revoke a server session without connectivity.

POST /api/auth/reauthenticate/ verifies a password or a freshly issued, verified
Google credential matching the current account. Confirmation lasts five minutes;
refresh never renews it. Account identity edits (first/last name) and
POST /api/auth/logout-all/ require recent confirmation. The settings UI offers
password/Google confirmation before signing out every device. Email is read-only
and password/account-deletion APIs do not currently exist. Future sensitive
endpoints must use IsAuthenticated and RecentAuthentication. Login and identity
confirmation are rate-limited; multi-worker deployments should use a shared cache
for consistent rate limits.

## Rollout (after approval)

This is a coordinated backend/frontend change. It intentionally requires existing
users to sign in once: legacy tokens without a server session ID are rejected,
and the frontend removes legacy access/refresh localStorage entries.

1. Set CORS_ALLOWED_ORIGINS and CSRF_TRUSTED_ORIGINS to the exact production
   frontend HTTPS origins (and any explicitly trusted preview/custom origins).
   CSRF_TRUSTED_ORIGINS defaults to CORS_ALLOWED_ORIGINS if unset. If using
   preview regexes for CORS, explicitly allow the corresponding preview origins
   for CSRF as well. The Frankfurt Render config currently trusts all HTTPS
   `*.vercel.app` origins, which includes previews belonging to other Vercel
   tenants; restrict this pattern to the project's deployment names if that is
   not intended.
2. Keep DEBUG=False and AUTH_COOKIE_SECURE=True in production. Use False only
   for local HTTP development. Configure VITE_API_BASE_URL=/api. Vercel's /api
   rewrite targets the existing backend; local Vite and Docker nginx proxy /api.
   Direct cross-site API URLs are unsupported with SameSite=Lax cookies.
3. Run python manage.py migrate before releasing the backend code. Deploy the
   frontend together with the new API; older frontends cannot refresh sessions.
4. Run python manage.py clear_expired_sessions and
   python manage.py flushexpiredtokens daily from the existing scheduler.
5. Verify Set-Cookie forwarding, CSRF trust and sign-in/refresh/logout using the
   actual production frontend domain. This work does not change live settings,
   run production migrations or deploy either service.

## Local validation

Backend: DATABASE_URL=sqlite:////tmp/nexora-test.sqlite3 python -m pytest -q

Frontend: npm test; npm run build

The browser suite uses the real Django API with a temporary SQLite database and
synthetic credentials. Keep the backend checkout at ../tradetrack-backend, install
its dependencies, then run BACKEND_PYTHON=/path/to/python npm run test:session.
Set PLAYWRIGHT_MODULE and CHROMIUM_PATH if using an external Playwright/browser
installation. It verifies HttpOnly storage, CSRF, Remember me, reload restoration,
multi-tab rotation/logout, immediate access revocation, confirmation before
sign-out-all, and recovery from a failed logout.

## Shared-database deployments

Both Render services currently deploy the same main branch against the same
PostgreSQL database. The users app overrides Django's migrate command to hold a
transaction-level advisory lock on a separate connection before calculating the
migration plan. Concurrent deploys wait, then read the committed migration
history. This prevents a second deploy from trying to create a table already
created by the first. Keeping the lock on its own transaction also supports
transaction poolers and leaves non-atomic migrations free to run normally.

The November 19 failure was a concurrent migration, not missing migration
history: Ohio applied users.0006_authsession while Frankfurt was still planning
it. The existing table, constraints, indexes and migration record were verified
to match. No table deletion or fake migration was needed.

users.0007_authsession_private_access enables PostgreSQL row-level security and
revokes direct public/anon/authenticated access to the browser-session table.
Django's owner connection continues to manage sessions through the API.
