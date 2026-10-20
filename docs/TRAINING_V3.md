# Champion continuation campaign

Training is complete: **86,016 additional games and 6,684,921 learner decisions** across three experiments. Champion-league iteration 448 was selected after all development comparisons and frozen before independent evaluation. The independent holdout did not demonstrate improvement: primary winning credit was 25.47% versus 26.09% for the release, a paired difference of −0.63 percentage points (95% interval −5.00 to +3.80). **The existing model is retained.**

This campaign began on 2026-10-19. The parent is the released Express128 planning-league model, preserved at [express128-release.json](../experiments/v3/models/express128-release.json), SHA-256 `06cda0d0fd8fa86a3b856e1ee8166368f2031b8738fd050a1005662aa5d3fb00`. Its PyTorch layers were checked against the browser JSON before training. These experiments measure performance against engine opponents; they do not establish human or superhuman strength.

## Training and accounting

| Branch                                  | Additional games | Additional learner decisions | Final iteration |
| --------------------------------------- | ---------------: | ---------------------------: | --------------: |
| Continued control                       |           24,576 |                    1,648,687 |             512 |
| Champion league, including continuation |           49,152 |                    4,154,910 |             512 |
| Harder planning-opponent league         |           12,288 |                      881,324 |             128 |
| **Total**                               |       **86,016** |                **6,684,921** |               — |

The [training summary](../experiments/v3/training-summary.json) and [archived configurations, metrics and provenance](../experiments/v3/training/) record the completed work. Control counters include its restored parent's 24,576 games and 1,647,150 decisions; these are subtracted once from the campaign totals. The harder branch's initial 384 smoke-stage games are included once. Evaluation, verification and 192 diagnostic replays are excluded.

The selected checkpoint's additional lineage is **43,008 games and 3,641,556 decisions**. The campaign total includes other branches and subsequent checkpoints; it is not the selected model's training history.

- **Control:** restored iteration 256 with optimizer, RNG and original opponent history, then continued to 512 under its original 1,024-iteration learning-rate schedule.
- **Champion league:** started from the same released weights, increased expert-rule coverage from 15% to 50% among 3–6-player games, and reserved half of learned-opponent selections for permanent champion anchors. It mixed learned, tactical and occasional four-world planning opponents. Behavior temperature was 0.5, entropy coefficient 0.01 and initial learning rate 0.00004. The initial 256-iteration stop was later extended to its reserved 512 maximum after iteration 256 led development. Optimizer, RNG, opponent pool and the original schedule were restored exactly.
- **Harder planning-opponent league:** increased conditional planning-opponent probability from 0.04 to 0.25, reduced learner-seat probability from 0.35 to 0.25 and behavior temperature to 0.3. It retained 50% expert coverage and permanent anchors, and stopped at 128 iterations. Four simulators shared one PyTorch learner. Planning opponents appeared in 5,455 of 12,288 games (44.39%).

Two-player games use the standard team variant. These branches change several settings together, so their results do not isolate individual settings' causal effects. The prospective [initial plan](../experiments/v3/plan.json), [harder-opponent extension](../experiments/v3/planning-opponent-extension.json) and [champion continuation](../experiments/v3/champion-continuation.json) preserve the decisions and seed audits.

## Evaluation protocol

The evaluator uses the same `difficultyChoice` function as the browser worker. Legend's search budgets, engine and AI sources remain unchanged. Reserved game seeds are disjoint from the audited training and earlier evaluation families. Reports preserve exact settings, source/model hashes and every game's outcome.

| Stage                                 | Standard games | Expert games | Team games | Purpose                                                           |
| ------------------------------------- | -------------: | -----------: | ---------: | ----------------------------------------------------------------- |
| Fast screen, per configuration        |            240 |          240 |        120 | Diagnose Bandit policy against a fixed mixed population           |
| Legend development, per configuration |            120 |          120 |         40 | Select one candidate against released Legend in every other seat  |
| Independent holdout, per model        |            480 |          240 |        120 | Compare the frozen candidate and release on matching fresh setups |

Standard and expert suites cover 3–6 players, with matching seeds, seats and opponents. Team results are separate. Winning credit shares a win among tied winners. The primary score weights standard and expert equally. Paired confidence intervals use 20,000 bootstrap resamples within player-count and variant strata.

Development chooses the highest primary score among candidates whose mode point estimates are no more than five percentage points below the reference. Exact ties retain the release. Promotion then requires both:

1. The independent primary gain's paired 95% interval has a lower endpoint greater than zero.
2. No independent mode point estimate regresses by more than five percentage points, including teams.

Failure retains the existing release. Fast screens and development results cannot substitute for this independent gate. No candidate, weights, search budgets or thresholds will be retuned to holdout outcomes.

## Completed development results

All 13 reference/candidate comparisons completed before selection. The table gives winning credit; gain and confidence intervals are in percentage points. These results were used for selection and are **not independent evidence of improvement**.

| Configuration | Standard | Expert |   Team | Primary | Paired primary gain [95% CI], pp | Mode guards |
| ------------- | -------: | -----: | -----: | ------: | -------------------------------: | ----------- |
| champion-448  |   23.75% | 34.17% | 50.00% |  28.96% |            +4.38 [-2.92, +11.67] | Pass        |
| champion-256  |   24.17% | 30.42% | 47.50% |  27.29% |             +2.71 [-3.96, +9.58] | Pass        |
| champion-384  |   23.75% | 25.83% | 50.00% |  24.79% |             +0.21 [-6.67, +7.29] | Pass        |
| control-448   |   25.83% | 23.33% | 65.00% |  24.58% |             +0.00 [-6.67, +6.67] | Pass        |
| release       |   21.67% | 27.50% | 47.50% |  24.58% |                        Reference | Pass        |
| control-384   |   21.67% | 25.83% | 47.50% |  23.75% |             -0.83 [-7.50, +5.83] | Pass        |
| champion-64   |   22.50% | 24.17% | 60.00% |  23.33% |             -1.25 [-7.92, +5.42] | Pass        |
| champion-512  |   22.92% | 21.67% | 47.50% |  22.29% |             -2.29 [-9.17, +4.58] | Fail        |
| champion-128  |   19.17% | 25.00% | 52.50% |  22.08% |             -2.50 [-9.17, +4.17] | Pass        |
| hard-128      |   20.83% | 23.33% | 72.50% |  22.08% |             -2.50 [-9.17, +4.58] | Pass        |
| control-320   |   18.33% | 25.00% | 37.50% |  21.67% |             -2.92 [-9.58, +3.75] | Fail        |
| hard-64       |   18.33% | 23.33% | 45.00% |  20.83% |            -3.75 [-10.42, +2.92] | Pass        |
| control-512   |   20.83% | 20.42% | 48.75% |  20.62% |            -3.96 [-10.62, +2.71] | Fail        |

Champion iteration 448 led eligible candidates at 28.96% primary winning credit against the release's 24.58%, a gain of 4.38 points with interval −2.92 to +11.67. Its interval includes zero. The newest checkpoint, iteration 512, regressed in expert mode and was excluded. Control iteration 448 tied the release on the primary score. The harder branch's large team gain did not compensate for its lower primary score under the recorded rule.

Iteration 448 was an adaptive development check: after iteration 384 finished, a [prospective record](../experiments/v3/intermediate-checkpoint-check.json) allowed a full comparison only if its fast screen surpassed iteration 384 and passed all screen mode guards. It did; the [decision record](../experiments/v3/intermediate-checkpoint-decision.json) preserves that result. This did not alter holdout seeds, the release rule or the final training stop. All 16 fast-screen configurations and their player-count breakdowns are in the [screen analysis](../experiments/v3/screen-analysis.json); full Legend records are in the [development analysis](../experiments/v3/development-analysis.json).

![Completed development comparisons, paired confidence intervals and selected checkpoint](../experiments/v3/development-comparison.png)

[Vector figure](../experiments/v3/development-comparison.svg) · [Figure provenance](../experiments/v3/development-plot-provenance.json). The generator reads only frozen development and selection records:

```sh
MPLCONFIGDIR=/tmp/colt-express-v3-mpl .venv/bin/python training/plot_development_v3.py
```

## Frozen candidate and independent holdout

Commit `93f6557e45793310411d8308c64ed07d2a727112` froze **champion iteration 448 before any holdout execution**. Exact browser weights are preserved at [selected.json](../experiments/v3/models/selected.json), SHA-256 `206bc3a2822355e24ab2ed9546bf5101a96543334361dc356b4329d05e91f114`.

