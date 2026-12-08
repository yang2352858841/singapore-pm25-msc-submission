# Phase 4 SHAP Explanation and Stability Analysis

**Scientific verdict: SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT**

This analysis explains the 18 frozen pooled regional direct `FG_WIND` XGBoost p03 models (1h, 3h and 6h × six outer folds). Every numerical summary uses all untouched outer-validation rows. The sealed final holdout was not loaded.

## Technical validity

Predictions reproduced Phase 3.3B-2: True. All 18 additivity checks passed: True. TreeSHAP used `tree_path_dependent`, raw model output, float32 SHAP arrays and absolute tolerance 0.0001. Two independent primary refits produced identical SHAP arrays: True.

## Six-fold wind coverage

| region | variable | total_validation_rows | usable_measurement_rows | missing_measurement_rows |
| --- | --- | --- | --- | --- |
| central | wind_direction | 38880 | 37041 | 1839 |
| central | wind_speed | 38880 | 37041 | 1839 |
| east | wind_direction | 38880 | 36501 | 2379 |
| east | wind_speed | 38880 | 36504 | 2376 |
| north | wind_direction | 38880 | 0 | 38880 |
| north | wind_speed | 38880 | 0 | 38880 |
| south | wind_direction | 38880 | 36720 | 2160 |
| south | wind_speed | 38880 | 36720 | 2160 |
| west | wind_direction | 38880 | 37095 | 1785 |
| west | wind_speed | 38880 | 37095 | 1785 |

The A-D availability strata are exhaustive and mutually exclusive. Missing weather never removes a validation row. North and Central coverage qualifications are evaluated below.

## Global model-associated contributions

| horizon_hours | feature_family | normalized_family_share |
| --- | --- | --- |
| 1 | shifted_rolling_pm25 | 0.314054369719915 |
| 1 | cross_region_pm25_lags | 0.29043135707197126 |
| 1 | own_region_pm25_lags | 0.27186880085392845 |
| 1 | cyclical_calendar | 0.053825619245169855 |
| 1 | wind_speed_measurement | 0.033543710271771325 |
| 1 | wind_direction_measurement | 0.03320016495114201 |
| 1 | wind_availability_controls | 0.0030734105586833174 |
| 1 | region_identity | 2.5673274187225256e-06 |
| 3 | shifted_rolling_pm25 | 0.42171702340011546 |
| 3 | cross_region_pm25_lags | 0.29750874456730714 |
| 3 | own_region_pm25_lags | 0.13486880565479722 |
| 3 | cyclical_calendar | 0.08420683835951719 |
| 3 | wind_direction_measurement | 0.03329254818970104 |
| 3 | wind_speed_measurement | 0.02559556298903703 |
| 3 | wind_availability_controls | 0.002810476839524949 |
| 3 | region_identity | 0.0 |
| 6 | shifted_rolling_pm25 | 0.4873950862898564 |
| 6 | cross_region_pm25_lags | 0.29441669465829867 |
| 6 | cyclical_calendar | 0.105798988053405 |
| 6 | own_region_pm25_lags | 0.0692910944771493 |
| 6 | wind_direction_measurement | 0.023671698687848602 |
| 6 | wind_speed_measurement | 0.015592855064018698 |
| 6 | wind_availability_controls | 0.0038327251145637395 |
| 6 | region_identity | 8.576548595581649e-07 |

| horizon_hours | feature_name | normalized_mean_absolute_shap |
| --- | --- | --- |
| 1 | own_pm25_lag_1h | 0.2091820986186862 |
| 1 | own_pm25_roll_3h_mean | 0.1282532081500476 |
| 1 | own_pm25_roll_24h_mean | 0.05368580449672169 |
| 1 | cross_north_pm25_lag_1h | 0.04921253448302216 |
| 1 | cross_east_pm25_lag_1h | 0.04571469076822691 |
| 1 | cross_west_pm25_lag_1h | 0.04110013852781336 |
| 1 | cross_central_pm25_lag_1h | 0.04058841570170086 |
| 1 | weather_wind_speed_latest_completed_hour_knots | 0.03354371027177133 |
| 1 | cross_south_pm25_lag_1h | 0.027400955265023147 |
| 1 | calendar_hour_cos | 0.026948598050067284 |
| 1 | own_pm25_roll_3h_min | 0.022995818629838072 |
| 1 | calendar_hour_sin | 0.022697412031108265 |
| 1 | own_pm25_roll_24h_median | 0.018858257710446344 |
| 1 | own_pm25_roll_48h_mean | 0.015926810191717423 |
| 1 | own_pm25_lag_48h | 0.0158619380842842 |
| 1 | own_pm25_lag_24h | 0.01576042232696483 |
| 1 | weather_wind_direction_latest_completed_hour_cos | 0.014722887377084819 |
| 1 | own_pm25_lag_168h | 0.014568000184936323 |
| 1 | own_pm25_roll_168h_mean | 0.014098710604043127 |
| 1 | own_pm25_lag_72h | 0.013742652461866858 |
| 3 | own_pm25_roll_24h_mean | 0.13658584017048173 |
| 3 | own_pm25_lag_1h | 0.12269512316974156 |
| 3 | own_pm25_roll_3h_mean | 0.08780104493889011 |
| 3 | cross_north_pm25_lag_1h | 0.04829674144252625 |
| 3 | cross_east_pm25_lag_1h | 0.04479221465214716 |
| 3 | calendar_hour_cos | 0.044267358860942095 |
| 3 | cross_west_pm25_lag_1h | 0.03850335318355116 |
| 3 | own_pm25_roll_168h_mean | 0.03676907837137375 |
| 3 | cross_central_pm25_lag_1h | 0.03310764792188259 |
| 3 | own_pm25_roll_48h_mean | 0.027003030941704097 |
| 3 | own_pm25_roll_24h_median | 0.026864517668984858 |
| 3 | weather_wind_speed_latest_completed_hour_knots | 0.025595562989037025 |
| 3 | calendar_hour_sin | 0.02525333986634752 |
| 3 | own_pm25_roll_168h_median | 0.025246195801077783 |
| 3 | cross_south_pm25_lag_1h | 0.022905151060288217 |
| 3 | weather_wind_direction_latest_completed_hour_cos | 0.015447074635825215 |
| 3 | own_pm25_roll_6h_mean | 0.011671263181882163 |
| 3 | weather_wind_direction_latest_completed_hour_resultant_magnitude | 0.010256205855079166 |
| 3 | own_pm25_roll_3h_median | 0.008592192517300505 |
| 3 | cross_north_pm25_lag_24h | 0.008571626779050432 |
| 6 | own_pm25_roll_24h_mean | 0.20754285333719166 |
| 6 | own_pm25_lag_1h | 0.05490079175759214 |
| 6 | own_pm25_roll_168h_mean | 0.04933125548330653 |
| 6 | calendar_hour_cos | 0.042930066681145074 |
| 6 | cross_east_pm25_lag_1h | 0.0398213145101014 |
| 6 | cross_north_pm25_lag_1h | 0.038882883666096935 |
| 6 | own_pm25_roll_24h_median | 0.03837574048809224 |
| 6 | own_pm25_roll_48h_mean | 0.036466041211318766 |
| 6 | own_pm25_roll_168h_median | 0.03390027960239455 |
| 6 | calendar_hour_sin | 0.03358915059120426 |
| 6 | cross_central_pm25_lag_1h | 0.029155269608718642 |
| 6 | cross_west_pm25_lag_1h | 0.02655295644696649 |
| 6 | cross_south_pm25_lag_1h | 0.021827165902193326 |
| 6 | own_pm25_roll_3h_mean | 0.01947422680064599 |
| 6 | weather_wind_speed_latest_completed_hour_knots | 0.015592855064018698 |
| 6 | own_pm25_roll_12h_mean | 0.012151534959877813 |
| 6 | own_pm25_roll_6h_mean | 0.011501928380358845 |
| 6 | calendar_month_sin | 0.011444183843024978 |
| 6 | weather_wind_direction_latest_completed_hour_cos | 0.010649351039209174 |
| 6 | own_pm25_lag_24h | 0.009760808109165216 |

