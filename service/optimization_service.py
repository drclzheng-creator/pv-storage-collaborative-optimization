from __future__ import annotations

import logging

from config.plant_config import PlantConfig
from data_objects.optimization_request import OptimizationRequest
from data_objects.optimization_response import OptimizationResponse
from yueda_simulation.yueda_algo_solver import YuedaAlgoSolver
from yueda_simulation.yueda_post_processor import YuedaPostProcessor
from yueda_simulation.yueda_pre_processor import YuedaPreProcessConfig, YuedaPreProcessor


logger = logging.getLogger(__name__)


class YuedaOptimizationService:
    def __init__(self, plant_config: PlantConfig | None = None):
        self.plant_config = plant_config or PlantConfig()

    def solve(self, request: OptimizationRequest) -> OptimizationResponse:
        logger.info(
            "Online optimization start: scenario=%s, service_date=%s",
            request.scenario,
            request.service_date,
        )
        self.plant_config.prediction_interval_minutes = request.prediction_interval_minutes
        pre_processor = YuedaPreProcessor(
            YuedaPreProcessConfig(
                request=request,
                plant_config=self.plant_config,
            )
        )
        problem = pre_processor.get_problem_dto_map([request.scenario])[request.scenario]
        result = YuedaAlgoSolver().model_and_solve(problem)
        hourly_rows = YuedaPostProcessor._build_hourly_rows(problem, result)
        response = OptimizationResponse.from_hourly_rows(problem.service_date, problem.scenario, hourly_rows)
        logger.info(
            "Online optimization finished: scenario=%s, service_date=%s, hourly_rows=%d",
            response.scenario,
            response.service_date,
            len(response.hourly),
        )
        return response

    def solve_dict(self, payload: dict) -> dict:
        request = OptimizationRequest.from_dict(payload)
        request.validate()
        return self.solve(request).to_dict()
