"""Display-only components for the local atmospheric forecasting console."""

from __future__ import annotations

import base64
from functools import lru_cache
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ASSETS = Path(__file__).resolve().parents[3] / "assets"
CYAN, BLUE, AMBER = "#74e4d6", "#8ab1ff", "#ffc277"
HOURS = (1, 3, 6)
REGIONS = ("north", "south", "east", "west", "central")


@lru_cache(maxsize=1)
def _style() -> str:
    sky = base64.b64encode((ASSETS / "singapore-atmosphere.webp").read_bytes()).decode("ascii")
    css = (ASSETS / "console.css").read_text(encoding="utf-8")
    return f"<style>{css}\n.pm-hero{{--sky:url(data:image/webp;base64,{sky})}}</style>"


def masthead() -> None:
    st.html(_style())
    st.html(
        '<header class="pm-hero"><div><div class="pm-kicker">Singapore · Regional forecasting</div>'
        "<h1><span>PM2.5</span> INTELLIGENCE SYSTEM</h1>"
        '<div class="pm-subtitle">Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore</div>'
        "</div></header>"
    )


def heading(title: str, tag: str) -> None:
    st.html(
        f'<div class="pm-heading"><h2>{escape(title)}</h2><span class="pm-tag">{escape(tag)}</span></div>'
    )


def panel_title(title: str, note: str) -> None:
    st.html(
        f'<div class="pm-plot-title">{escape(title)}</div><div class="pm-plot-note">{escape(note)}</div>'
    )


def render_points(
    frame: pd.DataFrame, issue, region: str, model: str, model_columns: dict[str, str]
) -> None:
    """Consume regional point predictions and their target timestamps without rounding the input."""
    selected = frame.loc[frame["region"] == region].sort_values("horizon_hours")
    keys = list(model_columns)
    primary = keys[-1]
    paired = len(keys) == 3
    accent = AMBER if paired else CYAN
    label = model_columns[primary]
    tiles = []
    for row in selected.to_dict("records"):
        hour = row["horizon_hours"]
        target = pd.Timestamp(row["target_time_sgt"]).strftime("%d %b %Y · %H:%M")
        references = ""
        if paired:
            references = (
                '<div class="pm-refs">'
                + "".join(
                    f'<span class="pm-ref{idx}">{escape(model_columns[key])} <b>{row[key]:.2f}</b></span>'
                    for idx, key in enumerate(keys[:2])
                )
                + "</div>"
            )
            difference = row[keys[2]] - row[keys[1]]
            references += (
                f'<div class="pm-diff">Momentum − FG_WIND &nbsp; {difference:+.4f} µg/m³</div>'
            )
        tiles.append(
            f'<article class="pm-card" style="--accent:{accent}"><div class="pm-horizon">{hour} '
            f'{"HOUR" if hour == 1 else "HOURS"} AHEAD</div><div class="pm-value">{row[primary]:.2f}'
            f'<span class="pm-unit">µg/m³</span></div><div class="pm-model">{escape(label)}</div>'
            f'<div class="pm-stamp">Target {target} SGT</div>{references}</article>'
        )
    stamp = pd.Timestamp(issue).strftime("%d %b %Y · %H:%M SGT")
    st.html(
        f'<div class="pm-meta">{escape(region.title())} region &nbsp; / &nbsp; Issued {stamp} &nbsp; / &nbsp; {escape(model)}</div>'
        + '<div class="pm-cards">'
        + "".join(tiles)
        + "</div>"
    )

    chart_col, matrix_col = st.columns([1.13, 1])
    with chart_col.container(border=True, key="panel_horizons"):
        panel_title(
            "Model comparison" if paired else "Forecast by horizon",
            f"{region.title()} · point forecasts in µg/m³",
        )
        long = selected.melt(
            id_vars="horizon_hours", value_vars=keys, var_name="Model", value_name="concentration"
        )
        long["Model"] = long["Model"].map(model_columns)
        palette = [CYAN, BLUE, AMBER] if paired else [CYAN]
        series = list(model_columns.values())
        chart = (
            alt.Chart(long)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
            .encode(
                x=alt.X("horizon_hours:O", title="Hours ahead", axis=alt.Axis(labelAngle=0)),
                xOffset=alt.XOffset("Model:N", sort=series),
                y=alt.Y("concentration:Q", title="µg/m³", scale=alt.Scale(zero=True)),
                color=alt.Color(
                    "Model:N",
                    scale=alt.Scale(domain=series, range=palette),
                    legend=alt.Legend(orient="top", title=None) if paired else None,
                ),
                tooltip=[
                    alt.Tooltip("Model:N"),
                    alt.Tooltip("horizon_hours:O", title="Hours ahead"),
                    alt.Tooltip("concentration:Q", title="µg/m³", format=".4f"),
                ],
            )
            .properties(height=191)
            .configure(background="transparent")
            .configure_view(stroke=None)
            .configure_axis(
                labelColor="#c0d3df",
                titleColor="#c0d3df",
                gridColor="#253c4d",
                domainColor="#3c5262",
                labelFontSize=12,
                titleFontSize=12,
            )
            .configure_legend(labelColor="#d3e3ee", labelFontSize=12)
        )
        st.altair_chart(chart, width="stretch", theme=None)
    with matrix_col.container(border=True, key="panel_regions"):
        panel_title("Regional forecast comparison", f"{label} · five regions · µg/m³")
        grid = frame.pivot(index="region", columns="horizon_hours", values=primary)
        scale = max(float(grid.max().max()), 1.0)
        rows = []
        for area in REGIONS:
            cells = "".join(
                f'<td>{grid.at[area, h]:.2f}<small aria-hidden="true" style="color:{accent};'
                f'width:{max(0.0, grid.at[area, h]) / scale * 100:.2f}%"></small></td>'
                for h in HOURS
            )
            active = "pm-active" if area == region else ""
            rows.append(f'<tr class="{active}"><td>{area.title()}</td>{cells}</tr>')
        st.html(
            '<table class="pm-grid"><thead><tr><th>Region</th><th>+1 h</th><th>+3 h</th>'
            "<th>+6 h</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
        )


def fg0_points(result, region: str) -> None:
    frame = pd.DataFrame([point.to_dict() for point in result.forecasts]).rename(
        columns={"target_time": "target_time_sgt"}
    )
    render_points(
        frame, result.issue_time, region, result.model_pack, {"predicted_pm25_ugm3": "FG0"}
    )
