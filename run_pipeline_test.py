import argparse
import logging
from datetime import date
from pathlib import Path

from config.plant_config import PlantConfig
from constants.scenario import Scenario
from data_objects.optimization_request import OptimizationRequest
from request_generation_test import default_request_path, write_mock_request
from utils.json_utils import read_json
from yueda_simulation.yueda_pipeline import YuedaPipeline, YuedaPipelineRequest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Yueda day-ahead PV-storage LP optimization.")
    parser.add_argument(
        "--scenario",
        choices=[Scenario.SUNNY, Scenario.CLOUDY, Scenario.OVERCAST, Scenario.ALL],
        default=Scenario.OVERCAST,
        help="Scenario to run.",
    )
    parser.add_argument("--output-dir", default="outputs", help="Directory for CSV outputs.")
    parser.add_argument("--date", default=None, help="Service date in YYYY-MM-DD format. Default is tomorrow.")
    parser.add_argument(
        "--request-json",
        default=None,
        help="Optimization request JSON path. If omitted, mock request data is generated and written first.",
    )
    parser.add_argument(
        "--mock-request-output",
        default=None,
        help="Output path for generated mock request JSON when --request-json is omitted. "
        "Default: inputs/request_<scenario>_<date>.json.",
    )
    parser.add_argument("--random-seed", type=int, default=50, help="Random seed for reproducible mock data.")
    parser.add_argument(
        "--prediction-interval-minutes",
        type=int,
        default=None,
        help="Forecast interval in minutes. Default uses PlantConfig, currently 15.",
    )
    parser.add_argument(
        "--no-visualization",
        action="store_true",
        help="Skip PNG visualization output.",
    )
    parser.add_argument("--log-level", default="INFO", help="Python logging level. Default is INFO.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    logging.info(
        "Start Yueda day-ahead optimization: scenario=%s, date=%s, output_dir=%s, random_seed=%s, visualization=%s",
        args.scenario,
        args.date or YuedaPipelineRequest.service_date.isoformat(),
        args.output_dir,
        args.random_seed,
        not args.no_visualization,
    )
    plant_config = PlantConfig()
    if args.prediction_interval_minutes is not None:
        plant_config.prediction_interval_minutes = args.prediction_interval_minutes

    if args.scenario == Scenario.ALL:
        raise ValueError("request.json now contains exactly one scenario. Please run sunny/cloudy/overcast separately.")

    service_date = date.fromisoformat(args.date) if args.date else YuedaPipelineRequest.service_date
    optimization_request = None
    if args.request_json:
        optimization_request = OptimizationRequest.from_dict(read_json(args.request_json))
        optimization_request.validate()
        if optimization_request.scenario != args.scenario:
            raise ValueError(
                f"request contains scenario {optimization_request.scenario}, but CLI requested {args.scenario}."
            )
        service_date = optimization_request.service_date
        plant_config.prediction_interval_minutes = optimization_request.prediction_interval_minutes
    else:
        request_path = (
            Path(args.mock_request_output)
            if args.mock_request_output
            else default_request_path(args.scenario, service_date)
        )
        optimization_request = write_mock_request(
            request_path,
            service_date=service_date,
            plant_config=plant_config,
            scenario=args.scenario,
            random_seed=args.random_seed,
        )
        logging.info("Mock request JSON written to: %s", request_path.resolve())

    request = YuedaPipelineRequest(
        scenario=args.scenario,
        service_date=service_date,
        output_dir=args.output_dir,
        plant_config=plant_config,
        random_seed=args.random_seed,
        enable_visualization=not args.no_visualization,
        prediction_interval_minutes=None,
        optimization_request=optimization_request,
    )
    YuedaPipeline(request).run()
    logging.info("Yueda day-ahead optimization finished")
    return 0


if __name__ == "__main__":
    main()
