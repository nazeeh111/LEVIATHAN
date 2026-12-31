# Reproduction guide

You can inspect the [standalone lab](../LEVIATHAN.html) without installing anything. For calculations, use Python 3.11 or later from the root of a source checkout. All outputs are local. The observation archives are downloaded separately. Review the [data register](data.md) before requesting them.

## Choose a level of checking

| Question | First command | What it checks |
|---|---|---|
| Is the phase example real under its own equations? | `python3 -B verification/certify.py` | Integer enclosures and a realized sampled wave |
| Is the claimed command budget justified? | `python3 -B verification/retiming.py` | Lower witnesses and continuous upper bounds |
| Is the instrument consistent with the supplied evidence? | `leviathan verify` | Source fingerprints, display calculations, trial counts, decisions and published studies |
| Can the proof files be regenerated? | `leviathan verify --proofs` | Above plus separate arithmetic and interval programs, including a full 1,024-world integer grid |
| Can an experiment be repeated without observations? | `leviathan run bench --out runs/small` | Phase and equation-discovery experiments |
| Did local refits score the intended outcomes? | `leviathan verify all --out runs/local --raw work/raw --proofs` | After a full run, rechecks input hashes, manifests, held-out scores, sampled wave labels, timing, alerts and paired-buoy results |

The first two checks use only the standard library. The full interval checks take longer and require NumPy. Run the proof readers without Python optimization. Their reported bounds apply to the specified models and arithmetic. Rechecking a file digest is a test of identity, not a new experiment.

## Install

~~~sh
git clone https://github.com/nazeeh111/LEVIATHAN.git
cd LEVIATHAN
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[test]"
leviathan --version
leviathan verify --proofs
~~~

On Windows, use the activation command for your shell. For the original numerical environment, use CPython 3.12.13 with the [pinned versions](../requirements.lock) instead of an unconstrained resolution. The pins record one macOS ARM64 environment. A different platform might need different wheels.

~~~sh
python -m pip install -r requirements.lock
python -m pip install --no-deps --no-build-isolation -e .
~~~

For numerical comparisons set the BLAS and OpenMP thread counts before starting Python. The experiment stages also limit their inner thread pools.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
~~~

A source install exposes the repository scripts. A wheel supplies the Python package, web instrument and check files. Use the repository root for commands under `scripts` and `verification`. A wheel can verify the supplied evidence from any directory via `leviathan verify --proofs`.

## Work with new inputs

### Design a sensor panel

~~~sh
leviathan example sign.csv --scenario sign
leviathan decide sign.csv --limit 8 --error 0.55 --read Start=0.630110 --out design.json
python3 -B verification/panel.py sign.csv design.json
~~~

The [decision guide](planner.md) defines the CSV columns, closed error boxes, deadlines, sensor outages, delivery costs, feasible actions and independent test file. Try `tank`, `tank250`, `mixed`, `mixed250`, `resonance`, `bands`, `refined` or `drift` with the example command. The `trials` scenario supplies 1,000 separate reports for the structural cases.

### Identify a dynamical response

~~~sh
leviathan example pulse.npz
leviathan learn pulse.npz
python -m leviathan.constitutive --example pairs.json
leviathan recover pairs.json
~~~

