# Free clean-copy sharing

The user approved Cloudflare Quick Tunnel publication of a separate clean
copy, excluding existing accounts, portfolios and private provider credentials.

`scripts/Share-RippleRisk.ps1` creates a fresh archive of the public Git source,
copies the built frontend, public issuer passage index and MiniLM weights,
and starts a separate server on loopback port 5190. It does not copy account
databases, provider settings, backups or logs. The sharing process clears all
inherited `RR_*` values before setting its public origin and local model name.
Google, SMTP and private broker integrations remain disabled in this copy.

Run the script after placing the checksum-verified official Windows
`cloudflared.exe` in `.local/cloudflared`. The active URL and process IDs are
saved privately in `.local/share-state.json`. Existing active sharing reuses
that URL. `scripts/Share-RippleRisk.ps1 -Stop` ends sharing without stopping
the normal dashboard. Restarting creates a new URL and a fresh clean account
database. Accounts created on an earlier clean copy are not migrated.

This is temporary sharing, not an always-on cloud deployment. Keep this laptop
awake, online and running the tunnel. Another laptop needs only a browser.
Visitors create a new password login. No original credentials are transferred.

Reference: https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/
