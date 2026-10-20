# Champion continuation campaign

This campaign began on 2026-10-19 after the request to keep improving the model. The frozen opponent is the shipped Express128 planning-league model, SHA-256 `06cda0d0fd8fa86a3b856e1ee8166368f2031b8738fd050a1005662aa5d3fb00`. New training starts from its actual PyTorch checkpoint; model layers were checked against the shipped JSON before starting. No new weights have been promoted at campaign initialization.

## Experiments

The control restores iteration 256, including optimizer, random state and the original league history. Its initial stopping point is iteration 512, with the original 1,024-iteration learning-rate schedule. This adds 24,576 games if completed. Its frozen simulator remains unchanged.

The challenger starts a new fine-tuning branch from the same weights. It trains against the frozen champion, older learned models, tactical players and occasional four-world planners using the champion network. Expert probability rises from 15% to 50% for 3–6-player games. Two-player team games remain standard. Half of learned-opponent selections come from permanent anchors when checkpoint opponents are available, so anchors do not become rarer as the history grows. This probability is conditional on selecting a learned opponent, not a fraction of all seats.

The challenger uses behavior temperature 0.5, entropy coefficient 0.01 and a lower learning rate, initially 0.00004. These are hypotheses about improving near-greedy browser play, not evidence of strength. Its initial budget is 256 batches of 96 games (24,576 games), with a preserved 512-iteration learning-rate schedule. Both branches save every 64 iterations. Only completed counters will be reported as training totals.

```sh
pnpm ai:build
.venv/bin/python training/verify_curriculum.py

.venv/bin/python training/train_v2.py --mode ppo --width 128 \
  --iterations 512 --stop-after 256 --batch 96 --threads 1 --seed 19000417 \
  --lr .00004 --lr-final .00001 --entropy .01 --behavior-temperature .5 \
  --gae-lambda .98 --score-mix .1 --learner-fraction .35 \
  --strategist-fraction .15 --planner-fraction .04 \
  --planner-model experiments/v3/models/express128-release.json \
  --expert-fraction .5 --anchor-fraction .5 --pool-size 8 --save-every 64 \
  --anchor experiments/v3/models/express128-release.json experiments/v2/models/express64-release.json \
  --resume training/runs/v2-planning-league/ppo-00256.pt \
  --output training/runs/v3-champion-league
```

`--restore` validates the two new curriculum settings as well as the existing training settings. Omitting the new settings preserves the old sampling sequence. Verification compared 32 full legacy games, tested extreme expert/anchor probabilities in 48 games, and compared uninterrupted versus restored training with exactly equal final weights and decision counts. New metrics report completed games by player count and variant.

## Selection and independent evaluation

The [reserved protocol](../experiments/v3/plan.json) is written before evaluation. It checks exact game-seed overlap against planned historical and current training, search-data games and the previous campaign's reserved evaluation families. The evaluator rejects changed baseline weights or game/AI/arena source.

1. A 600-game fast-policy screen (240 standard, 240 expert, 120 team) diagnoses checkpoints against a fixed mixed population. It cannot establish that Legend improved.
2. Development compares actual browser Legend policies against the frozen current Legend in every other seat: 120 standard, 120 expert and 40 team games. Select the highest equal-weight standard/expert score among candidates that meet every mode guardrail, with team results reported separately. Exact ties retain the release. Freeze the analysis and evaluation tool hashes together with the model before holdout testing.
3. Freeze one selected candidate before 840 fresh games (480 standard, 240 expert, 120 team), plus the same games for the released champion. Promotion requires a positive lower endpoint of the paired 95% bootstrap interval for the equal-weight standard/expert gain. No mode may regress by more than five percentage points, including teams. Otherwise preserve the current release.

```sh
.venv/bin/python training/campaign_v3.py --phase screen --jobs 4
.venv/bin/python training/campaign_v3.py --phase development \
  --candidate challenger-128 --model training/runs/v3-champion-league/ppo-00128.json --jobs 4
```

