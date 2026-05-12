from __future__ import annotations

import unittest

from data_objects.optimization_request import OptimizationRequest


class MyTestCase(unittest.TestCase):
    def test_request_validate_accepts_simple_two_step_forecast(self):
        request = OptimizationRequest.from_dict(
            {
                "service_date": "2026-05-13",
                "scenario": "sunny",
                "prediction_interval_minutes": 720,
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

        request.validate()

        self.assertEqual("sunny", request.scenario)
        self.assertEqual(2, len(request.forecast))
        self.assertEqual("2026-05-13", request.to_dict()["service_date"])

    def test_request_validate_rejects_non_continuous_timestamp(self):
        request = OptimizationRequest.from_dict(
            {
                "service_date": "2026-05-13",
                "scenario": "sunny",
                "prediction_interval_minutes": 720,
                "forecast": [
                    {
                        "timestamp": "2026-05-13T00:00:00",
                        "load_kw": 100.0,
                        "pv_kw": 0.0,
                        "price_yuan_per_kwh": 0.56,
                    },
                    {
                        "timestamp": "2026-05-13T13:00:00",
                        "load_kw": 80.0,
                        "pv_kw": 20.0,
                        "price_yuan_per_kwh": 0.33,
                    },
                ],
            }
        )

        with self.assertRaises(ValueError):
            request.validate()


if __name__ == "__main__":
    unittest.main()
