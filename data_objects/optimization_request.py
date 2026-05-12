from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Dict, List

from constants.scenario import SUPPORTED_SCENARIO_LIST


@dataclass
class ForecastPoint:
    timestamp: datetime
    load_kw: float
    pv_kw: float
    price_yuan_per_kwh: float

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ForecastPoint":
        return cls(
            timestamp=datetime.fromisoformat(str(data["timestamp"])),
            load_kw=float(data["load_kw"]),
            pv_kw=float(data["pv_kw"]),
            price_yuan_per_kwh=float(data["price_yuan_per_kwh"]),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "load_kw": round(self.load_kw, 4),
            "pv_kw": round(self.pv_kw, 4),
            "price_yuan_per_kwh": round(self.price_yuan_per_kwh, 6),
        }


@dataclass
class OptimizationRequest:
    service_date: date
    scenario: str
    prediction_interval_minutes: int
    description: str = ""
    pv_forecast_mape: float = 0.0
    forecast: List[ForecastPoint] = field(default_factory=list)
    grid_charge_cap_kw: float | None = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OptimizationRequest":
        return cls(
            service_date=date.fromisoformat(str(data["service_date"])),
            scenario=str(data["scenario"]),
            prediction_interval_minutes=int(data["prediction_interval_minutes"]),
            description=str(data.get("description", "")),
            pv_forecast_mape=float(data.get("pv_forecast_mape", 0.0)),
            grid_charge_cap_kw=(
                None if data.get("grid_charge_cap_kw") is None else float(data["grid_charge_cap_kw"])
            ),
            forecast=[ForecastPoint.from_dict(item) for item in data.get("forecast", [])],
        )

    def to_dict(self) -> Dict[str, Any]:
        data = {
            "service_date": self.service_date.isoformat(),
            "scenario": self.scenario,
            "prediction_interval_minutes": self.prediction_interval_minutes,
            "description": self.description,
            "pv_forecast_mape": self.pv_forecast_mape,
            "forecast": [point.to_dict() for point in self.forecast],
        }
        if self.grid_charge_cap_kw is not None:
            data["grid_charge_cap_kw"] = self.grid_charge_cap_kw
        return data

    def validate(self) -> None:
        if self.scenario not in SUPPORTED_SCENARIO_LIST:
            raise ValueError(f"unsupported scenario in request: {self.scenario}")
        if self.prediction_interval_minutes <= 0:
            raise ValueError("prediction_interval_minutes must be positive.")
        if 24 * 60 % self.prediction_interval_minutes != 0:
            raise ValueError("prediction_interval_minutes must divide 1440 minutes exactly.")

        expected_step_count = int(24 * 60 / self.prediction_interval_minutes)
        if len(self.forecast) != expected_step_count:
            raise ValueError(f"forecast length must be {expected_step_count}, got {len(self.forecast)}.")

        expected_timestamp = datetime.combine(self.service_date, datetime.min.time())
        step_delta = timedelta(minutes=self.prediction_interval_minutes)
        for idx, point in enumerate(self.forecast):
            if point.timestamp != expected_timestamp:
                raise ValueError(
                    f"timestamp mismatch at index {idx}: "
                    f"expected {expected_timestamp.isoformat()}, got {point.timestamp.isoformat()}."
                )
            if point.load_kw < 0:
                raise ValueError(f"load_kw must be non-negative at index {idx}.")
            if point.pv_kw < 0:
                raise ValueError(f"pv_kw must be non-negative at index {idx}.")
            if point.price_yuan_per_kwh < 0:
                raise ValueError(f"price_yuan_per_kwh must be non-negative at index {idx}.")
            expected_timestamp += step_delta