Normalized SHAP shares describe model attribution, not accuracy improvement or causal importance. Correlated PM2.5 lags and rolling features can redistribute attribution.

## Deterministic local explanation

The frozen local case is `west` at issue time `2024-10-31T06:00:00+08:00` for the 1h model in `validation_fold_06`. Target=91.000000, prediction=38.898285, base value=12.814393.

| rank | feature_name | feature_family | feature_value | signed_shap | absolute_shap |
| --- | --- | --- | --- | --- | --- |
| 1 | own_pm25_lag_1h | own_region_pm25_lags | 54.0 | 14.331875801086426 | 14.331875801086426 |
| 2 | own_pm25_roll_3h_mean | shifted_rolling_pm25 | 41.333332 | 5.903350353240967 | 5.903350353240967 |
| 3 | cross_north_pm25_lag_1h | cross_region_pm25_lags | 32.0 | 1.8803834915161133 | 1.8803834915161133 |
| 4 | cross_central_pm25_lag_1h | cross_region_pm25_lags | 44.0 | 1.8278135061264038 | 1.8278135061264038 |
| 5 | cross_east_pm25_lag_1h | cross_region_pm25_lags | 49.0 | 1.3459415435791016 | 1.3459415435791016 |
| 6 | own_pm25_roll_3h_min | shifted_rolling_pm25 | 27.0 | 1.2830249071121216 | 1.2830249071121216 |
| 7 | cross_south_pm25_lag_1h | cross_region_pm25_lags | 51.0 | 1.0634924173355103 | 1.0634924173355103 |
| 8 | own_pm25_roll_168h_median | shifted_rolling_pm25 | 18.0 | -0.8940848708152771 | 0.8940848708152771 |
| 9 | cross_central_pm25_lag_12h | cross_region_pm25_lags | 30.0 | -0.6536675095558167 | 0.6536675095558167 |
| 10 | own_pm25_lag_168h | own_region_pm25_lags | 29.0 | 0.6068667769432068 | 0.6068667769432068 |

This waterfall-equivalent signed decomposition explains one model output; it is not representative by itself and is not a causal account.

## Fold and horizon stability

| horizon_hours | median_pairwise_spearman |
| --- | --- |
| 1 | 0.9761904761904763 |
| 3 | 1.0 |
| 6 | 1.0 |

| row_type | horizon_hours | first | second | spearman_rank_correlation | top_3_overlap | top_3_jaccard | top_5_overlap | top_5_jaccard | rank_minimum | rank_maximum | rank_range | normalized_importance_mean | normalized_importance_std | normalized_importance_range | single_fold_dominance_fraction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pairwise_horizon | ALL | 1h | 3h | 0.9761904761904763 |  |  |  |  |  |  |  |  |  |  |  |
| pairwise_horizon | ALL | 1h | 6h | 0.9523809523809524 |  |  |  |  |  |  |  |  |  |  |  |
| pairwise_horizon | ALL | 3h | 6h | 0.9761904761904763 |  |  |  |  |  |  |  |  |  |  |  |

Feature-level and family-level stability were calculated with pairwise Spearman correlations, top-k overlaps, Jaccard similarity, rank ranges and normalized-share ranges. Identity summaries explicitly flag single-fold dominance.

## Wind observed versus missing

| horizon_hours | availability_condition | row_count | paired_mae_delta | wind_speed_measurement_attribution_mass | wind_direction_measurement_attribution_mass | wind_availability_controls_attribution_mass |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | observed_both | 49119 | -0.029079283750120477 | 0.3369564469344639 | 0.3138271635238233 | 0.023323052045514703 |
| 1 | partial_or_missing | 15681 | 0.011937928219259363 | 0.05520516458210568 | 0.10453355430158906 | 0.02647565526152835 |
| 3 | observed_both | 49119 | -0.04060887646525178 | 0.253259074989993 | 0.3073340188013066 | 0.0180234779891018 |
| 3 | partial_or_missing | 15681 | -0.01825773540718672 | 0.0532962374004253 | 0.11268481163244358 | 0.052550206382209426 |
| 6 | observed_both | 49119 | -0.028495722654037752 | 0.1423279460620945 | 0.20675248513254252 | 0.02515429654699947 |
| 6 | partial_or_missing | 15681 | 0.006007219797501105 | 0.045013390101167325 | 0.09869919725383669 | 0.11041659677559487 |

On stratum A rows, wind terms are described as measurement-related model attribution. On B-D rows, nonzero wind-feature values are missing-path attribution and are not an observed physical wind effect. The paired deltas and SHAP masses are reported together because attribution alone does not establish predictive gain.

## North diagnostic

