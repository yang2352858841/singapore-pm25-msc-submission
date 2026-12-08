"""Streamlit dashboard for FG0 live/current and independent development replays."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import streamlit as st  # noqa: E402

from pm25_forecasting.dashboard import console  # noqa: E402
from pm25_forecasting.dashboard.historical_replay import (  # noqa: E402
    build_chart_rows,
    build_display_rows,
    build_issue_time,
    build_provenance_rows,
    forecast_json,
    load_replay_settings,
    request_historical_forecast,
    selectable_hours,
)
from pm25_forecasting.dashboard.live_current import (  # noqa: E402
    build_live_chart_rows,
    build_live_display_rows,
    build_live_provenance_rows,
    build_live_status,
    live_error_view,
    request_live_forecast,
)
from pm25_forecasting.forecasting.live import (  # noqa: E402
    check_live_source_latest,
    run_live_forecast,
)
from pm25_forecasting.forecasting.runtime import forecast_strict_replay  # noqa: E402

CONFIG_PATH = ROOT / "configs" / "forecast_vertical_slice_v0.json"
HISTORICAL_MODE = "HISTORICAL REPLAY"
LIVE_MODE = "LIVE / CURRENT"
WIND_MOMENTUM_MODE = "WIND MOMENTUM REPLAY"


def _execute(request):
    """Keep the app's single runtime call explicit and injectable through the adapter."""
    return forecast_strict_replay(request, root=ROOT)


def _execute_live():
    """Use the exact Phase 7A source and inference entry point."""
    return run_live_forecast(root=ROOT)


def _check_live_source():
    """Probe only the official latest timestamp for the auto-refresh controller."""
    return check_live_source_latest(root=ROOT)


def _format_value(value: float | None) -> str:
    return "N/A" if value is None else f"{value:.2f} µg/m³"


def _format_datetime_short(value: object) -> str:
    """Format an ISO/datetime value compactly for the live status panel."""
    if value is None:
        return "N/A"
    try:
        return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(value)


def _format_time_short(value: object) -> str:
    """Format an ISO/datetime value as local clock time only."""
    if value is None:
        return "N/A"
    try:
        return pd.Timestamp(value).strftime("%H:%M:%S")
    except Exception:
        return str(value)


def _format_refresh_reason(value: object) -> str:
    """Keep the auto-refresh status line readable without hiding its meaning."""
    if value is None:
        return "N/A"
    text = str(value)
    if text == "Manual refresh":
        return "manual"
    prefix = "Automatic refresh: new official observation "
    if text.startswith(prefix):
        return f"auto @ {_format_time_short(text[len(prefix) :])[:-3]}"
    return text


def _render_historical_result(result) -> None:
    rows = build_display_rows(result)
    region = st.selectbox(
        "Region",
        options=[row.region for row in rows],
        format_func=str.title,
        index=3,
        key="historical_region",
    )
    console.fg0_points(result, region)
    with st.expander("Official observations, regional forecasts and trend cues"):
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.subheader("Five-region forecast")
        st.caption(
            "CURRENT is the historical official observation available at t-1. "
            "FORECAST values are project-model outputs, not official measurements."
        )
        for row in build_display_rows(result):
            with st.container(border=True):
                st.markdown(f"#### {row.region.title()}")
                current, plus_1h, plus_3h, plus_6h = st.columns(4)
                current.metric("CURRENT · t-1", _format_value(row.current_pm25_ugm3))
                plus_1h.metric("FORECAST · +1h", _format_value(row.forecast_1h_pm25_ugm3))
                plus_3h.metric("FORECAST · +3h", _format_value(row.forecast_3h_pm25_ugm3))
                plus_6h.metric("FORECAST · +6h", _format_value(row.forecast_6h_pm25_ugm3))
                elevated = (
                    "ELEVATED FORECAST CUE" if row.elevated_forecast else "No elevated forecast cue"
                )
                st.caption(
                    f"Trend: {row.trend} · {elevated} · {row.caution} · Status: {row.status}"
                )

        st.subheader("Current observation and forecast path")
        st.caption(
            "On the x-axis, -1h is the current historical observation at t-1; "
            "+1h, +3h and +6h are model forecasts."
        )
        chart_data = pd.DataFrame.from_records(build_chart_rows(result))
        st.line_chart(
            chart_data,
            x="Stage",
            y="PM2.5 concentration (µg/m³)",
            color="Region",
        )

    with st.expander("Model & Replay Provenance"):
        for label, value in build_provenance_rows(result):
            st.markdown(f"**{label}:** `{value}`")
        st.markdown("**Warnings:**")
        for warning in result.warnings:
            st.markdown(f"- {warning}")
        st.markdown(
            "The final holdout was accessed once under the frozen Phase 6A protocol, "
            "scientific evaluation is complete, and the historical byte-level "
            "procedural access incident remains documented."
        )

    with st.expander("Limitations"):
        st.markdown(
            """
    - Development-period historical replay only; it is not live and is not an official NEA forecast.
    - The demonstrator uses the `FG0_PM25` history-only model pack. Weather-enhanced final deployment remains separately gated.
    - Trend is presentation logic derived from the continuous +6h forecast; it is not a classifier or warning threshold.
    - The elevated cue means only that a point forecast is strictly above 55 µg/m³; confidence and rapid-rise cues are unavailable rather than inferred.
    - Rare/high PM2.5 conditions and rapid changes are known difficult forecasting conditions.
    - This research prototype must not be used for medical or public-health decisions.
    """
        )

    payload = forecast_json(result)
    filename = f"strict_replay_{result.issue_time.strftime('%Y%m%dT%H%M%z')}.json"
    st.download_button(
        "Download ForecastResult JSON",
        data=payload,
        file_name=filename,
        mime="application/json",
    )


