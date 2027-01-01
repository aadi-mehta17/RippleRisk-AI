# True-live NSE/BSE feed investigation

Requirement: free, true-live NSE and BSE quotes on a dashboard shared with other
users. Delayed or EOD data is not an accepted substitute. No personal broker
credential is to be copied into the public instance.

| Source | Finding from provider documentation | Decision |
| --- | --- | --- |
| Upstox | APIs are free for account holders; API usage policy excludes showing market data to website/app users | Does not meet public-display requirement under the published personal terms |
| Angel One SmartAPI | FAQ describes free API access; provider moderator explicitly rejects redistribution in a multi-user application question | Does not meet this requirement without a separate permitted arrangement |
| FYERS | Standard access is free for clients. Current terms describe platforms for FYERS clients with required exchange/statutory approvals, restrict third-party API use and restrict exchange-data purposes | No authorization for this independent shared research dashboard established; do not treat a personal account as public-display permission |
| Dhan | Free trading API is distinct from the paid data API; provider lists market data from INR 499 plus tax per month | Excluded by the free-only constraint |
| Twelve Data | Listed India exchange offering is EOD with paid individual/business plans; personal free access is not public-display permission | Does not meet the requirement |
| TradingView widgets | Widget availability and exchange latency differ; no verified true-live NSE/BSE widget satisfying this requirement | Not added as a substitute |
| Direct exchange feed | Exchange subscription products exist | No free public-display arrangement verified |

Primary sources:

