"""Export an allowlisted frontend and the registered FastAPI OpenAPI contract.

This reads committed frontend files and app.openapi(); it never starts the app
lifespan, queries an account database, or reads provider settings.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUTPUT = ROOT / "output" / "v0"
PREFIX = "frontend/web/"
ROOT_FILES = {
    ".env.example", ".gitignore", "index.html", "package.json",
    "pnpm-lock.yaml", "tsconfig.json", "vite.config.ts",
}
DIRECTORIES = {"src", "public", "scripts", "tests"}
SECRET_PATTERNS = [
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    r"GOCSPX-[A-Za-z0-9_-]{10,}",
    r"gh[pousr]_[A-Za-z0-9]{20,}",
    r"AKIA[0-9A-Z]{16}",
]

GUIDE = """# RippleRisk AI: frontend handoff for v0

Read this before editing. This ZIP contains the existing connected frontend,
not a new standalone backend. Use it with the accompanying
RippleRisk-Backend-OpenAPI.json and the owner's detailed redesign prompt.

## What to preserve

- React19, TypeScript, Vite8, Tailwind4, existing fonts and icon/chart/network
  dependencies. The package.json and pnpm lockfile are the build authority.
- src/main.tsx mounts App.tsx. App.tsx is the current connected entry point.
  LocalApp.tsx is an earlier alternative, not the current entry point.
- src/local.ts contains the main same-origin /api request helper, workspace
  snapshot types and the exchange-record-to-display adapter.
- App.tsx and EntryFlow.tsx implement session checks, account workspace saves,
  workspace revisions, OAuth entry, email verification and recovery.
- ExchangePortfolio.tsx, Markets.tsx, Research.tsx and ProviderTools.tsx contain
  current connected feature adapters. Workspace.tsx defines navigation/routes.
- Preserve source dates, missing values, source citations, account ownership,
  pending/error states and unsaved-change handling.
- Account workspace state is saved through /api/auth/workspace. Do not replace
  this with unauthenticated global portfolio storage.

## Important legacy distinction

src/market-api.ts and parts of contracts.ts describe an earlier separate demo
API. They are NOT authoritative descriptions of every current backend route.
Some draft contracts in those files are intentionally not connected.

For example, the real GET /api/stocks returns a paginated object containing
total, offset and items, not the plain Stock[] array expected by the earlier
demo adapter. The real GET /api/workspace supplies coverage and catalog items.
GET /api/stocks/{security_id}/history uses the backend's actual history shape
and series parameter. Do not fabricate OHLC values from closing prices.

Do not assume /api/predict or /api/stocks/{id}/financials exists. Check the
provided OpenAPI paths before adding calls. Keep fictional examples clearly
separate from saved exchange and historical research data.

## OpenAPI scope

The JSON is exported directly from src.web.app.openapi(), including registered
account, provider, market, analysis and research routes. No server startup,
credentials, live responses or account data were needed to export it.

Request bodies and parameters are defined where the backend declares them.
Many response handlers have no explicit response_model, so their OpenAPI
response schemas are intentionally broad. Use the supplied connected frontend
types and adapters for those responses. Do not interpret an empty response
schema as permission to invent fields or backend features.

Cookie sessions and same-origin checks are implemented by backend helpers and
are not fully expressed as OpenAPI security schemes. Preserve existing flows.
Google provider availability comes from /api/auth/providers; secrets remain
on the backend. Public sharing URLs can change. Never hardcode a tunnel URL.

Holdings have two representations: frontend holdings can contain shares and
optional cost, while analysis Allocation bodies map ISIN to positive current
holding value in INR. Preserve explicit existing conversion and missing-price
checks. Do not post share counts as rupee allocations.

## Build and preview

Use Node22.12+ and pnpm10.34.3:

    pnpm install --frozen-lockfile
    pnpm verify
    pnpm dev

Vite defaults to http://127.0.0.1:5173. pnpm verify runs TypeScript, frontend
tests and the production build. The ZIP intentionally excludes dependencies
and dist; install/build them in the preview environment.

The connected entry point needs a same-origin /api backend. For an isolated
v0 preview, implement a clearly labelled fixture adapter or a documented
development proxy when a backend is available. Treat absent backend access
as disconnected. Never simulate a successful login or save as a real one.

The provided .env.example is a public legacy catalog-mode template. Its
VITE_DATA_MODE and VITE_API_BASE_URL affect the older market adapter; they
do not redirect every request made by App.tsx or src/local.ts. Editing them
alone does not make the entire connected app work against a remote backend.

Once the owner approves the design, the generated frontend will be reviewed
and integrated with the existing FastAPI server. No deployment or backend
replacement is needed for this design handoff.

## Export contents and limits

