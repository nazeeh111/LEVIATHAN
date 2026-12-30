# What other methods can tell us

LEVIATHAN separates three questions. How likely is a large wave in this sea state? Which individual waves can we predict from these instruments? Can we choose an acceptable action without predicting the exact outcome? The measurements, targets and evidence for the three questions are different.

## Risk from spectra and buoy records

[Free Ocean Wave Data](https://journals.ametsoc.org/view/journals/atot/38/7/JTECH-D-20-0185.1.xml) links individual wave events to estimated sea-state properties. [Häfner and colleagues](https://www.nature.com/articles/s41598-021-89359-1) studied conditional probabilities in those records. Their later [machine-guided model](https://doi.org/10.1073/pnas.2306275120) distills a learned risk relationship into an equation with physical inputs. [Cicon and colleagues](https://journals.ametsoc.org/view/journals/phoc/54/10/JPO-D-24-0013.1.xml) evaluate empirical risk forecasts against alternatives including bandwidth-based predictors. This is a serious comparison class for probabilistic work.

The [window study](forecast-trials.md) has past maximum and significant heights and two periods, with no full directional spectra. It cannot implement those predictors faithfully. Its strongest matched comparisons include nonlinear tree ensembles and explicit empirical controls. Comparing their scores to the numbers in a paper with different inputs and targets would not establish superiority.

[Breunung and Balachandran](https://www.nature.com/articles/s41598-024-66315-3) study prediction from buoy time series at minute-scale leads. A test of practical warning requires the eligible stream of negative cases, unambiguous timestamps and the alert burden over time. LEVIATHAN’s [displacement replays](field-instruments.md) test much shorter leads. The three selected crests are examples for inspection, without a claim of reproducing that minute-ahead result.

A 2026 [Ocean Science study](https://os.copernicus.org/articles/22/367/2026/) compares observations and phase-averaged products and proposes a time-varying crest–trough correlation signature. This raises a testable question. Does the proposed trajectory occur more often before extremes than at matched non-event times, using only spectral windows that close before the issue? Conditional plots centered on known events cannot by themselves establish that answer.

## Predicting individual waves

[Predictable-zone theory](https://www.sciencedirect.com/science/article/pii/S0165212517301518) relates the useful region of a forecast to dispersion and the geometry of observation. [Sparse wave reconstruction](https://www.sciencedirect.com/science/article/pii/S0029801821003061) asks what can be recovered from limited measurements. A complementary route uses localized wave groups to study [nonlinear focusing](https://arxiv.org/abs/1411.4175) and [rare-event precursors](https://arxiv.org/abs/1501.05001). A phase-resolving model can use information that a few summaries have discarded.

The [phase-twin construction](phase-twins.md) gives an explicit non-uniqueness example with matched directional amplitudes. It shows what a specified elevation geometry cannot guarantee. It does not imply that adding radar, velocities or transverse displacement is useless. The [third-order experiment](catalogue.md) uses a truncated free-surface calculation related to [high-order spectral methods](https://doi.org/10.1017/S002211208700288X). Independent solvers, a wavemaker transfer function, currents, breaking and observation operators would all change the challenge.

## Equations and interventions

[Weak formulations for equation discovery](https://arxiv.org/abs/2007.02848) offer a way to fit structured differential laws while reducing some derivative sensitivity. The [mechanism experiments](mechanisms.md) instead emphasize forcing two plausible laws to disagree in a controlled measurement. The [response reconstruction](response.md) derives intervals under specified fault assumptions. Unknown initial phase supplies an adversarial test of those assumptions. The recovered laws are laws of controlled examples. They have not been inferred from the ocean records.

Impossibility under bounded perturbation connects to work on [adversarial risk](https://proceedings.mlr.press/v119/pydi20a.html) and [multiclass lower bounds](https://arxiv.org/abs/2401.09191). The [instrument designer](planner.md) allows multiple acceptable actions per state, costs, measurement deadlines and known outages. It uses minimal incompatible groups. Its [refinement](refinement-decision-plan.md) follows the broader principle of [counterexample-guided abstraction refinement](https://www.cs.cmu.edu/~emc/papers/Papers%20In%20Refereed%20Journals/Counterexample-guided%20abstraction%20refinement.pdf). Neither graph separation nor refinement by counterexample is claimed as a newly discovered mathematical principle.

The contributions to check here are the particular constructions, numerical enclosures, counterexamples and reproducible combination of those techniques. Priority over all prior literature is unestablished. A shared information constraint in an oscillator and a wave tank is evidence for a common decision problem. It is insufficient evidence for a universal law of catastrophe formation.

## The next discriminating tests

1. Freeze a stream of high-rate heave with simultaneous directional spectra from previously unused stations. Record both sample end time and receipt time. Set the operator’s cost of a false alarm and minimum useful lead before opening the outcomes. Reserve complete storms and entire stations.
2. Compare the crest–trough trajectory against bandwidth, present correlation, the published empirical equation, calibrated autoregression and a flexible nonlinear competitor on the **same eligible origins**. Test a shifted clock and phase-randomized histories. Hold sample count, gaps and sea-state distributions fixed where appropriate. Require improvement beyond the present spectrum.
3. Report probability calibration, missed first events, false alerts per operating day, time spent in warning and cases withheld. Resample whole storms in paired comparisons. Preserve the original predeclared endpoint if the proposed signal fails.
4. For intervention, first reproduce the [sign experiment](startup.md) in an independent simulator with actuator limits and an explicit repeatability error. Try to defeat the policy under uncertainty before running a tank experiment. Measure outside the protected square. Only then ask which physical sensor accuracy and command authority would be attainable.

A successful laboratory test would still leave field deployment, safety engineering and validation against independent observations open.
