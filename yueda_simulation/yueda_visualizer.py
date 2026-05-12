from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from data_objects.algo_result import AlgoResult
from data_objects.problem_dto import ProblemDTO
from utils.plot_utils import apply_grid_and_legend, import_pyplot, save_and_close_figure


logger = logging.getLogger(__name__)


class YuedaVisualizer:
    def __init__(self, output_dir: str | Path):
        self.output_dir = Path(output_dir)
        self.message = ""

    def export(self, problem: ProblemDTO, result: AlgoResult) -> Optional[Path]:
        if not result.hourly_records:
            self.message += f"{problem.scenario}: skip visualization because result is empty.\n"
            logger.info("Skip visualization: scenario=%s, empty result", problem.scenario)
            return None

        plt = import_pyplot()
        if plt is None:
            self.message += "matplotlib is not installed. Visualization skipped.\n"
            logger.info("Skip visualization: matplotlib is not installed")
            return None

        self.output_dir.mkdir(parents=True, exist_ok=True)
        x = [step.time_index for step in problem.time_steps]
        load_kw = [step.load_kw for step in problem.time_steps]
        pv_kw = [step.pv_kw for step in problem.time_steps]
        price = [step.price_yuan_per_kwh for step in problem.time_steps]
        charge_kw = [r["pv_to_batt_kw"] + r["grid_to_batt_kw"] for r in result.hourly_records]
        discharge_kw = [r["batt_to_load_kw"] for r in result.hourly_records]
        grid_charge_kw = [r["grid_to_batt_kw"] for r in result.hourly_records]
        grid_import_kw = [r["grid_import_kw"] for r in result.hourly_records]
        soc_kwh = [r["soc_kwh"] for r in result.hourly_records]
        width = problem.time_steps[0].duration_hours * 0.9

        fig, axes = plt.subplots(4, 1, figsize=(12, 12), sharex=True)
        axes[0].plot(x, load_kw, marker="o", markersize=2.5, color="#2563eb", label="load forecast")
        axes[0].plot(x, pv_kw, marker="o", markersize=2.5, color="#f59e0b", label="pv forecast")
        axes[0].set_ylabel("kW")
        axes[0].set_title(f"{problem.scenario} day-ahead forecast and storage schedule")
        apply_grid_and_legend(axes[0])

        axes[1].step(x, price, where="post", marker="o", markersize=2.5, color="#7c3aed", label="price forecast")
        axes[1].set_ylabel("yuan/kWh")
        apply_grid_and_legend(axes[1])

        axes[2].bar(x, charge_kw, width=width, color="#16a34a", alpha=0.65, label="charge")
        axes[2].bar(x, [-value for value in discharge_kw], width=width, color="#dc2626", alpha=0.65, label="discharge")
        axes[2].plot(x, grid_import_kw, marker="o", markersize=2.2, color="#2563eb", linewidth=1.6, label="grid import")
        axes[2].plot(x, grid_charge_kw, marker="o", markersize=2.2, color="#111827", linewidth=1.6, label="grid charge")
        axes[2].axhline(0, color="#111827", linewidth=0.8)
        axes[2].set_ylabel("kW")
        apply_grid_and_legend(axes[2])

        axes[3].plot(x, soc_kwh, marker="o", markersize=2.5, color="#0891b2", label="storage energy")
        axes[3].set_ylabel("kWh")
        axes[3].set_xlabel("hour")
        axes[3].set_xlim(0, 24)
        axes[3].set_xticks(list(range(0, 25, 2)))
        apply_grid_and_legend(axes[3])

        output_path = self.output_dir / f"visualization_{problem.scenario}_{problem.service_date.isoformat()}.png"
        save_and_close_figure(fig, output_path)
        logger.info("Visualization figure saved: scenario=%s, path=%s", problem.scenario, output_path)
        return output_path
