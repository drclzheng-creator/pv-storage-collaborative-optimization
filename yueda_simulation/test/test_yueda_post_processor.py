from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from data_objects.algo_result import AlgoResult
from data_objects.problem_dto import ProblemDTO, TimeStepDTO
from yueda_simulation.yueda_post_processor import YuedaPostProcessor


class MyTestCase(unittest.TestCase):
    def test_post_processor_exports_named_csv_and_response_json(self):
        problem = ProblemDTO(
            scenario="sunny",
            service_date=date(2026, 5, 13),
            time_steps=[
                TimeStepDTO(
                    timestamp=datetime(2026, 5, 13, 0, 0),
                    hour=0,
                    minute=0,
                    time_index=0.0,
                    duration_hours=1.0,
                    load_kw=100.0,
                    pv_kw=0.0,
                    price_yuan_per_kwh=0.56,
                    scenario="sunny",
                )
            ],
        )
        result = AlgoResult(
            scenario="sunny",
            status="OPTIMAL",
            objective_yuan=56.0,
            hourly_records=[
                {
                    "hour": 0,
                    "minute": 0,
                    "time_index": 0.0,
                    "duration_hours": 1.0,
                    "load_kw": 100.0,
                    "pv_kw": 0.0,
                    "price_yuan_per_kwh": 0.56,
                    "pv_to_load_kw": 0.0,
                    "pv_to_batt_kw": 0.0,
                    "grid_to_load_kw": 100.0,
                    "grid_to_batt_kw": 0.0,
                    "batt_to_load_kw": 0.0,
                    "grid_import_kw": 100.0,
                    "pv_curtail_kw": 0.0,
                    "soc_kwh": 8000.0,
                    "grid_charge_kwh": 0.0,
                    "charge_kwh": 0.0,
                    "discharge_kwh": 0.0,
                    "supply_balance_error_kw": 0.0,
                    "pv_balance_error_kw": 0.0,
                    "grid_import_balance_error_kw": 0.0,
                    "step_cost_yuan": 56.0,
                }
            ],
        )

        with tempfile.TemporaryDirectory() as tmp_dir:
            YuedaPostProcessor(tmp_dir, enable_visualization=False).stat_and_export(problem, result)

            output_dir = Path(tmp_dir)
            self.assertTrue((output_dir / "hourly_sunny_2026-05-13.csv").exists())
            self.assertTrue((output_dir / "summary_sunny_2026-05-13.csv").exists())
            response_path = output_dir / "response_sunny_2026-05-13.json"
            self.assertTrue(response_path.exists())
            response = json.loads(response_path.read_text(encoding="utf-8"))
            self.assertNotIn("supply_balance_error_kw", response["hourly"][0])


if __name__ == "__main__":
    unittest.main()