| horizon_hours | fold | total_rows | usable_wind_rows | missing_wind_rows | usable_percentage | wind_measurement_attribution | wind_control_attribution | fg_wind_minus_fg0_mae_delta | observed_row_delta | missing_row_delta | evidence_type |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | validation_fold_01 | 2160 | 0 | 2160 | 0.0 | 0.12162056582109708 | 0.013882506771693039 | -0.03809007041984147 |  | -0.03809007041984147 | missing-path attribution and pooled-model structural effects |
| 1 | validation_fold_02 | 2160 | 0 | 2160 | 0.0 | 0.12472723445481716 | 0.02511099401843458 | -0.010392012198766398 |  | -0.010392012198766398 | missing-path attribution and pooled-model structural effects |
| 1 | validation_fold_03 | 2160 | 0 | 2160 | 0.0 | 0.1264530714276555 | 0.023125242745320268 | -0.027586428324381185 |  | -0.027586428324381185 | missing-path attribution and pooled-model structural effects |
| 1 | validation_fold_04 | 2160 | 0 | 2160 | 0.0 | 0.15622156456070957 | 0.042003741518662235 | -0.03345097899436933 |  | -0.03345097899436933 | missing-path attribution and pooled-model structural effects |
| 1 | validation_fold_05 | 2160 | 0 | 2160 | 0.0 | 0.17414522873558344 | 0.025804271326670562 | -0.03542704913351269 |  | -0.03542704913351269 | missing-path attribution and pooled-model structural effects |
| 1 | validation_fold_06 | 2160 | 0 | 2160 | 0.0 | 0.17800218592111478 | 0.029539374743109404 | -0.020739448732800092 |  | -0.020739448732800092 | missing-path attribution and pooled-model structural effects |
| 3 | validation_fold_01 | 2160 | 0 | 2160 | 0.0 | 0.1305965281175203 | 0.01381027077368681 | -0.016601735794985917 |  | -0.016601735794985917 | missing-path attribution and pooled-model structural effects |
| 3 | validation_fold_02 | 2160 | 0 | 2160 | 0.0 | 0.13971286149919454 | 0.019572815570440813 | -0.03129418139104523 |  | -0.03129418139104523 | missing-path attribution and pooled-model structural effects |
| 3 | validation_fold_03 | 2160 | 0 | 2160 | 0.0 | 0.12314061569594978 | 0.025231176356747813 | -0.010871780139428466 |  | -0.010871780139428466 | missing-path attribution and pooled-model structural effects |
| 3 | validation_fold_04 | 2160 | 0 | 2160 | 0.0 | 0.18280469689988996 | 0.06695744965866618 | -0.03427755192474047 |  | -0.03427755192474047 | missing-path attribution and pooled-model structural effects |
| 3 | validation_fold_05 | 2160 | 0 | 2160 | 0.0 | 0.11572815514180008 | 0.022198953321188767 | -0.002534518197730762 |  | -0.002534518197730762 | missing-path attribution and pooled-model structural effects |
| 3 | validation_fold_06 | 2160 | 0 | 2160 | 0.0 | 0.2193784552087453 | 0.031200620414660485 | -0.045225137913668334 |  | -0.045225137913668334 | missing-path attribution and pooled-model structural effects |
| 6 | validation_fold_01 | 2160 | 0 | 2160 | 0.0 | 0.1053191951402739 | 0.018848730872499195 | -0.027868806653552625 |  | -0.027868806653552625 | missing-path attribution and pooled-model structural effects |
| 6 | validation_fold_02 | 2160 | 0 | 2160 | 0.0 | 0.14240524000781618 | 0.03335766024559769 | -0.0020356911200063443 |  | -0.0020356911200063443 | missing-path attribution and pooled-model structural effects |
| 6 | validation_fold_03 | 2160 | 0 | 2160 | 0.0 | 0.07842046436100511 | 0.01810914473109093 | 0.0011014971468181756 |  | 0.0011014971468181756 | missing-path attribution and pooled-model structural effects |
| 6 | validation_fold_04 | 2160 | 0 | 2160 | 0.0 | 0.12189206558519648 | 0.018806189751681072 | 0.006247506539027281 |  | 0.006247506539027281 | missing-path attribution and pooled-model structural effects |
| 6 | validation_fold_05 | 2160 | 0 | 2160 | 0.0 | 0.20304292149048705 | 0.033520361362614 | -0.039097664753596106 |  | -0.039097664753596106 | missing-path attribution and pooled-model structural effects |
| 6 | validation_fold_06 | 2160 | 0 | 2160 | 0.0 | 0.16919015500858828 | 0.042382543455719485 | -0.015649824451517524 |  | -0.015649824451517524 | missing-path attribution and pooled-model structural effects |

North evidence is reported as the observed-measurement, missing-path and pooled-model mixture actually supported in each fold; no local-wind causal claim is made where observations are absent.

## Central mapping sensitivity

