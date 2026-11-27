import uuid
from pathlib import Path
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


def dispatch_chart(df, outcome_col, group_col, plot_type, p_value, n_groups, style=None):
    style = style or DEFAULT_STYLE
    resolved = style.chart_type if style.chart_type != "auto" else plot_type

    apply_gms_style()
    ext = style.fmt
    name = f"{uuid.uuid4().hex[:8]}.{ext}"
    path = CHART_DIR / name

    try:
        # Skip groupby for Forest Plots
        if resolved == "forest":
            groups_data = {}
        else:
            groups_data = {
                str(k): v[outcome_col].astype(float).tolist()
                for k, v in df.groupby(group_col)
            } if n_groups == 2 else {}

        if resolved == "column_scatter" and n_groups == 2:
            eb = style.error_bar if style.error_bar != "auto" else "95ci"
            if eb == "none":
                eb = "sd"
            plot_column_scatter(
                groups=groups_data, ylabel=style.ylabel or outcome_col,
                error_bar=eb, p_value=p_value, save_path=str(path),
                dpi=style.dpi, fmt=style.fmt, p_display=style.p_display,
            )

        elif resolved == "box" and n_groups == 2:
            plot_boxplot(
                groups=groups_data, ylabel=style.ylabel or outcome_col,
                p_value=p_value, save_path=str(path),
                dpi=style.dpi, fmt=style.fmt, p_display=style.p_display,
            )

        elif resolved == "violin" and n_groups == 2:
            plot_violin(
                groups=groups_data, ylabel=style.ylabel or outcome_col,
                p_value=p_value, save_path=str(path),
                dpi=style.dpi, fmt=style.fmt, p_display=style.p_display,
            )

        elif resolved == "paired_line" and n_groups == 2:
            grps = sorted(df[group_col].unique())
            a = df[df[group_col] == grps[0]][outcome_col].astype(float).tolist()
            b = df[df[group_col] == grps[1]][outcome_col].astype(float).tolist()
            if len(a) != len(b):
                return None
            plot_paired_line(
                pairs=list(zip(a, b)), labels=[str(g) for g in grps],
                ylabel=style.ylabel or outcome_col,
                p_value=p_value, save_path=str(path),
                dpi=style.dpi, fmt=style.fmt, p_display=style.p_display,
            )

        elif resolved == "simple_bar" and n_groups == 2:
            plot_simple_bar(
                groups=groups_data, ylabel=style.ylabel or outcome_col,
                error_type=style.error_bar if style.error_bar != "auto" else "sem", p_value=p_value, save_path=str(path),
                dpi=style.dpi, fmt=style.fmt, p_display=style.p_display, palette=style.palette,
            )
        elif resolved == "line" and n_groups == 2:
            # Quick Line graph connecting the two group means
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(5, 4))
            means = [df[df[group_col]==g][outcome_col].mean() for g in groups_data.keys()]
            ax.plot(list(groups_data.keys()), means, marker="o", linewidth=2, color=get_color(style.palette, 0))
            ax.set_ylabel(style.ylabel or outcome_col)
            plt.tight_layout(); plt.savefig(path, dpi=style.dpi, format=style.fmt); plt.close(fig)

        elif resolved == "forest":
            from charts.plot_forest import plot_forest
            
            # Remove empty unnamed columns that pandas sometimes creates
            df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
            cols = [c for c in df.columns if str(c).strip() != ""]
            
            if len(cols) < 4:
                raise ValueError(f"Forest plot requires 4 columns, but found {len(cols)}: {list(df.columns)}")
            
            # Use the first 4 valid columns
            cols = cols[:4]
            
            # Use the first 4 columns directly to avoid string matching issues
            labels = df[cols[0]].astype(str).tolist()
            effects = df[cols[1]].astype(float).tolist()
            ci_low = df[cols[2]].astype(float).tolist()
            ci_high = df[cols[3]].astype(float).tolist()
            
            plot_forest(
                labels=labels,
                effects=effects,
                ci_low=ci_low,
                ci_high=ci_high,
                null_value=1.0,
                log_scale=True,
                xlabel=style.xlabel or "Effect Size",
                title=style.title or "Forest Plot",
                save_path=str(path)
            )
        elif resolved == "obs_vs_exp":
            # Observed vs Expected visualization
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(5, 4))
            obs = [len(v) for v in groups_data.values()]
            exp = [sum(obs)/len(obs)] * len(obs)
            x = range(len(obs))
            ax.bar([i-0.2 for i in x], obs, width=0.4, label="Observed", color=get_color(style.palette, 0))
            ax.bar([i+0.2 for i in x], exp, width=0.4, label="Expected", color="#9fb0c9")
            ax.set_xticks(x); ax.set_xticklabels(list(groups_data.keys()))
            ax.legend()
            plt.tight_layout(); plt.savefig(path, dpi=style.dpi, format=style.fmt); plt.close(fig)

        elif resolved == "grouped_bar":
            ct = pd.crosstab(df[group_col], df[outcome_col])
            plot_grouped_bar(
                table=ct.values.tolist(),
                row_labels=[str(r) for r in ct.index],
                col_labels=[str(c) for c in ct.columns],
                ylabel="Count",
                title=style.title or f"{outcome_col} by {group_col}",
                p_value=p_value, save_path=str(path),
                dpi=style.dpi, fmt=style.fmt, p_display=style.p_display,
            )

        else:
            return None

        return register_chart(path)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"CHART ERROR ({resolved}): {e}")
        return None
