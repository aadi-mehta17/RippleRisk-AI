# Hosted dashboard preparation

`render.example.yaml` is a reviewable blueprint, not an active deployment.
It uses the existing Docker image and a persistent volume for account and
prospective data. Render account connection and budget selection are still
required. Current provider prices and limits must be confirmed before creation.

Set `RR_APP_ORIGIN` to the exact HTTPS origin assigned to the service. Verify
proxy HTTPS handling, secure session cookies, registration and sign-in after
the provider is connected. The existing image exposes port 8000.

The current image supports the dashboard/API and saved research artifacts.
It does not include this laptop's private database, encrypted settings,
MiniLM cache, or local Ollama runtime. Hosted AI, Google callbacks, SMTP and
broker feeds require separate runtime provisioning and secret configuration.
Do not describe the hosted service as feature-complete until these checks pass.

Primary references: https://render.com/docs/blueprint-spec,
https://render.com/docs/docker and https://render.com/pricing.
