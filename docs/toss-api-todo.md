# Toss Securities Open API integration TODO

No undocumented endpoint, field, OAuth grant or order API has been invented. `TossMarketDataProvider` deliberately raises `TOSS_API_SPEC_REQUIRED`.

Before enabling market data, verify against the official documentation:

1. OAuth token URL, grant type, scopes, expiry and refresh rules.
2. Official instrument master, daily/intraday candle, quote, calendar and FX endpoints.
3. Exact request/response schemas, pagination, rate limits and market identifiers.
4. Corporate-action and adjusted-price semantics.
5. Error codes, retry rules, maintenance windows and terms for local storage.

Implement an in-memory token manager with redacted HTTP logging. Never persist tokens. Keep `MARKET_DATA_PROVIDER=mock` until contract tests pass. Live order integration is out of scope and must remain disabled.

