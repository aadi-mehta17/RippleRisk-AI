# RippleRisk deployment

The repository includes a production-oriented container definition. Build the
frontend first with `npm.cmd --prefix frontend/web run build`, then build and
run the API container:

```bash
docker build -t ripplerisk:local .
docker run --rm -p 8000:8000 -v ripplerisk-data:/app/.local ripplerisk:local
```

Open `http://localhost:8000/`. The health check is available at
`/api/health`. The `.local` volume preserves the prospective ledger and local
retrieval index across container restarts. Configure provider and SMTP
environment variables only when those integrations are required.

Public hosting still requires the operator's chosen host, domain and secrets;
the application itself is packaged and health-checked for deployment.
