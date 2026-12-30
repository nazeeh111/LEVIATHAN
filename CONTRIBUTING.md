# Contributing to LEVIATHAN

A useful contribution changes what a reader can check. A failed prediction, a counterexample and a stronger comparator are welcome. For a correction, give the smallest calculation, input or interaction that demonstrates it.

## Before proposing a new result

1. Identify the physical quantity, units, reference frame, intervention and time origin. Specify what becomes measurable when. Separate observation, numerical approximation and interpretation.
2. State the rival explanation, forecast or physical model. Write down an outcome that would count against the new idea. Declare previous exposure to the test material. For sealed tests, preserve the choices before scoring.
3. Use sources you may analyze and share. Put original records under a local ignored folder. Submit a public citation, source terms, a stable identifier and a checksum where redistribution is restricted. Never include credentials, personal information, confidential location logs or large local prediction files.
4. Preserve existing findings until the new evidence changes them. Explain changes to the cohort, grouping, timing, priors or uncertainty budget. Report the strongest test comparator even when it beats the proposed method.
5. Include the smallest reproducible check. An intervention needs an area, duration, cost, actuator bounds and a search for adverse effects outside the objective. A warning needs all eligible opportunities, misses, false alarms, delivery time and appropriate dependence controls.

## Development

Install with `python -m pip install -e '.[test]'` inside a virtual environment. Run `python -m pytest -q`, `ruff check leviathan verification scripts tests` and `node tests/models.cjs`. The [reproduction guide](docs/reproduce.md) gives the offline component test and archive checks.

Keep the published reference study and an experimental fork distinct. Edits to scientific source change its fingerprint. Use a fresh run directory and explain numerical changes. Never update an expected result solely to make its test pass. For a proposed public snapshot, check the generated HTML against the embedded study and inspect the release from a clean copy.

## Sending changes

Open an issue or pull request on [GitHub](https://github.com/nazeeh111/LEVIATHAN). Include the question, method, result, limiting assumptions, verification commands and evidence you have permission to share. Keep emergency reports and personal information out of public issues. This project has no live monitoring, warning or emergency-response role.
