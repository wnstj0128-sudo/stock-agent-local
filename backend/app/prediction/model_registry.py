from app.prediction.metadata import MODEL_STATES


def can_promote(current: str, target: str) -> bool:
    return current in MODEL_STATES and target in MODEL_STATES and target in {"CHALLENGER", "CHAMPION", "RETIRED"}

