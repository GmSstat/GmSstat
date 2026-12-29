"""Route chart requests to chart-specific renderers."""
import uuid
import numpy as np
import pandas as pd

from charts.style_spec import StyleSpec, DEFAULT_STYLE
from charts.palettes import get_color
from charts.style import apply_gms_style
from charts.plot_column_scatter import plot_column_scatter
from charts.plot_boxplot import plot_boxplot
from charts.plot_paired_line import plot_paired_line
from charts.plot_grouped_bar import plot_grouped_bar
from charts.plot_violin import plot_violin
from charts.plot_simple_bar import plot_simple_bar
from charts.temp_store import CHART_DIR, register_chart


def dispatch_chart(df, outcome_col, group_col, plot_type, p_value,
                   n_groups, style=None, error_bar=None):
    style = style or DEFAULT_STYLE
    resolved = style.chart_type if style.chart_type != "auto" else plot_type
    if resolved == "grouped_bar_scatter":
        resolved = "column_scatter"
    apply_gms_style()
    path = CHART_DIR / f"{uuid.uuid4().hex[:12]}.{style.fmt}"

    try:
        if resolved == "forest":
            from charts.plot_forest import plot_forest
            clean = df.loc[:, ~df.columns.astype(str).str.contains(r"^Unnamed")]
            cols = [c for c in clean.columns if str(c).strip()]
            if len(cols) < 4:
                raise ValueError("Forest plot requires label, estimate, lower CI and upper CI columns.")
            cols = cols[:4]
            labels = clean[cols[0]].astype(str).tolist()
            effects = pd.to_numeric(clean[cols[1]], errors="coerce").to_numpy()
            low = pd.to_numeric(clean[cols[2]], errors="coerce").to_numpy()
            high = pd.to_numeric(clean[cols[3]], errors="coerce").to_numpy()
            plot_forest(labels, effects, low, high, null_value=1.0,
                        log_scale=True, xlabel=style.xlabel or "Effect size",
                        title=style.title or "Forest Plot", save_path=str(path),
                        palette=style.palette, dpi=style.dpi, fmt=style.fmt)
            return register_chart(path)

        if resolved == "grouped_bar":
            df2 = df.copy().dropna(how="all")
            if len(df2.columns) < 2:
                raise ValueError("Grouped bar needs X column + at least one numeric column.")
            xcol = str(df2.columns[0])
            series_cols = []
            for c in df2.columns[1:]:
                num = pd.to_numeric(df2[c], errors="coerce")
                if num.notna().any():
                    df2[c] = num
                    series_cols.append(str(c))
            if not series_cols:
                raise ValueError("Grouped bar needs at least one numeric variable column.")

            # Preserve X order
            row_order = []
            for v in df2[xcol].astype(str).tolist():
                s = str(v).strip()
                if s and s not in row_order:
                    row_order.append(s)

            # Build means + raw replicate lists per (row, series)
            table = np.zeros((len(row_order), len(series_cols)), dtype=float)
            raw_groups = [[[] for _ in series_cols] for _ in row_order]
            for ri, rlab in enumerate(row_order):
                sub = df2[df2[xcol].astype(str).str.strip() == rlab]
                for ci, scol in enumerate(series_cols):
                    vals = pd.to_numeric(sub[scol], errors="coerce").dropna().astype(float).tolist()
                    raw_groups[ri][ci] = vals
                    table[ri, ci] = float(np.mean(vals)) if vals else 0.0

            eb = (error_bar if error_bar in {"sd", "sem", "95ci", "iqr", "none"}
                  else getattr(style, "error_bar", "none"))
            if not eb or eb == "auto":
                eb = "sd"

            plot_grouped_bar(
                row_labels=row_order,
                col_labels=series_cols,
                table=table,
                raw_groups=raw_groups,
                error_bar=eb,
                ylabel=style.ylabel or "",
                xlabel=style.xlabel or "",
                title=style.title or "",
                save_path=str(path),
                dpi=style.dpi, fmt=style.fmt, palette=style.palette,
                yscale=getattr(style, "yscale", "linear"),
                ymin=getattr(style, "ymin", None),
                ymax=getattr(style, "ymax", None),
                ytick=getattr(style, "ytick", None),
            )
            return register_chart(path)

        if group_col not in df or outcome_col not in df:
            raise ValueError("Selected grouping and outcome columns were not found.")

        group_order = list(pd.unique(df[group_col].dropna()))
        groups_data = {}
        for group in group_order:
            vals = pd.to_numeric(df.loc[df[group_col] == group, outcome_col],
                                 errors="coerce").dropna()
            groups_data[str(group)] = vals.astype(float).tolist()
        groups_data = {k: v for k, v in groups_data.items() if v}
        if not groups_data:
            raise ValueError("No valid numeric observations were found in the selected outcome.")

        error = (error_bar if error_bar in {"sd", "sem", "95ci", "iqr"}
                 else style.error_bar if style.error_bar not in ("auto", "none")
                 else "sem")
        common = dict(dpi=style.dpi, fmt=style.fmt, p_display=style.p_display,
                      palette=style.palette, title=style.title,
                      xlabel=style.xlabel or group_col)

        if resolved == "column_scatter":
            plot_column_scatter(groups=groups_data, ylabel=style.ylabel or outcome_col,
                                error_bar=error, p_value=p_value,
                                yscale=getattr(style, "yscale", "linear"),
                                save_path=str(path), **common)
        elif resolved == "box":
            plot_boxplot(groups=groups_data, ylabel=style.ylabel or outcome_col,
                         p_value=p_value,
                         ymin=getattr(style, "ymin", None),
                         ymax=getattr(style, "ymax", None),
                         ytick=getattr(style, "ytick", None),
                         yscale=getattr(style, "yscale", "linear"),
                         save_path=str(path), **common)
        elif resolved == "violin":
            plot_violin(groups=groups_data, ylabel=style.ylabel or outcome_col,
                        p_value=p_value,
                        ymin=getattr(style, "ymin", None),
                        ymax=getattr(style, "ymax", None),
                        ytick=getattr(style, "ytick", None),
                        yscale=getattr(style, "yscale", "linear"),
                        save_path=str(path), **common)
        elif resolved == "simple_bar":
            plot_simple_bar(groups=groups_data, ylabel=style.ylabel or outcome_col,
                            error_type=error, p_value=p_value,
                            ymin=getattr(style, "ymin", None),
                            ymax=getattr(style, "ymax", None),
                            ytick=getattr(style, "ytick", None),
                            yscale=getattr(style, "yscale", "linear"),
                            save_path=str(path), **common)
        elif resolved == "paired_line":
            if len(groups_data) != 2:
                raise ValueError("Paired before/after plots require exactly two groups.")
            first, second = list(groups_data)
            first_values = pd.to_numeric(df.loc[df[group_col].astype(str) == first, outcome_col],
                                         errors="coerce")
            second_values = pd.to_numeric(df.loc[df[group_col].astype(str) == second, outcome_col],
                                          errors="coerce")
            pair_frame = pd.DataFrame({"first": first_values, "second": second_values}).dropna()
            if pair_frame.empty:
                raise ValueError("No complete paired observations were found.")
            plot_paired_line(
                pairs=pair_frame.to_numpy(),
                labels=[first, second], ylabel=style.ylabel or outcome_col,
                p_value=p_value, save_path=str(path), dpi=style.dpi,
                fmt=style.fmt, p_display=style.p_display, palette=style.palette,
                title=style.title or "Paired observations",
                xlabel=style.xlabel or "Condition")
        elif resolved == "line":
            import matplotlib.pyplot as plt
            means = [sum(v)/len(v) for v in groups_data.values()]
            width = min(20, max(5.5, .62*len(groups_data)+2.5))
            fig, ax = plt.subplots(figsize=(width, 4.8))
            x = range(len(groups_data))
            ax.plot(list(x), means, marker="o", linewidth=2,
                    color=get_color(style.palette, 0))
            ax.set_xticks(list(x))
            ax.set_xticklabels(list(groups_data), rotation=35 if len(groups_data)>6 else 0,
                               ha="right" if len(groups_data)>6 else "center")
            ax.set_ylabel(style.ylabel or outcome_col)
            ax.set_xlabel(style.xlabel or group_col)
            ax.set_title(style.title or f"{outcome_col} by {group_col}")
            fig.tight_layout()
            fig.savefig(path, dpi=style.dpi, format=style.fmt,
                        bbox_inches="tight", pad_inches=.18)
            plt.close(fig)
        elif resolved == "obs_vs_exp":
            import matplotlib.pyplot as plt
            observed = [len(v) for v in groups_data.values()]
            expected = [sum(observed)/len(observed)] * len(observed)
            x = range(len(observed))
            width = min(20, max(5.5, .62*len(observed)+2.5))
            fig, ax = plt.subplots(figsize=(width, 4.8))
            ax.bar([i-.2 for i in x], observed, width=.4, label="Observed",
                   color=get_color(style.palette, 0))
            ax.bar([i+.2 for i in x], expected, width=.4, label="Expected",
                   color=get_color(style.palette, 1))
            ax.set_xticks(list(x)); ax.set_xticklabels(list(groups_data))
            ax.set_ylabel(style.ylabel or "Count")
            ax.set_xlabel(style.xlabel or group_col)
            ax.set_title(style.title or "Observed vs Expected")
            ax.legend()
            fig.tight_layout()
            fig.savefig(path, dpi=style.dpi, format=style.fmt,
                        bbox_inches="tight", pad_inches=.18)
            plt.close(fig)
        else:
            raise ValueError(f"Unsupported chart type: {resolved}")

        return register_chart(path)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print(f"CHART ERROR ({resolved}): {exc}")
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass
        return None