Each run saves exact settings, model/source hashes and complete per-game outcomes. Evaluation uses the same `difficultyChoice` function as the web worker, with unchanged search budgets. Training volume, self-play reward and selected development wins are not human-strength evidence.

## Early development observations

These are intermediate, selected-on comparisons; no candidate has passed the independent release gate.

| Checkpoint                    | Additional training games | Fast standard/expert average | Paired gain vs release, 95% interval |
| ----------------------------- | ------------------------: | ---------------------------: | -----------------------------------: |
| Released champion             |                         — |                       25.94% |                                    — |
| Control, iteration 320        |                     6,144 |                       25.94% |             0.00 pp (−4.17 to +4.06) |
| Control, iteration 384        |                    12,288 |                       26.04% |            +0.10 pp (−4.48 to +4.69) |
| Control, iteration 448        |                    18,432 |                       28.02% |            +2.08 pp (−2.08 to +6.25) |
| Champion league, iteration 64 |                     6,144 |                       27.71% |            +1.77 pp (−2.29 to +5.73) |

The first control checkpoint's full Legend standard suite scored 18.33% versus the reference's 21.67%, despite matching it in the fast-policy screen. Expert and team results for that checkpoint were still pending when this observation was recorded. This is why the fast screen is only diagnostic. The early champion-league checkpoint and the later control checkpoint were added to full Legend comparisons rather than assuming the newest weights would be strongest. The [screen analysis](../experiments/v3/screen-analysis.json) contains complete mode and player-count breakdowns.

At its first checkpoint, the new curriculum completed 6,144 games: 1,234 two-player games and 4,910 games at 3–6 players, of which 2,464 used expert rules. This verifies the intended approximately equal standard/expert coverage outside the team variant. The branch changes several training settings together; these comparisons do not isolate the causal effect of each individual setting.

A runtime-only pilot compared default Node memory settings with `--max-semi-space-size=64` on four identical expert games covering 3–6 players. Both produced exactly the same game records and source/model hashes. Recorded game times were 156.6 and 200.1 seconds respectively. No speedup was demonstrated, so the runtime settings remain unchanged. This sequential pilot ran alongside other training and tournaments and is not an isolated hardware benchmark. [Runtime evidence](../experiments/v3/runtime-probe.json).

## Stronger planning-opponent experiment

The control finished its initial 24,576 additional games with a fast standard/expert average of 25.94%, matching the release. Its intermediate iteration-448 checkpoint scored higher, so the final checkpoint is not automatically preferred. The champion-league iteration-128 screen also matched that branch's earlier standard/expert average. These observations motivated a separate stronger-opposition experiment rather than extending the ordinary control automatically.

The new branch starts from the same released weights. Conditional planning-opponent probability rises from 0.04 to 0.25, learner-seat probability falls from 0.35 to 0.25, and learner behavior temperature is 0.3. It keeps 50% expert coverage for 3–6-player games and permanent champion anchors. The initial budget is 128 batches of 96 games, with a preserved 256-iteration learning-rate schedule. [Parameters, parent hashes and prospective seed audit](../experiments/v3/planning-opponent-extension.json).

`--simulators 4` distributes games across separate Node processes, while one PyTorch policy samples all learner actions and performs the on-policy update. Results merge in worker order, preserving deterministic learning rather than depending on task completion timing. Every batch retains its prescribed set of game seeds. Multiple workers use separate opponent RNG streams, so worker count is part of the checkpoint configuration and cannot change during an exact restore. The single-worker default preserves legacy trajectories exactly.

Verification compared 20 legacy games, 20 deterministic multi-process games with uneven partitions, unique episode IDs and complete seed coverage. A separate two-simulator training check produced exactly identical final weights and counters when interrupted and restored. [Verification evidence](../experiments/v3/simulator-pool-verification.json). This new experiment does not change the independent holdout seeds, browser search budgets or promotion criteria.

The four-iteration stronger-opponent smoke stage completed 384 games and passed Python/JavaScript export parity (maximum absolute error 0.00000505). It was restored with the same optimizer, RNG state and simulator count to continue through iteration 128; these 384 games are part of the 12,288-game budget, not additional to it. Fast screens are reserved at iterations 32, 64, 96 and 128; full Legend development comparisons at 64 and 128 wait for the earlier tournaments and this training run to finish. `training/queue_hard_v3.py` executes this finite queue.

