from __future__ import annotations

import unittest
from datetime import date

from data_objects.optimization_response import OptimizationResponse


class MyTestCase(unittest.TestCase):
    def test_response_from_hourly_rows_excludes_balance_error_fields(self):
        response = OptimizationResponse.from_hourly_rows(
            date(2026, 5, 13),
            "sunny",
            [
                {
                    "timestamp": "2026-05-13T00:00:00",
                    "scenario": "sunny",
                    "hour": 0,
                    "minute": 0,
                    "time_index": 0.0,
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

        row = response.to_dict()["hourly"][0]

        self.assertEqual("sunny", response.scenario)
        self.assertNotIn("supply_balance_error_kw", row)
        self.assertNotIn("pv_balance_error_kw", row)
        self.assertNotIn("grid_import_balance_error_kw", row)


if __name__ == "__main__":
    unittest.main()
