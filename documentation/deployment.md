# RippleRisk deployment

The container builds the frontend in a separate Node stage and copies its
production assets into the Python image. Build and run it with:

```bash
docker build -t ripplerisk:local .
docker run --rm -p 8000:8000 -v ripplerisk-data:/app/.local ripplerisk:local
```

Open `http://localhost:8000/`. The health check is available at
`/api/health`. The `.local` volume preserves the prospective ledger and local
retrieval index across container restarts. Configure provider and SMTP
environment variables only when those integrations are required.

For a public domain set `RR_APP_ORIGIN=https://your-domain.example` so host
validation accepts that domain, and terminate HTTPS at the hosting proxy.
Private `.local` files and environment settings are excluded from the build
context. New volumes start with an empty prospective ledger; the status API
initializes the discovery schema. Optional RAG models need their own setup in
the persistent volume. Docker is not installed on the development laptop, so
the container build must be verified on a Docker-capable runner before release.

Public hosting still requires the operator's chosen host, domain and secrets;
the application itself is packaged and health-checked for deployment.
