"""
User-controlled chart style. Frontend sends JSON; backend parses to this.
All fields optional with sensible defaults.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Literal


class StyleSpec(BaseModel):
    # Chart type — "auto" means trust the rule engine
    chart_type: Literal[
        "auto", "column_scatter", "grouped_bar_scatter", "box", "paired_line",
        "grouped_bar", "violin", "simple_bar", "line", "obs_vs_exp",
        "kaplan_meier", "forest", "heatmap", "histogram"
    ] = "auto"

    # Error bars
    error_bar: Literal["auto", "sd", "sem", "95ci", "iqr", "none"] = "auto"

    # P-value display
    p_display: Literal["both", "stars", "exact", "none"] = "both"

    # Colors
    palette: Literal["gms", "viridis", "gray", "grayscale",
                     "colorblind", "dark"] = "gms"

    @field_validator("palette")
    @classmethod
    def _normalize_palette(cls, v):
        return "gray" if v == "grayscale" else v

    # Marker
    marker: Literal["circle", "square", "triangle", "diamond"] = "circle"
    marker_size: Literal["small", "medium", "large"] = "medium"

    # Layout
    fig_w: float = Field(default=5.0, ge=2, le=20)
    fig_h: float = Field(default=4.0, ge=2, le=20)
    dpi: int = Field(default=300, ge=72, le=1200)
    fmt: Literal["png", "svg", "pdf", "tiff", "eps"] = "png"

    # Labels (empty string = auto)
    title: str = ""
    xlabel: str = ""
    ylabel: str = ""
    yscale: Literal["linear", "log", "normalize"] = "linear"
    ymin: float | None = None
    ymax: float | None = None
    ytick: float | None = None

    # Y-axis scale (for grouped multi-variable charts with different scales)
    log_scale: bool = False


DEFAULT_STYLE = StyleSpec()
