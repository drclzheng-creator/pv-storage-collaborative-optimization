from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List

from data_objects.algo_result import AlgoResult
from data_objects.optimization_response import OptimizationResponse
from data_objects.problem_dto import ProblemDTO
from utils.csv_utils import write_csv
from utils.json_utils import write_json
from yueda_simulation.yueda_visualizer import YuedaVisualizer


logger = logging.getLogger(__name__)


class YuedaPostProcessor:
    def __init__(self, output_dir: str | Path, enable_visualization: bool = True):
        self.output_dir = Path(output_dir)
        self.enable_visualization = enable_visualization
        self.message = "\npost_process:\n"

    def stat_and_export(self, problem: ProblemDTO, result: AlgoResult) -> Dict[str, float | str | None]:
        logger.info("Post process start: scenario=%s", problem.scenario)
        hourly_rows = self._build_hourly_rows(problem, result)
        summary_row = self._build_summary_row(problem, result)

        service_date = problem.service_date.isoformat()
        hourly_path = self.output_dir / f"hourly_{problem.scenario}_{service_date}.csv"
        summary_path = self.output_dir / f"summary_{problem.scenario}_{service_date}.csv"
        response_path = self.output_dir / f"response_{problem.scenario}_{problem.service_date.isoformat()}.json"
        write_csv(hourly_path, hourly_rows)
        write_csv(summary_path, [summary_row])
        response = OptimizationResponse.from_hourly_rows(problem.service_date, problem.scenario, hourly_rows)
        write_json(response_path, response.to_dict())
        logger.info("Outputs exported: hourly=%s, summary=%s, response=%s", hourly_path, summary_path, response_path)
        if self.enable_visualization:
            visualizer = YuedaVisualizer(self.output_dir)
            output_path = visualizer.export(problem, result)
            self.message += visualizer.message
            if output_path:
                logger.info("Visualization exported: %s", output_path)
        return summary_row

    @staticmethod
    def _build_summary_row(problem: ProblemDTO, result: AlgoResult) -> Dict[str, float | str | None]:
        total_pv = sum(step.pv_kw * step.duration_hours for step in problem.time_steps)
        total_load = sum(step.load_kw * step.duration_hours for step in problem.time_steps)
        total_grid = sum(r["grid_import_kw"] * r["duration_hours"] for r in result.hourly_records)
        total_grid_charge = sum(r["grid_charge_kwh"] for r in result.hourly_records)
        total_charge = sum(r["charge_kwh"] for r in result.hourly_records)
        total_discharge = sum(r["discharge_kwh"] for r in result.hourly_records)
        total_curtail = sum(r["pv_curtail_kw"] * r["duration_hours"] for r in result.hourly_records)
        max_supply_balance_error = max(
            (abs(r["supply_balance_error_kw"]) for r in result.hourly_records),
            default=None,
        )
        max_pv_balance_error = max(
            (abs(r["pv_balance_error_kw"]) for r in result.hourly_records),
            default=None,
        )
        max_grid_import_balance_error = max(
            (abs(r["grid_import_balance_error_kw"]) for r in result.hourly_records),
            default=None,
        )

        return {
            "scenario": problem.scenario,
            "service_date": problem.service_date.isoformat(),
            "status": result.status,
            "objective_yuan": round(result.objective_yuan, 4),
            "total_load_kwh": round(total_load, 2),
            "total_pv_kwh": round(total_pv, 2),
            "total_grid_import_kwh": round(total_grid, 2),
            "total_grid_charge_kwh": round(total_grid_charge, 2),
            "total_charge_kwh": round(total_charge, 2),
            "total_discharge_kwh": round(total_discharge, 2),
            "total_pv_curtail_kwh": round(total_curtail, 2),
            "max_supply_balance_error_kw": round(max_supply_balance_error, 8) if max_supply_balance_error is not None else None,
            "max_pv_balance_error_kw": round(max_pv_balance_error, 8) if max_pv_balance_error is not None else None,
            "max_grid_import_balance_error_kw": round(max_grid_import_balance_error, 8) if max_grid_import_balance_error is not None else None,
            "final_soc_kwh": round(result.hourly_records[-1]["soc_kwh"], 4) if result.hourly_records else None,
            "message": result.message,
        }

    @staticmethod
    def _build_hourly_rows(problem: ProblemDTO, result: AlgoResult) -> List[Dict[str, float | str]]:
        rows: List[Dict[str, float | str]] = []
        for step, record in zip(problem.time_steps, result.hourly_records):
            rows.append(
                {
                    "timestamp": step.timestamp.isoformat(),
                    "scenario": problem.scenario,
                    "hour": record["hour"],
                    "minute": record["minute"],
                    "time_index": record["time_index"],
                    "load_kw": record["load_kw"],
                    "pv_kw": record["pv_kw"],
                    "price_yuan_per_kwh": record["price_yuan_per_kwh"],
                    "pv_to_load_kw": record["pv_to_load_kw"],
                    "pv_to_batt_kw": record["pv_to_batt_kw"],
                    "grid_to_load_kw": record["grid_to_load_kw"],
                    "grid_to_batt_kw": record["grid_to_batt_kw"],
                    "batt_to_load_kw": record["batt_to_load_kw"],
                    "grid_import_kw": record["grid_import_kw"],
                    "pv_curtail_kw": record["pv_curtail_kw"],
                    "soc_kwh": record["soc_kwh"],
                    "grid_charge_kwh": record["grid_charge_kwh"],
                    "charge_kwh": record["charge_kwh"],
                    "discharge_kwh": record["discharge_kwh"],
                    "supply_balance_error_kw": record["supply_balance_error_kw"],
                    "pv_balance_error_kw": record["pv_balance_error_kw"],
                    "grid_import_balance_error_kw": record["grid_import_balance_error_kw"],
                    "step_cost_yuan": record["step_cost_yuan"],
                }
            )
        return rows