| horizon_hours | fold | mapping_scenario | region | row_count | usable_wind_percentage | fg_wind_mae | feature_family | family_rank | mean_attribution_mass | signed_mean | prediction_reproduction_max_difference | additional_tuning_performed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | shifted_rolling_pm25 | 1 | 2.594207937265063 | 0.768841006909507 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | cross_region_pm25_lags | 2 | 2.4025356167971834 | -0.671452691097338 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | own_region_pm25_lags | 3 | 2.2169464539417705 | 0.4852750789779975 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | cyclical_calendar | 4 | 0.36820162660820194 | 0.016693029630643938 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | wind_direction_measurement | 5 | 0.06541373460011495 | 0.01643378230487879 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | wind_speed_measurement | 6 | 0.02246310674723241 | 0.010657624514594014 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | wind_availability_controls | 7 | 0.004355535941706673 | 0.0034282172504685217 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.6973887847529516 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | shifted_rolling_pm25 | 1 | 2.5760770019236396 | 0.7640678300639702 | 0.0 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | cross_region_pm25_lags | 2 | 2.203701057494544 | -0.7266545663708887 | 0.0 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | own_region_pm25_lags | 3 | 2.2027911845109664 | 0.48972855980987334 | 0.0 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | cyclical_calendar | 4 | 0.43387205861639544 | 0.03086170540612801 | 0.0 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | wind_direction_measurement | 5 | 0.3450229208811598 | -0.20460185928626473 | 0.0 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | wind_speed_measurement | 6 | 0.33156110406667993 | 0.15647160290098125 | 0.0 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | wind_availability_controls | 7 | 0.008981022162017191 | 0.0030386164116188645 | 0.0 | False |
| 1 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 3.7209340748963533 | region_identity | 8 | 1.690028805283132e-05 | 1.690028805283132e-05 | 0.0 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | shifted_rolling_pm25 | 1 | 4.258972858898342 | 2.7449423991123596 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | own_region_pm25_lags | 2 | 3.914214801858651 | 2.5232371763553494 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | cross_region_pm25_lags | 3 | 3.1376672531836998 | -0.14567732849105824 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | cyclical_calendar | 4 | 0.4065339234903284 | 0.0072159304762627234 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | wind_direction_measurement | 5 | 0.07222127239686045 | -0.020794566058655754 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | wind_speed_measurement | 6 | 0.03294279256108523 | 0.010191570251077389 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | wind_availability_controls | 7 | 0.014195808298308698 | 0.010310801688379561 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.840676163302527 | region_identity | 8 | 5.144334118169893e-06 | 5.144334118169893e-06 | 7.105427357601002e-15 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | shifted_rolling_pm25 | 1 | 4.14846603308761 | 2.6732147800297117 | 0.0 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | own_region_pm25_lags | 2 | 3.967930667408055 | 2.6004710459048095 | 0.0 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | cross_region_pm25_lags | 3 | 3.040108013837289 | -0.17971630386546672 | 0.0 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | cyclical_calendar | 4 | 0.5107628215539236 | 0.00043218931471116135 | 0.0 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | wind_speed_measurement | 5 | 0.45331711570570743 | 0.3803465363544429 | 0.0 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | wind_direction_measurement | 6 | 0.3284964683114123 | -0.0431438566362717 | 0.0 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | wind_availability_controls | 7 | 0.016459528402189488 | 0.009592233727847054 | 0.0 | False |
| 1 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 4.779955668802614 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | cross_region_pm25_lags | 1 | 2.019984825490426 | -0.5238700839845939 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | shifted_rolling_pm25 | 2 | 1.9896201191569869 | -0.8784039563452452 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | own_region_pm25_lags | 3 | 1.7796410282326325 | -0.8641387377477541 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | cyclical_calendar | 4 | 0.34374621331888666 | -0.002135209707463488 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | wind_direction_measurement | 5 | 0.06441694162644845 | 0.035240064636300764 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | wind_availability_controls | 6 | 0.020672181110989254 | 0.020530289315453316 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | wind_speed_measurement | 7 | 0.017929110122700136 | 0.00869465236346177 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.1528354982535043 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | shifted_rolling_pm25 | 1 | 2.0396569148507755 | -0.8910618500526051 | 0.0 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | cross_region_pm25_lags | 2 | 1.8689167398397657 | -0.5574156335825156 | 0.0 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | own_region_pm25_lags | 3 | 1.730751703748268 | -0.845456088435937 | 0.0 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | cyclical_calendar | 4 | 0.4113627553488443 | -0.02063647177605019 | 0.0 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | wind_speed_measurement | 5 | 0.29172983952990356 | 0.14357326140552348 | 0.0 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | wind_direction_measurement | 6 | 0.25551199746325304 | 0.0711150574007762 | 0.0 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | wind_availability_controls | 7 | 0.013290749085820574 | 0.013031292574603665 | 0.0 | False |
| 1 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.1578688067418557 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | shifted_rolling_pm25 | 1 | 2.165352619266487 | 0.1769407230154543 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | own_region_pm25_lags | 2 | 2.1201749402753216 | -0.012572381219967224 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | cross_region_pm25_lags | 3 | 2.0848447348556234 | -0.32838254773449066 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | cyclical_calendar | 4 | 0.3891791751934041 | 0.011404828661010958 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | wind_direction_measurement | 5 | 0.055894540820143584 | -0.0020388973877642357 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | wind_speed_measurement | 6 | 0.02092102770950448 | -0.0024044291558699047 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | wind_availability_controls | 7 | 0.02076569297609644 | 0.020394913637567326 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.027621747167022 | region_identity | 8 | 1.023539898449565e-05 | 1.023539898449565e-05 | 3.552713678800501e-15 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | shifted_rolling_pm25 | 1 | 2.169733954425112 | 0.14094325596085322 | 0.0 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | cross_region_pm25_lags | 2 | 2.144983247490257 | -0.4323051123131283 | 0.0 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | own_region_pm25_lags | 3 | 2.0755486916915538 | -0.014537484957016086 | 0.0 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | cyclical_calendar | 4 | 0.48563366280503123 | 0.005823392282202686 | 0.0 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | wind_speed_measurement | 5 | 0.38954560330641674 | 0.2875996424598742 | 0.0 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | wind_direction_measurement | 6 | 0.29325140759957086 | -0.03301553842856838 | 0.0 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | wind_availability_controls | 7 | 0.026031538284803025 | 0.025835810697565277 | 0.0 | False |
| 1 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 3.952624871995714 | region_identity | 8 | 6.438098401944175e-06 | -1.8027316244755369e-06 | 0.0 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | shifted_rolling_pm25 | 1 | 2.5680253108973807 | 1.0960097713846417 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | own_region_pm25_lags | 2 | 2.4499443058885775 | 0.8331464624614131 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | cross_region_pm25_lags | 3 | 2.2087891319054207 | 0.06047551524449933 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | cyclical_calendar | 4 | 0.4073526662801711 | 0.02374506266933925 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | wind_direction_measurement | 5 | 0.08581613123655929 | -0.0015985859515543174 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | wind_availability_controls | 6 | 0.021698490561278014 | 0.021475497559992653 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | wind_speed_measurement | 7 | 0.017081194934002675 | -0.005806451359637355 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9891413337654535 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | shifted_rolling_pm25 | 1 | 2.6257415103752684 | 1.1388167056167173 | 0.0 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | own_region_pm25_lags | 2 | 2.4213784281863977 | 0.7997520698873207 | 0.0 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | cross_region_pm25_lags | 3 | 2.1082809320423492 | -0.047579906313418865 | 0.0 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | cyclical_calendar | 4 | 0.501198113994755 | 0.02978940853665369 | 0.0 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | wind_speed_measurement | 5 | 0.3416035782646186 | 0.18314813098998758 | 0.0 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | wind_direction_measurement | 6 | 0.32826508055930526 | -0.15761094914069973 | 0.0 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | wind_availability_controls | 7 | 0.026373297965885823 | 0.025468205682197247 | 0.0 | False |
| 1 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 3.8819938008432033 | region_identity | 8 | 1.4991604965601895e-05 | -3.5164757525341918e-06 | 0.0 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | shifted_rolling_pm25 | 1 | 2.7250529562444545 | 1.2859328859945567 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | own_region_pm25_lags | 2 | 2.6989761107726173 | 1.038040621718231 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | cross_region_pm25_lags | 3 | 2.5493410059034796 | 0.027519631495440705 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | cyclical_calendar | 4 | 0.4647634250083397 | -0.00035223005750224356 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | wind_direction_measurement | 5 | 0.10779936131273442 | -0.02454261521046714 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | wind_speed_measurement | 6 | 0.02110587150626223 | -0.01366200728428979 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | wind_availability_controls | 7 | 0.01659779359993081 | 0.016597543527639032 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.9757127454987278 | region_identity | 8 | 8.597803603952005e-06 | 8.597803603952005e-06 | 7.105427357601002e-15 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | shifted_rolling_pm25 | 1 | 2.7788497135653527 | 1.2876880024381736 | 0.0 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | own_region_pm25_lags | 2 | 2.616397223606835 | 0.992902495452844 | 0.0 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | cross_region_pm25_lags | 3 | 2.367213352128406 | -0.10092170678516578 | 0.0 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | cyclical_calendar | 4 | 0.6447714890776077 | 0.02044646111039246 | 0.0 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | wind_speed_measurement | 5 | 0.467811737310856 | 0.3851837585472957 | 0.0 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | wind_direction_measurement | 6 | 0.33407255725585316 | -0.07812848308285875 | 0.0 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | wind_availability_controls | 7 | 0.024815222969654212 | 0.023054370564598987 | 0.0 | False |
| 1 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 3.85416739847925 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | shifted_rolling_pm25 | 1 | 3.428725346147909 | 0.9177291825479665 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | cross_region_pm25_lags | 2 | 2.446959141776339 | -0.6604883342001762 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | own_region_pm25_lags | 3 | 1.1629127424331347 | 0.19660163292859037 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | cyclical_calendar | 4 | 0.623415249360965 | 0.0028796848647962853 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | wind_direction_measurement | 5 | 0.08041994757272564 | 0.03026885582046277 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | wind_speed_measurement | 6 | 0.03186654869677012 | -0.011867421298110357 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | wind_availability_controls | 7 | 0.024490237370437845 | 0.022253874863102922 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.315250304230937 | region_identity | 8 | 0.0008841831940171855 | -0.0008841831940171855 | 3.552713678800501e-15 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | shifted_rolling_pm25 | 1 | 3.433101261631009 | 0.8924574423060037 | 0.0 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | cross_region_pm25_lags | 2 | 2.398474424798145 | -0.6817448295328585 | 0.0 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | own_region_pm25_lags | 3 | 1.148314794172786 | 0.2113170335443177 | 0.0 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | cyclical_calendar | 4 | 0.6527553447244111 | 0.056484482424454856 | 0.0 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | wind_direction_measurement | 5 | 0.34434854443091656 | -0.22224817728424737 | 0.0 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | wind_speed_measurement | 6 | 0.25585623937609114 | 0.10025547806121553 | 0.0 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | wind_availability_controls | 7 | 0.01582759427771668 | 0.01224460946299991 | 0.0 | False |
| 3 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.3239862653944225 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | shifted_rolling_pm25 | 1 | 6.550303074006768 | 4.244744296338465 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | cross_region_pm25_lags | 2 | 3.1184991003134357 | -0.14010204036255675 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | own_region_pm25_lags | 3 | 1.9208437465209676 | 1.0803115647741726 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | cyclical_calendar | 4 | 0.6814726855190808 | 0.03880245736906242 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | wind_direction_measurement | 5 | 0.1081694092960485 | -0.048606021043060874 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | wind_speed_measurement | 6 | 0.03081949590050162 | 0.026657558045307842 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | wind_availability_controls | 7 | 0.02119258267963165 | 0.013149656474289022 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.741896851636746 | region_identity | 8 | 0.0005582380538338907 | 0.0005582380538338907 | 7.105427357601002e-15 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | shifted_rolling_pm25 | 1 | 6.468279892096758 | 4.263665030772673 | 0.0 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | cross_region_pm25_lags | 2 | 3.0399000890597034 | -0.17575491175479985 | 0.0 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | own_region_pm25_lags | 3 | 1.858331599938942 | 1.0765544788873878 | 0.0 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | cyclical_calendar | 4 | 0.7795154884950601 | 0.04474113214600274 | 0.0 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | wind_speed_measurement | 5 | 0.3182806003687246 | 0.24988417704122623 | 0.0 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | wind_direction_measurement | 6 | 0.29078208442394193 | -0.041234159304709736 | 0.0 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | wind_availability_controls | 7 | 0.021113684710396936 | 0.001456974481809286 | 0.0 | False |
| 3 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 5.660876283601478 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | shifted_rolling_pm25 | 1 | 2.6174414719409125 | -1.2807301778520461 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | cross_region_pm25_lags | 2 | 2.026508424131117 | -0.36277905360331286 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | own_region_pm25_lags | 3 | 0.8510353129598385 | -0.4129646932105153 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | cyclical_calendar | 4 | 0.63028640201055 | -0.06492255630988876 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | wind_direction_measurement | 5 | 0.09161822359404781 | -0.055773890828546696 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | wind_availability_controls | 6 | 0.02530895739748505 | 0.02395621547866203 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | wind_speed_measurement | 7 | 0.019016104067894182 | -0.016537655050308752 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.567917432829186 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | shifted_rolling_pm25 | 1 | 2.55866737640435 | -1.251238780362566 | 0.0 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | cross_region_pm25_lags | 2 | 1.9585551918720343 | -0.4831953015727177 | 0.0 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | own_region_pm25_lags | 3 | 0.8357429979978641 | -0.40998772093783337 | 0.0 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | cyclical_calendar | 4 | 0.7364591056250581 | -0.11015161529610816 | 0.0 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | wind_direction_measurement | 5 | 0.2329071453824478 | 0.05211189479488254 | 0.0 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | wind_speed_measurement | 6 | 0.2207279133004906 | 0.09909553501032255 | 0.0 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | wind_availability_controls | 7 | 0.01326925432616985 | 0.009309622140925192 | 0.0 | False |
| 3 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.5750147077772354 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | shifted_rolling_pm25 | 1 | 2.7550710988400424 | 0.1673600638362077 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | cross_region_pm25_lags | 2 | 2.1492955039575237 | -0.26476978366304454 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | own_region_pm25_lags | 3 | 1.0383118403981884 | -0.04689459686421574 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | cyclical_calendar | 4 | 0.6992501824515751 | 0.02100607777667257 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | wind_direction_measurement | 5 | 0.060832748713769265 | -0.02693007234579791 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | wind_availability_controls | 6 | 0.03303530088921468 | 0.03238923287668951 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | wind_speed_measurement | 7 | 0.01138841922777458 | -0.005523564784777625 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.712356069352892 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | shifted_rolling_pm25 | 1 | 2.7596286263254095 | 0.15336948257085278 | 0.0 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | cross_region_pm25_lags | 2 | 2.0674785931600703 | -0.3330286852628858 | 0.0 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | own_region_pm25_lags | 3 | 0.9876230630877781 | -0.07134870949029037 | 0.0 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | cyclical_calendar | 4 | 0.7571653111134378 | 0.02030743709832913 | 0.0 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | wind_speed_measurement | 5 | 0.29562210701756325 | 0.2051022547601692 | 0.0 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | wind_direction_measurement | 6 | 0.2954612439030084 | -0.063847143143748 | 0.0 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | wind_availability_controls | 7 | 0.01958202762952068 | 0.011954106303259054 | 0.0 | False |
| 3 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.636157799208606 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | shifted_rolling_pm25 | 1 | 3.349004437516192 | 1.3977596724932204 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | cross_region_pm25_lags | 2 | 2.3046058051809535 | 0.07680746562968571 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | own_region_pm25_lags | 3 | 1.1825584900134458 | 0.3035452732802919 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | cyclical_calendar | 4 | 0.7229681788636004 | 0.004718695064417699 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | wind_direction_measurement | 5 | 0.06956705856762845 | 0.03630843756617887 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | wind_availability_controls | 6 | 0.03734400777048669 | 0.03656704246793568 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | wind_speed_measurement | 7 | 0.012519789053934532 | -0.0062628740571165475 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.829076173570421 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | shifted_rolling_pm25 | 1 | 3.4064060818914634 | 1.408395665422698 | 0.0 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | cross_region_pm25_lags | 2 | 2.2395588384343474 | 0.07275767635934892 | 0.0 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | own_region_pm25_lags | 3 | 1.1662312392757619 | 0.30481385657280785 | 0.0 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | cyclical_calendar | 4 | 0.7493813428960594 | 0.04296912379809496 | 0.0 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | wind_direction_measurement | 5 | 0.339690138065456 | -0.14375090152705322 | 0.0 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | wind_speed_measurement | 6 | 0.25535792117457445 | 0.12676235023473054 | 0.0 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | wind_availability_controls | 7 | 0.00825047891110747 | 0.006523596200991556 | 0.0 | False |
| 3 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 4.776865717437532 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | shifted_rolling_pm25 | 1 | 3.8481587520548266 | 1.7557223507651492 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | cross_region_pm25_lags | 2 | 2.6634453843148616 | 0.04087232661431089 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | own_region_pm25_lags | 3 | 1.3819880013867893 | 0.4046849269997362 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | cyclical_calendar | 4 | 0.8425993880500536 | 0.1031973504742264 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | wind_direction_measurement | 5 | 0.0684235104392205 | 0.012127296890834579 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | wind_availability_controls | 6 | 0.028858797977436214 | 0.025997495460150174 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | wind_speed_measurement | 7 | 0.021016110885547175 | -0.011093584757340808 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.988773832939289 | region_identity | 8 | 0.0 | 0.0 | 7.105427357601002e-15 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | shifted_rolling_pm25 | 1 | 3.8298075779191247 | 1.7626915115301505 | 0.0 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | cross_region_pm25_lags | 2 | 2.520682373151626 | -0.001474087995428927 | 0.0 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | own_region_pm25_lags | 3 | 1.3055698967535339 | 0.3788161378841121 | 0.0 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | cyclical_calendar | 4 | 0.9445231595482255 | 0.08076546121421954 | 0.0 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | wind_speed_measurement | 5 | 0.3599891062129279 | 0.2876404066013122 | 0.0 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | wind_direction_measurement | 6 | 0.3162465785598013 | -0.06892962106110442 | 0.0 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | wind_availability_controls | 7 | 0.017882416359061525 | 0.006060231440338797 | 0.0 | False |
| 3 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 4.887992953591876 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | shifted_rolling_pm25 | 1 | 3.8919132360885786 | 1.0631362125124977 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | cross_region_pm25_lags | 2 | 2.0874612095879606 | -0.47179598187711497 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | cyclical_calendar | 3 | 0.7558396372843331 | -0.030293875260071622 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | own_region_pm25_lags | 4 | 0.5568839532778245 | -0.018109174863476945 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | wind_direction_measurement | 5 | 0.07638104068774501 | -0.006193831407775481 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | wind_availability_controls | 6 | 0.025442842248577124 | 0.02148623918443575 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | wind_speed_measurement | 7 | 0.011872752188032286 | -0.011499821472399937 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 4.719804413671847 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | shifted_rolling_pm25 | 1 | 3.8602314871092918 | 1.020107112827467 | 0.0 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | cross_region_pm25_lags | 2 | 2.0922072910139193 | -0.45224270464316413 | 0.0 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | cyclical_calendar | 3 | 0.7277340572701018 | -0.030173522445532532 | 0.0 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | own_region_pm25_lags | 4 | 0.5635934915915637 | -0.011338227513131524 | 0.0 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | wind_direction_measurement | 5 | 0.23124466325670154 | -0.06181958867129854 | 0.0 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | wind_speed_measurement | 6 | 0.14929876396849134 | 0.08138784481550963 | 0.0 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | wind_availability_controls | 7 | 0.019597189357759986 | 0.007883981218165664 | 0.0 | False |
| 6 | validation_fold_01 | primary | central | 2160 | 91.1574074074074 | 4.658189986811744 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | shifted_rolling_pm25 | 1 | 8.112743165240031 | 5.251240939825628 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | cross_region_pm25_lags | 2 | 3.0102410977247978 | -0.04069895564090344 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | own_region_pm25_lags | 3 | 0.9254341945039557 | 0.1301019321951188 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | cyclical_calendar | 4 | 0.8874677973947419 | 0.10909924560109412 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | wind_direction_measurement | 5 | 0.06263572489493291 | 0.02010481935598431 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | wind_availability_controls | 6 | 0.0481194826162984 | 0.028096284339840672 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | wind_speed_measurement | 7 | 0.01766159070782494 | -0.013880424563514545 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 6.443566503568932 | region_identity | 8 | 0.0 | 0.0 | 7.105427357601002e-15 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | shifted_rolling_pm25 | 1 | 8.155929759770462 | 5.264648808993736 | 0.0 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | cross_region_pm25_lags | 2 | 3.039839496909086 | -0.04973725981350257 | 0.0 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | cyclical_calendar | 3 | 1.007443448462571 | 0.11124221330958083 | 0.0 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | own_region_pm25_lags | 4 | 0.9060296915503142 | 0.11178999314167531 | 0.0 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | wind_direction_measurement | 5 | 0.2545321564957939 | -0.04081030018727418 | 0.0 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | wind_speed_measurement | 6 | 0.2100788757559224 | 0.16725863803983515 | 0.0 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | wind_availability_controls | 7 | 0.03383086815873008 | 0.014002334866402347 | 0.0 | False |
| 6 | validation_fold_02 | primary | central | 2160 | 94.81481481481482 | 6.365522096995954 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | shifted_rolling_pm25 | 1 | 2.7703766774053724 | -1.5406252796036484 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | cross_region_pm25_lags | 2 | 1.915017207868863 | -0.3544131031001627 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | cyclical_calendar | 3 | 0.7930704603711883 | -0.12982886173856262 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | own_region_pm25_lags | 4 | 0.43608106077428743 | -0.13650587797428987 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | wind_direction_measurement | 5 | 0.04898217011282213 | 0.03058678098701101 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | wind_availability_controls | 6 | 0.035597088978277125 | 0.03353881101796072 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | wind_speed_measurement | 7 | 0.03126907167154261 | -0.03126907167154261 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 3.7656836317645177 | region_identity | 8 | 5.234241996276978e-06 | 5.234241996276978e-06 | 3.552713678800501e-15 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | shifted_rolling_pm25 | 1 | 2.7695770063981886 | -1.525586462208513 | 0.0 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | cross_region_pm25_lags | 2 | 1.9014428448921787 | -0.33348990911357007 | 0.0 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | cyclical_calendar | 3 | 0.8546287027844436 | -0.1297368418142974 | 0.0 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | own_region_pm25_lags | 4 | 0.4352402489732126 | -0.12462645859690198 | 0.0 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | wind_direction_measurement | 5 | 0.15312045263765497 | -0.021844960823300088 | 0.0 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | wind_speed_measurement | 6 | 0.12613895689134585 | 0.06342658857333676 | 0.0 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | wind_availability_controls | 7 | 0.019605223229650113 | 0.004839345095836136 | 0.0 | False |
| 6 | validation_fold_03 | primary | central | 2160 | 96.99074074074075 | 3.7962777769124068 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | shifted_rolling_pm25 | 1 | 2.8943004571800657 | 0.10643908360001643 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | cross_region_pm25_lags | 2 | 2.06081988692809 | -0.2160486165476161 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | cyclical_calendar | 3 | 0.8426657542077683 | 0.08687422728032322 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | own_region_pm25_lags | 4 | 0.5401807433820323 | -0.08257909165459577 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | wind_direction_measurement | 5 | 0.060060882916781744 | -0.0062855993312630875 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | wind_availability_controls | 6 | 0.042394826623031234 | 0.038728150327450646 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | wind_speed_measurement | 7 | 0.017354805401016537 | -0.0173398103862214 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.033923559056388 | region_identity | 8 | 7.52438826844405e-06 | -7.52438826844405e-06 | 3.552713678800501e-15 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | shifted_rolling_pm25 | 1 | 2.840002390520372 | 0.10775490504211499 | 0.0 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | cross_region_pm25_lags | 2 | 2.038433271217914 | -0.23649838821210728 | 0.0 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | cyclical_calendar | 3 | 0.8951179314055754 | 0.0268403377804315 | 0.0 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | own_region_pm25_lags | 4 | 0.5218310268565648 | -0.09974453391994997 | 0.0 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | wind_direction_measurement | 5 | 0.22994749574183043 | -0.07214146517852121 | 0.0 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | wind_speed_measurement | 6 | 0.1816700885606864 | 0.1378945339121182 | 0.0 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | wind_availability_controls | 7 | 0.01921197910511452 | 0.013227054187879091 | 0.0 | False |
| 6 | validation_fold_04 | primary | central | 2160 | 98.24074074074073 | 4.986163225880375 | region_identity | 8 | 5.995018135957219e-05 | -5.995018135957219e-05 | 0.0 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | shifted_rolling_pm25 | 1 | 3.602430944416508 | 1.5911745694733612 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | cross_region_pm25_lags | 2 | 2.0798286196890636 | 0.10330532745101242 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | cyclical_calendar | 3 | 0.8481281753404498 | -0.01775006578693676 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | own_region_pm25_lags | 4 | 0.5825708929403256 | 0.004690355596649506 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | wind_direction_measurement | 5 | 0.05785693892700052 | 0.00017619124475998062 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | wind_availability_controls | 6 | 0.04266052694987323 | 0.03798947991249912 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | wind_speed_measurement | 7 | 0.01913960062369437 | -0.018374065485733337 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.414622190484295 | region_identity | 8 | 5.054994235346537e-06 | 5.054994235346537e-06 | 3.552713678800501e-15 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | shifted_rolling_pm25 | 1 | 3.620980150318791 | 1.5814669705770914 | 0.0 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | cross_region_pm25_lags | 2 | 2.1282244903501284 | 0.04310489494675338 | 0.0 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | cyclical_calendar | 3 | 0.8169594998036768 | -0.010369794718577328 | 0.0 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | own_region_pm25_lags | 4 | 0.5874643895868564 | -0.005779509191199402 | 0.0 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | wind_direction_measurement | 5 | 0.22149575687979922 | -0.041187981216326414 | 0.0 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | wind_speed_measurement | 6 | 0.13411555382488047 | 0.07400820700477871 | 0.0 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | wind_availability_controls | 7 | 0.02153016540832166 | -0.0027694523808707815 | 0.0 | False |
| 6 | validation_fold_05 | primary | central | 2160 | 95.46296296296296 | 5.338511431217194 | region_identity | 8 | 0.0 | 0.0 | 0.0 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | shifted_rolling_pm25 | 1 | 4.30852993792855 | 2.0876793984801134 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | cross_region_pm25_lags | 2 | 2.4348382749224156 | 0.04411187941914755 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | cyclical_calendar | 3 | 1.055254587490159 | 0.16187850122526437 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | own_region_pm25_lags | 4 | 0.661867029082924 | -0.017579950924693603 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | wind_direction_measurement | 5 | 0.06873124520699868 | -0.03294117196059974 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | wind_availability_controls | 6 | 0.04576679770798954 | 0.04034969776347326 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | wind_speed_measurement | 7 | 0.03056209082903849 | -0.03041920034970476 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | exclude_high_uncertainty_stations | central | 2160 | 0.0 | 5.644117882516649 | region_identity | 8 | 0.0 | 0.0 | 3.552713678800501e-15 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | shifted_rolling_pm25 | 1 | 4.306793946325506 | 2.0658994215250996 | 0.0 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | cross_region_pm25_lags | 2 | 2.3972284748854635 | -0.049266062679103266 | 0.0 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | cyclical_calendar | 3 | 1.0870338947594451 | 0.16252010431050487 | 0.0 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | own_region_pm25_lags | 4 | 0.6874628123147962 | -0.011679468650862435 | 0.0 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | wind_direction_measurement | 5 | 0.25007930510223053 | -0.04022431755108334 | 0.0 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | wind_speed_measurement | 6 | 0.2270661341655998 | 0.1872938110038713 | 0.0 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | wind_availability_controls | 7 | 0.035423129078487735 | 0.020449172662881245 | 0.0 | False |
| 6 | validation_fold_06 | primary | central | 2160 | 94.95370370370371 | 5.561411540375816 | region_identity | 8 | 7.4678592284271875e-06 | 7.4678592284271875e-06 | 0.0 | False |

