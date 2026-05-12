from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class AlgoResult:
    scenario: str
    status: str
    objective_yuan: float
    hourly_records: List[Dict[str, float]] = field(default_factory=list)
    message: str = ""

