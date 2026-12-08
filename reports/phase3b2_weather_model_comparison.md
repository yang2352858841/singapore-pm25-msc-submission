# Phase 3.3B-2 Nested Rolling Weather Model Comparison

**Scientific verdict: WEATHER FEATURES PROVIDE ROBUST DEVELOPMENT-FOLD VALUE**

Checkpoint wall-clock span: 3915.1 seconds; summed model-fit time: 3771.2 seconds; final resume/report invocation: 48.7 seconds. Valid checkpoint records: 468.
The sealed final holdout was not loaded or evaluated. Rainfall was not used as a predictor.

## Common-period Scenario-B baselines

| row_type | baseline | horizon_hours | region | fold | n | mae | rmse | mae_skill_vs_persistence | mae_std_across_folds | rmse_std_across_folds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| summary | persistence | 1 | macro | ALL | 64800 | 3.972638888888889 | 5.42483481860695 | 0.0 | 0.3907794717434919 | 0.5666931872175945 |
| summary | previous_day_same_hour | 1 | macro | ALL | 64800 | 5.790138888888889 | 7.792095519896347 | -0.45051748691329124 | 0.8603460273516905 | 1.2947160102534472 |
| summary | shifted_rolling_median | 1 | macro | ALL | 64800 | 4.329398148148148 | 5.826982378354706 | -0.08518476485266428 | 0.6219886524934275 | 0.879557853555362 |
| summary | persistence | 3 | macro | ALL | 64800 | 4.793364197530864 | 6.463636253885354 | 0.0 | 0.5276890131838678 | 0.7790444433283064 |
| summary | previous_day_same_hour | 3 | macro | ALL | 64800 | 6.0283950617283955 | 8.061367875647191 | -0.25261893463830526 | 0.8907647366359657 | 1.318169475204383 |
| summary | shifted_rolling_median | 3 | macro | ALL | 64800 | 4.495586419753087 | 6.0268353994623505 | 0.06603726488999494 | 0.6668437729142191 | 0.9368735828068445 |
| summary | persistence | 6 | macro | ALL | 64800 | 5.399151234567902 | 7.213694924836531 | 0.0 | 0.6655294342978805 | 0.9774317458017306 |
| summary | previous_day_same_hour | 6 | macro | ALL | 64800 | 6.244614197530864 | 8.30299847962454 | -0.15402756056815037 | 0.8977294977199072 | 1.3365059080159312 |
| summary | shifted_rolling_median | 6 | macro | ALL | 64800 | 4.6618055555555555 | 6.237219773017229 | 0.13957313958203568 | 0.7132581104051718 | 1.0069696125854388 |

## XGBoost macro results