Central explanations are mapping-dependent where exclusion removes usable wind observations. The sensitivity models use the same p03 parameters and frozen station-hour lineage; no retuning occurred.

## Wind-speed and direction patterns

| horizon_hours | wind_speed_bin_knots | row_count | mean_signed_shap | median_signed_shap |
| --- | --- | --- | --- | --- |
| 1 | [0,2) | 8088 | 0.7931483986815923 | 0.8101361989974976 |
| 1 | [12,30) | 44 | -0.46233140575614845 | -0.44492554664611816 |
| 1 | [2,4) | 18863 | 0.14847259522326622 | 0.07935036718845367 |
| 1 | [4,6) | 14408 | -0.2501017185556567 | -0.2739678770303726 |
| 1 | [6,8) | 5652 | -0.3751475169872172 | -0.3661194145679474 |
| 1 | [8,12) | 1836 | -0.3858808584540725 | -0.38892094790935516 |
| 3 | [0,2) | 8088 | 0.5832962718879134 | 0.578924685716629 |
| 3 | [12,30) | 44 | -0.2435139183971015 | -0.3109087496995926 |
| 3 | [2,4) | 18863 | 0.10424993948546284 | 0.05633993819355965 |
| 3 | [4,6) | 14408 | -0.19039703770348648 | -0.18583103269338608 |
| 3 | [6,8) | 5652 | -0.2582985934925129 | -0.26455778628587723 |
| 3 | [8,12) | 1836 | -0.25136913754784496 | -0.27108335494995117 |
| 6 | [0,2) | 8088 | 0.33540934523461124 | 0.3004203885793686 |
| 6 | [12,30) | 44 | -0.20566563528369775 | -0.18793269246816635 |
| 6 | [2,4) | 18863 | 0.07827517873118899 | 0.040769425220787525 |
| 6 | [4,6) | 14408 | -0.08315719326059827 | -0.07815870456397533 |
| 6 | [6,8) | 5652 | -0.13037916616628603 | -0.12492284551262856 |
| 6 | [8,12) | 1836 | -0.1397674273862406 | -0.1392514631152153 |

