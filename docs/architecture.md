# Architecture

Stock Agent Lab is a single-computer, local-only application. React calls FastAPI on loopback; FastAPI owns all provider, analysis, persistence, prediction, risk and paper-execution behavior.

```text
React (127.0.0.1:5173)
  -> FastAPI (127.0.0.1:8100)
     -> MarketDataAgent -> FeatureAgent -> ScreenerAgent -> PredictionAgent
     -> PortfolioAgent -> RiskAgent -> ExecutionAgent(PaperBroker only)
     -> PostgreSQL: operations / Parquet: time series and features
```

`PredictionAgent` has no dependency on a broker. `RiskEngine` is mandatory before paper execution. `DisabledLiveBroker` is the only live implementation and rejects every method with `LIVE_TRADING_DISABLED`.

There is no mobile integration, shared database, network binding, cloud deployment or external authentication surface.

