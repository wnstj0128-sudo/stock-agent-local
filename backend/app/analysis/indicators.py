import polars as pl


def add_indicators(df: pl.DataFrame, benchmark: pl.DataFrame | None = None) -> pl.DataFrame:
    d = df.sort(["symbol", "timestamp"])
    by = "symbol"
    prev_close = pl.col("close").shift(1).over(by)
    delta = pl.col("close").diff().over(by)
    gain = delta.clip(lower_bound=0).rolling_mean(14).over(by)
    loss = (-delta.clip(upper_bound=0)).rolling_mean(14).over(by)
    tr = pl.max_horizontal(pl.col("high") - pl.col("low"), (pl.col("high") - prev_close).abs(), (pl.col("low") - prev_close).abs())
    for n in (5, 20, 60, 120):
        d = d.with_columns(pl.col("close").rolling_mean(n).over(by).alias(f"ma{n}"))
    d = d.with_columns(
        (pl.col("ma5") - pl.col("ma5").shift(5).over(by)).alias("ma5_slope"),
        pl.col("volume").rolling_mean(5).over(by).alias("volume_ma5"),
        pl.col("volume").rolling_mean(20).over(by).alias("volume_ma20"),
        (100 - 100 / (1 + gain / loss.replace(0, None))).alias("rsi14"),
        tr.rolling_mean(14).over(by).alias("atr14"),
    )
    ema12 = pl.col("close").ewm_mean(span=12, adjust=False).over(by)
    ema26 = pl.col("close").ewm_mean(span=26, adjust=False).over(by)
    macd = ema12 - ema26
    mid = pl.col("close").rolling_mean(20).over(by)
    std = pl.col("close").rolling_std(20).over(by)
    d = d.with_columns(macd.alias("macd"), macd.ewm_mean(span=9, adjust=False).over(by).alias("macd_signal"), mid.alias("bb_mid"), (mid + 2 * std).alias("bb_upper"), (mid - 2 * std).alias("bb_lower"), (pl.col("volume") / pl.col("volume_ma20")).alias("volume_ratio"))
    d = d.with_columns((pl.col("macd") - pl.col("macd_signal")).alias("macd_hist"))
    for n in (20, 60, 252):
        d = d.with_columns(pl.col("close").rolling_max(n).over(by).alias(f"high_{n}"), pl.col("close").rolling_min(n).over(by).alias(f"low_{n}"), (pl.col("close") / pl.col("close").shift(n).over(by) - 1).alias(f"return_{n}"))
    d = d.with_columns((pl.col("close") / pl.col("close").shift(1).over(by) - 1).alias("return_1"), (pl.col("close") / pl.col("close").shift(3).over(by) - 1).alias("return_3"), (pl.col("close") / pl.col("close").shift(5).over(by) - 1).alias("return_5"), (pl.col("close") / pl.col("close").shift(120).over(by) - 1).alias("return_120"), ((pl.col("close") - pl.col("low")) / (pl.col("high") - pl.col("low")).replace(0, None)).alias("close_position"))
    d = d.with_columns(pl.col("return_1").rolling_std(20).over(by).alias("volatility_20"))
    for n in (20, 60, 252): d = d.with_columns((pl.col("close") / pl.col(f"high_{n}") - 1).alias(f"distance_high_{n}"))
    for n in (20, 60, 120):
        d = d.with_columns(((pl.col("ma5") > pl.col(f"ma{n}")) & (pl.col("ma5").shift(1).over(by) <= pl.col(f"ma{n}").shift(1).over(by))).alias(f"cross_up_ma5_ma{n}"), ((pl.col("ma5") < pl.col(f"ma{n}")) & (pl.col("ma5").shift(1).over(by) >= pl.col(f"ma{n}").shift(1).over(by))).alias(f"cross_down_ma5_ma{n}"))
    d = d.with_columns(((pl.col("macd") > pl.col("macd_signal")) & (pl.col("macd").shift(1).over(by) <= pl.col("macd_signal").shift(1).over(by))).alias("macd_cross_up"))
    d = d.with_columns(
        (pl.col("return_1") * 100).alias("change_rate_pct"),
        (pl.col("close") > pl.col("ma20")).alias("price_above_ma20"),
        ((pl.col("ma5") > pl.col("ma20")) & (pl.col("ma20") > pl.col("ma60")) & (pl.col("ma60") > pl.col("ma120"))).alias("bullish_alignment"),
        ((pl.col("ma5") < pl.col("ma20")) & (pl.col("ma20") < pl.col("ma60")) & (pl.col("ma60") < pl.col("ma120"))).alias("bearish_alignment"),
        (pl.col("close") >= pl.col("high_20")).alias("new_high_20"),
        (pl.col("close") <= pl.col("low_20")).alias("new_low_20"),
        ((pl.col("macd") < pl.col("macd_signal")) & (pl.col("macd").shift(1).over(by) >= pl.col("macd_signal").shift(1).over(by))).alias("macd_cross_down"),
    )
    return d.with_columns(pl.col("return_20").alias("relative_return_20") if benchmark is None else (pl.col("return_20") - pl.lit(float(benchmark["return_20"][-1]))).alias("relative_return_20"))
