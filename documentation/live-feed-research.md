# True-live NSE/BSE feed investigation

Requirement: free, true-live NSE and BSE quotes on a dashboard shared with other
users. Delayed or EOD data is not an accepted substitute. No personal broker
credential is to be copied into the public instance.

| Source | Finding from provider documentation | Decision |
| --- | --- | --- |
| Upstox | APIs are free for account holders; API usage policy excludes showing market data to website/app users | Does not meet public-display requirement under the published personal terms |
| Angel One SmartAPI | FAQ describes free API access; provider moderator explicitly rejects redistribution in a multi-user application question | Does not meet this requirement without a separate permitted arrangement |
| FYERS | Standard access is free for clients; its API terms require written consent for redistribution and public display | No free public-display consent obtained. Provider permission and account authorization would be required |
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