| horizon_hours | direction_sector | resultant_class | row_count | mean_signed_shap |
| --- | --- | --- | --- | --- |
| 1 | E | adequate_resultant | 4828 | -0.10053639160655295 |
| 1 | N | adequate_resultant | 6817 | 0.2641178624906015 |
| 1 | N | low_resultant_poorly_defined | 43 | 0.10318476023412375 |
| 1 | NE | adequate_resultant | 10544 | 0.13088744551395123 |
| 1 | NE | low_resultant_poorly_defined | 135 | 0.11142512309913626 |
| 1 | NW | adequate_resultant | 3684 | 0.09934800669713573 |
| 1 | S | adequate_resultant | 7726 | -0.0827263534086437 |
| 1 | S | low_resultant_poorly_defined | 237 | 0.008285528736018491 |
| 1 | SE | adequate_resultant | 6413 | -0.1359298535785409 |
| 1 | SW | adequate_resultant | 4366 | -0.1460970512145805 |
| 1 | W | adequate_resultant | 3219 | -0.22233046371822587 |
| 3 | E | adequate_resultant | 4828 | -0.15648071011406608 |
| 3 | N | adequate_resultant | 6817 | 0.22306525973815883 |
| 3 | N | low_resultant_poorly_defined | 43 | 0.09207265432057686 |
| 3 | NE | adequate_resultant | 10544 | 0.12080900984926841 |
| 3 | NE | low_resultant_poorly_defined | 135 | 0.0643908616654612 |
| 3 | NW | adequate_resultant | 3684 | 0.12293969302690969 |
| 3 | S | adequate_resultant | 7726 | -0.07748753687819888 |
| 3 | S | low_resultant_poorly_defined | 237 | -0.035370192261806585 |
| 3 | SE | adequate_resultant | 6413 | -0.16350398242002517 |
| 3 | SW | adequate_resultant | 4366 | -0.0830476087063709 |
| 3 | W | adequate_resultant | 3219 | -0.14731274728915653 |
| 6 | E | adequate_resultant | 4828 | -0.03864901681813843 |
| 6 | N | adequate_resultant | 6817 | 0.012637020273331955 |
| 6 | N | low_resultant_poorly_defined | 43 | 0.0318210338591598 |
| 6 | NE | adequate_resultant | 10544 | 0.028464771456663557 |
| 6 | NE | low_resultant_poorly_defined | 135 | 0.052552185314857384 |
| 6 | NW | adequate_resultant | 3684 | -0.04729237892914491 |
| 6 | S | adequate_resultant | 7726 | 0.0032615047308986018 |
| 6 | S | low_resultant_poorly_defined | 237 | 0.009206740801406573 |
| 6 | SE | adequate_resultant | 6413 | 0.003093126356278159 |
| 6 | SW | adequate_resultant | 4366 | 0.0066615179675659905 |
| 6 | W | adequate_resultant | 3219 | -0.030423010944699277 |

