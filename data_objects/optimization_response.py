from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List


@dataclass
class ResponseHourlyRecord:
    timestamp: str
    scenario: str
    hour: int
    minute: int
    time_index: float
    load_kw: float
    pv_kw: float
    price_yuan_per_kwh: float
    pv_to_load_kw: float
    pv_to_batt_kw: float
    grid_to_load_kw: float
    grid_to_batt_kw: float
    batt_to_load_kw: float
    grid_import_kw: float
    pv_curtail_kw: float
    soc_kwh: float
    grid_charge_kwh: float
    charge_kwh: float
    discharge_kwh: float
    step_cost_yuan: float

    @classmethod
    def from_hourly_row(cls, row: Dict[str, Any]) -> "ResponseHourlyRecord":
        return cls(
            timestamp=str(row["timestamp"]),
            scenario=str(row["scenario"]),
            hour=int(row["hour"]),
            minute=int(row["minute"]),
            time_index=float(row["time_index"]),
            load_kw=float(row["load_kw"]),
            pv_kw=float(row["pv_kw"]),
            price_yuan_per_kwh=float(row["price_yuan_per_kwh"]),
            pv_to_load_kw=float(row["pv_to_load_kw"]),
            pv_to_batt_kw=float(row["pv_to_batt_kw"]),
            grid_to_load_kw=float(row["grid_to_load_kw"]),
            grid_to_batt_kw=float(row["grid_to_batt_kw"]),
            batt_to_load_kw=float(row["batt_to_load_kw"]),
            grid_import_kw=float(row["grid_import_kw"]),
            pv_curtail_kw=float(row["pv_curtail_kw"]),
            soc_kwh=float(row["soc_kwh"]),
            grid_charge_kwh=float(row["grid_charge_kwh"]),
            charge_kwh=float(row["charge_kwh"]),
            discharge_kwh=float(row["discharge_kwh"]),
            step_cost_yuan=float(row["step_cost_yuan"]),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "scenario": self.scenario,
            "hour": self.hour,
            "minute": self.minute,
            "time_index": self.time_index,
            "load_kw": self.load_kw,
            "pv_kw": self.pv_kw,
            "price_yuan_per_kwh": self.price_yuan_per_kwh,
            "pv_to_load_kw": self.pv_to_load_kw,
            "pv_to_batt_kw": self.pv_to_batt_kw,
            "grid_to_load_kw": self.grid_to_load_kw,
            "grid_to_batt_kw": self.grid_to_batt_kw,
            "batt_to_load_kw": self.batt_to_load_kw,
            "grid_import_kw": self.grid_import_kw,
            "pv_curtail_kw": self.pv_curtail_kw,
            "soc_kwh": self.soc_kwh,
            "grid_charge_kwh": self.grid_charge_kwh,
            "charge_kwh": self.charge_kwh,
            "discharge_kwh": self.discharge_kwh,
            "step_cost_yuan": self.step_cost_yuan,
        }


@dataclass
class OptimizationResponse:
    service_date: date
    scenario: str
    hourly: List[ResponseHourlyRecord] = field(default_factory=list)

    @classmethod
    def from_hourly_rows(
        cls,
        service_date: date,
        scenario: str,
        hourly_rows: List[Dict[str, Any]],
    ) -> "OptimizationResponse":
        return cls(
            service_date=service_date,
            scenario=scenario,
            hourly=[ResponseHourlyRecord.from_hourly_row(row) for row in hourly_rows],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "service_date": self.service_date.isoformat(),
            "scenario": self.scenario,
            "hourly": [record.to_dict() for record in self.hourly],
        }
