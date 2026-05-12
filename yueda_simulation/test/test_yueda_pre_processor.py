from __future__ import annotations

import unittest

from config.plant_config import PlantConfig
from data_objects.optimization_request import OptimizationRequest
from yueda_simulation.yueda_pre_processor import YuedaPreProcessConfig, YuedaPreProcessor


class MyTestCase(unittest.TestCase):
    def test_pre_processor_builds_problem_from_request(self):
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
        processor = YuedaPreProcessor(YuedaPreProcessConfig(request=request, plant_config=PlantConfig()))

        problem_map = processor.get_problem_dto_map(["sunny"])
        problem = problem_map["sunny"]

        self.assertEqual("sunny", problem.scenario)
        self.assertEqual(2, len(problem.time_steps))
        self.assertEqual(12.0, problem.time_steps[1].time_index)
        self.assertEqual(0.0, problem.grid_charge_cap_kw)


if __name__ == "__main__":
    unittest.main()