The [array contract](mechanisms.md#supply-another-experiment) describes intensities, shape, spacings and trial powers. The [pair contract](response.md#reproduce-and-supply-data) describes the reference anchor, paired differences and possible failed measurements. No API key or downloaded model is needed.

### One history

~~~sh
leviathan example past.csv
leviathan forecast past.csv --trial primary
~~~

Use the exact header `time,hs_m,hmax_m,tz_s,tp_s` followed by twelve consecutive half-hour rows in ascending order. Use one time standard. For example, write `2022-03-01T08:30` for a timestamp, then significant height and maximum height in metres and the two reported periods in seconds. Supply the entire required history. Gaps are not interpolated. The example is synthetic.

| Trial | Future report offset | Reported target |
|---|---:|---|
| `primary` | 1 h | Maximum height at least twice significant height |
| `three` | 3 h | Same relative criterion |
| `six` | 6 h | Same relative criterion |
| `strict` | 1 h | Ratio at least 2.2 |
| `absolute` | 1 h | Maximum height at least 4 m |

The command evaluates the frozen research equation. The result is a model probability, without live calibration or safety approval. The offset is measured between archive labels. See [the warning tests](forecast-trials.md) for the observed failure rates.

## Run individual studies

Choose a new run directory. Once a named stage has completed the pipeline checks its receipts before reuse. A changed input, numerical source, library identity or parent result can require a fresh directory. Preserve earlier runs to compare changes. Do not point a run at a folder of authored files.

~~~sh
leviathan run bench --out runs/small
leviathan verify bench --out runs/small
leviathan run bench --out runs/small
~~~

The second run should identify verified results for reuse. The exact input and output lists are in [workflow.py](../leviathan/workflow.py) and [extended.py](../leviathan/extended.py). The groups below are explicit ranges of work.

| Selection | Included work |
|---|---|
| `bench` | `twins discovery` |
| `simulation` | Bench plus `euler control challenge` |
| `field` | `arrays orbital swift latency overlap`, five prediction trials, `followup onsets`, required tables |
| `core` | Simulation and field |
| `extended` | `launch crossing recovery design spectral coast amets` |
| `catalogue` | 512 mirror pairs on the 64 grid |
| `resolution` | Catalogue, 512 pairs on the 96 grid, selected 144-grid cases and sensor geometry |
| `all` | Core, extended, catalogue and resolution |

For a smaller observation study, name just the stages you need. The acquisition command requires curl and HTTPS access. All run stages themselves operate offline on checked inputs.

~~~sh
leviathan fetch orbital swift latency --raw work/raw
leviathan run orbital swift latency --out runs/displacement --raw work/raw
leviathan verify orbital swift latency --out runs/displacement --raw work/raw --proofs
~~~

The study files include local archives of predictions and numerical fields. Keep these local. A result stage is reusable only when the source, data and output fingerprints match. Interrupted deterministic stages may recompute files identified by their pending receipt. Incomplete or inconsistent records should be preserved for inspection and retried in a fresh location.

## New measurements, control and archive checks

The worked examples in the [between-sample calculation](between-samples.md), [recording check](record-check.md), [decision designer](planner.md) and [control comparison](combined-design.md) work from the released evidence. Use fresh output paths. The following exercise uses no external observations.

~~~sh
leviathan example hidden.csv --scenario hidden-wave
leviathan inspect hidden.csv --threshold 8 --curvature 4.2 --stride 64 --budget 1 --out certificate.json
leviathan inspect hidden.csv --check certificate.json
leviathan example clock.csv --scenario clock
leviathan diagnose clock.csv --threshold 8 --compare
leviathan example packet.csv --scenario archive
leviathan retrieve packet.csv --budget 4 --score
leviathan example dual.csv --scenario dual
leviathan decide dual.csv --limit 8 --error 0.55 --by 0 --out dual.json
python3 -B verification/panel.py dual.csv dual.json
~~~

The command `leviathan verify --proofs` also replays the controlled calculations. To recreate the observational supplements, use the [five-file trial](sampling-trial.md#reproduce) and the [additional replays](record-check.md#reproduce-the-checks). The [nonlinear transfer](transfer-control.md) has its own restartable computation. These studies supplement the main pipeline. The full verification below rechecks the input hashes and runs separate readers. It does not retrain the archive rule or repeat every nonlinear simulation.

### Verify the next request and its cost

The [adaptive proof](adaptive.md) works on arbitrary supported decision tables, including costs, intervals and missing replies. Use the following to reproduce the hardest sequence and [choose additional simulation cases](ambiguity.md).

~~~sh
leviathan example challenge.csv --scenario veto2
leviathan adaptive challenge.csv --limit 8 --error 0.55 --by 0 --worst --out policy.json
python3 -B verification/adaptive.py challenge.csv policy.json
leviathan neighborhood challenge.csv --case 4 --case 846 --limit 8 --error 0.55 --by 0 --out coverage.json
python3 -B verification/neighborhood.py challenge.csv coverage.json
python3 -B verification/strategies.py
python3 -B verification/common_packing.py
~~~

## Full reconstruction

This includes 59 external files totaling 236,051,962 bytes before unpacking. **The Yura and Gullfaks C records are for non-commercial use only.** If their terms do not fit your use, fetch only specific unrestricted groups. Avoid `all`, `core`, `field`, `arrays` and `laser` when acquiring inputs. Allow several gigabytes of free disk space and a substantial compute budget for the complete simulation grid. Run time depends greatly on the FFT backend and hardware. Over a thousand free-surface integrations are required before the intervention studies.

~~~sh
leviathan fetch all --raw work/raw
leviathan run all --out runs/local --raw work/raw --orbits runs/local/orbits
leviathan verify all --out runs/local --raw work/raw --proofs
~~~

For a shared local computation, the two full grids can be prepared in disjoint partitions **before** running `all`. With two partitions, run both commands for each grid, on separate workers if desired. Do not run two processes on the same partition. The later catalogue step verifies the cache and computes any missing pairs.

~~~sh
python -m scripts.orbits runs/local/orbits --grid 64 --parts 2 --part 0
python -m scripts.orbits runs/local/orbits --grid 64 --parts 2 --part 1
python -m scripts.orbits runs/local/orbits --grid 96 --parts 2 --part 0
python -m scripts.orbits runs/local/orbits --grid 96 --parts 2 --part 1
~~~

### Supplemental experiments

The supplementary studies are explicitly separate from the stage groups. Run the following from the checkout. Use fresh output filenames for each independent report. The launch and wider survey modules can resume their own compatible folders. Run the first policy before finalizing the second so their common cases can be reused.

~~~sh
python -m leviathan.policy --orbits runs/local/orbits --out runs/local/policy
python -m leviathan.startup --policy runs/local/policy --out runs/local/startup
python -m leviathan.spillover --policy runs/local/policy --startup runs/local/startup --out runs/local/spillover
python -m scripts.compare 152 B --grid 144 --out runs/local/grid-152.json
python -m leviathan.rechecks --survey runs/local/spillover/survey.json --focus runs/local/grid-152.json --out runs/local/conflicts
python -m scripts.reposition --first --out runs/local/first-placement.json
python -m scripts.reposition --out runs/local/optimized-pair.json
python -m scripts.pilots --orbits runs/local/orbits --out runs/local/pilot-boxes.json
python -m leviathan.pilot_search --orbits runs/local/orbits --out runs/local/pilot-search.json
python -m leviathan.constitutive --out runs/local/response-study.json
python -m leviathan.phase_masks --out runs/local/mask-study.json
python -m scripts.transfer --out runs/local/transfer-study.json
python -m scripts.refine --out runs/local/refinement.json
python -B verification/continuum.py runs/local/refinement.json
python -m leviathan.paneltrial --raw work/raw --out runs/local/panel-study.json
python -m leviathan.delivery runs/local/extended/amets work/raw
python -m leviathan.ablate runs/local/extended/amets work/raw
~~~

The additional matched fields are in `conflicts/replays.json`. The [placement calculation](secondary-risk.md) uses that study to set finite exclusions. The two sensor layouts in the designer are generated with the scenario names `relocate` and `retain`. Use `fixed` to reproduce the one-probe failure.

For parallel startup replays, initialize its folder with one partition, then run the remaining distinct partitions with the same `--parts K` and different zero-based `--part I`. After all are complete, invoke the module with the same paths and `--finish` to check the combined record and run refinements. The single-worker command does both phases.

Compare the JSON data to the corresponding files in [verification](../verification). Compare parsed values, numerical tolerances, selected cases and commands, rather than whitespace. The controlled results are `policy/policy.json` and `startup/startup.json`, followed by `spillover/survey.json` in the output directory. The staged verification replays the alert cutoffs, array clock and paired comparisons when their stages and raw data are provided. The standalone proof readers recompute mathematical bounds from decimal inputs. The [review log](review.md) explains what each level of checking establishes.

## Export the instrument and study

~~~sh
leviathan export lab.html
leviathan export study.json
leviathan export rebuilt.html --from-run runs/local
~~~

Export without a run uses the published data. A complete stage directory replaces the stage results after their receipts are checked. Supplemental proof and sensitivity records in these exports come from the installed version’s `verification` directory. Rebuilding a stage does not regenerate those supplemental records. For a different scientific study, repeat and compare the appropriate supplements before drawing conclusions. All HTML dependencies are embedded, including source notices and the interface font. Local CSV and decision inputs stay separate.

An optional `leviathan serve` serves the bundled app on loopback only. The downloadable instrument does not need a server.

## Check the source

~~~sh
python -m pytest -q
python -m ruff check leviathan scripts verification tests
python -m ruff format --check leviathan scripts verification tests
node tests/models.cjs
npm install --no-save --package-lock=false linkedom
node tests/ui.mjs LEVIATHAN.html
python -m build
~~~

The JavaScript comparisons require Node. The component test uses a DOM implementation, checks user interactions and the numerical rendering buffers, and does not test a browser’s layout or graphics driver. The source includes the [figure generator](../scripts/figures.cjs), which uses the local renderer with Node and sharp, and the [report generator](../scripts/report.py), which requires ReportLab. For a fresh set of publication files run the following with unused output locations.

~~~sh
npm install --no-save --package-lock=false sharp@0.35.6
node scripts/figures.cjs work/figures
python -m pip install reportlab==4.4.10
python scripts/report.py --out work/report.pdf
~~~

For a formal reproduction record the commit ID, environment, input hashes, stage identities, numerical tolerances, changed classifications and every excluded row. Do not publish native inputs, copied logs or absolute local paths with a result.
