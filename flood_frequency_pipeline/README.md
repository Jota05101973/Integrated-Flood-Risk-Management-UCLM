# flood_frequency_pipeline.py

From the gauging record of a station to its flood-frequency curve: the three stages
of the analysis in one file and one command.

Release 1.1.1 (27 December 2026). The file holds, unchanged, the three scripts of the
pipeline: `reconstruct_peaks.py` 5.0.2, `statistical_screening_prior_to_ffa.py` 6.1.3
and `ema_ffa.py` 4.15.1.

## What it does

| Stage | Script held in the file | What it does | What it hands on |
| --- | --- | --- | --- |
| 1 `reconstruct` | `reconstruct_peaks.py` | Rebuilds the annual instantaneous peaks of a gauging station from its daily-mean peaks: a log-log calibration on the years that have both, a 95 % prediction interval for each reconstructed year, and a palaeoflood with its perception window taken from the configuration. Writes tables and a four-panel figure. | `<prefix>_panel_a_data.xlsx` |
| 2 `screen` | `statistical_screening_prior_to_ffa.py` | Screens that series for trend (Mann-Kendall, Theil-Sen), shift (Pettitt) and serial dependence (autocorrelation that allows for gaps). Writes a three-panel figure, a report and the input workbook of stage 3. | `ffa_input_bulletin17c.xlsx` |
| 3 `fit` | `ema_ffa.py` | Screens low outliers, fits the frequency curve by the Expected Moments Algorithm (by default a two-parameter lognormal distribution) and writes design discharges for return periods of 2 to 500 years with 95 % confidence intervals, goodness-of-fit tests, sensitivity fits, figures and a results workbook. | |

The file adds nothing to the method. Its own part checks the command, starts the three
stages in order, each in a process of its own, hands each one the file that the stage
before it wrote, checks that every file was written and keeps a record of the run. Each
stage runs with the defaults of its own script, with one exception: the `README` sheet
of the stage-2 workbook names the distribution that stage 3 fits, where stage 2 by
itself names the log-Pearson Type III.

