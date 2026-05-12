from __future__ import annotations

import unittest

from config.plant_config import PlantConfig
from data_objects.optimization_request import OptimizationRequest
from service.optimization_service import YuedaOptimizationService


class MyTestCase(unittest.TestCase):
    def test_service_solves_request_in_memory(self):
        request = OptimizationRequest.from_dict(
            {
                "service_date": "2026-05-13",
                "scenario": "sunny",
                "prediction_interval_minutes": 720,
                "grid_charge_cap_kw": 0.0,
                "forecast": [
                    {
                        "timestamp": "2026-05-13T00:00:00",
                        "load_kw": 100.0,
                        "pv_kw": 0.0,
                        "price_yuan_per_kwh": 0.56,
                    },
                    {
                        "timestamp": "2026-05-13T12:00:00",
                        "load_kw": 80.0,
                        "pv_kw": 20.0,
                        "price_yuan_per_kwh": 0.33,
                    },
                ],
            }
        )

        response = YuedaOptimizationService(PlantConfig()).solve(request)

        self.assertEqual("sunny", response.scenario)
        self.assertEqual(2, len(response.hourly))
        self.assertEqual("2026-05-13", response.to_dict()["service_date"])

    def test_fastapi_endpoint_function_returns_response_dict(self):
        try:
            from service.fastapi_app import health, optimize
        except ModuleNotFoundError as exc:
            if exc.name == "fastapi":
                self.skipTest("fastapi is not installed")
            raise

        payload = {
            "service_date": "2026-05-13",
            "scenario": "sunny",
            "prediction_interval_minutes": 720,
            "grid_charge_cap_kw": 0.0,
            "forecast": [
                {
                    "timestamp": "2026-05-13T00:00:00",
                    "load_kw": 100.0,
                    "pv_kw": 0.0,
                    "price_yuan_per_kwh": 0.56,
                },
                {
                    "timestamp": "2026-05-13T12:00:00",
                    "load_kw": 80.0,
                    "pv_kw": 20.0,
                    "price_yuan_per_kwh": 0.33,
                },
            ],
        }

        response = optimize(payload)

        self.assertEqual({"status": "ok"}, health())
        self.assertEqual("sunny", response["scenario"])
        self.assertEqual(2, len(response["hourly"]))


if __name__ == "__main__":
    unittest.main()
