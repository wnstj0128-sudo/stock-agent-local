from typing import Any
import polars as pl

OPS = {"eq": lambda c, v: c == v, "neq": lambda c, v: c != v, "gt": lambda c, v: c > v, "gte": lambda c, v: c >= v, "lt": lambda c, v: c < v, "lte": lambda c, v: c <= v, "between": lambda c, v: c.is_between(v[0], v[1]), "in": lambda c, v: c.is_in(v)}


def run_screen(df: pl.DataFrame, conditions: list[dict[str, Any]]) -> pl.DataFrame:
    result = df
    for condition in conditions:
        field, op, value = condition["field"], condition.get("operator", "eq"), condition.get("value")
        if field not in result.columns or op not in OPS: raise ValueError(f"Unsupported condition: {field} {op}")
        result = result.filter(OPS[op](pl.col(field), value))
    return result


def describe_conditions(conditions: list[dict[str, Any]]) -> str:
    labels = {"cross_up_ma5_ma20": "MA5가 MA20을 상향 돌파", "cross_up_ma5_ma60": "MA5가 MA60을 상향 돌파", "cross_up_ma5_ma120": "MA5가 MA120을 상향 돌파", "volume_ratio": "거래량/20일 평균", "rsi14": "RSI14", "close": "종가", "market": "시장"}
    op = {"eq": "=", "gte": "이상", "lte": "이하", "gt": "초과", "lt": "미만", "between": "범위"}
    return " AND ".join(f"{labels.get(c['field'], c['field'])} {op.get(c.get('operator','eq'), c.get('operator','eq'))} {c.get('value')}" for c in conditions)