| feature_group | horizon_hours | region | folds | n_total | mae_mean | mae_std | rmse_mean | rmse_std | mae_skill_vs_persistence_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FG0_PM25 | 1 | macro | 6 | 64800 | 3.502103688415186 | 0.3970044397502332 | 4.6599147770803775 | 0.5724917515924586 | 0.11967398387991192 |
| FG0_PM25 | 3 | macro | 6 | 64800 | 3.993548803951269 | 0.5092882512775092 | 5.269040400582385 | 0.7299554565546555 | 0.16841581022766197 |
| FG0_PM25 | 6 | macro | 6 | 64800 | 4.317477660466124 | 0.6018366645194179 | 5.672794267423247 | 0.8506673486507166 | 0.2017846934286528 |
| FG_ALL_APPROVED_WEATHER | 1 | macro | 6 | 64800 | 3.4745445345213386 | 0.38689347665296486 | 4.627817833886698 | 0.563893044587956 | 0.1263841906560179 |
| FG_ALL_APPROVED_WEATHER | 3 | macro | 6 | 64800 | 3.9656148117155205 | 0.5067597015856946 | 5.2344779085800655 | 0.7303666335063878 | 0.17421463989646702 |
| FG_ALL_APPROVED_WEATHER | 6 | macro | 6 | 64800 | 4.292237730857766 | 0.5879599355060474 | 5.640893153924853 | 0.8301025700144145 | 0.2062186994617898 |
| FG_FLAGS_ONLY | 1 | macro | 6 | 64800 | 5.588039878562644 | 0.8982369609760334 | 7.169521323708867 | 1.5035865234653623 | -0.4019335921378297 |
| FG_FLAGS_ONLY | 3 | macro | 6 | 64800 | 5.585919119274174 | 0.8871239631370581 | 7.1653758939019125 | 1.492033580748076 | -0.16402034733383997 |
| FG_FLAGS_ONLY | 6 | macro | 6 | 64800 | 5.5868778950123135 | 0.8838609682853701 | 7.165263796175551 | 1.4837920250076064 | -0.03658390259545585 |
| FG_TEMP_HUMIDITY | 1 | macro | 6 | 64800 | 3.4980696741592734 | 0.3917368006832627 | 4.660336910674016 | 0.5658574440032385 | 0.12058707339324154 |
| FG_TEMP_HUMIDITY | 3 | macro | 6 | 64800 | 3.9862139421848606 | 0.5086922331778432 | 5.266565852940806 | 0.7339533434621265 | 0.16995787119498185 |
| FG_TEMP_HUMIDITY | 6 | macro | 6 | 64800 | 4.3042987346649175 | 0.5967777017710721 | 5.65852529368822 | 0.8410854263072334 | 0.20417265054825406 |
| FG_WIND | 1 | macro | 6 | 64800 | 3.4755636030913872 | 0.3967360861233153 | 4.634816732858609 | 0.5806547757177832 | 0.12634327396098508 |
| FG_WIND | 3 | macro | 6 | 64800 | 3.957097662150124 | 0.4961602674544041 | 5.2230168470594 | 0.7158646593559329 | 0.17576215412709584 |
| FG_WIND | 6 | macro | 6 | 64800 | 4.294212546245551 | 0.5954546421696635 | 5.647071500645503 | 0.8463092339163252 | 0.2059987276362947 |

## Paired feature-group evidence

| feature_group | horizon_hours | macro_mae_mean | macro_mae_std | macro_rmse_mean | macro_skill_mean | macro_delta_mae_vs_fg0 | macro_folds_won | macro_folds_lost | region_fold_pairs_won | region_fold_pairs_lost | best_regional_improvement_percent | worst_regional_degradation_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FG0_PM25 | 1 | 3.502103688415186 | 0.3970044397502332 | 4.6599147770803775 | 0.11967398387991192 | 0.0 | 0 | 0 | 0 | 0 | 0.0 | 0.0 |
| FG0_PM25 | 3 | 3.993548803951269 | 0.5092882512775092 | 5.269040400582385 | 0.16841581022766197 | 0.0 | 0 | 0 | 0 | 0 | 0.0 | 0.0 |
| FG0_PM25 | 6 | 4.317477660466124 | 0.6018366645194179 | 5.672794267423247 | 0.2017846934286528 | 0.0 | 0 | 0 | 0 | 0 | 0.0 | 0.0 |
| FG_FLAGS_ONLY | 1 | 5.588039878562644 | 0.8982369609760334 | 7.169521323708867 | -0.4019335921378297 | 2.0859361901474585 | 0 | 6 | 0 | 30 | -24.41058565888142 | -121.89987679148729 |
| FG_FLAGS_ONLY | 3 | 5.585919119274174 | 0.8871239631370581 | 7.1653758939019125 | -0.16402034733383997 | 1.5923703153229056 | 0 | 6 | 0 | 30 | -10.968425302197025 | -109.92792242702 |
| FG_FLAGS_ONLY | 6 | 5.5868778950123135 | 0.8838609682853701 | 7.165263796175551 | -0.03658390259545585 | 1.2694002345461903 | 0 | 6 | 0 | 30 | -4.812529143452245 | -102.87239508121576 |
| FG_TEMP_HUMIDITY | 1 | 3.4980696741592734 | 0.3917368006832627 | 4.660336910674016 | 0.12058707339324154 | -0.0040340142559123215 | 3 | 3 | 15 | 15 | 1.0813960996615954 | -0.6755775027877453 |
| FG_TEMP_HUMIDITY | 3 | 3.9862139421848606 | 0.5086922331778432 | 5.266565852940806 | 0.16995787119498185 | -0.007334861766408555 | 6 | 0 | 19 | 11 | 1.5651447561759848 | -1.0367160139346834 |
| FG_TEMP_HUMIDITY | 6 | 4.3042987346649175 | 0.5967777017710721 | 5.65852529368822 | 0.20417265054825406 | -0.013178925801206423 | 5 | 1 | 22 | 8 | 1.4751998597795388 | -1.3545566815874885 |
| FG_WIND | 1 | 3.4755636030913872 | 0.3967360861233153 | 4.634816732858609 | 0.12634327396098508 | -0.0265400853237987 | 5 | 1 | 23 | 7 | 2.870598148019842 | -2.3998759037626574 |
| FG_WIND | 3 | 3.957097662150124 | 0.4961602674544041 | 5.2230168470594 | 0.17576215412709584 | -0.03645114180114536 | 6 | 0 | 27 | 3 | 2.2743943777903612 | -1.4863565212591885 |
| FG_WIND | 6 | 4.294212546245551 | 0.5954546421696635 | 5.647071500645503 | 0.2059987276362947 | -0.02326511422057198 | 5 | 1 | 25 | 5 | 1.3502740546073824 | -0.6502896368303075 |
| FG_ALL_APPROVED_WEATHER | 1 | 3.4745445345213386 | 0.38689347665296486 | 4.627817833886698 | 0.1263841906560179 | -0.027559153893847332 | 5 | 1 | 22 | 8 | 3.099645742266398 | -1.4202857554622128 |
| FG_ALL_APPROVED_WEATHER | 3 | 3.9656148117155205 | 0.5067597015856946 | 5.2344779085800655 | 0.17421463989646702 | -0.027933992235748367 | 6 | 0 | 25 | 5 | 2.119234206492569 | -1.63150411628682 |
| FG_ALL_APPROVED_WEATHER | 6 | 4.292237730857766 | 0.5879599355060474 | 5.640893153924853 | 0.2062186994617898 | -0.02523992960835682 | 5 | 1 | 26 | 4 | 1.8244934066988734 | -0.6696897770810111 |