Included: committed source, static public assets/research examples, bundled
fonts/licenses, lockfile, build configuration and existing frontend tests.
Research CSV/JSON files in public are already public project artifacts.

Excluded: .git, node_modules, dist, .local, real .env files, account databases,
personal holdings, provider credentials, OAuth secrets and server-side code.
This package supplies source and contracts, not a standalone functioning
financial backend. Existing legacy/demo components remain labelled for review.
"""


def assert_clean(name, payload):
    text = payload.decode("utf-8", errors="ignore")
    if any(re.search(pattern, text) for pattern in SECRET_PATTERNS):
        raise ValueError("Credential-like content detected in " + name)


def export():
    from src.web import app

    OUTPUT.mkdir(parents=True, exist_ok=True)
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    names = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", "HEAD", "--", "frontend/web"],
        cwd=ROOT).decode("utf-8").splitlines()
    members = {}
    for name in names:
        relative = name.removeprefix(PREFIX)
        path = PurePosixPath(relative)
        if relative not in ROOT_FILES and path.parts[0] not in DIRECTORIES:
            continue
        if any(part in {".local", ".git", "node_modules", "dist", "build"}
               for part in path.parts):
            raise ValueError("Unexpected export path")
        if any(part.startswith(".env") for part in path.parts) and relative != ".env.example":
            raise ValueError("Private environment file in export")
        mode = subprocess.check_output(
            ["git", "ls-tree", "HEAD", "--", name], cwd=ROOT).decode().split()[0]
        if mode == "120000":
            raise ValueError("Symlinks require separate review")
        payload = subprocess.check_output(["git", "show", "HEAD:"+name], cwd=ROOT)
        assert_clean(relative, payload)
        members[relative] = payload

    required = {"src/App.tsx", "src/main.tsx", "src/local.ts", "package.json", "pnpm-lock.yaml"}
    if not required.issubset(members):
        raise ValueError("Incomplete frontend export")
    members["README.md"] = GUIDE.encode("utf-8")
    members["EXPORT-INFO.json"] = (json.dumps({
        "source_commit": head,
        "scope": "Allowlisted committed frontend only; no private workspace state",
        "readme": "Current integration handoff replaces the outdated demo README in this export only",
    }, indent=2)+"\n").encode()

    target = OUTPUT / "RippleRisk-Clean-Frontend.zip"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name, payload in sorted(members.items()):
            archive.writestr(name, payload)

    schema = app.openapi()
    if not {"/api/auth/login", "/api/auth/workspace", "/api/workspace",
            "/api/provider/research", "/api/simulate/shock"}.issubset(schema["paths"]):
        raise ValueError("Incomplete backend OpenAPI export")
    schema_path = OUTPUT / "RippleRisk-Backend-OpenAPI.json"
    payload = (json.dumps(schema, indent=2, ensure_ascii=False)+"\n").encode("utf-8")
    assert_clean(schema_path.name, payload)
    schema_path.write_bytes(payload)
    (OUTPUT / "README-for-v0.md").write_text(GUIDE, encoding="utf-8")

    # Verify the actual saved files, not just the in-memory inputs.
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != set(members):
            raise ValueError("Archive integrity check failed")
        for name in members:
            if archive.read(name) != members[name]:
                raise ValueError("Archive member changed")
    saved = json.loads(schema_path.read_text(encoding="utf-8"))
    registered = {route.path for route in app.routes if getattr(route, "include_in_schema", False)}
    if set(saved["paths"]) != registered:
        raise ValueError("Schema does not match registered API routes")
    if hashlib.sha256((ROOT / "src/web.py").read_bytes()).digest() != hashlib.sha256(
            subprocess.check_output(["git", "show", "HEAD:src/web.py"], cwd=ROOT)).digest():
        # Git may normalize Windows line endings; compare text before rejecting.
        live = (ROOT / "src/web.py").read_text(encoding="utf-8")
        committed = subprocess.check_output(["git", "show", "HEAD:src/web.py"], cwd=ROOT).decode()
        if live.replace("\r\n", "\n") != committed.replace("\r\n", "\n"):
            raise ValueError("Backend entry differs from the recorded commit")
    record = {
        "source_commit": head,
        "frontend_files": len(members),
        "api_paths": len(saved["paths"]),
        "api_operations": sum(1 for value in saved["paths"].values() for method in value
                              if method in {"get", "post", "put", "patch", "delete"}),
        "openapi_version": saved["openapi"],
        "archive_integrity": "passed",
        "registered_route_coverage": "passed",
        "private_state_included": False,
        "files": {path.name: {"bytes": path.stat().st_size,
                              "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                  for path in [target, schema_path]},
    }
    (OUTPUT / "export-manifest.json").write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    export()