def _render_historical_mode() -> None:
    console.heading("Historical replay", "FG0  /  Fold 06")
    st.caption(
        "HISTORICAL REPLAY — NOT LIVE SENSOR DATA · Development-period forecasts with the strict Fold-06 model."
    )
    try:
        settings = load_replay_settings(CONFIG_PATH)
    except (FileNotFoundError, ValueError) as error:
        st.error(f"Replay configuration error: {error}")
        return

    # The standalone package contains a single strict-replay observation window.
    st.caption("Bundled observation window · 15 October 2024, 14:00 SGT.")
    date_column, hour_column, run_column = st.columns([1, 1, 1], vertical_alignment="bottom")
    selected_date = date_column.date_input(
        "Historical issue date (SGT)",
        value=settings.default.date(),
        min_value=settings.start.date(),
        max_value=settings.end.date(),
    )
    hours = selectable_hours(selected_date, settings)
    default_hour = settings.default.hour if selected_date == settings.default.date() else hours[0]
    selected_hour = hour_column.selectbox(
        "Issue hour (SGT)",
        options=hours,
        index=hours.index(default_hour) if default_hour in hours else 0,
        format_func=lambda hour: f"{hour:02d}:00",
    )

    if run_column.button("Run Historical Forecast", type="primary"):
        try:
            issue_time = build_issue_time(selected_date, selected_hour, settings)
            st.session_state["historical_forecast_result"] = request_historical_forecast(
                issue_time,
                _execute,
            )
        except Exception as error:  # Streamlit must surface fail-closed runtime errors.
            st.session_state.pop("historical_forecast_result", None)
            st.error(f"Historical replay failed: {error}")

    result = st.session_state.get("historical_forecast_result")
    if result is None or result.issue_time != build_issue_time(
        selected_date, selected_hour, settings
    ):
        st.info("Select an issue hour and run the verified historical forecast.")
    else:
        _render_historical_result(result)


