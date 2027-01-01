# Draft inquiry: zero-cost NSE/BSE display permission

Prepared 1 January 2027. **Draft only; not sent.** Do not include credentials,
account identifiers, portfolios or personal user information.

Subject: Confirm zero-cost live NSE/BSE data permission for RippleRisk research dashboard

Hello,

RippleRisk is a student-built Indian-equity research dashboard. It includes
stock tables/charts, saved watchlists and portfolios, source-grounded document
Q&A, supplier-network analysis, hypothetical disruption scenarios and
experimental predictions compared with historical baselines. It is accessible
to other signed-in users through a laptop-hosted HTTPS tunnel. It does not
execute trades. We need true-live NSE and BSE equity prices, with no charges to
the project owner and no trial expiry.

Before we connect an API, could you please confirm:

1. Is this specific use permitted, including displaying quotes to other users
   and using them in portfolio valuations, screening and opt-in price alerts?
2. Can you provide the relevant provider/exchange permission or agreement, and
   explain the applicable regulatory category given the research, education and
   prediction features? In particular, how does the SEBI 8 May 2026 circular on
   educational price-data use affect this application and its saved-close data?
3. Are both NSE and BSE cash-equity segments covered? What instrument exclusions,
   exchange timestamps, documented latency and market-status fields apply?
4. Are subscription, exchange, display, per-user, API and infrastructure fees
   all zero indefinitely? If this depends on a waiver, what is its duration and
   what happens when it ends? Please distinguish a free trial from continuing
   permission.
5. May one dedicated read-only service connection serve the users, or must each
   user authorize their own account? What onboarding and account requirements
   apply? We will not share a personal broker credential among users.
6. What are the request/subscription limits, simultaneous-user limits, permitted
   caching/retention, attribution and audit requirements? Are live SSE/WebSocket
   redistribution and historical storage permitted?
7. Are temporary changing Cloudflare HTTPS domains allowed? Can a permitted
   origin be updated when the tunnel changes?
8. Which documented read-only API/stream and authentication flow should be used,
   and what renewal, reconnect and revocation requirements apply?

If this arrangement is unavailable, please confirm that explicitly. We will
not treat personal-use API access or a free software package as permission to
redistribute exchange prices.

Thank you.
