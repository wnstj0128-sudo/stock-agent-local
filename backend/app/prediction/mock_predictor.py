from datetime import date
from typing import Any
from app.prediction.interfaces import Predictor


class MockPredictor(Predictor):
    def predict(self, row: dict[str, Any], horizon: int) -> dict[str, Any]:
        score = 0.5 + max(-0.2, min(0.2, float(row.get("relative_return_20") or 0) * 1.5))
        score += 0.06 if row.get("macd", 0) > row.get("macd_signal", 0) else -0.04
        score += 0.04 if 45 <= (row.get("rsi14") or 50) <= 70 else -0.03
        score = round(max(0.05, min(0.95, score)), 3)
        return {"symbol": row["symbol"], "as_of_date": str(row.get("timestamp", date.today())), "horizon": horizon, "probability_up": score, "expected_excess_return": round((score - 0.5) * horizon / 100, 4), "expected_max_drawdown": round(-max(0.01, (1 - score) * 0.08), 4), "model_version": "mock-v1", "reasons": ["20일 상대수익률", "MACD 추세", "RSI 구간"]}

