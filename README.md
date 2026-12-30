# LEVIATHAN

**An open research instrument for extreme waves and decisions under uncertainty.** Find the measurement that changes what you can do. When no measurement in your budget works, see the worlds that defeat it.

[Download the offline laboratory](https://github.com/nazeeh111/LEVIATHAN/raw/refs/heads/main/LEVIATHAN.html) · [Read the illustrated report](output/pdf/leviathan-report.pdf) · [Check the results](docs/reproduce.md) · [Explore the evidence](docs/index.md)

![Two simulated seas at the same instant with target markers and elevation traces. Their largest target waves are 9.81 and 3.94 metres.](docs/figures/phase-twins.png)

*Both seas produce exactly the same elevation at every point on a straight line, at every time. The circles mark the same target 72 m off that line. Shading marks the largest complete wave in each 36-second trace. The surfaces use tenfold vertical exaggeration.*

## A decision can be easier than a forecast

In a repeatable wave model, two seas can give the same pilot reading within a millimetre. One produces a wave above 9.81 m. The other stays below 6.27 m throughout the protected square. Despite that ambiguity, **one bit** chooses between two launch programs that work throughout the 1,024-sea model, with up to 55 cm of measurement error. No fixed program under the same timing cap works in every sea.

Adding a wider constraint changes the answer. The original command can reduce a wave near the target and cause a new 8 m exceedance elsewhere in a simulation. For six specific adverse choices, **two relocated sensors suffice, while retaining the original sensor requires three in total**. The lower bound covers every position between the grid points. The exclusions apply only to the tested cases.

[Check the sensor-count proof](docs/secondary-risk.md) · [Reconstruct the sign rule](docs/startup.md) · [Inspect the nonlinear failures](docs/policy-stress.md) · [Try a different system](docs/planner.md)

## Try it in two minutes

Save [LEVIATHAN.html](LEVIATHAN.html) and open it in a modern browser. On GitHub use **Download raw file** if you see source text. The instrument runs offline. It needs no account, API key or Python installation.

1. In **Rogue wave laboratory**, play the two seas. Switch between Focus and Reflection, then move the probe away from the line. The displayed surface comes from the same 96 travelling waves as the numerical traces.
2. In **Decide**, compare the two hidden seas and **Move the sensor**. Change the measurement from its sign to the full reading. Back in the designer, choose **Two commands · changed pilot**, then **Find a workable change**. See how precise the instruments would need to be. Under **Control**, compare the same 625 points before and after a launch.
3. In **Buoy replay**, inspect the Tweed crest. Change the lead from 5.08 s to 1.17 s. In **Forecast trials**, compare what a method detects with how many false alerts it issues.

**Research use only.** The instrument cannot issue maritime warnings. The interventions are programmed launches in repeatable mathematical models. No ocean intervention or reliable early-warning service has been demonstrated.

## Bring a problem from your own lab

The [decision designer](docs/planner.md) accepts a CSV of possible worlds, sensor intervals, measurement costs, arrival times and action losses. It finds the cheapest sufficient measurements, handles known outages and returns a common report that defeats every action when one exists. A second file tests the frozen design on new cases. Download a check and verify it with standard Python.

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
leviathan verify --proofs
leviathan example table.csv --scenario drift
leviathan decide table.csv --limit 1 --error 0.25 --missing 1 --alternatives
leviathan example pulse.npz
leviathan learn pulse.npz
~~~

The table tests a sensor outage in the oscillator. The pulse example uses measured quantities from a simulation. The learner fits an interpretable equation and proposes a second pair of powers to discriminate between tied hypotheses. You can [submit your own intensity arrays](docs/mechanisms.md#supply-another-experiment), [recover response intervals](docs/response.md#reproduce-and-supply-data) or [evaluate a local wave history](docs/reproduce.md#one-history). Use a new filename for each export.

## Reproduce or challenge a result

- [Research guide](docs/index.md) maps each result to its plan, implementation and limitations.
- [Reproduction](docs/reproduce.md) separates quick proof checks, numerical evolution, field refits and independent rescoring. Full simulations are compute-intensive.
- [Observation register](docs/data.md) identifies all 55 pinned inputs and their terms. Original files are acquired separately. The Yura record is restricted to non-commercial use.
- [Review log](docs/review.md) records findings that changed the conclusions. The [frontier notes](docs/frontier.md) compare the scope with related work.
- [Contribute](CONTRIBUTING.md) with a counterexample, a stricter comparator or a reproducible study. [Citation metadata](CITATION.cff) covers the software.

LEVIATHAN 0.1.0 is an experimental research release. Original software and documentation are available under the [MIT license](LICENSE). See the [source notices](docs/data.md) for observations and bundled materials.
