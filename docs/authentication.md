# Authentication lifecycle

Supabase mode uses the official browser client for credentials and the Next.js server client for cookie handling. No application table stores passwords. Browser configuration is limited to the project URL and a publishable key. The web proxy confirms the session with Auth, propagates cookie refreshes and sets private cache controls. The session access token is forwarded only to the configured FastAPI service. FastAPI confirms the bearer token using the project's Auth user endpoint on each request and rejects missing, invalid and anonymous users. Authorization comes from a database membership, never from user metadata.

## Development settings

Enable email and password in Supabase Auth. Disable anonymous sign-in. Set Site URL to http://127.0.0.1:3000 and allow the exact callback URLs http://127.0.0.1:3000/auth/callback and http://127.0.0.1:3000/auth/callback?flow=reset. For testing use an isolated mail capture service or local Auth sandbox. Do not request registration or password recovery against real addresses. Use preconfirmed synthetic Auth accounts for development seeding.

- /auth/login signs in and redirects to the protected dashboard.
- /auth/register requests an account. Confirmation does not create business access. On first verified API access the application creates a private profile. If membership is absent the app displays the UUID needed by an administrator.
- /auth/reset requests a recovery link. Open it in the same browser that started the PKCE flow. /auth/callback exchanges the one-time code for session cookies. Recovery proceeds to /auth/update. Invalid links return to sign-in.
- Settings updates the display name. /auth/logout requires explicit confirmation and signs out the current browser session.

The application is pinned to one organization per running instance. To review another test organization run a separately configured instance. Hosted mail delivery, provider token expiry, MFA, refresh races and cross-browser revocation require dedicated acceptance testing. Signed-out bearer tokens may remain valid until expiry. Revoke membership for immediate business access removal.
