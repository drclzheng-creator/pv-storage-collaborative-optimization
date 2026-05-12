from __future__ import annotations

from dataclasses import dataclass, field

from constants.time_of_use import TimeOfUsePeriod


@dataclass
class PlantConfig:
    # 光伏装机来自方案文档：一期 3.02MW + 二期 12.48MW = 15.5MW = 15500kW。
    pv_capacity_kw: float = 15500.0
    load_base_kw: float = 17000.0
    storage_capacity_kwh: float = 40000.0
    storage_max_charge_kw: float = 10000.0
    storage_max_discharge_kw: float = 10000.0
    storage_min_soc_ratio: float = 0.20
    storage_max_soc_ratio: float = 0.90
    storage_initial_soc_ratio: float = 0.20
    grid_charge_cap_kw: float = 150.0
    charge_efficiency: float = 0.90
    discharge_efficiency: float = 0.90
    charge_allowed_hours: list[int] = field(default_factory=lambda: list(range(6, 14)))
    discharge_allowed_hours: list[int] = field(default_factory=lambda: TimeOfUsePeriod.PEAK_HOURS.copy())
    mock_load_fluctuation_kw: float = 80.0
    sunny_pv_peak_kw: float = 7000.0
    cloudy_pv_peak_kw: float = 4000.0
    overcast_pv_peak_kw: float = 500.0
    prediction_interval_minutes: int = 15

    @property
    def storage_initial_soc_kwh(self) -> float:
        return self.storage_capacity_kwh * self.storage_initial_soc_ratio

    def validate(self) -> None:
        if self.prediction_interval_minutes <= 0:
            raise ValueError("prediction_interval_minutes must be positive.")
        if 24 * 60 % self.prediction_interval_minutes != 0:
            raise ValueError("prediction_interval_minutes must divide 1440 minutes exactly.")