**Before a number from it is used, read
[What the results are, and are not](#what-the-results-are-and-are-not).** In short:
the fit is not Bulletin 17C in full, and the years without a record enter it under an
assumption.

## Files of this repository

| File | Content |
| --- | --- |
| `flood_frequency_pipeline.py` | the script |
| `requirements.txt` | the packages that it imports, with the versions tested |
| `examples/navaluenga.yaml` | site configuration of the worked example |
| `examples/site.template.yaml` | a commented configuration to copy for another station |
| `data/Caudal_Maximo_Medio_Diario_Navaluenga.xml`, `data/Caudal_Maximo_Instantaneo_Navaluenga.xml` | the two gauging series of the worked example. Source: © Ministerio para la Transición Ecológica y el Reto Demográfico |
| `data/DATA.md` | the input data: source, terms of use, checksums and formats |
| `CHANGELOG.md` | what changed from release to release |
| `CITATION.cff` | how to cite the script |
| `LICENSE` | the licence (MIT) |
| `build_flood_frequency_pipeline.py`, `check_flood_frequency_pipeline.py`, `test_flood_frequency_pipeline.py`, `requirements-dev.txt` | for assembling the file again and for testing it: see [Rebuilding and tests](#rebuilding-and-tests) |

## Requirements and installation

- Python 3.11 or later.
- The packages of `requirements.txt`: numpy, scipy, pandas, matplotlib, openpyxl, lxml,
  PyYAML and pillow.

Install them in a virtual environment, which keeps them apart from other work. Some
installations of Python refuse `pip install` outside one. On Linux and macOS, in the
folder that holds the script:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows the first two commands are `python -m venv .venv` and
`.venv\Scripts\activate`; these two were not run for this file. In an environment that
you already use, the third command alone is enough.

The script itself is not installed. It is one file: run it with Python from the folder
that holds it.

Two things are optional, and neither is needed for the tables:

- **pypdf**, only for the PDF files of the two-panel mosaics of stage 3
  (`--fit-opts --figure-bbox full --mosaics`). Without it those two PDF files are
  skipped with a warning; the PNG and SVG mosaics are written.

  ```bash
  pip install "pypdf>=4.3.1"
  ```

- **pdftops**, a program of the poppler tools and not a Python package, only for the EPS
  figure of stage 1 (`--reconstruct-opts --eps`). Without it the EPS file is skipped with
  a warning.

The figures use Helvetica or Arial where one of them is installed. Otherwise they use
Liberation Sans or DejaVu Sans, and the log of each stage says so.

## Inputs

**1. A site configuration**, a YAML file. `examples/navaluenga.yaml` is the worked
example, with comments on its keys.

| Key | Meaning |
| --- | --- |
| `station.code` | station code. Required for SpreadsheetML input, where it selects the rows of the station |
| `station.name`, `.river`, `.basin`, `.agency` | names of the station, for the log |
| `inputs.format` | `cedex_spreadsheetml` (the default) or `csv` |
| `inputs.qd_file`, `inputs.qi_file` | file names of the two series |
| `qpc.percentile`, `qpc.basis` | the bound assumed for gauged years without a record: this percentile (default 80) of the observed instantaneous peaks (`all_observed_qi`, the default) or of those of the calibration (`calibration_qi`) |
| `regulation.regulated`, `.transition_start`, `.transition_end_exclusive` | when `regulated` is true, the years of the transition are labelled in the tables. The calibration is not split |
| `palaeoflood.events` | floods before the gauged record, each with `year`, `central`, `lower` and `upper` (m³/s): a min-max envelope, not a confidence interval |
| `palaeoflood.perception_window` | `start`, `end_inclusive` and `threshold`: the years in which a flood above the threshold would have been recorded. With `threshold: null` it is the smallest `lower` of the events. Every event must lie inside the window, and the window must not overlap gauged years that have a record |
| `output.prefix` | first word of the names of the stage-1 files (default `figure3`) |
| `pipeline` | read by this script only: `station_label`, `station_longname`, `file_tag`, `outdir`, and `reconstruct_options`, `screen_options`, `fit_options` (see [Usage](#usage)) |

**2. Two annual series of the station**, one value per hydrological year: the annual
maximum of the daily-mean discharge (Q_d) and the annual maximum of the instantaneous
discharge (Q_i). Two formats are read: the SpreadsheetML 2003 export of the Spanish
gauging yearbook (`cedex_spreadsheetml`), and a text file of two columns, year and
value (`csv`). [`data/DATA.md`](data/DATA.md) describes both.

Stage 1 looks for the two files, in this order, in the folder named by the environment
variable `PEAK_INPUT_DIR`, in `data/` of the working folder, in `data/` beside the
script, beside the script, and in the working folder.

**3. The names of the station**, which stages 2 and 3 write into their outputs: a short
label, a long name and a one-word tag for the names of the stage-3 files. They stand in
the `pipeline` block of the configuration or on the command line.

**For another station**, copy `examples/site.template.yaml` under a name of your own,
replace its values and put the two series in `data/`. A dry run of the template as it
comes prints the three commands that such a run gives, and runs nothing:

```bash
python flood_frequency_pipeline.py --config examples/site.template.yaml --dry-run
```

## Worked example: Navaluenga

Gauging station 3231, río Alberche at Navaluenga (Tagus basin, Spain), hydrological
years 1970 to 2020, with one palaeoflood.

The two data files are in `data/`; [`data/DATA.md`](data/DATA.md) gives their source,
their terms of use and their checksums. Give this command in the folder that holds the
script:

```bash
python flood_frequency_pipeline.py --config examples/navaluenga.yaml
```

The run takes about 20 seconds on a two-core machine and writes 35 files to
`pipeline_outputs/`. Its closing lines count the files of each stage and give the exit
status, 0. Without the two data files, stage 1 stops and names the files that it looked
for.

### Results to expect

Stage 1. Of 47 gauged years, 33 have an observed instantaneous peak, 9 are reconstructed
and 5 have no record. The calibration on the 33 years with both peaks gives
ln Q_i = 0.34675 + 1.07284 ln Q_d (residual standard deviation 0.23649, R² = 0.94890).
The bound assumed for the years without a record, Q_pc, is 349.9 m³/s. One reconstructed
year, 1989, lies above the range of the calibration and is flagged.

Stage 2. Mann-Kendall on the 33 observed years: Z = +1.100, p = 0.271; on the 42
observed and reconstructed years: Z = +0.607, p = 0.544. Pettitt: K = 86 at 1993,
p = 0.847. Autocorrelation: 9 of 10 lags inside the 95 % band.

Stage 3. 51 records: 33 exact peaks, 10 intervals and 8 years known or assumed to lie
below a bound. Seven low peaks are censored at 47.6 m³/s. Anderson-Darling p = 0.301,
Kolmogorov-Smirnov p = 0.32.

| Return period (years) | Discharge (m³/s) | Bootstrap 95 % interval | Closed-form 95 % interval |
| ---: | ---: | :---: | :---: |
| 2 | 159.4 | 115.0 – 219.0 | 110.3 – 230.3 |
| 5 | 400.6 | 278.7 – 569.6 | 274.1 – 651.7 |
| 10 | 648.6 | 422.4 – 980.3 | 424.1 – 1,167.5 |
| 25 | 1,084.1 | 651.6 – 1,795.7 | 664.4 – 2,210.1 |
| 50 | 1,510.8 | 850.2 – 2,663.1 | 882.8 – 3,357.3 |
| 100 | 2,036.3 | 1,082.3 – 3,799.9 | 1,136.8 – 4,903.1 |
| 200 | 2,676.0 | 1,346.6 – 5,275.4 | 1,430.6 – 6,946.0 |
| 500 | 3,726.3 | 1,751.3 – 7,907.7 | 1,886.8 – 10,611.3 |

The six CSV tables of the run have these SHA-256 checksums:

| Table | SHA-256 |
| --- | --- |
| `1_reconstruction/figure3_fit_summary.csv` | `69724fff94105833e58693c35d9ab3febb46edda0de7a375a8802822a4b6bd3d` |
| `1_reconstruction/figure3_joint_table.csv` | `236c1c881fa31a6e3a1644082f2494cae4fd08b25c4c44b9f7b071d8f2aaed0c` |
| `1_reconstruction/figure3_panel_a_data.csv` | `f51a33505169300a0b82de51512702787811b3a0c9f192f7b7d8e0995537cc49` |
| `1_reconstruction/figure3_reconstructed_series.csv` | `193113b7cb8c51e7c59d6c018d346b5158ad2631b782d6687cd3f905c4fdae43` |
| `3_frequency_analysis/flood_frequency_quantiles_navaluenga.csv` | `2026e189da5c8508f1b1ba74a88fc28e19693edbfb7be9c62b5ada282a1c8d91` |
| `3_frequency_analysis/flood_frequency_diagnostics_navaluenga.csv` | `3a9b95d0f7114808d42940507c414db01256c1fab5d348a3a1af67d043790646` |

They were obtained with NumPy 2.4.4, 2.5.3 and 2.5.5 (the sets listed in
`requirements.txt`). With the lowest versions tested (NumPy 1.26.4, SciPy 1.11.4,
pandas 2.2.3) five of the six tables differ in the last digits of some values: the
largest relative difference is 4 × 10⁻¹⁴.

## Usage

Every command below is given in the folder that holds the script.

```bash
python flood_frequency_pipeline.py --help
python flood_frequency_pipeline.py --version
```

**The whole pipeline.** `--dry-run` prints the three commands that a run would give,
and runs nothing:

```bash
python flood_frequency_pipeline.py --config examples/navaluenga.yaml --dry-run
```

| Option | Meaning |
| --- | --- |
| `--config FILE` | the site configuration |
| `--outdir FOLDER` | folder of the run (default `pipeline_outputs`) |
| `--station-label TEXT` | short name of the station |
| `--station-longname TEXT` | long name of the station |
| `--file-tag TAG` | tag in the names of the stage-3 files: one word |
| `--dry-run` | print the three commands and stop |
| `--keep-earlier-outputs` | leave in the folder of the run the files of an earlier run |
| `--allow-modified-code` | run although the code of a stage differs from its release. Not for results that are to be published |

The three names of the station stand in the `pipeline` block of the configuration, as in
the example, or on the command line, which takes precedence:

```bash
python flood_frequency_pipeline.py --config examples/navaluenga.yaml --outdir runs/named --station-label "Navaluenga (CEDEX 3231)" --station-longname "Navaluenga (CEDEX 3231), río Alberche" --file-tag navaluenga
```

**Options of a stage.** Whatever follows `--reconstruct-opts`, `--screen-opts` or
`--fit-opts` goes to that stage under its own name. This run draws the figure of stage 1
in the format of *Science*, adds the summary table of stage 2, and adds the mosaics and
the run record of stage 3:

```bash
python flood_frequency_pipeline.py --config examples/navaluenga.yaml --outdir runs/with_options --reconstruct-opts --journal science --screen-opts --summary --fit-opts --figure-bbox full --mosaics --run-record
```

A quick trial, with fewer replicates and no figures in stage 3. Its confidence
intervals and p-values are not those of a full run:

```bash
python flood_frequency_pipeline.py --config examples/navaluenga.yaml --outdir runs/trial --fit-opts --B 200 --M 100 --no-figures
```

The same options may stand in the `pipeline` block instead, as lists: for example
`fit_options: ["--figure-bbox", "full", "--mosaics"]`. Options given in both places are
passed one after the other, the block first. The options that the pipeline sets itself
cannot be passed to a stage: its input file, its sheet, its output folder, the names of
the station and the file tag.

The options of each stage are listed by its own help text:

```bash
python flood_frequency_pipeline.py reconstruct --help
python flood_frequency_pipeline.py screen --help
python flood_frequency_pipeline.py fit --help
```

**One stage alone**, with the options of its own script and nothing added. Stage 1 then
writes to `outputs/`:

```bash
python flood_frequency_pipeline.py reconstruct --config examples/navaluenga.yaml
```

**The scripts held in the file.** `stages` lists the release of each and checks that its
code is intact; with `--extract` it writes the three scripts back, byte for byte:

```bash
python flood_frequency_pipeline.py stages
python flood_frequency_pipeline.py stages --extract stage_scripts
```

**Exit status**

| Status | Meaning |
| ---: | --- |
| 0 | the three stages ran and every file of the run was written |
| 2 | the command, the configuration or the code of a stage was refused before any stage started, or a stage refused its input |
| 3 | the three stages ran, but not every file was written: stage 2 did not save its figure because a layout check failed, or a stage could not write a file. The last lines and the run record name the files |
| other | the chain stopped at a stage that failed, with the status of that stage |

**The folder of the run.** Before stage 1 starts, the files that an earlier run left in
the folder under the names of stage outputs are removed, together with its logs and its
run record, so that the folder holds the files of one run. Nothing else is removed, and
the run record lists what was. `--keep-earlier-outputs` leaves everything in place.

## Outputs

```text
pipeline_outputs/
  1_reconstruction/           12 files
  2_screening/                 4 files
  3_frequency_analysis/       15 files
  logs/                        what each stage printed
  pipeline_run_record.json     the record of the run
```

**Stage 1**, with `<prefix>` from the configuration (`figure3` in the example):

| File | Content |
| --- | --- |
| `<prefix>_joint_table.csv`, `.xlsx` | year by year: Q_d, Q_i and the class of the year |
| `<prefix>_reconstructed_series.csv`, `.xlsx` | the reconstructed peaks: median, 95 % prediction interval and Duan-corrected mean |
| `<prefix>_fit_summary.csv`, `.xlsx` | the calibration and its diagnostics, in one record |
| `<prefix>_panel_a_data.csv`, `.xlsx` | the assembled series, as plotted in the first panel of the figure. The `.xlsx` is what stage 2 reads |
| `<prefix>_mosaic.png`, `.pdf`, `.svg` | the figure: the series, the calibration, its residuals and a normal Q-Q plot |
| `<prefix>_mosaic_caption_notes.txt` | statements suggested for the caption |

**Stage 2**

| File | Content |
| --- | --- |
| `ffa_input_bulletin17c.xlsx` | sheet `FFA_input`, one row per hydrological year, which stage 3 reads; sheet `README`; sheet `Full_record_classified` |
| `statistical_screening_mosaic.png`, `.pdf`, `.svg` | the figure: Mann-Kendall, Pettitt and autocorrelation |
| `logs/2_statistical_screening_prior_to_ffa.log` | the report of the screening, which the stage prints |

**Stage 3**, with `<tag>` the file tag (`navaluenga` in the example):

| File | Content |
| --- | --- |
| `flood_frequency_quantiles_<tag>.csv` | the design discharges and the two sets of bounds |
| `flood_frequency_diagnostics_<tag>.csv` | the fit, the low-outlier screen, the tests, the counts and the seeds |
| `flood_frequency_results_<tag>.xlsx` | the same as a workbook. Its sheet `Read me` states the fit in words and its sheet `Provenance` records the run |
| `figure1_flood_frequency_curve_<tag>` | the curve with both intervals |
| `figure_bootstrap_confidence_interval_<tag>`, `figure_stedinger_confidence_interval_<tag>` | the curve with one interval each |
| `figure2_quantile_quantile_diagnostic_<tag>` | the Q-Q diagnostic |

Each figure of stage 3 is written as PNG, PDF and SVG. The workbook holds its derived
columns as formulas: Excel and LibreOffice compute them on opening, and a program that
does not calculate shows them empty.

**The run record**, `pipeline_run_record.json`, holds the release of the script and of
each stage, the three commands, their exit statuses and durations, the versions of the
libraries, the SHA-256 of every file written, the files removed before the run, and the
fit of stage 3 as its diagnostics table gives it.

## What the results are, and are not

These are the limits that the script itself states, in its header and in the header of
each stage.

**The frequency analysis is not Bulletin 17C in full.** Stage 3 is an Expected Moments
Algorithm fit, by default of the two-parameter lognormal distribution (the skew of the
logarithms fixed at zero). It departs from Bulletin 17C (England et al., 2019) in six
ways:

| | This script | Bulletin 17C |
| --- | --- | --- |
| Low floods | Multiple Grubbs-Beck test in one sweep, at the 5 % level; the flagged peaks are censored at the largest of them | two sweeps (appendix 6); the low floods enter as intervals from zero to the smallest retained peak |
| Variance | the factor n/(n − 1), with n the number of records | its own bias-correction factors for the moments (appendix 7) |
| Skew | no regional skew | the station skew is weighted with a regional skew |
| Zero flows | refused, or left out with `--fit-opts --allow-zero-flow-drop` | treated as low floods within the algorithm |
| Confidence intervals | a parametric bootstrap, and a closed form: the confidence limits of Bulletin 17B, appendix 9, which the script and its files name after Stedinger (1983) | its own intervals (appendix 7) |
| Plotting positions | Weibull positions on the whole record | threshold-exceedance positions (appendix 5) |

**The years without a record enter under an assumption.** A gauged year with no record
is taken to lie between zero and Q_pc, a percentile of the observed peaks that the
analyst sets in the configuration (the 80th by default). This is an assumption, not a
measurement. In the worked example it applies to five years. This run gives the analysis
without them:

```bash
python flood_frequency_pipeline.py --config examples/navaluenga.yaml --outdir runs/without_assumed_years --fit-opts --leave-out-type "Censored non-exceedance"
```

**Other limits of stage 3**

- With `--fit-opts --estimate-skew` the skew is estimated and the distribution is the
  log-Pearson Type III. A fit whose upper bound lies below an observation stops the run,
  with status 2. In the worked example it does.
- The run writes two sensitivity fits beside the adopted one: without the low-outlier
  screen, and log-Pearson Type III with the station skew.
- In the frequency curves, interval records are drawn at their conditional mean under
  the fitted curve and years below a bound at their bound. These markers lie close to
  the curve by construction and are not independent evidence of fit.
- The bands are exact at the tabulated return periods and interpolated between them.

**Limits of stage 1**

- The calibration is one regression over every year that has both peaks. A regulated
  station is not split into periods: `regulated: true` only labels the years of the
  transition.
- The central value of a reconstructed year is the back-transformed median, the centre
  of its 95 % prediction interval. The Duan-corrected mean is kept in a column of its own.
- A reconstructed year whose daily-mean peak lies above the largest of the calibration is
  an extrapolation. It is flagged in the figure and in the table.
- A palaeoflood enters as the min-max envelope given in the configuration. It is not a
  confidence interval.
- Stage 1 makes no frequency analysis.

**Limits of stage 2**

- The three analyses use the observed years, and the observed with the reconstructed
  years. Palaeofloods, the years of a perception window and the years without a record
  carry no value there: they enter only the workbook for stage 3.
- The whiskers of the Mann-Kendall panel are bands expected without a trend, obtained by
  resampling blocks of years. They are not confidence intervals of the estimate.
- For reconstructed years the Mann-Kendall test is also made on their intervals; the
  variance that it uses for overlapping intervals is an approximation of the script.
- The record needs at least 10 observed years.
- If the figure fails one of its layout checks it is not saved, and the run ends with
  status 3. The workbook and the report are written in every case.

The journals named in the stage-1 section of the file (*Nature*, *Science*, *PNAS*,
*Scientific Data*) are named for the format of its figure and for the manuscript that
the code accompanies. They say nothing about the method.

## Reproducibility and tests

- The results depend on the inputs, the options, the seeds and the versions of the
  libraries. The seeds are 42 in stage 2 and 20260522 in stage 3 (`--screen-opts --seed N`,
  `--fit-opts --seed N`). The results of stage 3 do not depend on the number of worker
  processes.
- The CSV tables are the files to compare between runs. The `.xlsx` files differ from run
  to run in what they record of the run (its time, or the checksum of the file that they
  read), not in their values. The figures depend on the release of Matplotlib and on the
  fonts installed, and their PNG and PDF files can differ between two installations with
  the same Matplotlib.
- The worked example was run from start to end on Linux (x86-64) with Python 3.11, 3.12,
  3.13 and 3.14: with the lowest versions of `requirements.txt`, with the newest ones
  that pip installed on 27 December 2026, and with sets in between. `requirements.txt`
  lists them all.
- The single file was compared with the three scripts run one after another, each from
  its own file, in 20 runs with different options: 1,151 comparisons of files, consoles
  and exit statuses, none different.
- Not tested: Windows and macOS.

## Rebuilding and tests

**Rebuilding.** The stage sections of the file are not edited by hand. When a stage
script changes, `build_flood_frequency_pipeline.py` assembles the file again from the
three scripts, and writes nothing unless the assembled file gives each script back byte
for byte. After `stages --extract stage_scripts` (under [Usage](#usage)), this command
assembles the file from the scripts that it gave back. The result,
`rebuilt/flood_frequency_pipeline.py`, is byte-identical to the file:

```bash
python build_flood_frequency_pipeline.py --template flood_frequency_pipeline.py --reconstruct stage_scripts/reconstruct_peaks.py --screen stage_scripts/statistical_screening_prior_to_ffa.py --fit stage_scripts/ema_ffa.py --output rebuilt/flood_frequency_pipeline.py
```

**Tests.** `test_flood_frequency_pipeline.py` holds 138 tests of the part of the file
that runs the stages, and of the two tools. They use synthetic records and no real
data, and take about three minutes. The method of each stage is tested by the test
suite of its own script, which is not in this repository.

```bash
pip install -r requirements-dev.txt
pytest -q test_flood_frequency_pipeline.py
```

**The same results as the three scripts.** `check_flood_frequency_pipeline.py` runs a
station three ways and compares every file: through this file; through the three
scripts one after another, each from its own file; and through scripts 2 and 3 on the
files that this file handed on. With a synthetic station it needs no data. It empties
its folder (`--workdir`) before it starts, so the folder must be new, empty or that of
an earlier check; any other folder is refused. The check ends with the line
`RESULT: every comparison passed`:

```bash
python check_flood_frequency_pipeline.py --pipeline flood_frequency_pipeline.py --reconstruct stage_scripts/reconstruct_peaks.py --screen stage_scripts/statistical_screening_prior_to_ffa.py --fit stage_scripts/ema_ffa.py --synthetic A --workdir check_synthetic
```

## Licence

MIT, copyright (c) 2026 Jose Maria Bodoque. See [`LICENSE`](LICENSE). The licence covers
the code: the whole of `flood_frequency_pipeline.py`, its three stage sections included,
and the other program files of this repository. The two gauging files in `data/` are not
under it. They are the Ministry's, with terms of their own: see
[`data/DATA.md`](data/DATA.md).

## Author and citation

Jose Maria Bodoque (ORCID
[0000-0002-7865-5141](https://orcid.org/0000-0002-7865-5141)), Department of Mining and
Geological Engineering, University of Castilla-La Mancha (UCLM), Spain.

Repository: <https://github.com/Jota05101973/Integrated-Flood-Risk-Management-UCLM>.

`CITATION.cff` holds the citation, and GitHub shows it under *Cite this repository*. A
DOI will be assigned with the archived release. [`CHANGELOG.md`](CHANGELOG.md) lists
what changed from release to release.

## Funding

This work was funded by the Spanish Ministry of Science and Innovation
(MCIN/AEI/10.13039/501100011033) and by "ERDF A way of making Europe" through the
ENGAGEMENT project (PID2023-151292OB-I00).

## References

The header of each stage in the file lists the references of its method. Those named
above:

- England, J.F., Jr., Cohn, T.A., Faber, B.A., Stedinger, J.R., Thomas, W.O., Jr.,
  Veilleux, A.G., Kiang, J.E., Mason, R.R., Jr. (2019). Guidelines for determining flood
  flow frequency — Bulletin 17C (ver. 1.1, May 2019; first released 2018). U.S.
  Geological Survey Techniques and Methods, book 4, chap. B5.
  <https://doi.org/10.3133/tm4B5>
- Interagency Advisory Committee on Water Data (1982). Guidelines for determining flood
  flow frequency: Bulletin 17B of the Hydrology Subcommittee. U.S. Geological Survey,
  Reston, Virginia.
- Stedinger, J.R. (1983). Confidence intervals for design events. Journal of Hydraulic
  Engineering 109(1), 13–27. <https://doi.org/10.1061/(ASCE)0733-9429(1983)109:1(13)>
