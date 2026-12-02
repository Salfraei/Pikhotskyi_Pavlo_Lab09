"""Незмінна типізована сутність наукового вимірювання."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True, slots=True)
class ExperimentRecord:
    experiment_id: int
    name: str
    researcher: str
    parameter: str
    result: float
    recorded_on: date

    def to_dict(self) -> dict[str, int | str | float]:
        return {
            "experiment_id": self.experiment_id,
            "name": self.name,
            "researcher": self.researcher,
            "parameter": self.parameter,
            "result": self.result,
            "date": self.recorded_on.isoformat(),
        }
