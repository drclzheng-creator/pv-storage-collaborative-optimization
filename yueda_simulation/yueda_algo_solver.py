from __future__ import annotations

import logging

from data_objects.algo_result import AlgoResult
from data_objects.problem_dto import ProblemDTO
from problem_solver.day_ahead_lp_ortools_solver import DayAheadLPOrtoolsSolver


logger = logging.getLogger(__name__)


class YuedaAlgoSolver:
    def __init__(self):
        self.message = "\nalgo_solver:\n"

    def model_and_solve(self, problem: ProblemDTO) -> AlgoResult:
        logger.info("Model and solve start: scenario=%s", problem.scenario)
        solver = DayAheadLPOrtoolsSolver(problem)
        result = solver.solve()
        self.message += solver.message
        logger.info(
            "Model and solve finished: scenario=%s, status=%s, objective=%.2f",
            problem.scenario,
            result.status,
            result.objective_yuan,
        )
        return result
