# Dashboard demo walkthrough

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**

Start the dashboard using the [Reviewer Quick Start](../README.md#reviewer-quick-start). The dashboard uses Singapore time (SGT, UTC+8). Allow about five minutes to work through the examples. Start with the paired replay, which uses the bundled 2024 development snapshots.

## 1. Wind Momentum Replay

1. Select **WIND MOMENTUM REPLAY** in the mode bar.
2. In **Development issue time (SGT)**, select **2024-10-15 14:00:00**. Click **Run paired Wind Momentum forecast** and select **West** in **Region**.
3. Check the three cards and the **Regional forecast comparison**. The large numbers are Wind Momentum predictions. FG0 and FG_WIND appear underneath and in the bar chart. The first West-region cards show **6.88, 7.63 and 9.98 µg/m³**.
4. Change the time to **2024-10-15 17:00:00** and click the run button again. At West, the three main cards now show **8.01, 9.41 and 10.91 µg/m³**. Selecting another region updates the cards and chart.
5. Scroll to **Prediction table and differences** for the numeric comparison. Open **Model provenance and reproducible output**, then select **Download all 15 paired predictions and model fingerprints** to save the full five-region grid. Each time has 15 region–horizon combinations and 45 model values.

![Actual 14:00 SGT Wind Momentum run with West selected and the three horizon cards](screenshots/wind-momentum-replay-1400.png)

![Actual 17:00 SGT Wind Momentum run showing the West model comparison and regional forecast table](screenshots/wind-momentum-replay.png)

The numbers compare three point forecasts for the same inputs. See the [expected West values and full-precision baselines](../examples/README.md). The **Published development evidence** section reports separate validation results. **LIVE WIND is unavailable.**

## 2. Historical Replay

1. Select **HISTORICAL REPLAY**. The available issue time for this strict FG0 example is **2024-10-15 at 14:00 SGT**.
2. Click **Run Historical Forecast** and select **West**. The cards should show **7.41, 9.04 and 10.26 µg/m³** for 1, 3 and 6 hours. Their target times are 15:00, 17:00 and 20:00 SGT.
3. Check that **Regional forecast comparison** has five rows. Open **Official observations, regional forecasts and trend cues** for the underlying historical observation and forecast values.
4. Confirm that the mode shows **NOT LIVE SENSOR DATA** and the **FG0 / Fold 06** label. You can run this example offline.

![Actual historical FG0 replay at 14:00 showing the West cards and five-region forecast table](screenshots/historical-replay.png)

## 3. Live / Current

1. Select **LIVE / CURRENT** and click **Refresh Now**. This mode uses the official PM2.5 feed and the FG0 deployment refit.
2. Under **Live source status**, check the latest observation, forecast issue time, retrieval time and freshness. On success the app shows the current five-region forecast grid and three horizons. Open **Official observations, regional forecasts and trend cues** to see the separation between the official readings and project outputs.
3. Treat the timestamp and values in the capture as examples. The current feed determines the actual values. If the source is unavailable, look for the diagnostic and switch back to either bundled replay. The app withholds forecasts when it cannot obtain the required input history.

![Actual LIVE run showing fresh source status and the FG0 forecast for North](screenshots/live-current.png)

![Actual LIVE view with the official source blocked and a source-unavailable diagnostic](screenshots/live-source-unavailable.png)

## Read the results

The models forecast a concentration at each horizon. Trend cues are derived from the point forecasts. Experimental forecast values and caution cues are for course demonstration. The [README](../README.md#scientific-and-runtime-model-identities) explains the relationship between the scientific evaluation, operational refit and replay models.

## Optional MQTT delivery

The commands below use the default launcher environment. If the launcher reused a compatible environment, use its printed Python path.

In terminal 1:

```powershell
.\.venv-pm25\Scripts\python.exe scripts\subscribe_forecasts.py --config configs\phase7d_mqtt_v1.json --max-messages 5
```

In terminal 2, publish the already-produced operational route:

```powershell
.\.venv-pm25\Scripts\python.exe scripts\publish_phase7d_forecast.py live
```

For a deterministic offline-friendly transport demonstration, use replay:

```powershell
.\.venv-pm25\Scripts\python.exe scripts\publish_phase7d_forecast.py replay --issue-time "2024-10-15T14:00:00+08:00"
```

Pass condition: five validated regional topics arrive at QoS 1 with
`retain=false`; each line preserves mode, issue time, three horizons, trend,
freshness/caution state and model identity.

For the controlled duplicate/QoS evidence run:

```powershell
.\.venv-pm25\Scripts\python.exe scripts\run_phase7d_mqtt_smoke.py replay --issue-time "2024-10-15T14:00:00+08:00"
```
