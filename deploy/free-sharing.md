# Free clean-copy sharing

The user approved Cloudflare Quick Tunnel publication of a separate clean
copy, excluding existing accounts, portfolios and private provider credentials.

`scripts/Share-RippleRisk.ps1` initially creates an archive of the public Git source,
copies the built frontend, public issuer passage index and MiniLM weights,
and starts a separate server on loopback port 5190. It does not copy account
databases, provider settings, backups or logs. The sharing process clears all
inherited `RR_*` values before setting its public origin and local model name.
Google and SMTP stay disabled until dedicated public settings are supplied.
Private broker integrations remain excluded.

Run the script after placing the checksum-verified official Windows
`cloudflared.exe` in `.local/cloudflared`. The active URL and process IDs are
saved privately in `.local/share-state.json`. Existing active sharing reuses
that URL. `scripts/Share-RippleRisk.ps1 -Stop` ends sharing without stopping
the normal dashboard. Subsequent starts reuse the same approved public instance
and its accounts. The temporary URL changes when the tunnel restarts, but
public accounts and saved work remain. Original private accounts stay separate.

Use `scripts/Share-RippleRisk.ps1 -Update` after committing and rebuilding to
update public code without overwriting its `.local` state. `-RestartServer`
restarts only the application and retains the current tunnel URL. Process
identity is checked before any stop; stale process IDs are not trusted.

If a live tunnel process loses its registration, startup detects the
`Tunnel not found` error and creates a replacement link. Use `-RestartTunnel`
for an explicit tunnel/server restart. Log paths and partial startup state are
retained atomically for scheduled retries; an initially empty log is handled.
An existing route is checked before reuse. A registered tunnel may still wait
for DNS propagation, so a printed URL alone does not prove public availability.
Run `scripts/Show-RippleRiskShareSetup.ps1` for the current address, callback
and credential-free provider status. The latest recovery retained accounts and
later passed a real public HTTP health check.

The instance checks the expected public GitHub repository every 15 minutes.
Only committed `data/` and `models/` files are synchronized. Incoming market
files are validated; failed imports restore previous files. The SQL market
rebuild retains account tables. A process lock prevents overlapping runs.
The public ledger, filing index and configured saved-close email alerts are
maintained inside this instance. Failed steps retain prior records and are
reported at `/api/sharing/status`; no provider settings or error secrets are
returned. Source failures are retried rather than filled with invented data.

The worker also fetches official saved-close archives independently every cycle,
including when Git has not changed. Newer local closing dates survive an older
upstream snapshot; a Git outage is reported separately and does not block the
exchange-source check. Status includes actual per-venue price dates and source
availability. The completed-weekday/19:00 IST convention does not infer exchange
holidays. A changed price date runs dependent evaluation jobs. Classifications
and account tables are retained; failed imports restore the prior market-file
snapshot. These are end-of-day prices, not a live feed.

Open browsers check snapshot revisions every minute and refresh changed data
without reloading the entire app or discarding unsaved workspace edits.
`Refresh saved prices` also reloads the saved snapshot. This is not live pricing.

Verified rolling SQLite backups are kept under the public instance's own
`.local/backups/`. Two weekly generations are retained. Recovery was tested on
a disposable backup copy, not by replacing the running user database.

`scripts/Register-RippleRiskShare.ps1` installs an ordinary-user Windows logon
task that starts sharing after Windows sign-in. It does not make the laptop
an always-on cloud host. Run the sharing script to print the new current link.
The owner explicitly approved this task. It is enabled, uses an interactive
ordinary-user logon trigger, and a manual verification run returned result 0.
It starts the clean dashboard and public tunnel after Windows sign-in; it does
not start before sign-in or keep the laptop awake. Disable it with
`Disable-ScheduledTask -TaskName 'RippleRisk Public Dashboard'` if needed.

For Google, use `scripts/Configure-RippleRiskShare.ps1 -Provider Google`.
It prints the exact current redirect URI and stores only newly supplied public
client settings using Windows-user encryption in a separate ignored file.
A changed tunnel origin disables unmatched Google settings until the registered
redirect is updated. `-Provider Email` configures a separately authorized sender.
After updating the existing client's callback in Google Console, use
`scripts/Configure-RippleRiskShare.ps1 -Provider Google -UseExistingGoogleClient`
to update only the local origin while retaining that public client's encrypted
credentials. This does not create a client or change the Google Console itself;
it refuses to proceed if a public client has not already been configured.
Apply either with `Share-RippleRisk.ps1 -RestartServer`. The private provider
settings file is never imported by these scripts. Provider account sign-in,
OAuth app creation and authorization of a public sender need the owner.

This is temporary sharing, not an always-on cloud deployment. Keep this laptop
awake, online and running the tunnel. Another laptop needs only a browser.
Visitors create a new password login. No original credentials are transferred.

Reference: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/

A release can copy a new committed data/model snapshot before the background sync compares files. The worker now records `source_snapshot_changed` independently of `changed_files`, so discovery, RAG and opted-in alerts still run for that newly observed snapshot even when the files already match. Unchanged snapshots reset that flag and retain the normal skip behavior.
