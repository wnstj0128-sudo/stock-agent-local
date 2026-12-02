from abc import ABC, abstractmethod
from typing import Any


class Predictor(ABC):
    @abstractmethod
    def predict(self, row: dict[str, Any], horizon: int) -> dict[str, Any]: ...