def _render_live_result(run) -> None:
    status = build_live_status(run)
    if status.freshness == "STALE":
        st.error(
            "**STALE INPUT — NOT CURRENT.** Forecasts are anchored to the last valid "
            "official observation shown below."
        )
    else:
        st.success("Official source input is available and classified FRESH.")

    with st.container(border=True):
        st.subheader("Live source status")
        st.markdown(f"**Source:** {status.source_name} (`{status.source_status}`)")
        observation, issue, retrieval, age, freshness = st.columns([1.3, 1.3, 0.8, 0.75, 0.75])
        observation.metric(
            "Latest observation (SGT)", _format_datetime_short(status.observation_time)
        )
        issue.metric("Forecast issue time (SGT)", _format_datetime_short(status.issue_time))
        retrieval.metric("Retrieved (SGT)", _format_time_short(status.retrieval_time))
        age.metric("Source age", f"{status.age_minutes:.0f} min")
        freshness.metric("Freshness", status.freshness)
        st.caption(
            f"Fallback: {status.fallback_status} · provisional stale threshold: "
            f"{status.stale_after_minutes:.0f} min · operational model: "
            f"{status.operational_model}"
        )

    rows = build_live_display_rows(run)
    selected_region = st.selectbox(
        "Region",
        options=[row.region for row in rows],
        format_func=str.title,
        key="live_region_detail",
    )
    selected = next(row for row in rows if row.region == selected_region)
    console.fg0_points(run.forecast_result, selected_region)
    with st.expander("Official observations, regional forecasts and trend cues"):
        st.subheader("Five-region current observations and project forecasts")
        st.caption(
            "OFFICIAL CURRENT values come from the named source. PROJECT FORECAST values "
            "are generated by this prototype and are not official NEA forecasts."
        )
        rows = build_live_display_rows(run)
        columns = st.columns(5)
        for column, row in zip(columns, rows, strict=True):
            with column.container(border=True):
                st.markdown(f"#### {row.region.title()}")
                st.metric("OFFICIAL CURRENT", _format_value(row.current_pm25_ugm3))
                st.markdown(
                    f"**PROJECT FORECAST**  \n"
                    f"+1h · {_format_value(row.forecast_1h_pm25_ugm3)}  \n"
                    f"+3h · {_format_value(row.forecast_3h_pm25_ugm3)}  \n"
                    f"+6h · {_format_value(row.forecast_6h_pm25_ugm3)}"
                )
                elevated = (
                    "ELEVATED FORECAST CUE" if row.elevated_forecast else "No elevated forecast cue"
                )
                st.caption(f"{row.trend_cue} · {elevated} · {row.caution} · {row.status}")

    detail_rows = build_live_chart_rows(run, selected_region)
    detail_frame = pd.DataFrame.from_records(detail_rows)
    st.dataframe(detail_frame, hide_index=True, width="stretch")
    st.line_chart(
        detail_frame,
        x="Timestamp (SGT)",
        y="PM2.5 concentration (µg/m³)",
    )
    st.caption(
        f"Cue: {selected.trend_cue}. Trend is derived presentation logic, not a "
        "classifier, warning, health statement, or causal claim."
    )
    st.caption(
        "Elevated forecast cue: "
        f"{'ACTIVE' if selected.elevated_forecast else 'not active'} (strictly above "
        "55 µg/m³). Confidence: unavailable for point-only forecasts. Rapid-rise cue: "
        "unavailable because no operational threshold is frozen."
    )

    with st.expander("Source, model & forecast provenance"):
        for label, value in build_live_provenance_rows(run):
            st.markdown(f"**{label}:** `{value}`")
        st.warning(
            "The scientific final-evaluation identity and operational runtime identity "
            "are distinct. The live demonstrator uses the verified post-evaluation "
            "FG0 deployment refit; it is not new scientific evaluation evidence."
        )
        st.markdown("**Runtime warnings:**")
        for warning in run.forecast_result.warnings:
            st.markdown(f"- {warning}")

    with st.expander("Live-mode limitations"):
        st.markdown(
            """
    - Experimental project forecasts only; they are not official NEA forecasts and must not be used for medical or public-health decisions.
    - The operational runtime uses the verified `fg0_pm25_deployment_refit_v1`, not the final scientific-evaluation artefact set.
    - The deployment refit was trained only after scientific evaluation completed; live outputs are not new scientific evaluation evidence.
    - This live mode provides point forecasts only. No `FG_WIND` residual bands or unsupported uncertainty intervals are attached.
    - Rising/stable/falling is a lightweight deterministic trend cue; it is not a warning threshold or causal interpretation.
    - The elevated cue is a display-only comparison against 55 µg/m³. Rapid-rise and confidence cues fail closed as unavailable; no warning, safe/unsafe, or health claim is made.
    """
        )

    st.download_button(
        "Download live result JSON",
        data=run.to_json(indent=2) + "\n",
        file_name=f"live_pm25_{run.forecast_result.result_id}.json",
        mime="application/json",
    )


