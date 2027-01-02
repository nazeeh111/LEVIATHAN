# LEVIATHAN

**An open research instrument for extreme waves and decisions under uncertainty.** Find the measurement that changes what you can do. When no measurement in your budget works, see the worlds that defeat it.

[Download the offline laboratory](https://github.com/nazeeh111/LEVIATHAN/raw/refs/heads/main/LEVIATHAN.html) · [Read the illustrated report](output/pdf/leviathan-report.pdf) · [Check the results](docs/reproduce.md) · [Explore the evidence](docs/index.md)

![Two simulated seas at the same instant with target markers and elevation traces. Their largest target waves are 9.81 and 3.94 metres.](docs/figures/phase-twins.png)

*Both seas produce exactly the same elevation at every point on a straight line, at every time. The circles mark the same target 72 m off that line. Shading marks the largest complete wave in each 36-second trace. The surfaces use tenfold vertical exaggeration.*

## Which experiment could overturn the decision?

A design can work on paper and still depend on a single bad assumption. Give LEVIATHAN a table of possible physical states, noisy measurements and acceptable actions. **Find essential tests** identifies every individual state and action whose failure would defeat the design. Each comes with sensor readings that would force the decision. This is a worst-case test of dependence, with no probabilities assigned.

In the wave tank, one of those tests found a command that reduced the protected range from **5.09 to 4.27 m** while raising an outside wave from **7.71 to 8.23 m**. Moving a gauge changed every case in which that command was compulsory. A new rule passed both model grids at 628 locations. A denser survey then caught a second failure between the points.

1. In **Experiments → When control fails**, switch the physics, jump from crest to trough and try moving the gauge 3 m. Two states become distinguishable while three others lose their common action.
2. Explore **A failure between survey points**. Compare the original site with the largest wave and switch commands at the same location.
3. In **Decide**, load **Five gauges · redesigned** and choose **Find essential tests**. Try the report for A1 in state 114. Repeat with **Move G1 · repeat test**, or bring [a new experiment](docs/indispensable.md).

[Replay the failures](docs/repair-test.md) · [Challenge your own table](docs/indispensable.md) · [Check the installation bounds](docs/installation.md)

## Where should a new gauge go?

For a choice among four launch programs and an unchanged launch, **five fixed gauges are necessary and sufficient** in the stated model at ±55 cm reading error. Four fail anywhere in the continuous tank. An earlier five-gauge installation passes every pairwise test but leaves seven conflicting triples after numerical exclusions.

![A 3 m survey grid misses every passing site at ±1.46 m. A 48-fold magnification reveals a verified sixth site between sampling points.](docs/figures/placement.png)

Keeping those original five, the location of a single addition controls how precise it needs to be. In **Sensors → Place gauges**, try ±1.46 m, zoom in and move the crosshair. The [continuous placement proof](docs/placement.md) covers positions between pixels. The [objective comparison](docs/site-comparison.md) shows how estimating the sea and making a decision favor different sites.

With a later layout and **unknown installation errors**, even a 4 mm displacement can defeat the nominal rule. [Better instrument accuracy can save two gauges](docs/installation.md). The demonstrations concern particular choices and equations in a repeatable tank.

**Push the model until it breaks.** At ±54 cm of reading error and ±5 ms of pilot timing error, the original 10 cm installation allowance fails a later stress test. Keeping the other gauges as they are, the [updated calculation](docs/installation.md#the-new-simulation-changes-the-required-calibration) certifies ±80 mm per axis at G2. At ±81 mm it produces the same report in two states requiring different actions. Try **Last passing mm** and **First failing mm** in the lab.

## Which measurement should you ask for next?

On 1,024 prepared seas, a decision can require **all six** startup gauges if you commit to a fixed list. Let each answer guide the next request, and **five are necessary and sufficient** in the same menu. The result includes a strategy covering every allowed report and an adversary that can defeat any four requests. All six gauges are still installed.

Try **Decide → Survey · Two pairs · exclude cubic failures → Reveal hardest reply**. Follow the readings from 1,024 possibilities to a single action, or challenge the strategy with your own answers. The [same solver](docs/adaptive.md) accepts a new table of physical states, sensor errors, deadlines and losses.

![Three measurement sequences for the same six-gauge menu. The longest requires five readings.](docs/figures/questions.png)

*The pilot reading at P1 determines which sensor the instrument asks for next. One path ends after three readings while 28 states remain possible. They agree on leaving the launch unchanged.*

## Can one reading decide the case?

In a prepared wave field, sampling at 8, 16 and 32 Hz gives the same maximum, **7.999935 m**. Each grid misses a wave that exceeds 8 m. Given 289 readings, LEVIATHAN requests one more at 6.76171875 s. Together with the earlier samples and an acceleration bound it proves an exceedance. An explicit smooth alternative shows why the extra measurement was needed. [Try it on a different trace](docs/between-samples.md).

## A decision can be easier than a forecast

In a repeatable wave model, two seas can give the same pilot reading within a millimetre. One produces a wave above 9.81 m. The other stays below 6.27 m throughout the protected square. Despite that ambiguity, **one bit** chooses between two launch programs that work throughout the 1,024-sea model, with up to 55 cm of measurement error. No fixed program under the same timing cap works in every sea.

Adding a wider constraint changes the answer. The original command can reduce a wave near the target and cause a new 8 m exceedance elsewhere in a simulation. For six specific adverse choices, **two relocated sensors suffice, while retaining the original sensor requires three in total**. The lower bound covers every position between the grid points. The exclusions apply only to the tested cases.

Go further and require **no new 8 m wave at 628 surrounding sites** throughout the comparison. With the original two programs and an unchanged option, a single timing revision needs at least 413 ms in the stated linear model at ±55 cm error. Two revisions bring the largest one down to 162 ms. Six probes suffice. The lower bounds allow arbitrarily many point elevations, even chosen adaptively. [See the proof and its limits](docs/combined-design.md). [Changing the propagation law exposes failures](docs/transfer-control.md).

In a third-order simulation, one of the two-pair programs created new 8 m exceedances elsewhere in two cases. Instead of retesting only those two cases, the instrument found [all thirteen seas that could share a report with either one](docs/ambiguity.md). One replacement action passed both sampled requirements in all thirteen on two numerical grids. Most nonlinear possibilities remain outside that test.

[Check the sensor-count proof](docs/secondary-risk.md) · [Reconstruct the sign rule](docs/startup.md) · [Inspect the nonlinear failures](docs/policy-stress.md) · [Try a different system](docs/planner.md)

## Try it in two minutes

Download the [release ZIP](https://github.com/nazeeh111/LEVIATHAN/archive/refs/tags/v0.3.0.zip) and open **LEVIATHAN.html** in a modern browser, or save the [single file](LEVIATHAN.html). On GitHub use **Download raw file** if you see source text. The instrument runs offline. It needs no account, API key or Python installation.

1. In **Rogue wave laboratory**, play the two seas. Switch between Focus and Reflection, then move the probe away from the line. The displayed surface comes from the same 96 travelling waves as the numerical traces.
2. In **Decide**, compare the two hidden seas and **Move the sensor**. Change the measurement from its sign to the full reading. Back in the designer, choose **Two commands · changed pilot**, then **Find a workable change**. See how precise the instruments would need to be. Under **Control**, compare the same 625 points before and after a launch.
3. In **Experiments → Between samples**, take the requested reading. Switch to **Smooth alternative** and try again. In **Sensor and control design**, inspect world 296 to see why the original program failed.
4. Open **Check the recording** and choose **Set high aside**. Then try **Pick a reading** with a local file.
5. In **Buoy replay**, inspect the Tweed crest. Change the lead from 5.08 s to 1.17 s. In **Forecast trials**, compare what a method detects with how many false alerts it issues.

**Research use only.** The instrument cannot issue maritime warnings. The interventions are programmed launches in repeatable mathematical models. No ocean intervention or reliable early-warning service has been demonstrated.

## A result that changed under scrutiny

A rule trained on one Brisbane day chose four extra readings from each short wave record. On a North Sea laser record it appeared to beat a natural cubic spline. **One block could reverse the result.** All five complete waves reaching 13.6 m touched the same recorded maximum. Every observed run at that maximum ended one sample before a 20-minute boundary. The cause is unknown.

![The six runs at the maximum in a Gullfaks laser record and the reversal of the ranking when affected blocks are set aside.](docs/figures/clock.png)

[Reproduce the recording check](docs/record-check.md) or bring a regular CSV with columns `time_s,elevation_m`. The lab checks for repeated extrema, compares the methods on paired blocks, and computes how many blocks can overturn a result. The comparison measures recovery from a recording and provides no advance warning.

## Bring a problem from your own lab

The [decision designer](docs/planner.md) accepts a CSV of possible worlds, sensor intervals, measurement costs, arrival times and action losses. It finds the cheapest sufficient measurements, handles known outages and returns a common report that defeats every action when one exists. A second file tests the frozen design on new cases. Download a check and verify it with standard Python.

Use [one additional reading](docs/augmentation.md) to ask what precision a new sensor would need. On a real Irish buoy archive, adding a three-reading mean resolved all five training conflicts. It missed 31 high outcomes on 4,943 later decisions, against three misses for persistence on the same cases. The lab displays this failed transfer alongside the design result.

Try the [forced oscillator](docs/structure.md). Every pair of drives admits a common tuning, yet the three together can defeat every tuning. The [refinement algorithm](leviathan/refinement.py) isolates unrealistic combinations in a coarse physical model and recovers a cheaper early sensor in eight splits. Unfamiliar forcing phases then break the cheaper solution.

![On an initialization map, 13 of 74,112 sites support a full reading at 55 cm error. Only the highlighted point works by sign.](docs/figures/probe-atlas.png)

*The [sensor search](docs/startup.md#move-the-instrument) tests the two stored programs at startup. A few metres can make the sign insufficient even when a full reading at the same location still works.*

## What survived testing?

| Question | Result | Check it |
|---|---|---|
| Can complete observations on a line miss a large wave? | Yes. Equal directional amplitudes and identical line histories give target waves of **9.813 m** and **3.937 m**. Another construction hides the difference on *two* perpendicular lines. | [Construction and bounds](docs/phase-twins.md) · [Crossed lines](docs/observability.md) |
| Can a measurement guide an intervention while leaving the event uncertain? | In 1,024 constructed linear seas, a one-bit choice between two timing schedules keeps the whole protected range below **7.985 m**. A fixed schedule cannot. One pilot rule fails when the propagation law changes. A separate startup rule survives 117 selected numerical tests, with hazards elsewhere. | [Decision proof](docs/decisions.md) · [Transfer test](docs/policy-stress.md) |
| Can an automated experiment distinguish physical laws? | A symbolic search separates four tied explanations by changing launch power. A phase error then impersonates a different law. Four phase settings recover the local response if the source repeats accurately. | [Symbolic search](docs/mechanisms.md) · [Hidden response](docs/response.md) · [Phase challenge](docs/phase-masks.md) |
| Did the relative-wave warning transfer? | **No.** At a cutoff calibrated for one false alert per 336 half-hour opportunities, it caught 23 of 4,261 positive windows and made 223 false calls on three new sites. | [Full comparison](docs/forecast-trials.md) |
| Does an extra instrument help? | At Caloundra, the error in significant height one hour later fell from 6.774 to 6.527 cm. A simpler paired model came close. In Ireland a three-minute delivery lag erased most of the benefit of waiting for an update. | [Queensland](docs/coast.md) · [Ireland](docs/amets.md) |
| Can a nominal forecast look into the past? | In two public four-buoy examples, 306 of 408 nominal five-second targets occurred before the latest heave input. The finding applies to those recordings and the tested time convention. | [Clock reconstruction](docs/array-clocks.md) |

These results span different tasks. A wave height is a crest-to-trough difference. Significant height describes a sea state. An offset between report timestamps is not a measured warning time. The catalogue is a deliberately constructed stress test, so its event frequency has no interpretation as an ocean probability.

## Run a first check

With Python 3.11 or later, run the following from this repository. The first two checks use only the standard library and the supplied mathematical inputs.

~~~sh
python3 -B verification/certify.py
python3 -B verification/retiming.py
~~~

The first calculation encloses the largest sampled complete wave over the family of 48 independent phase signs between 15.54746757 and 15.54746854 m. The second verifies that **exactly 28 pairs** must change under a 250 ms cap for the single focused sea and specified range constraint. [Read the hypotheses](docs/launch-limits.md).

For the full instrument, create an isolated environment and install the source.

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
leviathan verify
leviathan example clock.csv --scenario clock
leviathan diagnose clock.csv --threshold 8 --compare
leviathan example packet.csv --scenario archive
leviathan retrieve packet.csv --budget 4 --score
leviathan example challenge.csv --scenario veto2
leviathan adaptive challenge.csv --limit 8 --error .55 --by 0 --worst --out policy.json
python3 -B verification/adaptive.py challenge.csv policy.json
leviathan example table.csv --scenario drift
leviathan decide table.csv --limit 1 --error 0.25 --missing 1 --alternatives
leviathan example pulse.npz
leviathan learn pulse.npz
~~~

The first two files exercise the clock check and measurement selection on synthetic signals. The table tests a sensor outage in the oscillator. The pulse example uses measured quantities from a simulation. The learner fits an interpretable equation and proposes a second pair of powers to discriminate between tied hypotheses. You can [submit your own intensity arrays](docs/mechanisms.md#supply-another-experiment), [recover response intervals](docs/response.md#reproduce-and-supply-data) or [evaluate a local wave history](docs/reproduce.md#one-history). Use a new filename for each export.

## Reproduce or challenge a result

- [Research guide](docs/index.md) maps each result to its plan, implementation and limitations.
- [Reproduction](docs/reproduce.md) separates quick proof checks, numerical evolution, field refits and independent rescoring. Full simulations are compute-intensive.
- [Observation register](docs/data.md) identifies all 59 pinned inputs and their terms. Original files are acquired separately. Yura and Gullfaks C are restricted to non-commercial use.
- [Review log](docs/review.md) records findings that changed the conclusions. The [frontier notes](docs/frontier.md) compare the scope with related work.
- [Contribute](CONTRIBUTING.md) with a counterexample, a stricter comparator or a reproducible study. [Citation metadata](CITATION.cff) covers the software.

LEVIATHAN 0.3.0 is an experimental research release. Original software and documentation are available under the [MIT license](LICENSE). See the [source notices](docs/data.md) for observations and bundled materials.
