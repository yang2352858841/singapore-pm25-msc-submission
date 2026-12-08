# Wind Momentum exploratory extension — physical definition

**Short-Horizon Regional PM2.5 Concentration Forecasting in Singapore**
**Trend Interpretation with Leakage-Safe and Availability-Aware Weather Features**
**新加坡区域 PM2.5 短时浓度预测与趋势解释**

Date: 2026-11-04. Independent exploratory extension following clarified supervisor feedback. This is neither a pre-existing hypothesis nor evidence of supervisor approval of a particular formula or result. R3 remains frozen.

## 1. What can be defined

Momentum is **p = m U**, with units kg m/s. Momentum density is ρU. Advective transport of momentum through a surface of unit normal n has vector flux **ρ(U·n)U**; its tensor form is ρU⊗U. Pressure and viscous/turbulent stresses are separate terms in a full momentum balance. NASA explains momentum, mass flow ρVA and the density–speed-squared dependence of momentum transport [3]. The surface-normal expression here is a dimensional/vector derivation from that mass-flow relationship, not a claim that NASA defines this project’s features.

For a uniform horizontal wind and a surface normal parallel to the flow, dividing advective flux by density gives **S U**. This motivates directional speed-squared features. It does **not** make S² an actual measured momentum, nor is S U the full flux tensor across fixed east/north faces. It is also different from dynamic pressure ½ρS² and from surface wind stress, which needs a drag/stress model or turbulent covariance measurements.

The frozen data contain no measured air-parcel mass, density field, flux surface, vertical velocity, turbulent covariance or drag coefficient. No constant air density is inserted. Pollutant mass transport also requires pollutant concentration and geometry; these features do not measure that transport or establish pollution causation.

## 2. Locked operational definition

Use only the original FG_WIND **regional hourly summaries**, without rebuilding station aggregation:

- k: regional median speed, archival unit knots.
- a, b: regional means of station-hour mean sin(θ), cos(θ). These are **not** a unit vector.
- R = √(a²+b²). Existing FG_WIND already retains R.
- S = k × 1852/3600, in m/s. One knot is one international nautical mile per hour [4].
- For positive S and R > 10⁻¹²: **u = −S a/R**, **v = −S b/R**, in m/s.
- **qE = S u**, **qN = S v**, in m²/s².

θ follows the meteorological **FROM** convention, clockwise from north; positive u is towards east and positive v towards north [1, 2]. A northerly therefore has v < 0; an easterly has u < 0. Normalizing a,b obtains the circular mean bearing, rather than accidentally damping speed by R. The 10⁻¹² guard prevents division by a numerically undefined resultant; it is not a tuned directional-coherence cutoff.

Append exactly four fields: `wind_proxy_u_east_mps`, `wind_proxy_v_north_mps`, `wind_proxy_q_east_m2ps2`, `wind_proxy_q_north_m2ps2`. S is an intermediate, not an extra duplicate feature. All original 114 inputs remain in order; candidate has 118 inputs.

**Naming:** regional composite directional momentum-flux **proxies**, or directional speed-squared proxies. u,v are composite velocity-component proxies. Do not call any of them a measured regional wind vector, measured momentum flux, wind stress or air-quality mass flux.

## 3. Assumptions and limits

Regional speed is a median of station-hour speed medians; direction is a separate circular average from native non-calm speed/direction pairs. Their station/record support can differ. Combining them describes a regional composite; it does not recover the average of paired station-level S u or S v. Nonlinear transformation and aggregation do not commute. Low R makes the mean bearing unstable; retaining R permits model use of coherence but does not remove this limitation. No post-score R threshold or alternative proxy family will be searched in this run.

Missing speed gives four NaN. Valid exact-zero regional speed gives four zeros, even if direction is undefined. Positive speed with missing/undefined direction gives four NaN. No rows are dropped and original flags remain. XGBoost uses native NaN. No future wind is predicted or observed at target time.

These features contain **no new external information** beyond FG_WIND. Any gain is evidence about engineered representation under this development protocol. It cannot demonstrate physical causation or guaranteed improvement in a later period.

## 4. Verified primary sources and evidence boundaries

All web sources checked 2026-11-04; equations and wording above are paraphrased/derived, not extended quotations.

| ID | Source | Actual support | Boundary |
|---|---|---|---|
| [1] | [MSS — Observing the Weather](https://www.weather.gov.sg/learn_observations/) | Surface winds measured at 10 m; direction denotes where wind comes from; observations averaged | Does not certify this project's regional aggregation or archive units |
| [2] | [NCAR EOL — Wind Direction Quick Reference](https://www.eol.ucar.edu/content/wind-direction-quick-reference) | Meteorological direction and u/v conversion signs | Does not validate composite regional proxies |
| [3] | [NASA Glenn — Momentum Effects](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/momentum-effects/) | p=mV, mass flow ρVA, density and speed-squared scaling; dynamic pressure distinction | No measured flux in the project; surface-normal generalization above is our derivation |
| [4] | [NOAA — Nautical Mile and Knot](https://oceanservice.noaa.gov/facts/nautical-mile-knot.html) | International nautical mile exactly 1.852 km; knot = nautical mile/hour | Exact conversion follows from these definitions |
| [5] | [NEA/data.gov.sg — Historical Wind Speed](https://data.gov.sg/collections/2280/view) and [Historical Wind Direction](https://data.gov.sg/collections/2281/view) | Archival source, SGT timestamps, coverage/missing-record caveats | Current collection page alone does not expose all row-unit metadata |
| [6] | [NEA/data.gov.sg — Wind Speed API dataset](https://data.gov.sg/datasets/d_7677738484067741bf3b56ab5d69c7e9/view) | 10-minute mean wind available at 1-minute resolution; gaps/corrections/local siting effects | No new API observations acquired for modelling |

**Local unit evidence:** `configs/weather_sources.json` and `docs/data_source_audit.md` (2026-07-15 verification) record `Wind Speed AVG(S)10M M1M` in **knots**, and `Wind Dir AVG (S) 10M M1M` in **degrees**. The frozen processed column explicitly carries `_knots`; byte hashes are checked before reuse. This run does not reopen raw archives to repeat that earlier row-schema audit. Current MSS display units must not be substituted for this archival contract. The original archive's numeric degrees are interpreted using the official MSS meteorological FROM convention, corroborated by NCAR, not as a separately measured TO-bearing.

## 5. Decision table

| Decision | Evidence | Alternative rejected | Risk | Consequence |
|---|---|---|---|---|
| Four normalized-bearing composite proxies | Existing k,a,b,R; [1–4] | Call k² true momentum; invent density or mass | Aggregation/support mismatch and unstable low-R bearing | Explicit proxy label; retain R and flags; no causal claim |
| Reuse only frozen 2017–2024 development tables | Hash-bound Phase 3B1/3B2 manifests | Rebuild from mixed-period PM2.5 or new weather | Later-period provenance still unresolved | Final data excluded; results remain development-only |
| One locked feature definition and original nested grid | `PROTOCOL_LOCK.json` written before fitting | Choose transformation/threshold after outer scores | Retrospective development reuse and repeated research | Exploratory report, no confirmatory significance or final generalization |
