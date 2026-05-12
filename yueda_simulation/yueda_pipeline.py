from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List

from config.plant_config import PlantConfig
from constants.scenario import Scenario
from data_objects.optimization_request import OptimizationRequest
from request_generation_test import build_mock_request
from yueda_simulation.yueda_algo_solver import YuedaAlgoSolver
from yueda_simulation.yueda_post_processor import YuedaPostProcessor
from yueda_simulation.yueda_pre_processor import YuedaPreProcessConfig, YuedaPreProcessor


logger = logging.getLogger(__name__)


@dataclass
class YuedaPipelineRequest:
    scenario: str = Scenario.SUNNY
    service_date: date = date.today() + timedelta(days=1)
    output_dir: str = "outputs"
    plant_config: PlantConfig = field(default_factory=PlantConfig)
    random_seed: int = 50
    enable_visualization: bool = False
    prediction_interval_minutes: int | None = None
    optimization_request: OptimizationRequest | None = None


class YuedaPipeline:
    def __init__(self, request: YuedaPipelineRequest):
        self.request = request
        self.message = ""

    def run(self) -> List[Dict[str, float | str | None]]:
        logger.info(
            "Pipeline start: scenario=%s, service_date=%s, output_dir=%s, random_seed=%s, visualization=%s",
            self.request.scenario,
            self.request.service_date,
            self.request.output_dir,
            self.request.random_seed,
            self.request.enable_visualization,
        )
        if self.request.scenario == Scenario.ALL:
            raise ValueError("A single request JSON can only contain one scenario. Run one scenario at a time.")
        scenarios = [self.request.scenario]
        if self.request.prediction_interval_minutes is not None:
            self.request.plant_config.prediction_interval_minutes = self.request.prediction_interval_minutes
        optimization_request = self.request.optimization_request
        if optimization_request is None:
            optimization_request = build_mock_request(
                service_date=self.request.service_date,
                plant_config=self.request.plant_config,
                scenario=self.request.scenario,
                random_seed=self.request.random_seed,
            )
        else:
            if optimization_request.scenario != self.request.scenario:
                raise ValueError(
                    f"request contains scenario {optimization_request.scenario}, "
                    f"but CLI requested {self.request.scenario}."
                )
            self.request.plant_config.prediction_interval_minutes = optimization_request.prediction_interval_minutes
        pre_processor = YuedaPreProcessor(
            YuedaPreProcessConfig(
                request=optimization_request,
                plant_config=self.request.plant_config,
            )
        )
        problem_map = pre_processor.get_problem_dto_map(scenarios)
        logger.info("Prepared problem DTOs for scenarios=%s", scenarios)

        algo_solver = YuedaAlgoSolver()
        post_processor = YuedaPostProcessor(self.request.output_dir, self.request.enable_visualization)
        summary_rows = []
        for scenario in scenarios:
            logger.info("Scenario %s start", scenario)
            problem = problem_map[scenario]
            result = algo_solver.model_and_solve(problem)
            summary_row = post_processor.stat_and_export(problem, result)
            summary_rows.append(summary_row)

            logger.info(
                "Scenario %s finished: status=%s, objective=%.2f yuan, hourly_rows=%d",
                scenario,
                result.status,
                result.objective_yuan,
                len(result.hourly_records),
            )

        logger.info("Results written to: %s", Path(self.request.output_dir).resolve())
        self.message = pre_processor.message + algo_solver.message + post_processor.message
        logger.info("Pipeline finished")
        return summary_rows