## Flags-only diagnostic

| candidate_group | reference_group | horizon_hours | mean_delta_mae | macro_wins | macro_losses | region_fold_wins | region_fold_losses |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FG_FLAGS_ONLY | FG0_PM25 | 1 | 2.0859361901474585 | 0 | 6 | 0 | 30 |
| FG_FLAGS_ONLY | FG0_PM25 | 3 | 1.5923703153229056 | 0 | 6 | 0 | 30 |
| FG_FLAGS_ONLY | FG0_PM25 | 6 | 1.2694002345461903 | 0 | 6 | 0 | 30 |
| FG_ALL_APPROVED_WEATHER | FG_FLAGS_ONLY | 1 | -2.113495344041306 | 6 | 0 | 30 | 0 |
| FG_ALL_APPROVED_WEATHER | FG_FLAGS_ONLY | 3 | -1.6203043075586538 | 6 | 0 | 30 | 0 |
| FG_ALL_APPROVED_WEATHER | FG_FLAGS_ONLY | 6 | -1.294640164154547 | 6 | 0 | 30 | 0 |
| FG_TEMP_HUMIDITY | FG_FLAGS_ONLY | 1 | -2.0899702044033712 | 6 | 0 | 30 | 0 |
| FG_TEMP_HUMIDITY | FG_FLAGS_ONLY | 3 | -1.599705177089314 | 6 | 0 | 30 | 0 |
| FG_TEMP_HUMIDITY | FG_FLAGS_ONLY | 6 | -1.2825791603473966 | 6 | 0 | 30 | 0 |
| FG_WIND | FG_FLAGS_ONLY | 1 | -2.1124762754712574 | 6 | 0 | 30 | 0 |
| FG_WIND | FG_FLAGS_ONLY | 3 | -1.628821457124051 | 6 | 0 | 30 | 0 |
| FG_WIND | FG_FLAGS_ONLY | 6 | -1.2926653487667623 | 6 | 0 | 30 | 0 |

