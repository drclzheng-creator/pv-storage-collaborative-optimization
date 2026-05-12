from __future__ import annotations

from pathlib import Path
from typing import Any


def import_pyplot() -> Any | None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    return plt


def apply_grid_and_legend(axis: Any) -> None:
    axis.grid(True, alpha=0.3)
    axis.legend(loc="best")


def save_and_close_figure(fig: Any, output_path: str | Path, dpi: int = 160) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output_path, dpi=dpi)
    try:
        import matplotlib.pyplot as plt

        plt.close(fig)
    except ImportError:
        pass
    return output_path
