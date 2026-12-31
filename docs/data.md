# Observation register

The reference study reads **59 files, 236,051,962 bytes** before unpacking the K14 archive. The manifests record the expected size, SHA-256 checksum, source, station and retrieval URL. A matching checksum establishes the version of the bytes used. Instrument calibration, transmission delay, upstream quality control and any further corrections by archive owners require their own evidence.

The public distribution includes the original analysis code, controlled simulations, fitted equations, aggregate results and selected **derived** traces. It excludes the source files, full prediction archives, hardware logs and private working directories. A local rebuild uses the manifests below. The [MIT license](../LICENSE) applies to LEVIATHAN's own code and documentation. Third-party materials retain their own terms.

| Files | Record | Used for |
|---:|---|---|
| 23 | Queensland half-hour reports | Development, transfer and historical onset tests |
| 3 | Irish station reports with maxima | External test of the relative and absolute models |
| 6 | Queensland follow-up | Multi-threshold test in 2019 |
| 4 | Additional Queensland station files | Two-station timing control, 2013–2016 |
| 2 | Additional Irish stations | AMETS cutoff experiment, 2021–2022 |
| 1 | K14 North Sea | Overlap and proximity controls |
| 1 | Yura ultrasonic gauges | Short-horizon pilot and oscillator |
| 1 | Spotter buoy | Three displacement channels and oscillator |
| 4 | Datawell displacement | February training and three June tests |
| 2 | Sofar Ocean Spotter | Four-reading retrieval and clock checks |
| 1 | Gullfaks C | Laser record, non-commercial use only |
| 1 | WAT 1.1 | Cadence sensitivity, origin unknown |
| 10 | SWIFT | Two processed examples and eight original device records |

## Height summaries