The flags-only group is interpreted only as availability-pattern evidence, not as a physical weather effect.

## Regional and horizon stability

| horizon_hours | mean_delta_mae | mean_improvement_percent | wins | losses |
| --- | --- | --- | --- | --- |
| 1 | -0.0265400853237987 | 0.7578326538872108 | 5 | 1 |
| 3 | -0.03645114180114536 | 0.9127506283403904 | 6 | 0 |
| 6 | -0.02326511422057198 | 0.5388589368650082 | 5 | 1 |

| region | mean_delta_mae | wins | losses |
| --- | --- | --- | --- |
| central | -0.049945540818167364 | 14 | 4 |
| east | -0.019142517153127744 | 15 | 3 |
| north | -0.02132188202544986 | 16 | 2 |
| south | -0.031398036462779846 | 17 | 1 |
| west | -0.021952592449669097 | 13 | 5 |

The leading wind group improves mean MAE at all three horizons. Central has the largest mean regional gain in the primary mapping; the macro result is therefore not driven only by South, East or West. North also improves despite having the lowest primary wind availability, so the development folds do not show a simple pattern in which lower availability necessarily produces worse deltas.

## Mapping sensitivity

| row_type | feature_group | variable | horizon_hours | fold | region | primary_coverage_percentage | sensitivity_coverage_percentage | coverage_change_percentage_points | primary_mae | sensitivity_mae | delta_mae_sensitivity_minus_primary | delta_mae_vs_fg0 | parameter_set_id | additional_tuning_performed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| coverage | FG_WIND | wind_speed | ALL | ALL | north | 70.45645756983758 | 41.92536398248891 | -28.53109358734867 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_speed | ALL | ALL | south | 91.63945413321545 | 69.8988977141472 | -21.740556419068255 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_speed | ALL | ALL | east | 93.06829038743993 | 83.4129507892823 | -9.655339598157624 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_speed | ALL | ALL | west | 93.21516676886222 | 93.21516676886222 | 0.0 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_speed | ALL | ALL | central | 80.2672294551314 | 0.0 | -80.2672294551314 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_direction | ALL | ALL | north | 70.00869850414249 | 41.47903090107947 | -28.529667603063018 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_direction | ALL | ALL | south | 91.19454703609166 | 69.46539849130863 | -21.72914854478303 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_direction | ALL | ALL | east | 92.62338329031614 | 82.9623397550159 | -9.661043535300237 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_direction | ALL | ALL | west | 92.77168565602408 | 92.77168565602408 | 0.0 |  |  |  |  |  |  |
| coverage | FG_WIND | wind_direction | ALL | ALL | central | 79.8194703894363 | 0.0 | -79.8194703894363 |  |  |  |  |  |  |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_01 | north |  |  |  | 2.3161535809437432 | 2.3433528864825215 | 0.02719930553877825 | -0.01089076488106322 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_01 | south |  |  |  | 3.562676500832593 | 3.547665974608174 | -0.015010526224418896 | -0.017668977490177706 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_01 | east |  |  |  | 4.203004551375353 | 4.213725730224892 | 0.010721178849538937 | 0.040402855917260005 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_01 | west |  |  |  | 2.6556529612452895 | 2.6502322095411794 | -0.0054207517041100495 | -0.03298265867763117 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_01 | central |  |  |  | 3.7209340748963533 | 3.6973887847529516 | -0.023545290143401676 | 0.0025623127266212187 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_01 | macro |  |  |  | 3.2916843338586665 | 3.2904731171219437 | -0.0012112167367228643 | -0.003715446480998086 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_02 | north |  |  |  | 2.924413552769908 | 2.911678272706491 | -0.012735280063417065 | -0.023127292262183463 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_02 | south |  |  |  | 4.238180739349789 | 4.207897938843127 | -0.030282800506662433 | -0.030332520493754345 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_02 | east |  |  |  | 5.62127499823217 | 5.62194920513365 | 0.0006742069014800123 | 0.0281730417852053 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_02 | west |  |  |  | 3.350693902373314 | 3.3002850479549832 | -0.05040885441833076 | 0.028119068454813156 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_02 | central |  |  |  | 4.779955668802614 | 4.840676163302527 | 0.0607204944999129 | -0.016703517348678254 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_02 | macro |  |  |  | 4.1829037723055595 | 4.176497325588156 | -0.006406446717403647 | -0.002774243972919699 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_03 | north |  |  |  | 2.1165837248166404 | 2.1464330753794423 | 0.029849350562801913 | 0.002262922238420728 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_03 | south |  |  |  | 3.0087094106056074 | 3.010953848891788 | 0.0022444382861808165 | -0.004697521306850305 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_03 | east |  |  |  | 3.9843035324856086 | 3.999865404544053 | 0.015561872058444504 | -0.010985760556327051 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_03 | west |  |  |  | 2.3772823378995613 | 2.383532314830356 | 0.006249976930794876 | 0.03404648436440372 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_03 | central |  |  |  | 3.1578688067418557 | 3.1528354982535043 | -0.0050333084883513735 | 0.009952748925597277 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_03 | macro |  |  |  | 2.928949562509855 | 2.938724028379829 | 0.00977446586997388 | 0.0061157747330486956 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_04 | north |  |  |  | 3.121719856394662 | 3.144078038798438 | 0.022358182403776183 | -0.011092796590593146 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_04 | south |  |  |  | 3.0695007854037817 | 3.112676821152369 | 0.04317603574858753 | -0.0048171692424348045 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_04 | east |  |  |  | 3.504742251943659 | 3.5368976868965007 | 0.03215543495284168 | 0.020021345880296693 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_04 | west |  |  |  | 2.995343094622647 | 3.014051596544407 | 0.01870850192175988 | -0.021278574069341083 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_04 | central |  |  |  | 3.952624871995714 | 4.027621747167022 | 0.07499687517130837 | 0.01671694318453465 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_04 | macro |  |  |  | 3.3287861720720926 | 3.3670651781117478 | 0.03827900603965517 | -9.005016750673889e-05 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_05 | north |  |  |  | 3.4317034602165224 | 3.4680125978257923 | 0.036309137609269904 | 0.0008820884757572145 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_05 | south |  |  |  | 3.213654066015173 | 3.2489891637254646 | 0.03533509771029175 | -0.03803194363911944 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_05 | east |  |  |  | 2.9176165925131903 | 2.9761890353979887 | 0.05857244288479846 | 0.025922095775604337 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_05 | west |  |  |  | 3.386294079930694 | 3.4276281846894157 | 0.04133410475872168 | -0.03855434369157873 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_05 | central |  |  |  | 3.8819938008432033 | 3.9891413337654535 | 0.10714753292225021 | 0.02104128886152168 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_05 | macro |  |  |  | 3.3662523999037566 | 3.421992063080823 | 0.05573966317706658 | -0.005748162843562721 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_06 | north |  |  |  | 4.395910449601986 | 4.394643616455572 | -0.0012668331464134042 | -0.022006281879213496 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_06 | south |  |  |  | 3.444956159370917 | 3.474680576059553 | 0.029724416688636346 | -0.006014210648007001 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_06 | east |  |  |  | 3.122389371969082 | 3.1796900380540776 | 0.05730066608499573 | 0.058076532902541 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_06 | west |  |  |  | 3.95660351007073 | 3.950396842426724 | -0.006206667644006014 | -0.12314158633903238 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_06 | central |  |  |  | 3.85416739847925 | 3.9757127454987278 | 0.12154534701947783 | 0.009917917074980576 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 1 | validation_fold_06 | macro |  |  |  | 3.7548053778983927 | 3.795024763698931 | 0.04021938580053819 | -0.01663352577774635 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_01 | north |  |  |  | 2.613040713689945 | 2.615762498864421 | 0.0027217851744758548 | -0.013879950620510062 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_01 | south |  |  |  | 3.853206151503104 | 3.8741539771910065 | 0.020947825687902544 | 7.9315017770476e-05 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_01 | east |  |  |  | 4.680720045169195 | 4.694997677979646 | 0.014277632810451024 | -0.001413053274155196 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_01 | west |  |  |  | 2.9042497751889407 | 2.9137952393955655 | 0.009545464206624832 | -0.006054429323584909 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_01 | central |  |  |  | 4.3239862653944225 | 4.315250304230937 | -0.008735961163485406 | -0.02084522534299804 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_01 | macro |  |  |  | 3.675040590189121 | 3.682791939532315 | 0.00775134934319377 | -0.008422668708695458 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_02 | north |  |  |  | 3.2359721258834555 | 3.239628365083977 | 0.003656239200521494 | -0.027637942190523734 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_02 | south |  |  |  | 4.760761945556712 | 4.7735407376730885 | 0.012778792116376891 | -0.004294913344913276 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_02 | east |  |  |  | 6.3708696365356445 | 6.413963857403508 | 0.04309422086786352 | 0.009476212881229351 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_02 | west |  |  |  | 3.663672615422143 | 3.6430378779217047 | -0.020634737500438316 | 0.03302295472886829 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_02 | central |  |  |  | 5.660876283601478 | 5.741896851636746 | 0.08102056803526736 | -0.026669711978346555 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_02 | macro |  |  |  | 4.738430521399886 | 4.762413537943805 | 0.023983016543918545 | -0.0032206799807372732 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_03 | north |  |  |  | 2.265408690328951 | 2.2729879533803024 | 0.007579263051351148 | -0.003292517088077318 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_03 | south |  |  |  | 3.238074400027593 | 3.2442166365959024 | 0.006142236568309478 | 0.015034537182913699 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_03 | east |  |  |  | 4.387749126663914 | 4.410950959391064 | 0.023201832727149707 | 0.012589382242273572 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_03 | west |  |  |  | 2.6766968135480527 | 2.6648845696890797 | -0.011812243858972948 | 0.013881166555263391 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_03 | central |  |  |  | 3.5750147077772354 | 3.567917432829186 | -0.00709727494804957 | -0.023919072416093368 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_03 | macro |  |  |  | 3.228588747669149 | 3.232191510377107 | 0.003602762707958007 | 0.002858699295256173 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_04 | north |  |  |  | 3.457799985232177 | 3.477982215307377 | 0.02018223007520037 | -0.014095321849540099 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_04 | south |  |  |  | 3.2889204970112553 | 3.350745940649951 | 0.0618254436386958 | -0.0038049022356667628 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_04 | east |  |  |  | 3.9857185891381017 | 4.048595772186915 | 0.06287718304881329 | 0.03642750183741228 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_04 | west |  |  |  | 3.48376655931826 | 3.4923232363329992 | 0.008556677014739389 | -0.018507524993684576 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_04 | central |  |  |  | 4.636157799208606 | 4.712356069352892 | 0.07619827014428626 | 0.0009243329366048769 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_04 | macro |  |  |  | 3.77047268598168 | 3.816400646766027 | 0.04592796078434702 | 0.00018881713902541009 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_05 | north |  |  |  | 3.886856491035885 | 3.9058093686898547 | 0.01895287765396958 | 0.016418359456238818 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_05 | south |  |  |  | 3.4994901716709137 | 3.5199355677322104 | 0.020445396061296695 | -0.059517344942799255 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_05 | east |  |  |  | 3.2808037685023415 | 3.3387075271871356 | 0.05790375868479414 | 0.01840228924044851 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_05 | west |  |  |  | 4.082128698737533 | 4.096358482484464 | 0.014229783746931624 | -0.05935727137106461 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_05 | central |  |  |  | 4.776865717437532 | 4.829076173570421 | 0.05221045613288844 | -0.04123958128469951 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_05 | macro |  |  |  | 3.905228969476841 | 3.937977423932817 | 0.03274845445597574 | -0.025058709780375388 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_06 | north |  |  |  | 4.8892378493591595 | 4.917351726690928 | 0.0281138773317684 | -0.017111260581899934 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_06 | south |  |  |  | 3.9446061118885325 | 3.977075664643888 | 0.03246955275535557 | -0.011521248905747239 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_06 | east |  |  |  | 3.6069647952362343 | 3.6702620647571704 | 0.06329726952093617 | -0.015973808147289326 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_06 | west |  |  |  | 4.795320580844526 | 4.761686274740431 | -0.033634306104094236 | -0.10658153516274904 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_06 | central |  |  |  | 4.887992953591876 | 4.988773832939289 | 0.10078087934741298 | -0.012978699030699481 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 3 | validation_fold_06 | macro |  |  |  | 4.424824458184065 | 4.463029912754341 | 0.03820545457027613 | -0.03283331036567638 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_01 | north |  |  |  | 2.800865429860574 | 2.7920073312741738 | -0.00885809858640041 | -0.036726905239953034 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_01 | south |  |  |  | 4.047502111284821 | 4.035457721904472 | -0.012044389380348797 | -0.02694908248053629 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_01 | east |  |  |  | 5.014596413683008 | 5.042397671496427 | 0.0278012578134188 | -0.013200225432713708 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_01 | west |  |  |  | 3.1363725278112624 | 3.1226346889027843 | -0.013737838908478128 | -0.043850655136285166 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_01 | central |  |  |  | 4.658189986811744 | 4.719804413671847 | 0.06161442686010332 | 0.008466711529979243 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_01 | macro |  |  |  | 3.9315052938902815 | 3.9424603654499406 | 0.010955071559659135 | -0.022452031351901436 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_02 | north |  |  |  | 3.5035731392878073 | 3.495396582727079 | -0.008176556560728354 | -0.010212247680734698 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_02 | south |  |  |  | 5.133315365844303 | 5.072364536921183 | -0.06095082892311954 | -0.1178587635358177 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_02 | east |  |  |  | 7.120763876703051 | 7.102483811422631 | -0.018280065280420033 | -0.05012849149880605 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_02 | west |  |  |  | 3.8348013420899707 | 3.834585326689261 | -0.00021601540070959047 | -0.015309452789801004 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_02 | central |  |  |  | 6.365522096995954 | 6.443566503568932 | 0.07804440657297818 | 0.10917489219594856 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_02 | macro |  |  |  | 5.191595164184217 | 5.189679352265817 | -0.0019158119183995126 | -0.01686681266184209 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_03 | north |  |  |  | 2.362860145833757 | 2.359960870831101 | -0.0028992750026559655 | -0.00179777785583779 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_03 | south |  |  |  | 3.3510901504092745 | 3.343136184303849 | -0.007953966105425536 | -0.01366332813545501 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_03 | east |  |  |  | 4.682889757774494 | 4.69841802738331 | 0.015528269608815926 | 0.006774014013784857 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_03 | west |  |  |  | 2.8222621304017528 | 2.808272209211632 | -0.013989921190120658 | 0.004244381189346225 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_03 | central |  |  |  | 3.7962777769124068 | 3.7656836317645177 | -0.03059414514788905 | -0.015119456361841532 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_03 | macro |  |  |  | 3.403075992266337 | 3.395094184698882 | -0.007981807567455146 | -0.003912433430000473 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_04 | north |  |  |  | 3.6821152113102102 | 3.677131701840295 | -0.004983509469915326 | 0.001263997069111955 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_04 | south |  |  |  | 3.4885760962963106 | 3.543350182639228 | 0.05477408634291736 | 0.034919567019850994 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_04 | east |  |  |  | 4.3870606051550975 | 4.405575418693048 | 0.01851481353795048 | 0.010294182653780126 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_04 | west |  |  |  | 3.820429703041359 | 3.8213272401580105 | 0.0008975371166513035 | -0.011768499568656665 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_04 | central |  |  |  | 4.986163225880375 | 5.033923559056388 | 0.04776033317601325 | 0.014536551192954938 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_04 | macro |  |  |  | 4.072868968336671 | 4.096261620477394 | 0.023392652140723058 | 0.009849159673407826 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_05 | north |  |  |  | 4.095925501540855 | 4.127737247060846 | 0.031811745519990886 | -0.00728591923360522 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_05 | south |  |  |  | 3.802596479433554 | 3.822626225815879 | 0.02002974638232491 | -0.03201852153848739 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_05 | east |  |  |  | 3.588223013612959 | 3.6395072636780914 | 0.051284250065132486 | 0.028234485785166186 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_05 | west |  |  |  | 4.588241491715113 | 4.617772280507618 | 0.02953078879250448 | -0.016523404033095268 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_05 | central |  |  |  | 5.338511431217194 | 5.414622190484295 | 0.07611075926710065 | 0.0030401693450086142 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_05 | macro |  |  |  | 4.282699583503936 | 4.324453041509345 | 0.04175345800540953 | -0.004910637935002349 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_06 | north |  |  |  | 5.176279184774116 | 5.19102821637083 | 0.014749031596713813 | -0.0009007928548037114 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_06 | south |  |  |  | 4.292974480876216 | 4.30391664173868 | 0.010942160862463801 | -0.019414909901441568 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_06 | east |  |  |  | 3.9727252752692612 | 3.985250465737449 | 0.012525190468187564 | -0.0006464951568179167 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_06 | west |  |  |  | 5.414260895163925 | 5.414163186152776 | -9.770901114869446e-05 | -0.04165699548191526 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_06 | central |  |  |  | 5.561411540375816 | 5.644117882516649 | 0.08270634214083294 | 0.007972372461248156 | xgb_p03_deeper_regularized | False |
| metric | FG_WIND | ALL_CANDIDATE_VARIABLES | 6 | validation_fold_06 | macro |  |  |  | 4.883530275291866 | 4.907695278503277 | 0.024165003211410685 | -0.010929364186745616 | xgb_p03_deeper_regularized | False |