The first champion-league checkpoint completed its full 280-game Legend development comparison: 22.50% standard, 24.17% expert and 60.00% team winning credit, versus 21.67%, 27.50% and 47.50% for the reference. Its equal-weight standard/expert average is 23.33%, below the reference's 24.58%, so it is not the development leader despite its better team result and fast-policy screen. Later checkpoints remain under evaluation. [Development analysis](../experiments/v3/development-analysis.json).

At champion-league iteration 192 (18,432 additional games), the fast screen scored 27.92% standard, 24.58% expert and 57.50% team. Its primary average of 26.25% is only 0.31 percentage points above the release, with a paired 95% interval of −3.96 to +4.69 points. This is weaker screening evidence than iterations 64 and 128; it does not justify expanding the full Legend queue. The planned iteration-256 comparison remains scheduled.

Control iteration 320 also completed all 280 full Legend development games: 18.33% standard, 25.00% expert and 37.50% team. Its primary average is 21.67% against the reference's 24.58%. The team result is 10 percentage points below the reference, failing the five-point mode guardrail, so this checkpoint is excluded from selection. Its completed tournament released the two workers reserved for control iteration 448.

The stronger-opponent branch reached iteration 32 with 3,072 completed games and 218,675 learner decisions. Planning opponents appeared in 1,382 games (44.99%). Its first fast screen scored 23.75% standard, 27.08% expert and 47.50% team. The primary average of 25.42% is 0.52 percentage points below the release, with a paired 95% interval of −4.58 to +3.44 points. This early result provides no demonstrated gain; training continues to the prospectively planned milestones, with full Legend checks reserved at iterations 64 and 128.

The original two branches have now completed their planned initial budgets. The control added 24,576 games and 1,648,687 decisions; the champion league added 24,576 games and 2,081,226 decisions. Their final Python/JavaScript export checks passed with maximum absolute errors of 0.00000378 and 0.00000405, respectively. Exact configurations, source provenance, parity results and completed metrics are archived under [training evidence](../experiments/v3/training/). Control metrics retain their original cumulative counters; subtract the restored parent's 24,576 games and 1,647,150 decisions when counting this campaign. The stronger-opponent branch remains in progress and is not included in those two-branch totals.

The final champion-league checkpoint has the strongest fast screen so far: 27.92% standard, 32.50% expert and 61.67% team. Its primary average is 30.21% versus 25.94% for the release, a paired gain of 4.27 percentage points with a 95% interval from 0.00 to +8.54 points. This is selected-on screening evidence and the interval still touches zero; the already-planned full Legend development comparison is required before candidate selection.

Control iteration 384 completed its full Legend comparison with 21.67% standard, 25.83% expert and 47.50% team. Its primary average of 23.75% is below the release's 24.58%, so it does not become the development leader. The queue has advanced to champion-league iteration 128.

Champion-league iteration 128 completed its full Legend comparison at 19.17% standard, 25.00% expert and 52.50% team. Its primary average is 22.08% versus 24.58% for the release, a paired difference of −2.50 percentage points with a 95% interval from −9.17 to +4.17 points. It does not replace the development leader.

The stronger-opponent iteration-64 checkpoint completed 6,144 training games and 439,951 learner decisions, including 2,771 games with planning opponents. Its fast screen scored 23.54% standard, 24.38% expert and 57.08% team. The primary average of 23.96% is 1.98 percentage points below the release, with a paired 95% interval from −6.15 to +2.19 points. This screen shows no overall gain; the prospective full Legend comparisons at 64 and 128 and the initial iteration-128 training stop remain unchanged.

## Sampling diagnostic

Two completed training batches were replayed from their preceding checkpoints without performing optimizer updates. Both matched the recorded decision counts, game counts, setup coverage and learner winning share, and all parameters remained unchanged. The 192 replayed games reuse existing training seeds and are excluded from additional-training totals. The diagnostic also checks that those seeds do not intersect the current reserved evaluation suites.

