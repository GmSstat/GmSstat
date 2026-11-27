"""
Central color palettes for all GmSSTAT charts.
"""
PALETTES = {
    "gms":        ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3"],
    "viridis":    ["#440154", "#31688E", "#35B779", "#FDE725", "#90D743"],
    "colorblind": ["#0173B2", "#DE8F05", "#029E73", "#D55E00", "#CC78BC"],
    "gray":       ["#222222", "#555555", "#777777", "#999999", "#BBBBBB"],
    "dark":       ["#00D9FF", "#FF6B6B", "#4ECDC4", "#FFE66D", "#A8E6CF"],
}
DEFAULT_PALETTE = "gms"

def get_color(palette_name: str, index: int) -> str:
    colors = PALETTES.get(palette_name or DEFAULT_PALETTE, PALETTES[DEFAULT_PALETTE])
    return colors[index % len(colors)]