The [selection record](../experiments/v3/selection.json) includes all 13 considered configurations, the original checkpoint path, baseline, engine/AI/arena source hash and hashes of the campaign, parallel evaluator and analysis tools. Four workers per model run the candidate and reference independently, totaling 1,680 games; parallelism preserves the global game seeds and seat assignments. Both runs completed successfully before analysis: 480 standard, 240 expert and 120 team games per model. All frozen input hashes, report counts and paired setup identities passed verification.

To reproduce the fixed evaluation, use a separate checkout so generated reports and timing metadata do not overwrite the archived evidence. Install the project's JavaScript and Python dependencies as described in [training documentation](TRAINING.md), then run:

```sh
pnpm ai:build
.venv/bin/python training/campaign_v3.py --phase holdout \
  --candidate champion-448 --model experiments/v3/models/selected.json --jobs 4
.venv/bin/python training/campaign_v3.py --phase holdout \
  --candidate release --jobs 4
.venv/bin/python training/analyze_v3.py --phase holdout
```

The two evaluation commands may run concurrently or sequentially. Training checkpoints and optimizer state remain local under ignored `training/runs/`; the committed browser weights support independent gameplay evaluation without those checkpoints. The completed [release decision](../experiments/v3/release-decision.json) records retention and hashes every holdout report, configuration and analysis input.

## Independent result and release decision

| Suite            | Games per model | Candidate winning credit | Release winning credit | Paired gain [95% CI], pp |
| ---------------- | --------------: | -----------------------: | ---------------------: | -----------------------: |
| Standard         |             480 |                   25.52% |                 23.65% |     +1.88 [-3.02, +6.88] |
| Expert           |             240 |                   25.42% |                 28.54% |    -3.12 [-10.42, +4.17] |
| Two-player teams |             120 |                   54.17% |                 57.50% |    -3.33 [-15.00, +8.33] |

The equal-weight standard/expert primary score is **25.47% for the candidate versus 26.09% for the release**, a paired difference of **−0.63 percentage points**, with a **95% interval of −5.00 to +3.80 points**. All three mode point estimates meet the five-point regression guard, but the independent primary interval does not have a positive lower endpoint. The fixed promotion rule therefore fails, and `public/models/champion.json` retains its original SHA-256 shown above. The experimental checkpoint is not used for any difficulty or game mode.

The development expert gain did not reproduce on fresh games. Standard-mode point estimates improved, while expert and team point estimates declined; none of the mode intervals excludes zero. These results support no claim of a stronger replacement, nor do they prove a meaningful regression. No alternate checkpoint was selected and no new holdout seeds or thresholds were introduced after seeing this result. [Full holdout analysis, including player-count breakdowns](../experiments/v3/holdout-analysis.json) and [all per-game records](../experiments/v3/holdout/) preserve the evidence.

This continuation improved the experiment infrastructure: configurable expert/anchor coverage, deterministic parallel training simulators, exact restore checks and a frozen paired release gate. More PPO training under these tested settings did not establish better browser Legend play. Further research would need a new hypothesis and fresh independent evaluation; the current campaign is complete.

## Verification and diagnostics

All final branch exports passed Python/JavaScript parity. The **selected** export passed 200 probes: 100 synthetic inputs and 100 legal observations covering 2–6 players and planning, execution, choice, cover and card-retention phases. Maximum absolute prediction error was **0.00001020**, below the 0.0001 tolerance. [Selected export evidence](../experiments/v3/champion-448-export-parity.json). Numerical agreement verifies export correctness, not playing strength.

[Curriculum verification](../experiments/v3/curriculum-verification.json) checked 32 legacy games, 48 games at extreme expert/anchor probabilities, and exact interrupted-versus-continuous training restoration. [Parallel simulator verification](../experiments/v3/simulator-pool-verification.json) checked 20 legacy games, 20 deterministic multi-worker games with uneven partitions and unique seeds, and identical restored weights and counters. Worker count is part of a restorable training configuration because workers have separate opponent RNG streams; batch results merge in deterministic worker order.

Two batches replayed without optimization matched their recorded games, decisions, setup coverage and learner winning share; parameters remained unchanged. Team games provided about 10% of decisions in those batches, while expert games provided 58–62%, partly due to retention choices. These 192 reused games are excluded from training totals and do not establish a causal explanation of performance. [Diagnostic evidence](../experiments/v3/diagnostics/).

A four-game Node memory-settings pilot produced identical records but no demonstrated speedup, so runtime settings were retained. It ran alongside other computation and is not an isolated hardware benchmark. [Runtime evidence](../experiments/v3/runtime-probe.json).
