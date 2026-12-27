# Changelog

Releases of `flood_frequency_pipeline.py`. The file holds three stage scripts, and each
has release notes of its own in the header of its section. The entries below give, for
each release of the file, the releases of the scripts that it holds and what changed in
the part of the file that runs them. C marks a correction and D a change of
documentation, as in the scripts.

## 1.1.1 — 27 December 2026

Documentation only. No statement of the pipeline part or of a stage section changed, and
the stage scripts held are those of 1.1.0, byte for byte. The first public release.

- D. Head of the file: `SPDX-License-Identifier: MIT` and the copyright line, so that
  the licence is stated once for the whole file. Until now only the section of stage 1
  named a licence.
- D. Header: the author as Jose Maria Bodoque, the licence, the address of this
  repository and the funding. The header of each stage section stays that of its
  script, and so still names the repository of stage 1.
- Repository: the two gauging files of the worked example are now in `data/`, with
  their source and terms in `data/DATA.md`; `README.md` gained a section on funding.
- `test_flood_frequency_pipeline.py`: one test added, of the licence line (138 in all).

## 1.1.0 — 26 December 2026

No change to the method or to any number. With the same libraries, the six CSV tables of
the worked example are byte-identical to those of 1.0.0.

**Stage scripts held:** `reconstruct_peaks.py` 5.0.2 (was 5.0.1),
`statistical_screening_prior_to_ffa.py` 6.1.3 (was 6.1.2), `ema_ffa.py` 4.15.1
(was 4.15.0).

### What a run does differently

- **The folder of the run holds the files of one run.** Before stage 1 starts, the files
  that an earlier run left in the folder under the names of stage outputs are removed,
  with its logs and its run record. Nothing else is removed, and nothing at all when the
  command is refused or with `--dry-run`. A file that cannot be removed stops the run
  before stage 1. The new option `--keep-earlier-outputs` leaves everything in place, as
  1.0.0 did.
- **Every file of a stage is checked by name** when the stage has ended. A missing file
  that the next stage reads stops the chain, as before. Any other missing file is named
  on the console and in the run record, and the run ends with status 3.
- **Exit status 3** meant *the three stages ran, but stage 2 did not save its figure*.
  It now means *the three stages ran, but not every file of the run was written*.
- **The three words that go into file names are checked before any stage starts:** the
  prefix of the configuration, `--basename` of stage 2 and the file tag. Each must be
  one word, without spaces or path separators. A prefix or a basename with a space in
  it, accepted until now, is refused.

### Added

- The run record lists, for each stage, the files required, missing and optional; the
  files removed before the run and those in the folder that are not of the run; the fit
  of stage 3 as its diagnostics table gives it; and a paragraph on the limits of the
  method.
- Header of the file: the sections *The folder of the run* and *What the results are,
  and are not*.
- The pipeline part names the releases of the stage scripts for which it was written
  (`KNOWN_STAGE_RELEASES`).

### In the stage scripts

- `ema_ffa.py` 4.15.1
  - C1. What `--leave-out-type` and `--regime` leave of the input table is checked
    before the fit: at least two different exact peaks. Through 4.15.0 such a run went
    into the fit and ended there, in a general message or a traceback.
  - C2. Every file of a run is required or optional (optional: the PDF of a mosaic,
    which needs pypdf). A run that cannot write a required file names it and ends with
    exit status 3. Through 4.15.0 a workbook that could not be saved left a warning and
    exit status 0.
  - D1. The sheet `Read me` of the results workbook states the run in words: the
    distribution fitted, the records and the assumptions on those that are not exact
    peaks, the low-outlier screen, the support check, the replicates lost, the
    sensitivity runs and the departures from Bulletin 17C. With `--run-record` the JSON
    file holds the same statements and the list of files expected and written.
  - D2. Header and `--help`: the above, and the exit statuses.
- `reconstruct_peaks.py` 5.0.2. `output.prefix` of the configuration is checked: one
  word, not empty, without white space or path separators. Through 5.0.1 a prefix such
  as `../other/run` wrote every file outside the output folder.
- `statistical_screening_prior_to_ffa.py` 6.1.3
  - C36. `--basename` is checked by the same rule.
  - D12. Docstring.

### Tools of the repository

- `build_flood_frequency_pipeline.py` 1.1.0 refuses to assemble the file with a release
  of a stage script other than those named in `KNOWN_STAGE_RELEASES`.
- `test_flood_frequency_pipeline.py`: 81 tests in 1.0.0, 132 in 1.1.0. The new ones run
  the whole chain on small synthetic records: a filter that leaves too few records, a
  zero flow, a fixed skew other than zero, and a workbook that cannot be written.
- 27 December 2026, the script unchanged: `check_flood_frequency_pipeline.py` takes as
  `--workdir` only a folder that is new, empty or that of an earlier check. Until then
  it emptied whatever folder it was given. Five tests of this were added (137 in all).

## 1.0.0 — 26 December 2026

First release of the single file. Not published.

**Stage scripts held:** `reconstruct_peaks.py` 5.0.1,
`statistical_screening_prior_to_ffa.py` 6.1.2, `ema_ffa.py` 4.15.0.

- The three scripts stand in the file as they stand in their own files, each in a
  section of its own, and each runs in a process of its own. `stages` lists them and
  checks that their code is intact; `stages --extract` writes them back, byte for byte.
- One command runs the three stages in order. Stage 1 writes to `1_reconstruction/`,
  stage 2 to `2_screening/` and stage 3 to `3_frequency_analysis/`; stages 2 and 3 read
  the file that the stage before them wrote; the station is named once.
- Any option of a stage is passed to it under its own name after `--reconstruct-opts`,
  `--screen-opts` or `--fit-opts`, or from a `pipeline` block of the site configuration.
- The one default of a stage that the pipeline replaces: the README sheet of the stage-2
  workbook names the distribution that stage 3 fits.
- A run leaves a log for each stage and a run record with the three commands, their
  exit statuses and durations, the library versions and the SHA-256 of every file.
- `--dry-run` prints the three commands and runs nothing. A run on stage code that
  differs from its release is refused unless `--allow-modified-code` is given.