- [Upstox API usage](https://upstox.com/developer/api-documentation/api-usage-policy/)
- [SmartAPI FAQ](https://smartapi.angelone.in/faq)
- [SmartAPI provider response on multi-user redistribution](https://smartapi.angelbroking.com/smartapi/forum/topic/5758/smartapi-live-market-data-permission-for-multi-user-application/2?lang=en-GB)
- [FYERS free Standard access and account requirement](https://support.fyers.in/portal/en/kb/articles/does-fyers-charge-any-subscription-fees-for-trading-api)
- [FYERS API terms](https://fyers.in/terms-and-conditions-api)
- [Dhan subscription plans](https://blog.dhan.co/support/platforms/dhanhq-api/what-are-the-available-api-subscription-plans-and-how-can-i-subscribe-to-them/)
- [Twelve Data India exchange coverage](https://twelvedata.com/exchanges?country=India)
- [Twelve Data plan usage](https://twelvedata.com/pricing)
- [TradingView widget data FAQ](https://www.tradingview.com/widget-docs/faq/data/)
- [TradingView widget market coverage](https://www.tradingview.com/widget-docs/markets/asia-pacific/)
- [NSE real-time subscription products](https://www.nse.in/static/market-data/real-time-data-subscription)

## Exact remaining confirmation

### 1 January 2027: private streaming option rechecked

Upstox's current Analytics Token documentation describes a free, read-only,
one-year token supporting market quotes and WebSocket access without a static
IP for market-data APIs. Its V3 feed supports streaming updates. This is a
concrete candidate for an owner's private instance, subject to account
authorization, token availability, actual instrument coverage and operational
testing. Starting/reconnecting a feed when Windows signs in is technically
separate from obtaining authorized data access.

The current usage policy still prohibits showing those quotes to other website
users, including free and educational platforms. This is not a verified free
public redistribution solution. No broker credential was requested in chat,
no live quote connection was enabled, and the shared dashboard still uses
recorded exchange closes. Existing private quote panels can request supported
configured providers; that does not make the public exchange-close catalog live.

Sources: [Analytics Token](https://upstox.com/developer/api-documentation/announcements/analytics-token/),
[V3 streaming](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/),
[usage policy](https://upstox.com/developer/api-documentation/api-usage-policy/).

No paid resource was provisioned and no provider was contacted on the owner's
behalf. If the owner wants to approach a candidate provider, ask:

> Can a student research dashboard display your true-live NSE and BSE prices to
> its signed-in users at no cost, without trading? Please confirm redistribution
> permission, latency, both exchange segments, allowed domains, request limits,
> account requirements and whether individual users must connect their own accounts.

Public access being reachable or a private API call returning a quote does not
answer that question. A positive provider response may unblock a dedicated
read-only adapter; it must still be tested for timestamps, missing listings,
stale data, reconnects and rate limits. Current portfolio valuations remain on
saved closes until that separate end-to-end work is complete.

### Additional primary-source check — 1 January 2027

No qualifying free public true-live feed was established in this check. This is
an unresolved requirement, not a claim that every possible negotiated agreement
has been ruled out. No provider was contacted, subscription activated, account
created or personal credential moved into the public instance.

| Additional candidate | Verified distinction | Result for this dashboard |
| --- | --- | --- |
| [TrueData Market Data API](https://www.truedata.in/market-data-apis) | Public/client website display requires prior written approval from both the exchanges and TrueData, with separate licensing. A free trial or free workspace does not establish those rights | No permanent free public-display arrangement verified |
| [QuantXpress QXMarket](https://quantxpress.com/products/qxmarket) | The free offering is API technology for exchange members/brokers; its FAQ directs users to their broker for portal access | No free exchange-data licence or permission for this project established |
| [NSE data usage policy](https://nseindia.in/static/market-data/nse-data-policy) | Subscription agreements specify intended use and dissemination; redistribution is limited to what the relevant agreement permits | Merely reaching an endpoint does not establish permission to display the results |

FYERS was re-read rather than relying on the earlier short description. Its
current clauses 2, 8, 9 and 11 describe a regulated client-platform context,
FYERS-client end users, approval requirements and use restrictions. They do not
establish permission for this standalone research service. The matrix above
has been corrected accordingly; no exception is assumed.

#### Educational use needs its own scope confirmation

The [SEBI circular of 8 May 2026](https://www.sebi.gov.in/legal/circulars/may-2026/norms-for-sharing-and-usage-of-price-data-for-educational-purposes_101293.html),
also [forwarded by NSE](https://nsearchives.nseindia.com/content/circulars/COMP74156.pdf),
sets a 30-day lag for educational sharing/use, effective 1 July 2026, with a
specific NISM simulation-lab exception. Its revised FAQ addresses education
involving security names and future-price/advice/recommendation content.
An educational project description therefore does not establish eligibility
for a live-feed exemption. Some vendor pages still describe older lag rules;
those descriptions should not override the circular.

This is a scoped source finding, not a legal classification of RippleRisk or a
conclusion that every market-data use falls under the same provision. A provider
and the relevant exchanges must confirm the permitted category, data age,
display rights and predictive/research use for this actual application. That
scope check also matters for the current saved-close display; its public
availability alone does not prove a redistribution licence. Existing display
behavior was not changed during this investigation.

#### What is needed before integration can be completed

1. Written confirmation of a genuinely zero-cost arrangement covering both NSE
   and BSE equity prices, shared signed-in users, the actual research/prediction
   features and the applicable exchange/regulatory category. A generic API key
   or trial is insufficient. The prepared [provider inquiry](live-feed-provider-inquiry.md)
   captures the unanswered questions and has not been sent.
2. Any required provider account authorization performed by the owner. Enter
   read-only credentials through a secure local setup, never chat or GitHub.
   No new credentials are needed from the owner until an eligible arrangement
   is established.
3. Provider-specific implementation and verification: exact venue/instrument
   mapping, trade timestamps versus receipt time, missing/halted instruments,
   quotas, stream reconnect/backoff, expired-token handling, restart recovery,
   and separation of current quotes from saved historical closes.
4. Verify downstream portfolio values, screening and alerts against the same
   quote timestamps. Existing daily-close calculations cannot be called live
   merely because a separate quote card updates.

The Windows sign-in starter and public maintenance already run independently
of a live-feed licence. Neither faster polling nor a laptop staying on converts
saved exchange closes into true-live quotes. No unused provider adapter was
added before the provider, transport and permitted scope are known.

### Continued search — 1 January 2027

[Global Datafeeds' trial page](https://globaldatafeeds.in/take-a-free-trial-of-our-products/)
advertises an activation-based trial and links separately to an API trial.
It does not establish an indefinitely free public-display arrangement. An
ordinary direct request to its homepage returned HTTP 403; that response was
recorded without bypassing access restrictions.

[iCharts' broker integration page](https://www.icharts.in/opt/Brokers.php)
advertises zero API charges and subscriptions conditional on referral-account
trading thresholds. Those conditions do not establish a free redistribution
licence for RippleRisk, and executing trades to qualify would not satisfy this
project's requested zero-cost, read-only arrangement. Neither candidate was
connected, registered for a trial or contacted. No new qualifying feed was
verified in this continuation.