| Replayed batch                 | Team games | Team decisions | Expert games | Expert decisions |
| ------------------------------ | ---------: | -------------: | -----------: | ---------------: |
| Stronger-opponent iteration 65 |      15.6% |           9.9% |        46.9% |            61.6% |
| Champion-league iteration 129  |      13.5% |          10.5% |        38.5% |            57.6% |

In the second replay, 2,276 of 4,477 expert decisions were card-retention choices. Equal game proportions therefore do not imply equal proportions of optimization examples. These two batches do not establish the cause of a strength difference, and they do not support simple team oversampling as an explanation. No training settings were changed in response. The diagnostic records are in [diagnostics](../experiments/v3/diagnostics/); `training/diagnose_training_batch.py` replays setup-reporting curriculum checkpoints using their saved trainer, simulator, opponent pool and Torch RNG state. The final archive also retains the stronger run's initial smoke configuration and export check so its two-stage history remains explicit.

The final control checkpoint (iteration 512) completed its full Legend comparison at 20.83% standard, 20.42% expert and 48.75% team. Its primary average is 20.63% versus 24.58% for the release, a paired difference of −3.96 percentage points with a 95% interval from −10.63 to +2.71 points. The 7.08-point expert regression fails the mode guardrail and excludes this checkpoint from promotion.

The final champion-league checkpoint (iteration 256) completed the standard Legend suite at 24.17%, compared with 21.67% for the release. Expert and team results remain pending at this observation; this partial result does not establish an overall improvement.

Control iteration 448 completed all Legend development modes: 25.83% standard, 23.33% expert and 65.00% team. Its primary average is exactly the release's 24.58%, so the predefined tie preference retains the release despite the better team point estimate. This is selected-on development evidence, not an independent strength claim.

The stronger-opponent iteration-96 checkpoint completed 9,216 training games and 662,657 learner decisions. Its fast screen scored 22.08% standard, 28.54% expert and 54.17% team. The primary average is 25.31% versus 25.94% for the release, a paired difference of −0.63 percentage points with a 95% interval from −5.00 to +3.65 points. It does not justify adding a further full Legend checkpoint beyond the planned iterations 64 and 128.

The final champion-league checkpoint completed all 280 Legend development games: 24.17% standard, 30.42% expert and 47.50% team. Its equal-weight standard/expert average is 27.29% versus 24.58% for the reference, a paired gain of 2.71 percentage points with a 95% interval from −3.96 to +9.58 points. It leads the completed development comparisons and meets the mode guardrails. The interval still includes zero, and this checkpoint was selected using development results, so this is not a confirmed improvement. The two prospectively planned stronger-opponent comparisons must finish before freezing one candidate for independent evaluation.

## Final champion-league continuation

The iteration-256 checkpoint improved both standard and expert development point estimates and led the completed comparisons. This new evidence justifies one finite continuation of that branch from iteration 256 to its originally reserved maximum of 512, adding 24,576 training games. The optimizer, random state, opponent pool, single simulator and original learning-rate schedule are restored exactly. The original configuration and parity check are preserved alongside the continuation. No further training extension is planned in this campaign.

[The prospective continuation record](../experiments/v3/champion-continuation.json) records the decision evidence and verifies that all new training seeds remain disjoint from the reserved evaluation games. Checkpoints 384 and 512 each receive the existing fast screen and full Legend development comparison after the harder-opponent queue finishes. The selected checkpoint must still pass the unchanged independent holdout gate. The iteration-256 browser export also passed 200 synthetic and legal-observation probes, with maximum absolute error 0.00000832.

The stronger-opponent branch finished its planned 128 iterations: 12,288 new games, 881,324 learner decisions and 5,455 games with planning opponents (44.39%). Its final Python/JavaScript export check passed with maximum absolute error 0.00000334. Final metrics, configuration, source provenance and both the initial smoke and final export checks are archived under [the harder-opponent training evidence](../experiments/v3/training/v3-hard-league/). Its final fast screen averaged 27.92% standard/expert winning credit versus 25.94% for the reference, a paired gain of 1.98 percentage points with a 95% interval from −2.29 to +6.15 points; team winning credit was 57.50%. This remains inconclusive screening evidence. Full Legend comparisons at iterations 64 and 128 are now running; the training branch stops at 128.

