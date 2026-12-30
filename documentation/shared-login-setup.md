# Exact owner steps for public Google login and email

The current shared instance has passed live Google linking/Google-only login and real Gmail Inbox delivery of both a test message and a password-recovery message. See `public-auth-validation.json`. These instructions remain the reconfiguration guide when the tunnel or sender changes.

Password login and saved public accounts already work. The original private
installation's providers do not configure the clean public copy. Authorize the
public settings below. Keep secrets out of chat and GitHub.
The approved login update always shows **Forgot password?**. If public email
delivery is unavailable, opening recovery explains that limitation; the visible
link does not itself enable SMTP. Setup diagnostics stay off the sign-in form.

Open PowerShell in `C:\Users\Shefa\Desktop\AI-ML Project` for these commands. Run the scripts directly in that window. This avoids launching a different PowerShell major version with incompatible inherited module paths. The configuration script imports encryption/storage modules before asking for any secret, so a module problem fails before entry.

## 1. Print the current address and callback

```powershell
& .\scripts\Show-RippleRiskShareSetup.ps1
```

Copy the printed Google redirect URI exactly. It is the current HTTPS dashboard
address followed by `/api/auth/google/callback`. Restarting the tunnel can change
it. This status command reads no credentials.

## 2. Create the public Google client

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create or
   select a project dedicated to RippleRisk's shared dashboard.
2. Open **Google Auth Platform > Branding**. Enter `RippleRisk AI`, your support
   email and developer contact email.
3. Under **Audience**, use the external/testing setup for a demo shared with
   other Google accounts. Add your own address and each intended tester under
   **Test users**. Personal-mode applications only work for their owner. For the current basic `openid email` sign-in request, Google documents an exception to the Testing user-list and seven-day-expiry restrictions; adding broader scopes removes that exception. See [Manage App Audience](https://support.google.com/cloud/answer/15549945?hl=en).
4. Under **Data Access**, configure only `openid` and `email`. This application
   does not need Gmail inbox access for login.
5. Under **Clients**, create a **Web application** OAuth client. Add the exact
   printed callback under **Authorized redirect URIs**. A JavaScript origin
   does not replace the server callback.
6. Save the client ID and secret securely. If Google requests domain verification
   or rejects the temporary host, resolve that owner/domain setup before claiming
   success. Only a real consent/login test proves it works.

See Google's [Auth Platform setup](https://support.google.com/cloud/answer/15544987?hl=en)
and [web-server client instructions](https://developers.google.com/identity/protocols/oauth2/web-server#creatingcred).

## 3. Enter and apply public Google settings locally

```powershell
& .\scripts\Configure-RippleRiskShare.ps1 -Provider Google
& .\scripts\Share-RippleRisk.ps1 -RestartServer
```

Enter the dedicated public client ID and secret in the hidden prompts. Windows
user encryption protects `.local/share-provider-settings.clixml`. The server
restart retains the current tunnel and public accounts.

Sign into your public account with its password, save edits, then open
**Settings > Profile > Connect Google account**. Select the Google account with
the same email. Confirm connected status, sign out, and test **Continue with Google**.
This links the existing public account; the private account/portfolio is not copied.

When the tunnel address changes, register the new callback and rerun public
Google configuration. A stable host avoids repeated changes.

## 4. Authorize a free public email sender

For a Gmail sender you control, enable **2-Step Verification**, then create an
app password named `RippleRisk public dashboard` at
[Google App Passwords](https://myaccount.google.com/apppasswords).
A dedicated sender can keep it separate from your personal mailbox.
Google explains the [2-Step Verification requirement and account restrictions](https://support.google.com/mail/answer/185833?hl=en).
If App Passwords is unavailable, resolve the account restriction or use an
authorized SMTP provider supporting implicit TLS.

```powershell
& .\scripts\Configure-RippleRiskShare.ps1 -Provider Email
```

Enter these values at the hidden prompts for Gmail:

| Prompt | Value |
| --- | --- |
| Public SMTP hostname | `smtp.gmail.com` |
| Direct TLS port | `465` |
| Verified public sender address | Your full sender Gmail address |
| SMTP username | The same full Gmail address |
| SMTP app password | The app password, without display spaces |

Use the app password, not the ordinary Google password. This adapter uses direct
TLS, not port 587/STARTTLS. Google's [SMTP reference](https://developers.google.com/workspace/gmail/imap/imap-smtp)
lists port 465 for implicit TLS. Gmail's account limits apply; this is a demo
sender rather than a bulk delivery service.

Apply the settings:

```powershell
& .\scripts\Share-RippleRisk.ps1 -RestartServer
```

In the public dashboard, open **Settings > Profile > Send verification link**.
Open the received message and follow its link; check Spam if needed. Links expire
in 30 minutes. Confirm that Profile shows a verified address. Then test **Forgot
password** from a signed-out/private browser session. Optional email alerts use
saved closes, not live prices.

## What to tell me afterward

Tell me which real checks passed: Google connection/login, verification message
received, verification completed, and reset message received. For a failed step,
share only the visible error text with secrets, codes and tokens removed.
Provider flags prove configuration presence, not consent or inbox delivery.

Public settings never import `.local/provider-settings.clixml`. Public accounts
and backups stay separate and survive server restarts.

New Google users can enter directly without password signup. A pre-existing password account requires a one-time authenticated Google link to preserve its identity and workspace; subsequent Google-only logins work. The live returning-user path and isolated new-Google-user path were both checked.