Central has zero usable wind values after the frozen high-uncertainty-station exclusion: True. This is an expected sensitivity outcome, not a software failure. The sensitivity weakens the aggregate gain and produces some regional/horizon losses, although the aggregate macro delta versus FG0 remains negative.

## Reproducibility

| feature_group | horizon_hours | outer_fold | selected_parameter_set_id_run_1 | selected_parameter_set_id_run_2 | prediction_row_order_equal | prediction_hash_equal | maximum_absolute_prediction_difference | maximum_absolute_metric_difference | prediction_tolerance | metric_tolerance | within_tolerance |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FG0_PM25 | 1 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 1 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 1 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 1 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 1 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 1 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 3 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 3 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 3 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 3 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 3 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 3 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 6 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 6 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 6 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 6 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 6 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG0_PM25 | 6 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 1 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 1 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 1 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 1 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 1 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 1 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 3 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 3 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 3 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 3 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 3 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 3 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 6 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 6 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 6 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 6 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 6 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_ALL_APPROVED_WEATHER | 6 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 1 | validation_fold_01 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 1 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 1 | validation_fold_03 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 1 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 1 | validation_fold_05 | xgb_p01_balanced | xgb_p01_balanced | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 1 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 3 | validation_fold_01 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 3 | validation_fold_02 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 3 | validation_fold_03 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 3 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 3 | validation_fold_05 | xgb_p01_balanced | xgb_p01_balanced | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 3 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 6 | validation_fold_01 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 6 | validation_fold_02 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 6 | validation_fold_03 | xgb_p02_shallow_regularized | xgb_p02_shallow_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 6 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 6 | validation_fold_05 | xgb_p01_balanced | xgb_p01_balanced | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_FLAGS_ONLY | 6 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 1 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 1 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 1 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 1 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 1 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 1 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 3 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 3 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 3 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 3 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 3 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 3 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 6 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 6 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 6 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 6 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 6 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_TEMP_HUMIDITY | 6 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 1 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 1 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 1 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 1 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 1 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 1 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 3 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 3 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 3 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 3 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 3 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 3 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 6 | validation_fold_01 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 6 | validation_fold_02 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 6 | validation_fold_03 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 6 | validation_fold_04 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 6 | validation_fold_05 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |
| FG_WIND | 6 | validation_fold_06 | xgb_p03_deeper_regularized | xgb_p03_deeper_regularized | True | True | 0.0 | 0.0 | 1e-12 | 1e-12 | True |

## Boundary and limitations

All results are development-fold evidence. Weather station mapping is approximate, weather availability is uneven, and `reading_update_timestamp` is not a documented guaranteed public-release time. The 2025-2026 weather route remains required before any weather-enhanced final-holdout evaluation.
