from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List

from config.plant_config import PlantConfig
from data_objects.optimization_request import OptimizationRequest
from data_objects.problem_dto import ProblemDTO, TimeStepDTO


logger = logging.getLogger(__name__)


@dataclass
class YuedaPreProcessConfig:
    request: OptimizationRequest
    plant_config: PlantConfig


class YuedaPreProcessor:
    def __init__(self, config: YuedaPreProcessConfig):
        self.config = config
        self.config.plant_config.validate()
        self.config.request.validate()
        self.message = "pre_process:\n"

    def get_problem_dto_map(self, scenarios: List[str]) -> Dict[str, ProblemDTO]:
        logger.info(
            "Build problem DTO from request: service_date=%s, scenario=%s, interval_minutes=%s",
            self.config.request.service_date,
            self.config.request.scenario,
            self.config.request.prediction_interval_minutes,
        )
        if scenarios != [self.config.request.scenario]:
            raise ValueError(
                f"request contains scenario {self.config.request.scenario}, but pipeline requested {scenarios}."
            )

        problem = self._build_problem_dto()
        problem_map = {problem.scenario: problem}
        for scenario, problem in problem_map.items():
            logger.info(
                "ProblemDTO built: scenario=%s, time_steps=%d, max_pv_kw=%.2f, avg_load_kw=%.2f",
                scenario,
                len(problem.time_steps),
                max(step.pv_kw for step in problem.time_steps),
                sum(step.load_kw for step in problem.time_steps) / len(problem.time_steps),
        )
        return problem_map

    def _build_problem_dto(self) -> ProblemDTO:
        plant = self.config.plant_config
        return ProblemDTO(
            scenario=self.config.request.scenario,
            service_date=self.config.request.service_date,
            time_steps=self._build_time_steps(),
            pv_forecast_mape=self.config.request.pv_forecast_mape,
            description=self.config.request.description,
            pv_capacity_kw=plant.pv_capacity_kw,
            load_base_kw=plant.load_base_kw,
            storage_capacity_kwh=plant.storage_capacity_kwh,
            storage_initial_soc_kwh=plant.storage_initial_soc_kwh,
            storage_min_soc_ratio=plant.storage_min_soc_ratio,
            storage_max_soc_ratio=plant.storage_max_soc_ratio,
            storage_max_charge_kw=plant.storage_max_charge_kw,
            storage_max_discharge_kw=plant.storage_max_discharge_kw,
            grid_charge_cap_kw=(
                self.config.request.grid_charge_cap_kw
                if self.config.request.grid_charge_cap_kw is not None
                else plant.grid_charge_cap_kw
            ),
            charge_efficiency=plant.charge_efficiency,
            discharge_efficiency=plant.discharge_efficiency,
            charge_allowed_hours=plant.charge_allowed_hours,
            discharge_allowed_hours=plant.discharge_allowed_hours,
        )

    def _build_time_steps(self) -> List[TimeStepDTO]:
        duration_hours = self.config.request.prediction_interval_minutes / 60.0
        steps: List[TimeStepDTO] = []
        for point in self.config.request.forecast:
            timestamp = point.timestamp
            steps.append(
                TimeStepDTO(
                    timestamp=timestamp,
                    hour=timestamp.hour,
                    minute=timestamp.minute,
                    time_index=timestamp.hour + timestamp.minute / 60.0,
                    duration_hours=duration_hours,
                    load_kw=point.load_kw,
                    pv_kw=point.pv_kw,
                    price_yuan_per_kwh=point.price_yuan_per_kwh,
                    scenario=self.config.request.scenario,
                )
            )
        return steps
