# Expected demo results

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**

Use these values to check the [illustrated walkthrough](../docs/DEMO_RUNBOOK.md). All times are Singapore time (SGT, UTC+8). The values below are the West-region cards rounded to the two decimal places shown by the dashboard, in µg/m³.

## Wind Momentum Replay

Select **West** after running each time. The three large cards show Wind Momentum, with the corresponding FG0 and FG_WIND values below.

| Issue time on 15 October 2024 | Model | +1 h | +3 h | +6 h |
| --- | --- | ---: | ---: | ---: |
| 14:00 | FG0 | 7.41 | 9.04 | 10.26 |
| 14:00 | FG_WIND | 6.74 | 7.87 | 9.78 |
| 14:00 | Wind Momentum | 6.88 | 7.63 | 9.98 |
| 17:00 | FG0 | 8.71 | 10.38 | 11.73 |
| 17:00 | FG_WIND | 7.77 | 9.10 | 10.65 |
| 17:00 | Wind Momentum | 8.01 | 9.41 | 10.91 |

The target times are 15:00, 17:00 and 20:00 for the first issue, and 18:00, 20:00 and 23:00 for the second. The regional overview lists North, South, East, West and Central. Each JSON export covers **15 region–horizon combinations**, with three model predictions per combination. See the [90 full-precision baseline values](../tests/fixtures/viva_wind_replay_baseline.csv).

## Historical Replay

At **15 October 2024, 14:00 SGT**, select West. The strict FG0 cards show **7.41, 9.04 and 10.26 µg/m³**. The regional table gives three predictions for each of the five regions. See the [15 full-precision baseline values](../tests/fixtures/viva_strict_replay_baseline.csv).

## Live / Current

With current official observations available, **Refresh Now** shows source status and a five-region FG0 forecast. The PM2.5 values and timestamps vary with the feed. When the source is unavailable, the screen displays a diagnostic and withholds live forecast cards. The bundled replay examples remain usable in that state.
