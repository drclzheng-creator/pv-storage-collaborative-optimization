from __future__ import annotations

import argparse
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import List

from config.plant_config import PlantConfig
from constants.scenario import Scenario
from constants.time_of_use import FixPriceFee, TimeOfUsePeriod
from data_objects.optimization_request import ForecastPoint, OptimizationRequest
from utils.json_utils import write_json


def build_mock_request(
    service_date: date,
    plant_config: PlantConfig,
    scenario: str = Scenario.SUNNY,
    random_seed: int = 50,
) -> OptimizationRequest:
    load_profile = _load_profile(plant_config, random_seed)
    request = _build_request(scenario, service_date, plant_config, random_seed, load_profile)
    request.validate()
    return request


def write_mock_request(
    output_path: str | Path | None,
    service_date: date,
    plant_config: PlantConfig,
    scenario: str = Scenario.SUNNY,
    random_seed: int = 50,
) -> OptimizationRequest:
    request = build_mock_request(service_date, plant_config, scenario, random_seed)
    output_path = output_path or default_request_path(scenario, service_date)
    write_json(output_path, request.to_dict())
    return request


def default_request_path(scenario: str, service_date: date, output_dir: str | Path = "inputs") -> Path:
    return Path(output_dir) / f"request_{scenario}_{service_date.isoformat()}.json"


def _build_request(
    scenario: str,
    service_date: date,
    plant_config: PlantConfig,
    random_seed: int,
    load_profile: List[float],
) -> OptimizationRequest:
    scenario_meta = _scenario_meta(scenario, plant_config, random_seed)
    day_start = datetime.combine(service_date, datetime.min.time())
    forecast = []
    for idx, (load_kw, pv_kw) in enumerate(zip(load_profile, scenario_meta["pv_profile"])):
        timestamp = day_start + timedelta(minutes=idx * plant_config.prediction_interval_minutes)
        forecast.append(
            ForecastPoint(
                timestamp=timestamp,
                load_kw=load_kw,
                pv_kw=pv_kw,
                price_yuan_per_kwh=_tariff_for_hour(timestamp.hour),
            )
        )
    return OptimizationRequest(
        service_date=service_date,
        scenario=scenario,
        prediction_interval_minutes=plant_config.prediction_interval_minutes,
        description=scenario_meta["description"],
        pv_forecast_mape=scenario_meta["pv_forecast_mape"],
        grid_charge_cap_kw=scenario_meta["grid_charge_cap_kw"],
        forecast=forecast,
    )


def _scenario_meta(scenario: str, plant_config: PlantConfig, random_seed: int) -> dict:
    if scenario == Scenario.SUNNY:
        return {
            "description": "晴天：光伏出力充足，优先光伏充电，峰段满功率放电。",
            "pv_forecast_mape": 0.08,
            "pv_profile": _sunny_pv_profile(plant_config, random_seed),
            "grid_charge_cap_kw": 0.0,
        }
    if scenario == Scenario.CLOUDY:
        return {
            "description": "阴雨/多云：光伏波动且不足，允许少量市电补充充电。",
            "pv_forecast_mape": 0.18,
            "pv_profile": _cloudy_pv_profile(plant_config, random_seed),
            "grid_charge_cap_kw": plant_config.grid_charge_cap_kw,
        }
    if scenario == Scenario.OVERCAST:
        return {
            "description": "阴天：光伏几乎无出力，主要依赖谷段少量市电充电。",
            "pv_forecast_mape": 0.25,
            "pv_profile": _overcast_pv_profile(plant_config, random_seed),
            "grid_charge_cap_kw": plant_config.grid_charge_cap_kw,
        }
    raise ValueError(f"unsupported scenario: {scenario}")


def _tariff_for_hour(hour: int) -> float:
    if hour in TimeOfUsePeriod.VALLEY_HOURS:
        return FixPriceFee.VALLEY
    if hour in TimeOfUsePeriod.PEAK_HOURS:
        return FixPriceFee.PEAK
    return FixPriceFee.FLAT


def _load_profile(plant_config: PlantConfig, random_seed: int) -> List[float]:
    rng = _rng(random_seed, "load")
    return [
        round(plant_config.load_base_kw + rng.uniform(-plant_config.mock_load_fluctuation_kw, plant_config.mock_load_fluctuation_kw), 2)
        for _ in range(_step_count(plant_config))
    ]


