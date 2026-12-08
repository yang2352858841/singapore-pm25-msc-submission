"""Streamlit view for the independent Wind Momentum replay."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from xgboost.core import XGBoostError

from pm25_forecasting.dashboard import console
from pm25_forecasting.forecasting.wind_momentum_replay import (
    BASE,
    CANDIDATE,
    FG0,
    FOLD,
    PACK_ID,
    REGIONS,
    TIMESTAMP_SUFFIXES,
    WIND_VARIABLES,
    WindReplay,
    read_manifest,
    run_replay,
)
from research_extensions.wind_momentum import wind_momentum_proxy as proxy


def _stamp(value: pd.Timestamp) -> str:
    return "—" if pd.isna(value) else value.strftime("%Y-%m-%d %H:%M:%S")


def _input_rows(result: WindReplay, region: str) -> list[dict]:
    row = result.inputs.loc[region]
    resultant = np.hypot(row[proxy.SINE], row[proxy.COSINE])
    bearing = (
        float(np.degrees(np.arctan2(row[proxy.SINE], row[proxy.COSINE])) % 360)
        if resultant > proxy.EPSILON
        else np.nan
    )
    values = (
        ("Regional median wind speed", row[proxy.SPEED], "kn"),
        ("Circular mean FROM bearing", bearing, "°"),
        ("Circular mean sine", row[proxy.SINE], "1"),
        ("Circular mean cosine", row[proxy.COSINE], "1"),
        ("Converted wind speed S", row[proxy.SPEED] * proxy.KNOT_TO_MPS, "m/s"),
        ("u · eastward component", row[proxy.EXTRA[0]], "m/s"),
        ("v · northward component", row[proxy.EXTRA[1]], "m/s"),
        ("qE · eastward speed-squared proxy", row[proxy.EXTRA[2]], "m²/s²"),
        ("qN · northward speed-squared proxy", row[proxy.EXTRA[3]], "m²/s²"),
    )
    return [
        {
            "Input or derived feature": label,
            "Value": value,
            "Unit": unit,
            "Status": "Missing / undefined" if pd.isna(value) else "Present",
        }
        for label, value, unit in values
    ]


def _source_rows(result: WindReplay, region: str) -> list[dict]:
    row = result.inputs.loc[region]
    records = []
    for variable in WIND_VARIABLES:
        prefix = f"weather_{variable}"
        times = [_stamp(row[f"{prefix}_{suffix}"]) for suffix in TIMESTAMP_SUFFIXES]
        available = not row[f"{prefix}_missing_flag"]
        records.append(
            {
                "Archive series": variable.replace("_", " ").capitalize(),
                "Usable stations": int(row[f"{prefix}_valid_station_count"]),
                "Hour end (SGT)": times[0],
                "Latest native reading (SGT)": times[1],
                "Latest usable update (SGT)": times[2],
                "Issue-time rule": "Pass for recorded inputs"
                if available
                else "Unavailable · missing",
            }
        )
    return records


def _render_result(result: WindReplay, region_column) -> None:
    region = region_column.selectbox(
        "Region", REGIONS, index=REGIONS.index("west"), format_func=str.title
    )
    cutoff = result.issue_time - pd.Timedelta(hours=2)
    console.render_points(
        result.forecasts,
        result.issue_time,
        region,
        "Matched Fold-06 models",
        {FG0: "FG0", BASE: "FG_WIND", CANDIDATE: "Wind Momentum"},
    )
    forecasts = (
        result.forecasts.loc[result.forecasts.region == region].drop(columns="region").copy()
    )
    forecasts["target_time_sgt"] = pd.to_datetime(forecasts["target_time_sgt"]).map(_stamp)
    forecasts["Candidate − FG_WIND"] = forecasts[CANDIDATE] - forecasts[BASE]
    with st.expander("Prediction table and differences", expanded=True):
        st.subheader("Model predictions from this replay")
        st.dataframe(
            forecasts,
            hide_index=True,
            column_config={
                "horizon_hours": st.column_config.NumberColumn("Horizon (h)", format="%d"),
                "target_time_sgt": "Target time (SGT)",
                FG0: st.column_config.NumberColumn("FG0 (µg/m³)", format="%.4f"),
                BASE: st.column_config.NumberColumn("FG_WIND (µg/m³)", format="%.4f"),
                CANDIDATE: st.column_config.NumberColumn("Wind Momentum (µg/m³)", format="%.4f"),
                "Candidate − FG_WIND": st.column_config.NumberColumn(
                    "Prediction difference (µg/m³)", format="%+.4f"
                ),
            },
        )
        st.caption(
            "The difference is Wind Momentum minus FG_WIND. The snapshot contains inputs only, "
            "so this view reports point predictions without per-case errors."
        )
    with st.expander("Wind inputs and directional proxies"):
        st.caption(
            f"Wind cutoff {_stamp(cutoff)} SGT · latest PM2.5 feature hour "
            f"{_stamp(result.issue_time - pd.Timedelta(hours=1))} SGT"
        )
        st.caption(
            "Source: NEA / data.gov.sg historical station observations, aggregated with the frozen regional mapping."
        )
        st.dataframe(_source_rows(result, region), hide_index=True)
        st.caption(
            "LATENCY_T_MINUS_2 requires the recorded hour end and native readings by t−2 h "
            "and the recorded usable update by issue time. This check uses archive timestamps."
        )
        st.dataframe(
            _input_rows(result, region),
            hide_index=True,
            height="content",
            column_config={"Value": st.column_config.NumberColumn(format="%.6f")},
        )
        st.caption(
            "The bearing is meteorological FROM. Positive u points east and positive v points north. "
            "qE = S × u and qN = S × v. These regional composites describe directional squared speed. "
            "Missing values follow the models’ learned XGBoost missing-value branches."
        )
    with st.expander("Model provenance and reproducible output"):
        st.caption(
            "All three models share 96 base predictors. FG_WIND adds 18 archived wind predictors. "
            "Wind Momentum adds four directional proxies. LIVE wind requires verified station pairing, "
            "publication times and a complete real-time feature contract."
        )
        st.write(f"{PACK_ID} · {FOLD} · 96 FG0 / 114 FG_WIND / 118 Wind Momentum features")
        payload = {
            "replay_pack": PACK_ID,
            "fold": FOLD,
            "issue_time_sgt": result.issue_time.isoformat(),
            "forecasts": result.forecasts.to_dict("records"),
            "models": result.model_provenance,
        }
        st.download_button(
            "Download all 15 paired predictions and model fingerprints",
            json.dumps(payload, indent=2, allow_nan=False),
            file_name="wind_momentum_replay.json",
            mime="application/json",
        )


def render_wind_momentum(root: Path) -> None:
    """Render the optional replay independently of the two established FG0 modes."""
    console.heading("Wind Momentum replay", "Development replay  /  Fold 06")
    st.warning(
        "LIVE Wind Momentum is unavailable · LIVE WIND is unavailable. Wind models use archived inputs only."
    )
    try:
        manifest = read_manifest(root)
        time_column, region_column, run_column = st.columns(
            [1.1, 0.75, 1], vertical_alignment="bottom"
        )
        issue = time_column.selectbox(
            "Development issue time (SGT)",
            manifest["issue_times"],
            format_func=lambda value: _stamp(pd.Timestamp(value)),
            key="wind_issue",
        )
        if run_column.button("Run paired Wind Momentum forecast", type="primary"):
            st.session_state.pop("wind_replay_result", None)
            with st.spinner("Checking input timestamps and running nine frozen boosters…"):
                st.session_state["wind_replay_result"] = run_replay(root, issue)
        result = st.session_state.get("wind_replay_result")
        if result is not None and result.issue_time == pd.Timestamp(issue):
            _render_result(result, region_column)
        else:
            st.caption(
                "Run the paired forecast to compute all five regions at +1, +3 and +6 hours."
            )
    except (OSError, ValueError, TypeError, KeyError, XGBoostError) as error:
        st.session_state.pop("wind_replay_result", None)
        st.error(
            "Wind Momentum replay is unavailable. Check the local replay bundle or use either FG0 mode."
        )
        with st.expander("Replay diagnostics"):
            st.write(str(error))
        return

    with st.expander("Published development evidence"):
        st.subheader("Published development MAE")
        st.caption(
            "Equal-region macro MAE averaged across six development folds. This historical evaluation "
            "is shown separately from the single-hour model predictions above."
        )
        evidence = pd.DataFrame(manifest["published_development_mae"]).drop(columns="folds")
        st.dataframe(
            evidence,
            hide_index=True,
            column_config={
                "horizon_hours": st.column_config.NumberColumn("Horizon (h)", format="%d"),
                "reference_mae": st.column_config.NumberColumn(
                    "FG_WIND MAE (µg/m³)", format="%.6f"
                ),
                "candidate_mae": st.column_config.NumberColumn(
                    "Wind Momentum MAE (µg/m³)", format="%.6f"
                ),
                "fold_wins": "Candidate fold wins",
                "fold_losses": "Candidate fold losses",
            },
        )
        st.caption(
            "The development study found no consistent incremental MAE gain over FG_WIND. "
            "FG0 remains the selected forecasting backbone."
        )
