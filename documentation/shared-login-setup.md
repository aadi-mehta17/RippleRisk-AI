# Shared login: what works and what needs the owner

Email/password login is implemented and public accounts are retained across
server and tunnel restarts. Use the account created on the public dashboard;
the original private local accounts are intentionally separate. The URL may
change when the free tunnel restarts, but the account database stays the same.

Backups live in that public instance's ignored `.local/backups/` directory.
Source updates do not overwrite its `.local` state. A disposable account test
verified persistence across app restart; Chrome verified login, save/reload and
refresh with unsaved changes. No real Google consent or SMTP delivery is claimed
for the public instance before the owner configures those services.

## Google sign-in

1. Sign into Google Cloud Console using the account that will own the public app.
2. Configure the OAuth consent screen and a Web application client. Add test
   users if the app is in testing. Follow Google's current domain requirements.
3. Run this from the project directory; it prints the current exact callback:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\Configure-RippleRiskShare.ps1 -Provider Google
   ```

4. Register the printed redirect URI, ending in `/api/auth/google/callback`,
   and enter the dedicated public client settings into the hidden prompts.
5. Apply with `Share-RippleRisk.ps1 -RestartServer`. That retains the active
   tunnel and the public accounts. Test the real consent/login in the browser.

When the temporary tunnel changes, Google configuration for the previous origin
is not reused. Register the new callback and rerun the setup, or first use a
stable hosting address. The application cannot create a Google project or grant
the owner's consent on its own. Don't paste secrets into chat or GitHub.

## Public email verification and recovery

Run the same command with `-Provider Email` and supply a public sender you
authorize, its TLS SMTP hostname/port and any required app credential. Apply
with `-RestartServer`, request verification in Profile and confirm receipt.
Recovery requires a verified address. The worker sends only opted-in saved-close
watchlist alerts; this is not a real-time alert service.

Both providers use `.local/share-provider-settings.clixml`, encrypted for the
current Windows user. The private `.local/provider-settings.clixml` is never
read by the public sharing scripts. Broker settings are not accepted there.

Reference: [Google web-server OAuth requirements](https://developers.google.com/identity/protocols/oauth2/web-server).