The stronger-opponent iteration-64 checkpoint completed all 280 full Legend development games: 18.33% standard, 23.33% expert and 45.00% team, compared with 21.67%, 27.50% and 47.50% for the reference. Its primary average is 20.83% versus 24.58%, a paired difference of −3.75 percentage points with a 95% interval from −10.42 to +2.92 points. It falls behind in all three mode point estimates and does not replace the development leader. The queue advances to the final stronger-opponent checkpoint at iteration 128.

The final stronger-opponent checkpoint at iteration 128 completed all 280 full Legend development games: 20.83% standard, 23.33% expert and 72.50% team. Its primary average is 22.08% versus 24.58% for the reference, a paired difference of −2.50 percentage points with a 95% interval from −9.17 to +4.58 points. Team winning credit improved by 25.00 points (paired interval +7.50 to +42.50), but this selected-on result does not compensate for the lower primary score under the prospectively defined selection rule. No mode-specific replacement is selected from these development outcomes. The harder-opponent queue completed successfully; champion iteration 256 remains the overall development leader.

Champion-league iteration 384 completed 36,864 training games and 3,125,051 learner decisions. Its 600-game fast screen scored 27.50% standard, 34.17% expert and 56.67% team. The primary average is 30.83% versus 25.94% for the reference, a paired gain of 4.90 percentage points with a 95% interval from +0.63 to +9.17 points. This is the strongest fast screen so far, but remains selected-on evidence from the Bandit policy against a mixed opponent population. It cannot establish improved browser Legend strength; the reserved full Legend comparison is now running, and the final independent holdout remains untouched. Training continues to the recorded final stop at iteration 512.

Champion iteration 384 passed the 200-probe Python/JavaScript export check: 100 synthetic inputs and 100 legal game observations covering two through six players and choice, cover, execution, retention and planning phases. Maximum absolute prediction error was 0.00000897, below the 0.0001 tolerance. This verifies the browser export, not playing strength. [Export evidence](../experiments/v3/champion-384-export-parity.json).

Champion iteration 384 completed all 280 full Legend development games: 23.75% standard, 25.83% expert and 50.00% team. Its primary average is 24.79% versus 24.58% for the reference, a paired gain of 0.21 percentage points with a 95% interval from −6.67 to +7.29 points. The stronger Bandit screen did not carry over to a clear full Legend gain. Iteration 256 remains the development leader; the queue now waits for the final reserved checkpoint at iteration 512. Neither the positive screen interval nor the later training date overrides the predefined full Legend selection rule.

## Intermediate checkpoint check during the final training segment

After the iteration-384 Legend comparison finished, the evaluation workers were idle while training continued toward the unchanged iteration-512 stop. Before inspecting iteration 448 results, [one additional checkpoint check](../experiments/v3/intermediate-checkpoint-check.json) was recorded: run its existing 600-game fast screen, then add a full Legend comparison only if its primary screen score exceeds the strongest already-evaluated checkpoint (iteration 384, 30.83%) and all screen mode guardrails pass. This is adaptive development selection; it does not use or alter the independent holdout. No other intermediate checkpoints or additional training are added.

The iteration-448 intermediate screen passed its recorded condition: 26.67% standard, 37.50% expert and 55.00% team, with a primary average of 32.08% versus 25.94% for the release. Its paired gain is 6.15 percentage points with a 95% interval from +1.46 to +10.73 points. The primary score exceeds iteration 384 and every screen mode guardrail passes, so its existing 280-game full Legend development comparison is added before selection. [Recorded decision](../experiments/v3/intermediate-checkpoint-decision.json). This remains selected-on screening evidence; the final training stop and independent holdout are unchanged.

