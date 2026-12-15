# Self-hosted identity bootstrap

## Purpose

This optional development overlay starts a local Keycloak identity server backed by PostgreSQL and imports the `netops-lab` realm. It does not require an external identity-provider subscription.

**Important:** this is identity-provider infrastructure only. The current FastAPI API and React UI do not yet validate Keycloak tokens, enforce account roles, or migrate anonymous browser progress into accounts. Do not present login or multi-user authorization as implemented until that application integration and its tests are merged.

## Local development

1. Copy `identity/.env.example` to `.env` in the repository root, then edit the three values. Never commit `.env`.
2. Set three different strong random values for the Keycloak bootstrap admin password and database password. For example, generate values with your operating system password manager or cryptographic random generator.
3. Start the existing app plus identity services:

```bash
docker compose -f docker-compose.yml -f compose.identity.yml --profile identity up --build
```

4. Open Keycloak at `http://127.0.0.1:8080`, sign in with the bootstrap admin credentials, and confirm that the `netops-lab` realm and `netops-lab-web` client were imported.
5. The Keycloak sign-in realm defaults to Arabic and supports English. The public web client uses Authorization Code Flow and requires PKCE S256. Direct Access Grants and implicit flow are disabled.

## Required local environment

The repository template is [`identity/.env.example`](.env.example). Copy it to the repository-root `.env` file before starting Compose.

```dotenv
KEYCLOAK_ADMIN_USERNAME=local-admin
KEYCLOAK_ADMIN_PASSWORD=replace-with-a-long-random-secret
KEYCLOAK_DB_PASSWORD=replace-with-a-different-long-random-secret
```

## Security boundaries

- The overlay binds the Keycloak HTTP port to loopback only and places the database on an internal Docker network. The API joins that private network so a future server-side token validator can reach Keycloak by its internal service name; the API does not yet perform token validation.
- `start-dev` is for local development only. It is not an internet-facing production configuration.
- Do not expose the admin console or use HTTP in production. Production requires a stable HTTPS hostname, TLS termination, strict hostname configuration, production Keycloak startup, secret management, persistent storage, backup/restore tests, monitoring, and a reviewed realm/client configuration.
- The imported realm has self-registration disabled. Create learner accounts deliberately through the Keycloak admin console during local evaluation.
- Realm roles are defined but are not authorization until the API verifies signed tokens and enforces role/ownership checks on every protected endpoint.
- Do not store secrets in Git or in frontend source code.
- This setup does not isolate Linux runner containers per learner or attempt.

## Next application integration gates

1. Implement OIDC Authorization Code + PKCE in the browser client using a maintained OIDC library.
2. Validate access tokens in FastAPI against the realm's issuer and JWKS; validate signature, issuer, audience, expiry, and allowed algorithms.
3. Map immutable `(iss, sub)` identity to an internal user record; never use email as the stable identity key.
4. Add learner/instructor/admin authorization and enforce ownership on attempts, reports, commands, and progress APIs.
5. Add explicit consent and conflict-safe migration from anonymous browser progress.
6. Add automated tests for invalid/expired tokens, wrong issuer/audience, role escalation, cross-user access, logout, and session renewal.