def _sunny_pv_profile(plant_config: PlantConfig, random_seed: int) -> List[float]:
    values = []
    rng = _rng(random_seed, Scenario.SUNNY)
    peak_kw = min(plant_config.sunny_pv_peak_kw, plant_config.pv_capacity_kw)
    for time_index in _time_indexes(plant_config):
        if 6 <= time_index <= 18:
            shape = math.sin((time_index - 6) / 12.0 * math.pi)
            factor = rng.uniform(0.96, 1.02)
            values.append(round(min(plant_config.pv_capacity_kw, max(0.0, peak_kw * shape * factor)), 2))
        else:
            values.append(0.0)
    return values


def _cloudy_pv_profile(plant_config: PlantConfig, random_seed: int) -> List[float]:
    values = []
    rng = _rng(random_seed, Scenario.CLOUDY)
    peak_kw = min(plant_config.cloudy_pv_peak_kw, plant_config.pv_capacity_kw)
    for time_index in _time_indexes(plant_config):
        if 6 <= time_index <= 18:
            shape = math.sin((time_index - 6) / 12.0 * math.pi)
            cloud_factor = rng.uniform(0.45, 1.0)
            values.append(round(min(plant_config.pv_capacity_kw, max(0.0, peak_kw * shape * cloud_factor)), 2))
        else:
            values.append(0.0)
    return values


def _overcast_pv_profile(plant_config: PlantConfig, random_seed: int) -> List[float]:
    values = []
    rng = _rng(random_seed, Scenario.OVERCAST)
    peak_kw = min(plant_config.overcast_pv_peak_kw, plant_config.pv_capacity_kw)
    for time_index in _time_indexes(plant_config):
        if 7 <= time_index <= 17:
            shape = math.sin((time_index - 7) / 10.0 * math.pi)
            overcast_factor = rng.uniform(0.15, 1.0)
            values.append(round(min(plant_config.pv_capacity_kw, max(0.0, peak_kw * shape * overcast_factor)), 2))
        else:
            values.append(0.0)
    return values


def _rng(random_seed: int, key: str) -> random.Random:
    seed_offset = sum(ord(ch) for ch in key)
    return random.Random(random_seed + seed_offset)


def _step_count(plant_config: PlantConfig) -> int:
    return int(24 * 60 / plant_config.prediction_interval_minutes)


def _time_indexes(plant_config: PlantConfig) -> List[float]:
    return [idx * plant_config.prediction_interval_minutes / 60.0 for idx in range(_step_count(plant_config))]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate mock optimization request JSON.")
    parser.add_argument(
        "--output",
        default=None,
        help="Output request JSON path. Default: inputs/request_<scenario>_<date>.json.",
    )
    parser.add_argument(
        "--output-dir",
        default="inputs",
        help="Output directory used when --output is omitted. Default is inputs.",
    )
    parser.add_argument("--date", default=None, help="Service date in YYYY-MM-DD format. Default is tomorrow.")
    parser.add_argument("--random-seed", type=int, default=50, help="Random seed for reproducible mock data.")
    parser.add_argument(
        "--prediction-interval-minutes",
        type=int,
        default=None,
        help="Forecast interval in minutes. Default uses PlantConfig, currently 15.",
    )
    parser.add_argument(
        "--scenario",
        choices=[Scenario.SUNNY, Scenario.CLOUDY, Scenario.OVERCAST],
        default=Scenario.SUNNY,
        help="Scenario to generate.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    plant_config = PlantConfig()
    if args.prediction_interval_minutes is not None:
        plant_config.prediction_interval_minutes = args.prediction_interval_minutes
    plant_config.validate()

    service_date = date.fromisoformat(args.date) if args.date else date.today() + timedelta(days=1)
    output_path = Path(args.output) if args.output else default_request_path(args.scenario, service_date, args.output_dir)
    write_mock_request(output_path, service_date, plant_config, args.scenario, args.random_seed)
    print(f"Mock request written to {output_path.resolve()}")
    return 0


if __name__ == "__main__":
    main()