Within the fitted model and observed development-fold data, the listed wind ranges and direction sectors were associated with positive or negative prediction contributions. Low-resultant direction rows remain distinct. These are predictive associations, not causal meteorological effects.

## Reproducibility and runtime

| horizon_hours | fold | validation_rows | row_order_identical | target_order_identical | feature_order_identical | model_lineage_identical | maximum_prediction_difference_between_runs | maximum_shap_difference | prediction_reproduction_max_difference | prediction_reproduction_pass | shap_exactly_identical | within_tolerance | maximum_summary_metric_difference | feature_importance_identical | family_importance_identical | rank_stability_identical | scientific_verdict_identical | scientific_verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | validation_fold_01 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 1 | validation_fold_02 | 10800 | True | True | True | True | 0.0 | 0.0 | 7.105427357601002e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 1 | validation_fold_03 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 1 | validation_fold_04 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 1 | validation_fold_05 | 10800 | True | True | True | True | 0.0 | 0.0 | 7.105427357601002e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 1 | validation_fold_06 | 10800 | True | True | True | True | 0.0 | 0.0 | 7.105427357601002e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 3 | validation_fold_01 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 3 | validation_fold_02 | 10800 | True | True | True | True | 0.0 | 0.0 | 7.105427357601002e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 3 | validation_fold_03 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 3 | validation_fold_04 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 3 | validation_fold_05 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 3 | validation_fold_06 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 6 | validation_fold_01 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 6 | validation_fold_02 | 10800 | True | True | True | True | 0.0 | 0.0 | 7.105427357601002e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 6 | validation_fold_03 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 6 | validation_fold_04 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 6 | validation_fold_05 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |
| 6 | validation_fold_06 | 10800 | True | True | True | True | 0.0 | 0.0 | 3.552713678800501e-15 | True | True | True | 0.0 | True | True | True | True | SHAP EXPLANATIONS ARE PARTIALLY STABLE AND REGION-DEPENDENT |

The final-tolerance execution took 739.7 seconds across one shell-timeout boundary and one successful resume. Checkpoint metadata records 467.786 seconds of summed model-refit time and 177.620 seconds of summed SHAP time. The table below is the final reporting-only cache invocation.

| invocation_seconds | summed_model_refit_seconds | summed_shap_calculation_seconds | aggregation_seconds | checkpoint_count | checkpoints_created_this_invocation | checkpoints_reused_this_invocation | primary_models | independent_primary_runs | mapping_sensitivity_models | total_explained_primary_rows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 39.46369470003992 | 467.7859266991727 | 177.62016030051745 | 0.720996499992907 | 54 | 0 | 54 | 18 | 2 | 18 | 194400 |

## Interpretation boundary

SHAP explains model-associated feature contribution. It does not identify pollution sources, source shares, emissions mass or causality. Phase 4 does not reopen model selection and does not evaluate the final holdout.