@st.fragment(run_every="60s")
def _render_live_mode() -> None:
    console.heading("Live observation feed", "FG0  /  Deployment refit")
    st.caption(
        "Official NEA / data.gov.sg observations · Five Singapore regions · LIVE WIND unavailable"
    )
    auto_enabled = st.toggle(
        "Auto-refresh when a new official hourly observation arrives",
        value=False,
        key="live_auto_refresh_enabled",
        help=(
            "When enabled, the dashboard checks the official latest timestamp every 60 seconds. "
            "The full 168-hour forecast pipeline reruns only when a new official observation is detected."
        ),
    )

    def store_manual_error(error: Exception) -> None:
        code, message = live_error_view(error)
        st.session_state["live_forecast_error"] = {
            "code": code,
            "message": message,
            "detail": str(error),
            "exception_type": type(error).__name__,
        }

    manual_refresh = st.button("Refresh Now", type="primary")
    if manual_refresh:
        st.session_state.pop("live_forecast_run", None)
        st.session_state.pop("live_forecast_error", None)
        st.session_state.pop("live_auto_error", None)
        with st.spinner("Fetching official PM2.5 history and generating project forecasts…"):
            try:
                st.session_state["live_forecast_run"] = request_live_forecast(_execute_live)
                st.session_state["live_last_refresh_reason"] = "Manual refresh"
            except Exception as error:  # Keep UI fail-closed across source/runtime failures.
                store_manual_error(error)

    if auto_enabled and not manual_refresh:
        try:
            check = _check_live_source()
            latest_iso = check.observation_time.isoformat()
            st.session_state["live_auto_last_check"] = check.retrieved_at.isoformat()
            st.session_state["live_auto_latest_observation"] = latest_iso
            st.session_state.pop("live_auto_error", None)

            current_run = st.session_state.get("live_forecast_run")
            current_iso = (
                str(current_run.source["source_observation_timestamp"])
                if current_run is not None
                else None
            )
            if current_iso != latest_iso:
                try:
                    new_run = request_live_forecast(_execute_live)
                    st.session_state["live_forecast_run"] = new_run
                    st.session_state.pop("live_forecast_error", None)
                    st.session_state["live_last_refresh_reason"] = (
                        f"Automatic refresh: new official observation {latest_iso}"
                    )
                except Exception as error:
                    code, message = live_error_view(error)
                    st.session_state["live_auto_error"] = {
                        "code": code,
                        "message": message,
                        "detail": str(error),
                        "exception_type": type(error).__name__,
                    }
        except Exception as error:
            code, message = live_error_view(error)
            st.session_state["live_auto_error"] = {
                "code": code,
                "message": message,
                "detail": str(error),
                "exception_type": type(error).__name__,
            }

    status_bits: list[str] = []
    if auto_enabled:
        status_bits.append("AUTO REFRESH ON · 60s")
    else:
        status_bits.append("AUTO REFRESH OFF")
    if st.session_state.get("live_auto_last_check"):
        status_bits.append(
            f"last check {_format_time_short(st.session_state['live_auto_last_check'])}"
        )
    if st.session_state.get("live_auto_latest_observation"):
        status_bits.append(
            f"latest obs {_format_time_short(st.session_state['live_auto_latest_observation'])[:-3]}"
        )
    if st.session_state.get("live_last_refresh_reason"):
        status_bits.append(
            f"last refresh {_format_refresh_reason(st.session_state['live_last_refresh_reason'])}"
        )
    st.caption(" · ".join(status_bits))

    auto_error = st.session_state.get("live_auto_error")
    if auto_error is not None:
        st.warning(
            f"**AUTO REFRESH CHECK/UPDATE FAILED: {auto_error['code']}** — "
            "the last successful forecast, if present, remains displayed and must not be treated as newly refreshed."
        )
        with st.expander("Auto-refresh technical diagnostics"):
            st.code(
                f"message: {auto_error['message']}\n"
                f"exception: {auto_error['exception_type']}\n"
                f"detail: {auto_error['detail']}"
            )

    error_state = st.session_state.get("live_forecast_error")
    if error_state is not None:
        st.error(f"**{error_state['code']}** — {error_state['message']}")
        with st.expander("Technical diagnostics"):
            st.code(
                f"code: {error_state['code']}\n"
                f"exception: {error_state['exception_type']}\n"
                f"detail: {error_state['detail']}"
            )
        st.caption("No live observation cards or forecasts are shown for this failed manual run.")
        return

    run = st.session_state.get("live_forecast_run")
    if run is None:
        st.info(
            "Use Refresh Now for an immediate forecast, or enable Auto-refresh to let the "
            "dashboard wait for the latest official hourly observation."
        )
    else:
        try:
            _render_live_result(run)
        except Exception as error:
            code, message = live_error_view(error)
            st.error(f"**{code}** — {message}")
            with st.expander("Technical diagnostics"):
                st.code(f"exception: {type(error).__name__}\ndetail: {error}")


def main() -> None:
    st.set_page_config(
        page_title="Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore",
        page_icon="🌐",
        layout="wide",
    )
    console.masthead()
    mode = st.radio(
        "Dashboard mode",
        options=(HISTORICAL_MODE, LIVE_MODE, WIND_MOMENTUM_MODE),
        index=1,
        label_visibility="collapsed",
        width="stretch",
        horizontal=True,
        help="FG0 powers Live / Current and Historical Replay. Wind Momentum Replay uses a separate development pack.",
    )
    if mode == HISTORICAL_MODE:
        _render_historical_mode()
    elif mode == LIVE_MODE:
        _render_live_mode()
    else:
        from pm25_forecasting.dashboard.wind_momentum import render_wind_momentum

        render_wind_momentum(ROOT)

    with st.container(key="project_identity"):
        st.title("Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore")
    st.html(
        '<footer class="pm-footer">'
        "Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features"
        "<br>Experimental project forecasts · All times Asia/Singapore (UTC+8)</footer>"
    )


if __name__ == "__main__":
    main()
