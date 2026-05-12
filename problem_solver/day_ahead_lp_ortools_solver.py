from __future__ import annotations

import logging
import time
from typing import Dict, List

from constants.algo_state import AlgoState
from data_objects.algo_result import AlgoResult
from data_objects.problem_dto import ProblemDTO


logger = logging.getLogger(__name__)


class DayAheadLPOrtoolsSolver:
    def __init__(self, problem: ProblemDTO):
        self.problem = problem
        self.message = ""
        self.solver = None
        self.objective = None
        self.vars: Dict[str, List] = {}

    @staticmethod
    def get_algo_name():
        return "DAY_AHEAD_LP_ORTOOLS"

    def solve(self) -> AlgoResult:
        logger.info("Create OR-Tools solver: scenario=%s, solver=GLOP", self.problem.scenario)
        try:
            from ortools.linear_solver import pywraplp
        except ImportError:
            message = "ortools is required. Install dependencies with `pip install -r requirements.txt`."
            logger.info(message)
            return AlgoResult(self.problem.scenario, AlgoState.FAILED, float("nan"), [], message)

        self.solver = pywraplp.Solver.CreateSolver("GLOP")
        if self.solver is None:
            message = "Failed to create OR-Tools GLOP solver."
            logger.info(message)
            return AlgoResult(self.problem.scenario, AlgoState.FAILED, float("nan"), [], message)
        self.solver.EnableOutput()

        self._add_vars()
        self._add_constraints()
        self._add_objective()

        logger.info(
            "Start OR-Tools Solve: scenario=%s, variables=%d, constraints=%d",
            self.problem.scenario,
            self.solver.NumVariables(),
            self.solver.NumConstraints(),
        )
        start_time = time.perf_counter()
        status_code = self.solver.Solve()
        elapsed_seconds = time.perf_counter() - start_time
        status = self._status_name(status_code, pywraplp)
        logger.info(
            "OR-Tools Solve finished: scenario=%s, status=%s, elapsed_seconds=%.6f, wall_time_ms=%s, iterations=%s, gap=%s",
            self.problem.scenario,
            status,
            elapsed_seconds,
            self.solver.WallTime(),
            self.solver.iterations(),
            "N/A for LP",
        )
        if status_code not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
            logger.info("Solve failed or non-feasible: scenario=%s, status=%s", self.problem.scenario, status)
            return AlgoResult(self.problem.scenario, status, float("nan"), [], self.message)

        records = self._interpret_solver_result()
        objective_yuan = sum(record["step_cost_yuan"] for record in records)
        logger.info(
            "Solver result interpreted: scenario=%s, objective_yuan=%.4f, records=%d",
            self.problem.scenario,
            objective_yuan,
            len(records),
        )
        return AlgoResult(self.problem.scenario, status, objective_yuan, records, self.message)

    def _add_vars(self):
        n = len(self.problem.time_steps)
        infinity = self.solver.infinity()
        cap_kwh = self.problem.storage_capacity_kwh
        min_soc = cap_kwh * self.problem.storage_min_soc_ratio
        max_soc = cap_kwh * self.problem.storage_max_soc_ratio

        self.vars["pv_to_load"] = [self.solver.NumVar(0.0, infinity, f"pv_to_load_{t}") for t in range(n)]
        self.vars["pv_to_batt"] = [self.solver.NumVar(0.0, infinity, f"pv_to_batt_{t}") for t in range(n)]
        self.vars["grid_to_load"] = [self.solver.NumVar(0.0, infinity, f"grid_to_load_{t}") for t in range(n)]
        self.vars["grid_to_batt"] = [self.solver.NumVar(0.0, infinity, f"grid_to_batt_{t}") for t in range(n)]
        self.vars["grid_import"] = [self.solver.NumVar(0.0, infinity, f"grid_import_{t}") for t in range(n)]
        self.vars["batt_to_load"] = [self.solver.NumVar(0.0, infinity, f"batt_to_load_{t}") for t in range(n)]
        self.vars["soc"] = [self.solver.NumVar(min_soc, max_soc, f"soc_{t}") for t in range(n + 1)]
        logger.info(
            "Variables added: scenario=%s, time_steps=%d, soc_bounds_kwh=(%.2f, %.2f)",
            self.problem.scenario,
            n,
            min_soc,
            max_soc,
        )

    def _add_constraints(self):
        steps = self.problem.time_steps
        soc = self.vars["soc"]
        pv_to_load = self.vars["pv_to_load"]
        pv_to_batt = self.vars["pv_to_batt"]
        grid_to_load = self.vars["grid_to_load"]
        grid_to_batt = self.vars["grid_to_batt"]
        grid_import = self.vars["grid_import"]
        batt_to_load = self.vars["batt_to_load"]

        self.solver.Add(soc[0] == self.problem.storage_initial_soc_kwh)

        for t, step in enumerate(steps):
            self.solver.Add(pv_to_load[t] + pv_to_batt[t] <= step.pv_kw)

            if step.hour in self.problem.charge_allowed_hours:
                self.solver.Add(grid_to_batt[t] <= self.problem.grid_charge_cap_kw)
                self.solver.Add(pv_to_batt[t] + grid_to_batt[t] <= self.problem.storage_max_charge_kw)
            else:
                self.solver.Add(grid_to_batt[t] == 0.0)
                self.solver.Add(pv_to_batt[t] + grid_to_batt[t] == 0.0)

            if step.hour in self.problem.discharge_allowed_hours:
                self.solver.Add(batt_to_load[t] <= self.problem.storage_max_discharge_kw)
            else:
                self.solver.Add(batt_to_load[t] == 0.0)

            self.solver.Add(pv_to_load[t] + grid_to_load[t] + batt_to_load[t] == step.load_kw)
            self.solver.Add(grid_import[t] == grid_to_load[t] + grid_to_batt[t])
            self.solver.Add(
                soc[t + 1]
                == soc[t]
                + step.duration_hours * self.problem.charge_efficiency * (pv_to_batt[t] + grid_to_batt[t])
                - step.duration_hours * batt_to_load[t] / self.problem.discharge_efficiency
            )
        logger.info(
            "Constraints added: scenario=%s, constraints=%d, charge_hours=%s, discharge_hours=%s",
            self.problem.scenario,
            self.solver.NumConstraints(),
            self.problem.charge_allowed_hours,
            self.problem.discharge_allowed_hours,
        )

    def _add_objective(self):
        self.objective = self.solver.Objective()
        for t, step in enumerate(self.problem.time_steps):
            self.objective.SetCoefficient(self.vars["grid_to_load"][t], step.price_yuan_per_kwh * step.duration_hours)
            self.objective.SetCoefficient(self.vars["grid_to_batt"][t], step.price_yuan_per_kwh * step.duration_hours)
        self.objective.SetMinimization()
        logger.info("Objective added: scenario=%s, sense=min grid purchase cost", self.problem.scenario)

    def _interpret_solver_result(self) -> List[Dict[str, float]]:
        records: List[Dict[str, float]] = []
        for t, step in enumerate(self.problem.time_steps):
            record = {
                "timestamp": step.timestamp.isoformat(),
                "hour": step.hour,
                "minute": step.minute,
                "time_index": step.time_index,
                "duration_hours": step.duration_hours,
                "load_kw": step.load_kw,
                "pv_kw": step.pv_kw,
                "price_yuan_per_kwh": step.price_yuan_per_kwh,
                "pv_to_load_kw": self.vars["pv_to_load"][t].solution_value(),
                "pv_to_batt_kw": self.vars["pv_to_batt"][t].solution_value(),
                "grid_to_load_kw": self.vars["grid_to_load"][t].solution_value(),
                "grid_to_batt_kw": self.vars["grid_to_batt"][t].solution_value(),
                "grid_import_kw": self.vars["grid_import"][t].solution_value(),
                "batt_to_load_kw": self.vars["batt_to_load"][t].solution_value(),
                "soc_kwh": self.vars["soc"][t + 1].solution_value(),
            }
            record["grid_import_balance_error_kw"] = record["grid_import_kw"] - record["grid_to_load_kw"] - record["grid_to_batt_kw"]
            record["pv_curtail_kw"] = max(0.0, step.pv_kw - record["pv_to_load_kw"] - record["pv_to_batt_kw"])
            record["supply_balance_error_kw"] = (
                record["pv_to_load_kw"]
                + record["grid_to_load_kw"]
                + record["batt_to_load_kw"]
                - step.load_kw
            )
            record["pv_balance_error_kw"] = record["pv_to_load_kw"] + record["pv_to_batt_kw"] + record["pv_curtail_kw"] - step.pv_kw
            record["grid_charge_kwh"] = record["grid_to_batt_kw"] * step.duration_hours
            record["charge_kwh"] = (record["pv_to_batt_kw"] + record["grid_to_batt_kw"]) * step.duration_hours
            record["discharge_kwh"] = record["batt_to_load_kw"] * step.duration_hours
            record["step_cost_yuan"] = record["grid_import_kw"] * step.price_yuan_per_kwh * step.duration_hours
            records.append(record)
        return records

    @staticmethod
    def _status_name(status_code, pywraplp) -> str:
        status_map = {
            pywraplp.Solver.OPTIMAL: AlgoState.OPTIMAL,
            pywraplp.Solver.FEASIBLE: AlgoState.FEASIBLE,
            pywraplp.Solver.INFEASIBLE: AlgoState.INFEASIBLE,
            pywraplp.Solver.UNBOUNDED: AlgoState.UNBOUNDED,
        }
        return status_map.get(status_code, f"STATUS_{status_code}")
