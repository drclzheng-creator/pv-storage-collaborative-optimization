from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List


@dataclass
class TimeStepDTO:
    timestamp: datetime
    hour: int
    minute: int
    time_index: float
    duration_hours: float
    load_kw: float
    pv_kw: float
    price_yuan_per_kwh: float
    scenario: str


@dataclass
class ProblemDTO:
    scenario: str
    service_date: date
    time_steps: List[TimeStepDTO] = field(default_factory=list)
    pv_forecast_mape: float = 0.0
    description: str = ""
    pv_capacity_kw: float = 0.0
    load_base_kw: float = 0.0
    storage_capacity_kwh: float = 0.0
    storage_initial_soc_kwh: float = 0.0
    storage_min_soc_ratio: float = 0.0
    storage_max_soc_ratio: float = 0.0
    storage_max_charge_kw: float = 0.0
    storage_max_discharge_kw: float = 0.0
    grid_charge_cap_kw: float = 0.0
    charge_efficiency: float = 1.0
    discharge_efficiency: float = 1.0
    charge_allowed_hours: List[int] = field(default_factory=list)
    discharge_allowed_hours: List[int] = field(default_factory=list)
