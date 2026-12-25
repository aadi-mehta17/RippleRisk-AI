"""Evaluate opt-in watch thresholds using the latest stored exchange closes."""
import argparse
from contextlib import closing
import json
import logging
import smtplib

from .account_delivery import mail_config
from .accounts import initialize_accounts
from .storage import DB, connect
from .web import catalog

LOGGER = logging.getLogger(__name__)


def matching_alerts(workspace, snapshot):
    by_isin = {row["isin"]: row for row in snapshot["items"]}
    dates = snapshot["coverage"]["venue_end"]
    found = {}
    for watchlist in workspace.get("watchlists", []):
        for isin, rule in watchlist.get("alerts", {}).items():
            if isin not in watchlist.get("symbols", []):
                continue
            row = by_isin.get(isin)
            venue = next((venue for venue in ("NSE", "BSE") if row and row["quotes"].get(venue)), None)
            if not venue:
                continue
            quote = row["quotes"][venue]["price"]
            direction, target = rule["direction"], rule["target"]
            if (direction == "above" and quote >= target) or (direction == "below" and quote <= target):
                day = dates[venue]
                key = f"{day}:{venue}:{isin}:{direction}:{float(target)}"
                symbol = row["nse"] or row["bse_symbol"] or row["bse"] or isin
                found[key] = f"{symbol} · {venue} close on {day}: INR {quote:,.2f} ({direction} INR {target:,.2f})."
    return found


def deliver(db, preferences, snapshot, mail, send=False):
    if send and not mail:
        raise RuntimeError("SMTP delivery is not configured")
    pending = delivered = failed = 0
    for row in preferences:
        owner = row["id"]
        triggered = matching_alerts(json.loads(row["body"]), snapshot)
        unsent = {event: line for event, line in triggered.items()
                  if not db.execute("SELECT 1 FROM email_alert_delivery WHERE owner=? AND event=?",(owner,event)).fetchone()}
        pending += len(unsent)
        if not send or not unsent:
            continue
        # Reserve each event before delivery so overlapping CLI jobs do not both send.
        with db:
            claimed = [key for key in unsent if db.execute(
                """INSERT OR IGNORE INTO email_alert_delivery
                   SELECT ?, ? WHERE EXISTS(
                     SELECT 1 FROM email_alert_preferences WHERE owner=? AND enabled=1
                   )""",(owner,key,owner)).rowcount]
        if not claimed:
            continue
        try:
            mail.send(row["email"],"RippleRisk watchlist thresholds",
                      "Thresholds met in saved exchange closes:\n\n" +
                      "\n".join(unsent[key] for key in claimed) +
                      "\n\nThis alert uses stored closes. Manage email delivery in RippleRisk Notifications.")
            delivered += len(claimed)
        except (OSError, ValueError, smtplib.SMTPException):
            with db:
                db.executemany("DELETE FROM email_alert_delivery WHERE owner=? AND event=?",
                               [(owner,key) for key in claimed])
            failed += len(claimed)
            LOGGER.warning("An alert email failed. Check SMTP settings before retrying.")
    return {"pending":pending,"delivered":delivered,"failed":failed}


def run(send=False):
    initialize_accounts(DB)
    with closing(connect(DB)) as db:
        stamp=db.execute("SELECT version FROM snapshot").fetchone()[0]
        preferences=db.execute("""SELECT a.id,a.email,w.body FROM accounts a
            JOIN verified_emails v ON a.id=v.owner
            JOIN account_workspaces w ON a.id=w.owner
            JOIN email_alert_preferences p ON a.id=p.owner WHERE p.enabled=1""").fetchall()
        return deliver(db,preferences,json.loads(catalog(stamp)),mail_config(),send)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--send",action="store_true",help="Send alerts to verified recipients who opted in")
    print(run(parser.parse_args().send))