Champion iteration 448 completed all 280 full Legend development games: 23.75% standard, 34.17% expert and 50.00% team. Its primary average is 28.96% versus 24.58% for the reference, a paired gain of 4.38 percentage points with a 95% interval from −2.92 to +11.67 points. All mode guardrails pass, making it the new development leader. The uncertainty interval still includes zero, and the checkpoint was selected adaptively, so an independent improvement is not established. The final iteration-512 comparison must finish before freezing one candidate.

Iteration 448 also passed the 200-probe Python/JavaScript export check across synthetic inputs and legal observations for all two-through-six player counts and choice, cover, execution, retention and planning phases. Maximum absolute prediction error was 0.00001020, below the 0.0001 tolerance. [Export evidence](../experiments/v3/champion-448-export-parity.json).

## Completed training totals

All three branches have reached their recorded final stops and passed their final Python/JavaScript export checks. The [completed training archive](../experiments/v3/training-summary.json) records **86,016 additional games and 6,684,921 learner decisions**. These computation totals exclude the restored control parent, evaluation games, verification runs and the 192 diagnostic replays. The initial harder-opponent smoke games are included once.

| Branch | Additional games | Additional learner decisions | Final iteration |
| --- | ---: | ---: | ---: |
| Continued control | 24,576 | 1,648,687 | 512 |
| Champion league, including continuation | 49,152 | 4,154,910 | 512 |
| Harder planning-opponent league | 12,288 | 881,324 | 128 |

Configurations, complete fresh metrics, source provenance and parity checks are archived for every branch. The champion league also preserves its iteration-256 stage configuration and parity result, and the harder league preserves its initial smoke-stage evidence. All frozen trainer and simulator hashes were checked against their source files. The final champion-league parity error was 0.00000376. Training is complete; candidate selection and independent evaluation remain pending.

The final champion-league checkpoint at iteration 512 completed its fast screen: 25.42% standard, 35.00% expert and 53.33% team. Its primary average is 30.21% versus 25.94% for the release, a paired gain of 4.27 percentage points with a 95% interval from −0.31 to +8.75 points. This is below iteration 448's screen, and the interval includes zero. Its prospectively reserved full Legend comparison is running; the most recently trained checkpoint is not automatically selected.

The final iteration-512 checkpoint completed its full Legend comparison: 22.92% standard, 21.67% expert and 47.50% team. Its primary average is 22.29% versus 24.58% for the release, a paired difference of −2.29 percentage points with a 95% interval from −9.17 to +4.58 points. The 5.83-point expert regression fails the mode guardrail, so this checkpoint is excluded from selection. All 13 reference/candidate development comparisons are complete. Iteration 448 has the highest eligible primary score.

## Candidate frozen for independent evaluation

After all planned comparisons completed, the selection rule chose **champion iteration 448**. Its exact browser weights are preserved as [selected.json](../experiments/v3/models/selected.json), SHA-256 `206bc3a2822355e24ab2ed9546bf5101a96543334361dc356b4329d05e91f114`. The [selection record](../experiments/v3/selection.json) freezes the model, engine/AI source and evaluation/analysis tool hashes, and records all 13 considered reference/candidate configurations. The selected checkpoint adds **43,008 games and 3,641,556 learner decisions** to the released parent; the entire campaign's 86,016 games include other checkpoints and branches.

This freeze precedes any holdout execution. One 840-game candidate tournament and the same 840 setups for the released reference will use the unchanged Legend implementation, reserved seeds and promotion rule. Four workers per tournament allow the two independent runs to share the available eight-worker evaluation budget; global seeds and seat assignments are unchanged. No weights or search budgets will be tuned to those results. The published model remains the original release until the independent gate passes.

![Completed development comparisons, showing paired confidence intervals and the selected checkpoint](../experiments/v3/development-comparison.png)

[Vector version](../experiments/v3/development-comparison.svg). The figure is generated solely from the frozen development analysis and selection record; it does not read holdout results. Reproduce it with `MPLCONFIGDIR=/tmp/colt-express-v3-mpl .venv/bin/python training/plot_development_v3.py`. [Figure provenance](../experiments/v3/development-plot-provenance.json) records its exact inputs and generator hash.
