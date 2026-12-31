# How the claims were challenged

In the second study, changing the observational resolution changed the decision. A 67 ms timing correction survived checks at 8, 16 and 32 Hz but [failed in continuous time](between-samples.md). The 68 ms repair passed at the surveyed points and [failed a few millimetres away](combined-design.md). At Gullfaks C, [one block could reverse a model ranking](record-check.md). The original counts, alternate measurement assumptions, negative tests and follow-ups remain visible.

The project uses internal analysis plans and reproducible checks. A plan records the decisions made before a particular calculation and the earlier results that motivated it. These plans were kept in local development before the corresponding public release. They have no independent public timestamp. The checks are computational and analytical. They do not constitute peer review, external reproduction by another lab, or operator acceptance.

## What changed in review

| Question | Consequence for the result |
|---|---|
| Does the largest algebraic difference actually describe a wave? | Check the signs of the samples around upward crossings and enclose a realized wave as well as the relaxed bound. See [phase twins](phase-twins.md). |
| Can a good forecast arrive after the storm begins? | Recount cluster starts, require a quiet history and check every candidate alert cutoff independently. See [forecast trials](forecast-trials.md). |
| Does an eight-second delay hurt all buoys equally? | Separate predicting the delayed buoy from predicting its neighbors. The delayed buoy itself accounted for 98.6% and 89.7% of the original squared-error penalty. Compare known and unknown age at matched origins. See [array clocks](array-clocks.md). |
| Does changing a small number of commands protect neighboring locations? | Calculate both the protected square and a wider survey with two numerical resolutions. Two wider points still exceeded 8 m in the sparse replay. See [launch stress](launch-stress.md). |
| Did a weak reference exaggerate a sensor design gain? | Compare every tied optimum for resolved-frequency conditioning, including continuous translation and independent half-period shifts. The remaining gain is on the millimetre scale. See [observability](observability.md). |
| Can rounding or missing records defeat the inverse calculation? | Keep the reference in exact arithmetic through path summation, round bounds outwards, and require both fault conditions before issuing a result. A deliberately mismatched launch also produced the wrong law with no consistency failure. See [response](response.md) and [phase masks](phase-masks.md). |
| Did a change of dynamics invalidate the original action? | Separate changes to the pilot from changes during the controlled launch. In the focused example the new pilot can select an action which was already unsafe in the original model. See [one bit](decisions.md). |
| Are apparent instrument costs physical limits? | A shared force parameter constrained both a sensor and a loss. Eight targeted refinements recovered a cost-two design where the first rectangular table asked for three. A separate proof confirms it. Its early decisions still fail with unfamiliar forcing phases. See [the oscillator](structure.md). |
| Can the very edge of the sensor error box be supplied to the program? | The first reader accepted design endpoints up to one million but could reject a valid reading just beyond them. Both interfaces and the independent checker now accept measured values up to two million in magnitude. |
| Would a different model or delivery delay change the value of waiting? | Report the immediate two-buoy blend, refit without travel time or remote direction, and re-evaluate all arrival deadlines at six simulated transmission delays. The primary improvement at B largely disappeared under a three-minute lag. See [Irish timing](amets.md). |

Independent readings here used fresh AI review contexts given fixed material and a bounded question. The reviews could identify and test failures but shared the same development environment. Each cited calculation can be challenged directly through the released code. The material includes unfavorable results and the stronger comparators that changed the interpretation.

## Scope of the startup result

A separate check of the probe search distinguished full-valued readings from a sign bit. At 55 cm error, thirteen grid positions passed with full readings and only one with the specified sign rule. A rounding step adds one conservative combination in the joint error calculation. The report identifies that case and the time domain required for sensor jitter. The original six-probe result was supplemented with a search across distinct-position pairs and a recheck of selected linear readings.

## Repositioning review

An independent calculation checked the continuous cell bounds, six exclusions, seven candidate location tables, both grids and the conflict counts. The review identified the need to report a separate one-probe precision comparison at (333,390) m. The [revised result](secondary-risk.md) also identifies reused simulations and hazards that remain when no new point crosses the threshold.

## Timing, retrieval and decision checks in 0.2

| Challenge | Result and effect |
|---|---|
| Could the 67 ms command be adequate when three sampling rates agree? | A continuous calculation found a missed exceedance in 296. The [two compatible histories](between-samples.md) explain why another reading was necessary. |
| Do the 628-site conclusions depend on rounding the sensors or the losses? | An additional [lower witness](adaptive.md#does-numerical-rounding-decide-the-minimum) favors the controller on both counts and still rules out four requests. Each omitted gauge also leaves a concrete conflicting pair. |
| Can two correct implementations hide different requests behind equal averages? | Each of the four requests and the final height were checked separately in Python and JavaScript on 449 eligible WAFO blocks for both policies. The [clock result](record-check.md) retains the original full population alongside its post hoc sensitivity. |
| Can a summary report a false paired height? | A deliberately changed maximum and an incorrect site index exposed missing checks. The [comparison](transfer-control.md) now includes a separate record for all nine new site exposures. Both surveys and the additional thirteen-world test were checked against all local field values. |
| Could a caller alter the certificate with a low decimal precision? | An embedded verifier inherited an ambient six-digit context in a counterexample. The three decision readers now use their own context. [Regression tests](../tests/test_review_bounds.py) also reject duplicate observations supplied as a sequence. |
| Is the replacement necessary for every report? | The initial assumption was too strong. The eight states around trigger 846 also permit leaving the launch unchanged. Only A2 covers the union of [both trigger sets](ambiguity.md). |

All references to locations and times are conditional on the respective input files and numerical conventions. The field records contain no measurement of a launch intervention. No identified extreme was independently certified as an ocean event by these numerical checks.

## Reading the checks

- **An integer or rational enclosure** bounds a numerical result under the precise equations, inputs and arithmetic assumptions in its derivation. It does not prove the physical model correct.
- **A simulation rerun** can reveal code drift or numerical sensitivity. Agreement on selected resolutions does not establish convergence to nature.
- **A score replay** reconstructs labels and metrics from the archived predictions and, in selected tests, the original measurement files. A result digest identifies bytes. It cannot prove the order in which a developer first saw information.
- **An independent field test** needs measurements and storms outside the work used to design, debug and compare the models. Further changes made after a test require fresh evidence.

[Reproduction guide](reproduce.md) · [Archive register](data.md) · [Contribution requirements](../CONTRIBUTING.md)