- **Queensland.** © State of Queensland, [Coastal Data System historical wave data](https://www.data.qld.gov.au/dataset/coastal-data-system-historical-wave-data), [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). The catalogue describes Hs as the average height of the highest third of waves in a 26.6-minute record and Hmax as the maximum wave height. The [main manifest](../leviathan/sources.json) uses snapshots from [wave_weather_data](https://github.com/cxd/wave_weather_data/tree/9b7a010010d19536e9cf80e250f990053bbd5fa9) and [project-3](https://github.com/pepenunez/project-3/tree/d49e497939197dbf78915ae64ef9acfb3ddeed56). The [coastal manifest](../leviathan/coast-sources.json) contains four additional files. Changes include time-grid checks, station and period selection, lagged summaries, fitted models and aggregate score calculations. The archive convention is local standard time. Neither the measurement interval nor time spent in transit should be counted as available lead.
- **Ireland.** Marine Institute, [Irish Wave Buoys 30 Min](https://erddap.marine.ie/erddap/tabledap/IWaveBNetwork30Min.html), [Irish open-data catalogue and attribution terms](https://data.gov.ie/en_GB/dataset/986e018f-b754-4510-aec1-bfcd9f6aa597/resource/55710fc8-a3e4-4a02-8cc6-dee54b8b7c53), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [Irish Sea snapshot](https://github.com/vitorhmf/irish-sea/tree/7709eba2089842df3a910161bb3ef6dcadb7f4c2/data/wave_dataset) supplies Bantry Bay, Brandon Bay and SmartBay in the main manifest. Times are UTC and heights are converted from centimetres. The [AMETS manifest](../leviathan/amets-sources.json) adds two different records without usable Hmax, kept on their actual asynchronous report clocks. Modifications include eligibility filters, time alignment, unit conversion, recomputed comparisons and summary tables. See the [AMETS study](amets.md) for site sources and missing timing information.
- **K14.** The [Helmholtz AI release v1.0.3](https://github.com/HelmholtzAI-Consultants-Munich/rogue_wave_forecasting/releases/tag/v1.0.3) supplies a ZIP containing a rolling metocean feature table. See the [project description](https://github.com/HelmholtzAI-Consultants-Munich/rogue_wave_forecasting). The reader checks the archive and matrix shape. The test uses only ordinal proximity because the selected table lacks individual timestamps. No rows are distributed here.

These are archived snapshots. The links to official catalogues describe the measurements and terms. A mirror may differ from a revised official export. Provider documentation does not establish endorsement of this analysis.

## Displacement records

- **Yura.** Prepared and made available by H. Tomita, Ship Research Institute, Ministry of Transport, Japan. The [WAFO data description](https://github.com/wafo-project/pywafo/blob/a7f8e50ea2cc188461249818efd58afa47c68d86/src/wafo/data/info.py#L429-L474) states **non-commercial use only**. The input is fetched only when requesting a group including the arrays stage. Use the independent simulation, field report, SWIFT or Australian orbital stages separately if that source is outside your permitted use. Only derived performance statistics and experimental parameters are supplied. There is no Yura waveform in the release.
- **Spotter.** The [EWDM example](https://github.com/dspelaez/extended-wdm/tree/ebd8c618c6cf3ed69d97cde264ff671cf51ad13a) supplies six hours of three-component motion. The experiment reads the example file directly. It neither imports the upstream toolkit nor republishes its data.
- **Sofar Ocean Spotter.** Two further [Spotter example files](https://github.com/sofarocean/spotter-sd-parser/tree/aac3c476a2e2a99360a385fe6d257baefab160bc/example_data) from the Sofar Ocean parser repository, with its [Apache 2.0 license](https://github.com/sofarocean/spotter-sd-parser/blob/aac3c476a2e2a99360a385fe6d257baefab160bc/LICENSE). The [manifest](../leviathan/spotter-sources.json) pins Git objects and file hashes. Analysis uses only GPS times, vertical displacements and row checks. See [exclusions and the paired comparison](sampling-trial.md). No parser code or original observation file is bundled.
- **Gullfaks C.** Prepared and made available by Dr S. Haver, STATOIL, Norway. Original EMI laser record from instrument 219, 24 December 1989. The [WAFO description](https://github.com/wafo-project/pywafo/blob/a7f8e50ea2cc188461249818efd58afa47c68d86/src/wafo/data/info.py) states **non-commercial use only**. The [laser manifest](../leviathan/laser-sources.json) uses the original `gfaks89.dat`, with its gap and repeated levels. No reconstructed series is used. The public [recording check](record-check.md) contains aggregate counts, timing diagnostics and statistical comparisons. They do not establish an instrument fault.
- **WAT 1.1.** The same manifest identifies WAFO's 4 Hz `sea.dat` example. WAFO lists its origin and measuring device as unknown. This file is a separate sensitivity check with limited provenance. No observations are republished.
- **Datawell.** [waveTools example displacement data](https://github.com/DrakonianMight/waveTools/tree/22108f0a1f2726bf3c77309e0f71689016e7420d/example_data), copyright 2020 Leo, [MIT notice](../leviathan/web/licenses/waveTools.txt). Site names follow the file names. The reader checks uniform 2.56 Hz spacing, zero status fields and finite channels. Archive seconds are interpreted as Unix time. The application shows 192 **means of successive pairs**, on a 1.28 Hz display grid, aligned to the second member of each pair. It includes derived summaries for the selected full-rate waves. The [replay](field-instruments.md) explains how the selection was made. Original horizontal and full-resolution time series stay in the local run.
- **SWIFT.** The [array manifest](../leviathan/array-sources.json) pins [The Next Wave example files](https://github.com/SASlabgroup/TheNextWave/tree/40dfbaa22df000e56b558c2512d09d52c35f64ad) at revision 40dfbaa, distributed under [CC0](https://github.com/SASlabgroup/TheNextWave/blob/40dfbaa22df000e56b558c2512d09d52c35f64ad/LICENSE). We reconstruct timing, interpolate target heave to common UTC times at two-second intervals, estimate relative positions and compare new physical and empirical forecasts. The displayed results contain these aligned, derived values. The unmodified logs and upstream forecasts are excluded. The [clock audit](array-clocks.md) is specific to the two pinned examples.

## Credits carried in exports

The application includes [Public Sans](https://github.com/uswds/public-sans) and its [SIL Open Font License](../leviathan/web/licenses/public-sans.txt). The project, waveTools and font notices are embedded in the standalone HTML. Source links and credits are available from **Methods**. The study export includes the input register. When redistributing a plot, include attribution, the transformation and its limitations. A reanalysis is a separate work from the original data.

## Acquisition and storage

Fetch only the named stages for your analysis. `leviathan fetch retrieval` obtains the seven Spotter and Datawell displacement files. `leviathan fetch laser` obtains both further WAFO records, including the restricted Gullfaks file. `leviathan fetch all` includes both non-commercial records. For example, the following selects the four paired Queensland records and the two AMETS records.

~~~sh
python -m leviathan fetch coast amets --raw work/raw
python -m leviathan run coast amets --raw work/raw --out runs/local
python -m leviathan verify coast amets --raw work/raw --out runs/local --proofs
~~~

Acquisition requires HTTPS access and curl. A network failure leaves the completed files available for reuse. A wrong file size or fingerprint stops the calculation. The pipeline does not refresh a changed archive silently. A known copy can be placed locally under the exact manifest filename and rechecked. A new archive revision merits a new manifest, documented changes and a fresh result directory.

The input files are not training examples for the visitor interface. The bundled twelve-report example is synthetic. It is evaluated with the same frozen equation as the corresponding trial. The HTML runs locally with no telemetry. It reads pasted histories in memory and excludes them from the evidence export.
