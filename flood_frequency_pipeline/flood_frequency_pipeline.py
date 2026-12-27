#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jose Maria Bodoque
"""
flood_frequency_pipeline.py -- from the gauging record to the flood-frequency
curve: the three stages of the pipeline in one file and one command.

Purpose
-------
Runs, one after another, the three scripts of the peak-flow pipeline. This
file holds the three of them in full:

  1. reconstruct  reconstruct_peaks.py
                  rebuilds the annual instantaneous peaks of a gauging
                  station from its daily-mean peaks (log-log calibration,
                  95 % prediction intervals, palaeoflood and perception
                  window) and writes tables and a figure;
  2. screen       statistical_screening_prior_to_ffa.py
                  screens that series for trend (Mann-Kendall, Theil-Sen),
                  shift (Pettitt) and serial dependence (gap-aware
                  autocorrelation) and writes the Bulletin 17C / EMA input
                  workbook;
  3. fit          ema_ffa.py
                  screens low outliers, fits the frequency curve by the
                  Expected Moments Algorithm and writes design discharges
                  with confidence intervals, goodness-of-fit tests,
                  sensitivities, figures and a results workbook.

Each stage reads what the stage before it wrote:
  stage 1  ->  <prefix>_panel_a_data.xlsx, sheet panel_a_data  ->  stage 2
  stage 2  ->  ffa_input_bulletin17c.xlsx, sheet FFA_input     ->  stage 3

Author       Jose Maria Bodoque
ORCID        https://orcid.org/0000-0002-7865-5141
Affiliation  Department of Mining and Geological Engineering,
             University of Castilla-La Mancha (UCLM), Spain
Licence      MIT. Copyright (c) 2026 Jose Maria Bodoque. The licence covers
             the whole of this file, the three stage sections included; its
             text is in the LICENSE file distributed with this script.
Repository   https://github.com/Jota05101973/Integrated-Flood-Risk-Management-UCLM
DOI          to be assigned with the archived release
Funding      Spanish Ministry of Science and Innovation
             (MCIN/AEI/10.13039/501100011033) and "ERDF A way of making
             Europe", through the ENGAGEMENT project (PID2023-151292OB-I00).

The header of each stage section is that of its script, word for word, and
names the author, the repository and the licence as that script does. For
this file, the lines above hold.

What this file is
-----------------
PART 0 is the pipeline itself: it checks the command line, clears the folder
of the run of the files of an earlier run, starts the stages in order, hands
each one the file that the stage before it wrote, checks that each stage
wrote its files, and keeps the record of the run. It computes nothing. The
three sections that follow hold the stage scripts as they stand in their own
files; no statement of them was rewritten, and the method, the defaults, the
seeds and the texts of each stage are those of its script. The command
    python flood_frequency_pipeline.py stages
lists the release of each stage held here and checks that its code is
intact; with --extract FOLDER it writes the three scripts back, byte for
byte.

Each stage runs in a process of its own: the file starts itself once per
stage. The three scripts were not written to share a process: each has its
own main(), reads the command line and may end the process itself; each
sets Matplotlib in its own way (stage 1 when it is loaded, with the logging;
stages 2 and 3 also set the console); and the worker processes of stage 3
may load the starting file anew. In separate processes none of the stages
can affect another, and each runs exactly as its own script does.

Usage
-----
The whole pipeline (the word "run" may be left out):
    python flood_frequency_pipeline.py run --config SITE.yaml \\
        --outdir OUT --station-label "Navaluenga (CEDEX 3231)" \\
        --station-longname "Navaluenga (CEDEX 3231), río Alberche" \\
        --file-tag navaluenga

    --config FILE            the site configuration of stage 1 (YAML). It
                             names the station, its two input series, the
                             palaeoflood and perception window and the
                             prefix of the stage-1 files.
    --outdir FOLDER          folder of the run (default pipeline_outputs)
    --station-label TEXT     short station name (stage 3: console banner and
                             workbook titles)
    --station-longname TEXT  long station name (stage 2: report and
                             workbook; stage 3: Read-me sheet)
    --file-tag TAG           tag in the names of the stage-3 files
    --dry-run                print the three commands and stop
    --keep-earlier-outputs   leave in the folder of the run the files that
                             an earlier run wrote there (see "The folder of
                             the run" below)
    --allow-modified-code    run although a stage section differs from the
                             release recorded for it (not for results that
                             are to be published)
    --version, --help

Any option of a stage is passed to it, under its own name, after one of
three markers:
    --reconstruct-opts ...   options of reconstruct_peaks.py
    --screen-opts ...        options of statistical_screening_prior_to_ffa.py
    --fit-opts ...           options of ema_ffa.py
for example
    ... --file-tag navaluenga \\
        --reconstruct-opts --journal science \\
        --screen-opts --summary \\
        --fit-opts --figure-bbox full --mosaics --run-record
The options that the pipeline sets itself cannot be passed this way: the
input file, the sheet and the output folder of each stage, the station
names and the file tag.

The four values above and the stage options may instead be written once in
the site configuration, in a block that stage 1 does not read:
    pipeline:
      outdir: OUT
      station_label: "Navaluenga (CEDEX 3231)"
      station_longname: "Navaluenga (CEDEX 3231), río Alberche"
      file_tag: navaluenga
      fit_options: ["--figure-bbox", "full", "--mosaics"]
(likewise screen_options and reconstruct_options). The command line takes
precedence over the block; stage options given in both places are passed
one after the other, the block first.

One stage alone, with the options of its own script and nothing added:
    python flood_frequency_pipeline.py reconstruct --config SITE.yaml
    python flood_frequency_pipeline.py screen --xlsx TABLE.xlsx --outdir OUT
    python flood_frequency_pipeline.py fit --xlsx WORKBOOK.xlsx ...
    python flood_frequency_pipeline.py fit --help

What the pipeline adds to the stages
------------------------------------
Only what the chain needs. Each stage runs with the defaults of its own
script, except that
  - stage 1 writes to OUT/1_reconstruction, stage 2 to OUT/2_screening and
    stage 3 to OUT/3_frequency_analysis;
  - stages 2 and 3 read the file written by the stage before them;
  - the station is named once and passed to stages 2 and 3;
  - the distribution named in the README of the stage-2 workbook is the one
    that stage 3 fits: the two-parameter lognormal (--distribution ln2)
    unless stage 3 is asked to estimate the skew or to fix it at a value
    other than zero (--distribution lp3). By itself, stage 2 names lp3
    unless told otherwise; this is the one default of a stage that the
    pipeline replaces. An explicit --distribution after --screen-opts is
    kept, with a warning if it does not match.
The pipeline also checks, before any stage starts, the three words that go
into file names (the prefix of the stage-1 files in the configuration,
--basename of stage 2 and the file tag): each must be one word without
spaces or path separators, so that no file is written outside the folder of
the run. And after each stage it checks that the stage wrote every file
that it writes with the options given, by name.

The folder of the run
---------------------
After a run, the folder of the run holds the files of that run. Before the
first stage starts, the pipeline removes what an earlier run left there
under the names that the stages give their files: in each of the three
stage folders, the files that the stage can write with this prefix,
basename and file tag (whatever the options of the earlier run were), the
three logs and the run record. Nothing else is removed, and nothing at all
when the command line or the configuration is refused. The run record
lists what was removed, and any file in the stage folders that this run did
not write (a file with another prefix or tag, or one put there by hand).
A file that cannot be removed, because another program has it open, stops
the run before any stage starts: the stage could not have replaced it.
--keep-earlier-outputs leaves everything in place, as release 1.0.0 did;
a file of the earlier run that this run does not replace then stays beside
the new ones, and the run record lists it.

Four things read differently from a run of the scripts by hand, and none is
a result. The SHA-256 that stage 3 records as that of "the script" (console,
sheet Provenance, run record) is that of this file, the file that ran. A
Python warning or traceback names this file and its line, which is the line
of the stage script plus the offset given at the head of the section. Stage
1 looks for the two input files named in the configuration in the folder
given by PEAK_INPUT_DIR, in ./data, in data/ beside the script, beside the
script and in the working folder, in that order: "the script" is here this
file. And in a run of the whole pipeline, what a stage prints on either of
its output streams reaches the console through the standard output of the
pipeline, and the log of the stage. The stage writes it in UTF-8: a
character that the console cannot show appears there as an escape (\\u221a)
where stage 2 by itself writes a stand-in (sqrt), and in the log as written.

Requirements
------------
Those of the three scripts: Python 3.11 or later with numpy, scipy, pandas,
matplotlib, openpyxl, lxml and PyYAML; pypdf for the PDF mosaics of stage 3
(--fit-opts --mosaics). Nothing else.

Outputs
-------
  OUT/1_reconstruction/        the files of stage 1
  OUT/2_screening/             the files of stage 2
  OUT/3_frequency_analysis/    the files of stage 3
  OUT/logs/                    what each stage printed, in UTF-8 (the report
                               of stage 2 is the second of the three files)
  OUT/pipeline_run_record.json this script and the release of each stage,
                               the three commands, their exit statuses and
                               durations, the library versions, the SHA-256
                               of every file written, the files that each
                               stage was to write and those that it did
                               not, the files removed before the run and
                               those in the folder that are not of this
                               run, and the fit of stage 3 as its
                               diagnostics file gives it (distribution,
                               records, low-outlier screen, upper bound,
                               convergence and replicates lost)

What the results are, and are not
---------------------------------
The fit of stage 3 is an Expected Moments Algorithm fit, by default of the
two-parameter lognormal distribution. It is not Bulletin 17C (England et
al., 2019) in full: ema_ffa.py runs the low-outlier test in one sweep at
the 5 % level, where the Bulletin runs two sweeps; it applies the factor
n/(n-1) to the variance, where the Bulletin defines its own bias-correction
factors; it uses no regional skew; it refuses zero flows; and its
confidence intervals are a parametric bootstrap and the closed form of
Bulletin 17B, appendix 9 (Stedinger, 1983), not those of Bulletin 17C. The
gauged years without a record enter the fit as 'Censored non-exceedance'
years, assumed to lie below the threshold set in stage 1: an assumption,
not a measurement (--fit-opts --leave-out-type "Censored non-exceedance"
gives the analysis without it). The header of the stage-3 section gives
the full statement and the references; the sheet 'Read me' of the stage-3
workbook states, for each run, the distribution fitted, how the records
that are not exact peaks entered, the low-outlier screen, the support
check, the replicates lost and the sensitivity runs. The journals named in
the stage-1 section (Nature, Science, PNAS, Scientific Data) are named for
the format of its figure and for the manuscript that the code accompanies;
they say nothing about the method.

Exit status
-----------
  0  the three stages ran and every file of the run was written;
  2  the command line, the configuration or the stage code was refused
     before any stage started (a file of an earlier run that cannot be
     removed included), or a stage refused its input;
  3  the three stages ran, but not every file of the run was written: stage
     2 did not save its figure because a layout check failed (its workbook
     and report were written), or a stage could not write a file (stage 3
     then ends with 3 itself); the last lines and the run record name the
     files;
  otherwise the chain stopped at a stage that failed, and the exit status
  is that of the stage (1 if stage 1 or 2 gave 3, or ended without writing
  the file that the next stage reads; 127 if the stage could not be
  started; 128 + N if signal N ended it).

Reproducibility
---------------
The results are those of the three scripts: a function of the inputs, the
options, the seeds of stages 2 and 3 (--screen-opts --seed N, --fit-opts
--seed N) and the versions of the libraries, which the run record lists
(they can change the last digits of a value and the rendering of a figure).
The docstring of each section says what its stage records and which files
are byte-stable.

Rebuilding
----------
The stage sections are not edited here. When a stage script changes, the
file is assembled again from the three scripts:
    python build_flood_frequency_pipeline.py \\
        --template flood_frequency_pipeline.py \\
        --reconstruct reconstruct_peaks.py \\
        --screen statistical_screening_prior_to_ffa.py \\
        --fit ema_ffa.py --output flood_frequency_pipeline.py
"""
from __future__ import annotations

import os as _pipeline_os
import sys as _pipeline_sys

# The part of this file that runs in the present process. Empty: PART 0, the
# pipeline. "reconstruct", "screen" or "fit": the section of that stage, and
# nothing else, exactly as the stage's own script runs. PART 0 sets the
# variable when it starts a stage in a process of its own; it is not meant to
# be set by hand.
_PIPELINE_STAGE_VARIABLE = "FLOOD_FREQUENCY_PIPELINE_STAGE"
_PIPELINE_STAGE = _pipeline_os.environ.get(_PIPELINE_STAGE_VARIABLE, "")
_PIPELINE_STAGE_SCRIPTS = {
    "reconstruct": "reconstruct_peaks.py",
    "screen": "statistical_screening_prior_to_ffa.py",
    "fit": "ema_ffa.py",
}
if _PIPELINE_STAGE and _PIPELINE_STAGE not in _PIPELINE_STAGE_SCRIPTS:
    raise SystemExit(
        f"{_PIPELINE_STAGE_VARIABLE} holds {_PIPELINE_STAGE!r}; it is set by "
        "flood_frequency_pipeline.py itself and must not be set by hand.")
if _PIPELINE_STAGE and _pipeline_sys.argv:
    # A stage names itself in its messages as its own script does.
    _pipeline_sys.argv[0] = _PIPELINE_STAGE_SCRIPTS[_PIPELINE_STAGE]
del _pipeline_os, _pipeline_sys


# =============================================================================
# PART 0 -- THE PIPELINE
# =============================================================================
if not _PIPELINE_STAGE:
    import argparse
    import ast
    import csv
    import difflib
    import hashlib
    import io
    import json
    import locale
    import os
    import platform
    import shlex
    import subprocess
    import sys
    import time
    import tokenize
    from pathlib import Path

    PIPELINE_NAME = "flood_frequency_pipeline.py"
    PIPELINE_VERSION = "1.1.1"
    PIPELINE_DATE = "2026-12-27"

    # The release of each stage held in this file. Written by
    # build_flood_frequency_pipeline.py from the three scripts; not edited by
    # hand. "first_line" is the line of this file that holds line 1 of the
    # script, so that line L of this file is line L - first_line + 1 of it.
    # >>>>> STAGE INVENTORY BEGIN >>>>>
    STAGES = (
        {"key": "reconstruct", "number": 1,
         "script": "reconstruct_peaks.py",
         "version": "5.0.2",
         "source_sha256":
             "3815466af801686f74046b3ac6d6808928a66c5b4ce890f89827928014f25574",
         "source_lines": 2548, "first_line": 1568,
         "options": (
             "--qd-file", "--qd-xml", "--qi-file", "--qi-xml", "--outdir",
             "--journal", "--eps", "--config", "--version",
         )},
        {"key": "screen", "number": 2,
         "script": "statistical_screening_prior_to_ffa.py",
         "version": "6.1.3",
         "source_sha256":
             "cdb373cf688873d22d988933fbe06730d8b479c5c7602ee14f9988a1fd1b7f83",
         "source_lines": 2954, "first_line": 4130,
         "options": (
             "--xlsx", "--sheet", "--outdir", "--basename", "--station",
             "--distribution", "--seed", "--n-boot", "--n-mi", "--n-perm",
             "--summary", "--allow-overlap", "--version",
         )},
        {"key": "fit", "number": 3,
         "script": "ema_ffa.py",
         "version": "4.15.1",
         "source_sha256":
             "34171fd887369c45f351fc1ed43345b8ddd987505de43a5c2f22447372690259",
         "source_lines": 6875, "first_line": 7098,
         "options": (
             "--version", "--xlsx", "--sheet", "--B", "--M", "--seed",
             "--outdir", "--skip-gof", "--skip-bootstrap", "--no-figure1",
             "--no-figures", "--no-xlsx", "--verbose", "--return-periods",
             "--return-periods-paper", "--allow-zero-flow-drop",
             "--no-stedinger-ci", "--workers", "--ema-max-iter", "--regime",
             "--no-mgbt-sensitivity", "--station-label", "--station-longname",
             "--file-tag", "--fix-skew", "--estimate-skew",
             "--override-support-stop", "--fig-width-mm", "--figure-bbox",
             "--fig-height-mm", "--mosaics", "--leave-out-type",
             "--run-record",
         )},
    )
    # <<<<< STAGE INVENTORY END <<<<<

    STAGE_KEYS = ("reconstruct", "screen", "fit")
    OPTION_MARKERS = {
        "--reconstruct-opts": "reconstruct",
        "--screen-opts": "screen",
        "--fit-opts": "fit",
    }
    # Options that the pipeline sets itself and a stage may not be given.
    MANAGED_OPTIONS = {
        "reconstruct": ("--config", "--outdir"),
        "screen": ("--xlsx", "--sheet", "--outdir", "--station"),
        "fit": ("--xlsx", "--sheet", "--outdir", "--station-label",
                "--station-longname", "--file-tag"),
    }
    STAGE_FOLDERS = {
        "reconstruct": "1_reconstruction",
        "screen": "2_screening",
        "fit": "3_frequency_analysis",
    }
    PIPELINE_BLOCK_KEYS = (
        "outdir", "station_label", "station_longname", "file_tag",
        "reconstruct_options", "screen_options", "fit_options")
    OWN_OPTIONS = ("--config", "--outdir", "--station-label",
                   "--station-longname", "--file-tag", "--dry-run",
                   "--keep-earlier-outputs", "--allow-modified-code",
                   "--version", "--help")
    DEFAULT_OUTDIR = "pipeline_outputs"
    RUN_RECORD_NAME = "pipeline_run_record.json"
    # File that stage 2 writes for stage 3 (the name is fixed in its script).
    SCREENING_WORKBOOK = "ffa_input_bulletin17c.xlsx"
    # Stage 2 ends with this status when its figure fails a layout check; its
    # workbook and report are written all the same.
    SCREEN_FIGURE_NOT_SAVED = 3
    # What run_stage_logged() returns when the stage process could not be
    # started at all (the status that a shell gives to a missing command).
    STAGE_NOT_STARTED = 127
    # Stage 3 ends with this status when its analysis was done but a file of
    # the run could not be written (ema_ffa.py 4.15.1).
    FIT_FILE_NOT_WRITTEN = 3
    # Exit status of the pipeline when the three stages ran but not every
    # file of the run was written.
    RUN_INCOMPLETE = 3

    # What the pipeline knows about the stages beyond their options: the
    # names of the files that each stage writes and the options that add or
    # drop one (stage_outputs), the default basename of the stage-2 figure,
    # the rows of the stage-3 diagnostics file (FIT_SUMMARY_KEYS) and the
    # notes on the method of stage 3 (METHOD_LIMITS). All of it was written
    # for the releases named here. build_flood_frequency_pipeline.py refuses
    # to assemble this file with another release of a stage until these
    # have been checked against it and its number entered here.
    KNOWN_STAGE_RELEASES = {"reconstruct": "5.0.2", "screen": "6.1.3",
                            "fit": "4.15.1"}
    SCREEN_FIGURE_DEFAULT = "statistical_screening_mosaic"
    # Rows of flood_frequency_diagnostics_<tag>.csv that the run record
    # repeats: what was fitted, on which records, the low-outlier screen,
    # the upper bound of the fitted curve, convergence and replicates lost,
    # goodness of fit, and which sensitivity fits were computed.
    FIT_SUMMARY_KEYS = (
        "skew_treatment", "gamma_fixed_value", "gamma_skew", "mu_log10",
        "sigma_log10", "n_systematic", "n_intervals", "n_nonexceedance",
        "n_zero_flow_systematic_dropped", "n_total", "record_types_left_out",
        "n_records_left_out", "regime_filter", "mgb_alpha",
        "mgb_threshold_cms", "n_censored_by_mgb", "lp3_upper_bound_cms",
        "converged", "gamma_clip_events_main_fit", "bootstrap_B_requested",
        "bootstrap_B_effective", "bootstrap_n_exceptions",
        "bootstrap_n_nonconverged", "bootstrap_n_recovered_by_retry",
        "M_GOF_effective", "gof_n_exceptions", "gof_n_nonconverged", "p_AD",
        "p_KS", "mgbt_sensitivity_computed", "gamma_unscreened",
        "gamma_lp3_station_screened", "gamma_lp3_station_unscreened")
    METHOD_LIMITS = (
        "The fit of stage 3 (ema_ffa.py) is an Expected Moments Algorithm "
        "fit, by default of the two-parameter lognormal distribution. It is "
        "not Bulletin 17C (England et al., 2019) in full: the low-outlier "
        "test is run in one sweep at the 5 % level, not in the two sweeps "
        "of the Bulletin; the variance takes the factor n/(n-1), not the "
        "bias-correction factors of the Bulletin; no regional skew is used; "
        "zero flows are refused; and the confidence intervals are a "
        "parametric bootstrap and the closed form of Bulletin 17B, appendix "
        "9 (Stedinger, 1983), not those of Bulletin 17C. The gauged years "
        "without a record enter as 'Censored non-exceedance' years, assumed "
        "to lie below the threshold set in stage 1: an assumption, not a "
        "measurement. The sheet 'Read me' of the stage-3 workbook states, "
        "for this run, the distribution fitted, how the records that are "
        "not exact peaks entered, the low-outlier screen, the support "
        "check, the replicates lost and the sensitivity runs; the header of "
        "ema_ffa.py gives the references.")

    # How a stage script stands in its section. Every line is moved four
    # columns to the right, so that it lies inside the "if" of the section.
    # The lines of a text that spans several lines are left where they are
    # (moving them would change the text), except in docstrings, which no
    # stage reads. The line that must open a file, "from __future__ import
    # annotations", stands once at the top of this file and is marked in the
    # section. recover_stage_source() undoes all of it.
    SECTION_BEGIN = "# >>>>> STAGE SECTION BEGIN: {key} >>>>>"
    SECTION_END = "# <<<<< STAGE SECTION END: {key} <<<<<"
    SECTION_GUARD = 'if _PIPELINE_STAGE == "{key}":'
    INDENT = "    "
    FUTURE_LINE = "from __future__ import annotations"
    FUTURE_MOVED = ("# from __future__ import annotations"
                    "   (moved to the top of this file)")

    class PipelineError(Exception):
        """A fault that stops the pipeline before a stage is started. main()
        prints the message and ends with exit status 2."""

    # -------------------------------------------------------------------------
    # 0.1  The stage code held in this file
    # -------------------------------------------------------------------------
    def stage(key):
        """The inventory entry of a stage."""
        for entry in STAGES:
            if entry["key"] == key:
                return entry
        raise PipelineError(
            f"this file holds no stage '{key}'. It has not been assembled: "
            "see 'Rebuilding' in the header.")

    def own_path():
        return Path(os.path.abspath(__file__))

    def own_text():
        """This file as text, with line ends read as written on any system."""
        with open(own_path(), "r", encoding="utf-8", newline=None) as handle:
            return handle.read()

    def sha256_of_file(path):
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def section_lines(text, key):
        """(lines of the section of a stage, number of its first line)."""
        lines = text.split("\n")
        try:
            begin = lines.index(SECTION_BEGIN.format(key=key))
            end = lines.index(SECTION_END.format(key=key), begin)
            guard = lines.index(SECTION_GUARD.format(key=key), begin, end)
        except ValueError:
            raise PipelineError(
                f"the section of stage '{key}' was not found in "
                f"{own_path().name}; the file has been altered.") from None
        return lines[guard + 1:end], guard + 2

    def rows_inside_strings(text):
        """{row: start of the text} for every row that continues a text
        (string literal) begun on an earlier row."""
        rows = {}
        depth, opened = 0, None
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            name = tokenize.tok_name[tok.type]
            if name == "STRING":
                for row in range(tok.start[0] + 1, tok.end[0] + 1):
                    rows[row] = tok.start
            elif name in ("FSTRING_START", "TSTRING_START"):
                if depth == 0:
                    opened = tok.start
                depth += 1
            elif name in ("FSTRING_END", "TSTRING_END"):
                depth -= 1
                if depth == 0:
                    for row in range(opened[0] + 1, tok.end[0] + 1):
                        rows[row] = opened
        return rows

    def docstring_starts(text, inside_guard):
        """Starts (row, column) of the docstrings of a script: the text that
        opens the module, a class or a function. inside_guard: the text is a
        section, its statements lying inside one leading 'if'."""
        tree = ast.parse(text)
        bodies = [tree.body[0].body if inside_guard else tree.body]
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)):
                bodies.append(node.body)
        starts = set()
        for body in bodies:
            first = body[0] if body else None
            if (isinstance(first, ast.Expr)
                    and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                starts.add((first.value.lineno, first.value.col_offset))
        return starts

    def recover_stage_source(text, key):
        """The script of a stage as it was before it was placed in this
        file, from the text of this file."""
        body, _ = section_lines(text, key)
        wrapped = "if True:\n" + "\n".join(body) + "\n"
        try:
            in_string = rows_inside_strings(wrapped)
            docstrings = docstring_starts(wrapped, inside_guard=True)
        except (SyntaxError, tokenize.TokenError) as exc:
            raise PipelineError(
                f"the section of stage '{key}' cannot be read as Python "
                f"[{type(exc).__name__}: {exc}]; it has been altered.") from None
        out = []
        for index, line in enumerate(body):
            row = index + 2                      # row 1 is the 'if True:'
            if line == INDENT + FUTURE_MOVED:
                out.append(FUTURE_LINE)
            elif not line.strip():
                out.append(line)
            elif row in in_string and in_string[row] not in docstrings:
                out.append(line)
            elif line.startswith(INDENT):
                out.append(line[len(INDENT):])
            else:
                raise PipelineError(
                    f"line {index + 1} of the section of stage '{key}' is "
                    "not indented; the section has been altered.")
        return "\n".join(out) + "\n"

    def verify_stage_code(text=None):
        """Compare the code of each section with the release recorded for
        it. Returns one dict per stage: key, ok, sha256 (None when the
        section cannot be read) and message."""
        text = own_text() if text is None else text
        results = []
        for entry in STAGES:
            try:
                source = recover_stage_source(text, entry["key"])
            except PipelineError as exc:
                results.append({"key": entry["key"], "ok": False,
                                "sha256": None, "message": str(exc)})
                continue
            found = hashlib.sha256(source.encode("utf-8")).hexdigest()
            results.append({
                "key": entry["key"], "ok": found == entry["source_sha256"],
                "sha256": found,
                "message": ("" if found == entry["source_sha256"] else
                            f"the section of stage '{entry['key']}' differs "
                            f"from {entry['script']} {entry['version']} as "
                            "recorded in this file")})
        return results

    # -------------------------------------------------------------------------
    # 0.2  Command line and configuration
    # -------------------------------------------------------------------------
    def split_command_line(argv):
        """(arguments of the pipeline, {stage: its arguments}). Everything
        after a marker, up to the next marker, belongs to that stage."""
        own, per_stage, target = [], {key: [] for key in STAGE_KEYS}, None
        seen = set()
        for token in argv:
            if token in OPTION_MARKERS:
                target = OPTION_MARKERS[token]
                if target in seen:
                    raise PipelineError(f"{token} is given more than once.")
                seen.add(target)
            elif target is None:
                own.append(token)
            else:
                per_stage[target].append(token)
        return own, per_stage

    def resolve_option(token, options):
        """Full name of a stage option, written in full or shortened as far
        as it stays unique (argparse accepts both). None: no such option; a
        list: several options begin that way."""
        name = token.split("=", 1)[0]
        if name in options:
            return name
        hits = [option for option in options if option.startswith(name)]
        if len(hits) == 1:
            return hits[0]
        return hits or None

    def check_stage_options(key, args):
        """Refuse, before anything runs, an option that the stage does not
        have or that the pipeline sets itself. Returns [(position, full
        option name)] for the options found."""
        entry = stage(key)
        marker = next(m for m, k in OPTION_MARKERS.items() if k == key)
        options = tuple(entry["options"]) + ("--help",)
        found = []
        for position, token in enumerate(args):
            if token == "-h":
                name = "--help"
            elif token.startswith("--") and len(token) > 2:
                name = resolve_option(token, options)
            else:
                continue
            shown = token.split("=", 1)[0]
            if name is None:
                hint = ""
                if shown in OWN_OPTIONS or shown in OPTION_MARKERS:
                    hint = (f" It is an option of the pipeline: write it "
                            f"before {marker}.")
                else:
                    close = difflib.get_close_matches(shown, options, n=3)
                    if close:
                        hint = f" Did you mean {', '.join(close)}?"
                raise PipelineError(
                    f"{entry['script']} (after {marker}) has no option "
                    f"{shown}.{hint} Its options: python {PIPELINE_NAME} "
                    f"{key} --help")
            if isinstance(name, list):
                raise PipelineError(
                    f"{shown} (after {marker}) is ambiguous: it could be "
                    f"{', '.join(name)}.")
            if name in ("--help", "--version"):
                raise PipelineError(
                    f"{shown} cannot be passed to a stage of a pipeline run; "
                    f"use: python {PIPELINE_NAME} {key} {name}")
            if name in MANAGED_OPTIONS[key]:
                raise PipelineError(
                    f"{name} of {entry['script']} is set by the pipeline "
                    f"and cannot be given after {marker}. To run the stage "
                    f"with your own value, run it alone: python "
                    f"{PIPELINE_NAME} {key} ...")
            found.append((position, name))
        return found

    def fitted_distribution(fit_args, fit_found):
        """'ln2' or 'lp3': what stage 3 will fit with these options. Its
        default is the skew fixed at zero, the two-parameter lognormal."""
        distribution = "ln2"
        for position, name in fit_found:
            if name == "--estimate-skew":
                distribution = "lp3"
            elif name == "--fix-skew":
                token = fit_args[position]
                if "=" in token:
                    raw = token.split("=", 1)[1]
                elif position + 1 < len(fit_args):
                    raw = fit_args[position + 1]
                else:
                    raw = ""
                try:
                    distribution = "ln2" if float(raw) == 0.0 else "lp3"
                except ValueError:
                    pass            # stage 3 will refuse the value itself
        return distribution

    def option_value(args, found, wanted):
        """Value of the last occurrence of an option, or None."""
        value = None
        for position, name in found:
            if name != wanted:
                continue
            token = args[position]
            if "=" in token:
                value = token.split("=", 1)[1]
            elif position + 1 < len(args):
                value = args[position + 1]
        return value

    def load_configuration(path):
        """(configuration, its 'pipeline' block, prefix of the stage-1
        files). The checks of the configuration itself are those of stage 1,
        which reads the same file."""
        path = Path(path)
        if not path.is_file():
            raise PipelineError(f"the site configuration was not found: {path}")
        try:
            import yaml
        except ModuleNotFoundError:
            raise PipelineError(
                "reading the site configuration needs the PyYAML package "
                "(pip install pyyaml).") from None
        try:
            with open(path, encoding="utf-8") as handle:
                cfg = yaml.safe_load(handle) or {}
        except (yaml.YAMLError, UnicodeDecodeError) as exc:
            raise PipelineError(
                f"{path.name} cannot be read as YAML: {exc}") from None
        if not isinstance(cfg, dict):
            raise PipelineError(
                f"{path.name}: the configuration must be a YAML mapping "
                "(key: value).")
        block = cfg.get("pipeline") or {}
        if not isinstance(block, dict):
            raise PipelineError(
                f"{path.name}: 'pipeline' must be a mapping (key: value).")
        unknown = sorted(str(k) for k in block if k not in PIPELINE_BLOCK_KEYS)
        if unknown:
            raise PipelineError(
                f"{path.name}: key(s) not known in the 'pipeline' block: "
                f"{', '.join(unknown)}. Known keys: "
                f"{', '.join(PIPELINE_BLOCK_KEYS)}.")
        # The same expression as in stage 1 (configure_site), so that the
        # pipeline looks for the table under the name that stage 1 gives it,
        # and the same check of the prefix (text or a whole number, one
        # word), made here before any stage starts.
        output = cfg.get("output", {}) or {}
        prefix = (output.get("prefix", "figure3")
                  if isinstance(output, dict) else "figure3")
        if isinstance(prefix, bool) or not isinstance(prefix, (str, int)):
            raise PipelineError(
                f"{path.name}: output.prefix must be one word (text or a "
                f"whole number), got {prefix!r}; it goes into the names of "
                "the stage-1 files. Without the line, the prefix is "
                "'figure3'.")
        prefix = check_file_word(prefix, f"{path.name}: output.prefix",
                                 "stage-1 files")
        return cfg, block, prefix

    def check_file_word(value, what, goes_into):
        """A value that goes into the names of output files must be one
        word: not empty, without white space and without a path separator.
        With a separator in it the files would be written outside the
        folder of the run. Each stage checks its own value by this rule;
        the pipeline checks the three of them before any stage starts."""
        text = str(value)
        if (not text or any(ch.isspace() for ch in text)
                or "/" in text or "\\" in text):
            raise PipelineError(
                f"{what} must be one word without spaces or path separators "
                f"(got {value!r}); it goes into the names of the "
                f"{goes_into}.")
        return text

    def block_options(block, key, config_name):
        """Stage options written in the 'pipeline' block, as a list."""
        value = block.get(f"{key}_options")
        if value is None:
            return []
        if isinstance(value, str):
            return shlex.split(value)
        if isinstance(value, (list, tuple)) and all(
                isinstance(v, (str, int, float)) and not isinstance(v, bool)
                for v in value):
            return [str(v) for v in value]
        raise PipelineError(
            f"{config_name}: pipeline.{key}_options must be a list of "
            "options and values, for example [\"--B\", 2000].")

    def check_passable(text, option):
        """Refuse a station name that cannot be handed to the stages as it
        was typed: one that Python could not decode from the command line
        (it then holds stand-ins for the undecoded bytes), or that the
        encoding of this system cannot write on a command line."""
        undecoded = any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)
        try:
            os.fsencode(text)
        except UnicodeEncodeError:
            undecoded = True
        if undecoded:
            raise PipelineError(
                f"{option} holds characters that the encoding of this "
                f"system ({sys.getfilesystemencoding()}) cannot carry: "
                f"{ascii(text)}. Use a UTF-8 locale, or start Python in "
                f"UTF-8 mode: python -X utf8 {PIPELINE_NAME} ...")
        return text

    def build_parser():
        parser = argparse.ArgumentParser(
            prog=PIPELINE_NAME, allow_abbrev=False,
            formatter_class=argparse.RawDescriptionHelpFormatter,
            usage=(f"{PIPELINE_NAME} [run] --config SITE.yaml [--outdir "
                   "FOLDER]\n           [--station-label TEXT] "
                   "[--station-longname TEXT] [--file-tag TAG]\n           "
                   "[--dry-run] [--keep-earlier-outputs]\n           "
                   "[--reconstruct-opts ...] [--screen-opts ...] "
                   "[--fit-opts ...]\n       "
                   f"{PIPELINE_NAME} reconstruct|screen|fit [options of "
                   f"that stage]\n       {PIPELINE_NAME} stages [--extract "
                   "FOLDER]"),
            description=(
                "Runs the three stages of the peak-flow pipeline in order: "
                "reconstruct_peaks.py\n(the annual instantaneous peaks), "
                "statistical_screening_prior_to_ffa.py (trend,\nshift and "
                "serial dependence; the Bulletin 17C / EMA input workbook) "
                "and\nema_ffa.py (the flood-frequency curve). The three "
                "scripts are held in this\nfile and each runs in a process "
                "of its own, as it does by itself."),
            epilog=(
                "stage options: everything after --reconstruct-opts, "
                "--screen-opts or\n--fit-opts goes to that stage under its "
                "own name, for example\n  --fit-opts --figure-bbox full "
                "--mosaics --run-record\nThe station names, the file tag, "
                "--outdir and the stage options may also\nstand in a "
                "'pipeline:' block of the site configuration (see the header "
                "of\nthis file).\n"
                "\none stage alone, with the options of its own script:\n"
                f"  python {PIPELINE_NAME} fit --help\n"
                "\nexample:\n"
                f"  python {PIPELINE_NAME} --config navaluenga.yaml "
                "--outdir out \\\n      --station-label \"Navaluenga "
                "(CEDEX 3231)\" \\\n      --station-longname \"Navaluenga "
                "(CEDEX 3231), r\u00edo Alberche\" \\\n      --file-tag "
                "navaluenga\n"
                "\nexit status: 0 the three stages ran and every file of "
                "the run was written;\n2 refused before any stage started, "
                "or a stage refused its input; 3 the three\nstages ran, but "
                "not every file was written (the last lines name them);\n"
                "otherwise the chain stopped, with the status of the stage "
                "that failed."))
        parser.add_argument("--config", required=True, metavar="FILE",
                            help="site configuration of stage 1 (YAML)")
        parser.add_argument("--outdir", default=None, metavar="FOLDER",
                            help="folder of the run (default: "
                                 f"{DEFAULT_OUTDIR})")
        parser.add_argument("--station-label", default=None, metavar="TEXT",
                            help="short station name, e.g. \"Navaluenga "
                                 "(CEDEX 3231)\"")
        parser.add_argument("--station-longname", default=None,
                            metavar="TEXT",
                            help="long station name, e.g. \"Navaluenga "
                                 "(CEDEX 3231), r\u00edo Alberche\"")
        parser.add_argument("--file-tag", default=None, metavar="TAG",
                            help="tag in the names of the stage-3 files, "
                                 "e.g. navaluenga")
        parser.add_argument("--dry-run", action="store_true",
                            help="print the three commands and stop")
        parser.add_argument("--keep-earlier-outputs", action="store_true",
                            help="leave in the folder of the run the files "
                                 "that an earlier run wrote there (by "
                                 "default those that bear the name of an "
                                 "output of a stage are removed before "
                                 "stage 1 starts)")
        parser.add_argument("--allow-modified-code", action="store_true",
                            help="run although a stage section differs from "
                                 "the release recorded for it")
        parser.add_argument("--version", action="version",
                            version=f"{PIPELINE_NAME} {PIPELINE_VERSION}")
        return parser

    def plan_run(own_args, cli_stage_args):
        """Everything that a run needs, checked. Nothing is written and no
        stage is started here."""
        ns = build_parser().parse_args(own_args)
        config = Path(ns.config)
        _cfg, block, prefix = load_configuration(config)

        def setting(cli_value, block_key, option):
            value = cli_value if cli_value is not None else block.get(block_key)
            if value is None or not str(value).strip():
                raise PipelineError(
                    f"the station identity is incomplete: give {option}, or "
                    f"'{block_key}' in the 'pipeline' block of "
                    f"{config.name}. Stage 3 names the station in every "
                    "file that it writes.")
            return check_passable(str(value), option)

        label = setting(ns.station_label, "station_label", "--station-label")
        longname = setting(ns.station_longname, "station_longname",
                           "--station-longname")
        tag = check_file_word(
            setting(ns.file_tag, "file_tag", "--file-tag").strip(),
            "--file-tag", "stage-3 files")
        outdir = Path(ns.outdir if ns.outdir is not None
                      else block.get("outdir") or DEFAULT_OUTDIR)

        args, found = {}, {}
        for key in STAGE_KEYS:
            args[key] = (block_options(block, key, config.name)
                         + list(cli_stage_args[key]))
            found[key] = check_stage_options(key, args[key])

        # Stage 2 names its figure files after --basename.
        basename = option_value(args["screen"], found["screen"], "--basename")
        basename = (SCREEN_FIGURE_DEFAULT if basename is None else
                    check_file_word(basename.strip(),
                                    "--basename (after --screen-opts)",
                                    "stage-2 figure files"))

        fitted = fitted_distribution(args["fit"], found["fit"])
        named = option_value(args["screen"], found["screen"], "--distribution")
        distribution = {"fitted_by_stage_3": fitted, "named_in_stage_2": fitted,
                        "set_by": "pipeline", "consistent": True}
        if named is not None:
            distribution.update(named_in_stage_2=named, set_by="--screen-opts",
                                consistent=(named == fitted))

        folders = {key: outdir / STAGE_FOLDERS[key] for key in STAGE_KEYS}
        table = folders["reconstruct"] / f"{prefix}_panel_a_data.xlsx"
        workbook = folders["screen"] / SCREENING_WORKBOOK
        commands = {
            "reconstruct": (["--config", str(config), "--outdir",
                             str(folders["reconstruct"])]
                            + args["reconstruct"]),
            "screen": (["--xlsx", str(table), "--outdir",
                        str(folders["screen"]), "--station", longname]
                       + ([] if named is not None
                          else ["--distribution", fitted])
                       + args["screen"]),
            "fit": (["--xlsx", str(workbook), "--outdir", str(folders["fit"]),
                     "--station-label", label, "--station-longname", longname,
                     "--file-tag", tag] + args["fit"]),
        }
        logs = {key: f"{number}_{Path(stage(key)['script']).stem}.log"
                for number, key in enumerate(STAGE_KEYS, start=1)}
        return {
            "config": config, "outdir": outdir, "folders": folders,
            "table": table, "workbook": workbook, "commands": commands,
            "station": {"label": label, "longname": longname, "file_tag": tag},
            "distribution": distribution, "dry_run": ns.dry_run,
            "allow_modified_code": ns.allow_modified_code,
            "keep_earlier": ns.keep_earlier_outputs, "found": found,
            "prefix": prefix, "basename": basename, "logs": logs,
        }

    def stage_outputs(key, plan):
        """The files of a stage in a run with the options of this plan:
        'required' are written by every run that goes well; 'optional'
        ({name: what it needs}) may be absent after one; 'figure' are the
        required files that stage 2 withholds when a layout check fails;
        'possible' are all the names that the stage can give a file under
        any of its options, which is what is cleared from its folder before
        a run. The rules are those of the releases in KNOWN_STAGE_RELEASES
        (the docstring of each stage section lists its outputs)."""
        given = {name for _position, name in plan["found"][key]}
        optional, figure = {}, []
        if key == "reconstruct":
            prefix = plan["prefix"]
            required = [f"{prefix}_{table}.{ext}"
                        for table in ("joint_table", "reconstructed_series",
                                      "fit_summary", "panel_a_data")
                        for ext in ("csv", "xlsx")]
            required += [f"{prefix}_mosaic.{ext}"
                         for ext in ("png", "pdf", "svg")]
            required.append(f"{prefix}_mosaic_caption_notes.txt")
            eps = f"{prefix}_mosaic.eps"
            possible = required + [eps]
            if "--eps" in given:
                optional[eps] = "needs pdftops (poppler)"
        elif key == "screen":
            basename = plan["basename"]
            figure = [f"{basename}.{ext}" for ext in ("png", "pdf", "svg")]
            summary = f"{basename}_summary.csv"
            required = ([SCREENING_WORKBOOK] + figure
                        + ([summary] if "--summary" in given else []))
            possible = [SCREENING_WORKBOOK] + figure + [summary]
        else:
            tag = plan["station"]["file_tag"]
            tables = [f"flood_frequency_quantiles_{tag}.csv",
                      f"flood_frequency_diagnostics_{tag}.csv"]
            workbook = f"flood_frequency_results_{tag}.xlsx"
            record = f"flood_frequency_run_{tag}.json"
            stems = ("figure1_flood_frequency_curve",
                     "figure_bootstrap_confidence_interval",
                     "figure_stedinger_confidence_interval",
                     "figure2_quantile_quantile_diagnostic",
                     "figure2_quantile_quantile_diagnostic_stedinger",
                     "mosaic_bootstrap_ci_qq", "mosaic_stedinger_ci_qq")
            files = {stem: [f"{stem}_{tag}.{ext}"
                            for ext in ("png", "pdf", "svg")]
                     for stem in stems}
            possible = (tables + [workbook]
                        + [name for stem in stems for name in files[stem]]
                        + [record])
            required = list(tables)
            if "--no-xlsx" not in given:
                required.append(workbook)
            if "--no-figures" not in given and "--skip-bootstrap" not in given:
                stedinger = "--no-stedinger-ci" not in given
                mosaics = "--mosaics" in given
                wanted = [stem for stem, asked in (
                    (stems[0], "--no-figure1" not in given),
                    (stems[1], True),
                    (stems[2], stedinger),
                    (stems[3], True),
                    (stems[4], mosaics and stedinger),
                    (stems[5], mosaics),
                    (stems[6], mosaics and stedinger)) if asked]
                for stem in wanted:
                    for name in files[stem]:
                        if stem.startswith("mosaic_") and name.endswith(".pdf"):
                            optional[name] = "needs the pypdf package"
                        else:
                            required.append(name)
            if "--run-record" in given:
                required.append(record)
        return {"required": required, "optional": optional, "figure": figure,
                "possible": possible}

    def earlier_outputs(plan):
        """Files that an earlier run left in the folder of the run under a
        name that this run can give a file: in each stage folder the names
        of stage_outputs()['possible'], the three logs and the run record.
        Returns [(path within the folder of the run, Path)]."""
        targets = [("logs", name) for name in plan["logs"].values()]
        for key in STAGE_KEYS:
            targets += [(STAGE_FOLDERS[key], name)
                        for name in stage_outputs(key, plan)["possible"]]
        targets.append(("", RUN_RECORD_NAME))
        found = []
        for folder, name in targets:
            path = plan["outdir"] / folder / name
            if path.is_file():
                found.append((f"{folder}/{name}" if folder else name, path))
        return found

    def clear_earlier_outputs(plan):
        """Remove the files of earlier_outputs(), and nothing else. A file
        that cannot be removed stops the run before any stage starts: the
        stage could not have replaced it either. Returns the files removed,
        as paths within the folder of the run."""
        removed, held = [], []
        for shown, path in earlier_outputs(plan):
            try:
                path.unlink()
                removed.append(shown)
            except OSError as exc:
                held.append(f"{path} [{exc}]")
        if held:
            raise PipelineError(
                "a file that an earlier run left in the folder of the run "
                "cannot be removed, so this run could not replace it "
                "either:\n  " + "\n  ".join(held) + "\nClose the program "
                "that has it open, or give another --outdir."
                + (f" {len(removed)} other file(s) of the earlier run were "
                   "removed." if removed else ""))
        return removed

    def files_not_of_this_run(plan, record):
        """{folder: [names]}: the files in the three stage folders and in
        logs/ that this run did not write. They were left by an earlier run
        (under another prefix or file tag, or with --keep-earlier-outputs)
        or put there by hand."""
        wrote = {STAGE_FOLDERS[key]: set() for key in STAGE_KEYS}
        wrote["logs"] = set()
        for item in record["stages"]:
            wrote[item["folder"]] = {w["file"] for w in item["files_written"]}
            wrote["logs"].add(Path(item["log"]).name)
        others = {}
        for folder, names in wrote.items():
            rest = sorted(name for name in folder_state(plan["outdir"] / folder)
                          if name not in names)
            if rest:
                others[folder] = rest
        return others

    def name_list(names, limit=4):
        """Names for a line of the console: all of them when they are few,
        otherwise the first ones and how many more (the run record names
        them all)."""
        names = list(names)
        if len(names) <= limit:
            return ", ".join(names)
        return (", ".join(names[:limit]) + f" and {len(names) - limit} more "
                "(the run record names them all)")

    def read_fit_summary(plan):
        """The rows FIT_SUMMARY_KEYS of the diagnostics file of stage 3, as
        it wrote them, for the run record. None if the file cannot be
        read."""
        name = f"flood_frequency_diagnostics_{plan['station']['file_tag']}.csv"
        try:
            with open(plan["folders"]["fit"] / name, newline="",
                      encoding="utf-8") as handle:
                rows = [row for row in csv.reader(handle) if len(row) == 2]
        except (OSError, UnicodeDecodeError, csv.Error):
            return None
        values = dict(rows[1:])
        return {"file": f"{STAGE_FOLDERS['fit']}/{name}",
                "values": {key: values[key] for key in FIT_SUMMARY_KEYS
                           if key in values}}

    # -------------------------------------------------------------------------
    # 0.3  Running a stage
    # -------------------------------------------------------------------------
    def interpreter_flags():
        """Options of this Python process that the stage processes share
        (-W, -X, -O ...), as the standard library passes them on."""
        try:
            return list(subprocess._args_from_interpreter_flags())
        except Exception:
            return []

    def stage_environment(key):
        env = dict(os.environ)
        env[_PIPELINE_STAGE_VARIABLE] = key
        return env

    def show_command(key, args):
        """The command as it would be typed for the stage's own script."""
        words = ["python", stage(key)["script"]] + list(args)
        if os.name == "nt":
            return subprocess.list2cmdline(words)
        return shlex.join(words)

    def run_stage_plain(key, args):
        """One stage alone, on the console of this process: exactly its own
        script. Returns its exit status."""
        stage(key)
        command = ([sys.executable or "python"] + interpreter_flags()
                   + [str(own_path())] + list(args))
        try:
            return subprocess.call(command, env=stage_environment(key))
        except KeyboardInterrupt:
            return 130

    def run_stage_logged(key, args, log_path):
        """One stage of a pipeline run: what it prints goes to the console
        and, word for word, to its log. Returns its exit status."""
        env = stage_environment(key)
        # The log is UTF-8 whatever the console is; -u keeps the lines of the
        # two output streams in the order in which they were written.
        env["PYTHONIOENCODING"] = "utf-8"
        command = ([sys.executable or "python", "-u"] + interpreter_flags()
                   + [str(own_path())] + list(args))
        try:
            log = open(log_path, "w", encoding="utf-8", newline="\n",
                       errors="backslashreplace")
        except OSError as exc:
            sys.stdout.write("the log of the stage cannot be written, so the "
                             f"stage was not started: {log_path} [{exc}]\n")
            return STAGE_NOT_STARTED
        with log:
            try:
                process = subprocess.Popen(command, env=env,
                                           stdout=subprocess.PIPE,
                                           stderr=subprocess.STDOUT)
            except (OSError, ValueError) as exc:
                message = f"the stage could not be started: {exc}\n"
                log.write(message)
                sys.stdout.write(message)
                return STAGE_NOT_STARTED
            try:
                for raw in process.stdout:
                    try:
                        line = raw.decode("utf-8")
                    except UnicodeDecodeError:
                        # a Python that was told to ignore its environment
                        # (-E, -I) writes in the encoding of the system
                        line = raw.decode(locale.getpreferredencoding(False),
                                          errors="replace")
                    line = line.replace("\r\n", "\n")
                    log.write(line)
                    sys.stdout.write(line)
                    sys.stdout.flush()
                return process.wait()
            except KeyboardInterrupt:
                process.terminate()
                process.wait()
                return 130
            finally:
                process.stdout.close()

    def folder_state(folder):
        """{file name: (size, time of last change)} of a folder."""
        state = {}
        try:
            for name in os.listdir(folder):
                path = os.path.join(folder, name)
                if os.path.isfile(path):
                    info = os.stat(path)
                    state[name] = (info.st_size, info.st_mtime_ns)
        except OSError:
            pass
        return state

    def files_written(folder, before):
        """Files of a folder that are new or changed since 'before', with
        size and SHA-256, sorted by name."""
        after = folder_state(folder)
        return [{"file": name, "bytes": after[name][0],
                 "sha256": sha256_of_file(os.path.join(folder, name))}
                for name in sorted(after) if before.get(name) != after[name]]

    def library_versions():
        from importlib import metadata
        versions = {"python": platform.python_version()}
        for name in ("numpy", "scipy", "pandas", "matplotlib", "openpyxl",
                     "lxml", "PyYAML", "pypdf", "Pillow"):
            try:
                versions[name] = metadata.version(name)
            except Exception:
                versions[name] = "not installed"
        return versions

    def keep_console_printable():
        """A character that the console cannot encode is written as an
        escape and never stops the run."""
        for stream in (sys.stdout, sys.stderr):
            try:
                errors = getattr(stream, "errors", None)
                encoding = (getattr(stream, "encoding", None) or "").lower()
                # UTF-8 and its relatives can write every character; there
                # the handler of the C locale is left as it is.
                if errors == "strict" or (
                        errors in ("surrogateescape", "surrogatepass")
                        and not encoding.startswith("utf")):
                    stream.reconfigure(errors="backslashreplace")
            except Exception:
                pass

    # -------------------------------------------------------------------------
    # 0.4  The commands
    # -------------------------------------------------------------------------
    RULE = "=" * 78

    def report_code_check(results, allow_modified):
        """Print the outcome of verify_stage_code(); refuse a run on altered
        stage code unless it was allowed."""
        altered = [r for r in results if not r["ok"]]
        if not altered:
            print("  stage code    : the three sections are the releases "
                  "recorded in this file")
            return
        for result in altered:
            print(f"  WARNING: {result['message']}.")
        if not allow_modified:
            raise PipelineError(
                "the stage code in this file is not the code of the "
                "releases recorded in it, so its results would not be those "
                "of the three scripts. Assemble the file again from the "
                "scripts (see 'Rebuilding' in the header); "
                "--allow-modified-code runs it as it is.")
        print("  stage code    : ALTERED; running as it is "
              "(--allow-modified-code)")

    def command_run(argv):
        own_args, cli_stage_args = split_command_line(argv)
        plan = plan_run(own_args, cli_stage_args)
        station, outdir = plan["station"], plan["outdir"]
        dist = plan["distribution"]

        print(RULE)
        print(f"{PIPELINE_NAME} {PIPELINE_VERSION}")
        print(f"  configuration : {plan['config']}")
        print(f"  station       : {station['longname']}  [label: "
              f"{station['label']}; file tag: {station['file_tag']}]")
        print(f"  output folder : {outdir}")
        for number, key in enumerate(STAGE_KEYS, start=1):
            entry = stage(key)
            print(f"  stage {number}       : {entry['script']} "
                  f"{entry['version']}")
        code_check = verify_stage_code()
        report_code_check(code_check, plan["allow_modified_code"])
        names = {"ln2": "two-parameter lognormal",
                 "lp3": "log-Pearson Type III"}
        print(f"  distribution  : stage 3 fits the "
              f"{names[dist['fitted_by_stage_3']]}; the README of the "
              f"stage-2 workbook names --distribution "
              f"{dist['named_in_stage_2']} (set by {dist['set_by']})")
        if not dist["consistent"]:
            print("  WARNING: the README of the stage-2 workbook will name a "
                  "distribution that stage 3 does not fit.")
        if plan["dry_run"]:
            earlier = earlier_outputs(plan)
            if earlier:
                print(f"  earlier files : {len(earlier)} file(s) of an earlier "
                      "run are in the output folder; a run "
                      + ("would leave them (--keep-earlier-outputs)"
                         if plan["keep_earlier"] else "would remove them"))
            print("\ncommands (dry run; nothing was run):")
            for number, key in enumerate(STAGE_KEYS, start=1):
                print(f"  {number}. {show_command(key, plan['commands'][key])}")
            print(RULE)
            return 0

        try:
            (outdir / "logs").mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise PipelineError(
                f"the output folder cannot be created: {outdir} [{exc}]"
            ) from None
        # After a run, the folder of the run holds the files of that run.
        if plan["keep_earlier"]:
            removed = []
            if earlier_outputs(plan):
                print("  earlier files : left in the output folder "
                      "(--keep-earlier-outputs); those that this run does "
                      "not replace are named in the run record")
        else:
            removed = clear_earlier_outputs(plan)
            if removed:
                print(f"  earlier files : {len(removed)} file(s) of an earlier "
                      "run removed from the output folder (named in the run "
                      "record)")
        print(RULE)

        record = {
            "pipeline": {"script": PIPELINE_NAME, "version": PIPELINE_VERSION,
                         "sha256": sha256_of_file(own_path()),
                         "stage_code_intact": all(r["ok"] for r in code_check)},
            "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "configuration": {"file": plan["config"].name,
                              "sha256": sha256_of_file(plan["config"])},
            "station": station,
            "distribution": dist,
            "libraries": library_versions(),
            "platform": platform.platform(),
            "earlier_outputs": {"kept": plan["keep_earlier"],
                                "removed_before_run": removed},
            "stages": [],
        }
        handed_on = {"reconstruct": plan["table"], "screen": plan["workbook"]}
        status, stopped = 0, False
        not_written = []        # [{"stage": number, "files": [...], "why": ...}]
        for number, key in enumerate(STAGE_KEYS, start=1):
            entry, args = stage(key), plan["commands"][key]
            folder = plan["folders"][key]
            log_name = plan["logs"][key]
            print(f"\n{RULE}\nSTAGE {number} OF 3 -- {entry['script']} "
                  f"{entry['version']}\n  {show_command(key, args)}\n{RULE}")
            sys.stdout.flush()
            before = folder_state(folder)
            started = time.time()
            code = run_stage_logged(key, args, outdir / "logs" / log_name)
            written = files_written(folder, before)
            seconds = round(time.time() - started, 1)
            # The files that the stage writes with these options, by name.
            outputs = stage_outputs(key, plan)
            names_written = {w["file"] for w in written}
            missing = [name for name in outputs["required"]
                       if name not in names_written]
            optional_absent = {name: needs
                               for name, needs in outputs["optional"].items()
                               if name not in names_written}
            record["stages"].append({
                "stage": number, "name": key, "script": entry["script"],
                "version": entry["version"],
                "source_sha256": entry["source_sha256"],
                "arguments": list(args), "exit_status": code,
                "seconds": seconds, "log": f"logs/{log_name}",
                "folder": STAGE_FOLDERS[key], "files_written": written,
                "files_required": list(outputs["required"]),
                "files_missing": missing,
                "files_optional_not_written": optional_absent})
            print(f"{'-' * 78}\nstage {number} ({entry['script']}): exit "
                  f"status {code}, {seconds:.1f} s, {len(written)} file(s) "
                  f"written to {folder}")
            target = handed_on.get(key)
            produced = target is not None and target.name in names_written
            figure_withheld = (key == "screen" and produced
                               and code == SCREEN_FIGURE_NOT_SAVED)
            went_through = (code == 0 or figure_withheld
                            or (key == "fit" and code == FIT_FILE_NOT_WRITTEN))
            if not went_through:
                stopped = True
                if code == STAGE_NOT_STARTED:
                    status, how = code, "could not be started"
                elif code < 0:
                    # ended by a signal: the status that a shell reports
                    status, how = 128 - code, f"was ended by signal {-code}"
                else:
                    # Status 3 is kept for a run that went through.
                    status = 1 if code == RUN_INCOMPLETE else code
                    how = f"ended with exit status {code}"
                print(f"\nPIPELINE STOPPED: stage {number} "
                      f"({entry['script']}) {how}; its messages are above "
                      f"and in logs/{log_name}.")
                break
            if target is not None and not produced:
                status, stopped = 1, True
                print(f"\nPIPELINE STOPPED: stage {number} "
                      f"({entry['script']}) ended with exit status 0 but "
                      f"did not write {target.name}, which stage "
                      f"{number + 1} reads.")
                break
            if figure_withheld:
                held = [name for name in missing if name in outputs["figure"]]
                missing = [name for name in missing if name not in held]
                not_written.append({
                    "stage": number, "files": held,
                    "why": "withheld by stage 2: a layout check of the "
                           "figure failed"})
                print("  NOTE: stage 2 did not save its figure (a layout "
                      "check failed; see its log). Its workbook and report "
                      "were written, so the pipeline goes on. --screen-opts "
                      "--allow-overlap saves the figure regardless.")
            if missing:
                not_written.append({
                    "stage": number, "files": missing,
                    "why": f"not written by stage {number}; see "
                           f"logs/{log_name}"})
                print(f"  NOTE: stage {number} did not write "
                      f"{len(missing)} file(s) that it writes with these "
                      f"options: {name_list(missing)}. Its messages are "
                      f"above and in logs/{log_name}.")
            for name, needs in optional_absent.items():
                print(f"  NOTE: {name} was not written ({needs}); the run "
                      "is complete without it.")
        if not stopped and not_written:
            status = RUN_INCOMPLETE

        # What stage 3 fitted, as its diagnostics file of this run gives it.
        fit_item = next((item for item in record["stages"]
                         if item["name"] == "fit"), None)
        if fit_item is not None and any(
                w["file"].startswith("flood_frequency_diagnostics_")
                for w in fit_item["files_written"]):
            record["fit_summary"] = read_fit_summary(plan)
        record["method_limits"] = METHOD_LIMITS
        record["files_not_written"] = not_written
        others = files_not_of_this_run(plan, record)
        record["files_not_of_this_run"] = others
        record["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                               time.gmtime())
        record["exit_status"] = status
        record_path = outdir / RUN_RECORD_NAME
        record_note = str(record_path)
        try:
            with open(record_path, "w", encoding="utf-8", newline="\n",
                      errors="backslashreplace") as handle:
                json.dump(record, handle, indent=2, ensure_ascii=False,
                          default=str)
                handle.write("\n")
        except OSError as exc:
            record_note = f"NOT WRITTEN [{exc}]"

        print(f"\n{RULE}")
        if not stopped:
            only_figure = (len(not_written) == 1 and not_written[0]["why"]
                           .startswith("withheld by stage 2"))
            print("PIPELINE FINISHED: the three stages ran"
                  + ("" if not not_written else
                     ", but stage 2 did not save its figure" if only_figure
                     else ", but not every file of the run was written")
                  + ".")
            print(f"  handed on     : {plan['table'].name} [panel_a_data]  "
                  f"->  {plan['workbook'].name} [FFA_input]")
        for item in record["stages"]:
            print(f"  stage {item['stage']}       : exit status "
                  f"{item['exit_status']}, {len(item['files_written'])} "
                  f"file(s) in {outdir / item['folder']}")
        for item in not_written:
            print(f"  not written   : stage {item['stage']}: "
                  f"{name_list(item['files'])}  [{item['why']}]")
        if others:
            print(f"  other files   : {sum(len(v) for v in others.values())} "
                  "file(s) in the stage folders or logs are not of this run "
                  "(named in the run record)")
        print(f"  logs          : {outdir / 'logs'}")
        print(f"  run record    : {record_note}")
        print(f"  exit status   : {status}")
        print(RULE)
        return status

    def command_stages(argv):
        parser = argparse.ArgumentParser(
            prog=f"{PIPELINE_NAME} stages", allow_abbrev=False,
            description="List the release of each stage held in this file "
                        "and check that its code is intact.")
        parser.add_argument("--extract", metavar="FOLDER", default=None,
                            help="write the three stage scripts, as they "
                                 "were before they were placed in this "
                                 "file, to FOLDER")
        ns = parser.parse_args(argv)
        if not STAGES:
            raise PipelineError("this file holds no stage: it has not been "
                                "assembled (see 'Rebuilding' in the header).")
        text = own_text()
        results = {r["key"]: r for r in verify_stage_code(text)}
        print(f"{PIPELINE_NAME} {PIPELINE_VERSION} ({PIPELINE_DATE})")
        intact = True
        for number, entry in enumerate(STAGES, start=1):
            result = results[entry["key"]]
            intact = intact and result["ok"]
            print(f"  stage {number}  {entry['key']:<12s}{entry['script']} "
                  f"{entry['version']}")
            print(f"           {entry['source_lines']} lines, from line "
                  f"{entry['first_line']} of this file; SHA-256 "
                  f"{entry['source_sha256']}")
            print("           code: " + ("identical to that release"
                                         if result["ok"]
                                         else f"ALTERED ({result['message']})"))
        if ns.extract is not None:
            if not intact:
                raise PipelineError("a stage section has been altered; "
                                    "nothing was extracted.")
            folder = Path(ns.extract)
            folder.mkdir(parents=True, exist_ok=True)
            for entry in STAGES:
                source = recover_stage_source(text, entry["key"])
                with open(folder / entry["script"], "w", encoding="utf-8",
                          newline="\n") as handle:
                    handle.write(source)
                print(f"  wrote {folder / entry['script']}")
        return 0 if intact else 2

    def main(argv=None):
        """Entry point of the pipeline; returns the exit status."""
        argv = list(sys.argv[1:] if argv is None else argv)
        keep_console_printable()
        try:
            if argv and argv[0] in STAGE_KEYS:
                return run_stage_plain(argv[0], argv[1:])
            if argv and argv[0] == "stages":
                return command_stages(argv[1:])
            if argv and argv[0] == "run":
                argv = argv[1:]
            return command_run(argv)
        except PipelineError as exc:
            print(f"\nERROR: {exc}", file=sys.stderr)
            if argv[:1] != ["stages"]:
                print("No stage was started.", file=sys.stderr)
            return 2

    if __name__ == "__main__":
        raise SystemExit(main())


# >>>>> STAGE SECTION BEGIN: reconstruct >>>>>
# =============================================================================
# STAGE 1 OF 3 -- reconstruct_peaks.py 5.0.2
#
# The script as it stands in its own file (2,548 lines, SHA-256
# 3815466af801686f74046b3ac6d6808928a66c5b4ce890f89827928014f25574),
# every line moved four columns to the right. Do not edit this section:
# change the script and assemble this file again ("Rebuilding" in the header).
# Line L of this file is line L - 1567 of reconstruct_peaks.py.
# =============================================================================
if _PIPELINE_STAGE == "reconstruct":
    """
    reconstruct_peaks.py
    ====================
    End-to-end pipeline for instantaneous peak-discharge reconstruction at a gauging
    station ("Reconstruction of the instantaneous peak series from concurrent
    daily-mean peaks"). The station is described by a YAML site configuration (see
    --config); an example configuration is provided under ``examples/``. The script
    reads two daily-mean / instantaneous series (CEDEX SpreadsheetML 2003 by default,
    or a generic two-column CSV), fits a log-log OLS calibration with a Duan smearing
    estimate, reconstructs the missing instantaneous peaks for years where only the
    daily-mean peak is available, classifies the remaining gauged years as
    left-censored [0, Q_pc] (an explicit assumption, not a measured bound; see
    QPC_ASSUMPTION), folds a pre-gauge palaeoflood and perception window into the
    assembled series, and renders a 4-panel mosaic styled to the publication
    standards of Nature/Science/PNAS. A single TARGET_JOURNAL switch selects the
    double-column width (Nature 183 mm, Science 184 mm, PNAS 178 mm), the
    panel-letter case (lower-case a, b, c for Nature; upper-case A, B, C for
    Science/PNAS), and whether grid lines / minor ticks are drawn and axes are
    trimmed to the data (off / trimmed for Science). All axis labels, tick labels,
    legend entries and panel letters are rendered at >= 6 pt (verified on the drawn
    figure and reported in the run log), clearing the Science and PNAS 6 pt minimum and
    sitting within the Nature 5-7 pt window. In-figure maths uses a sans-serif fontset
    (DejaVu Sans) so it matches the labels; mathematical subscripts and superscripts
    (variable indices and unit exponents such as Q_i and m^3 s^-1) follow standard
    reduced-size notation, as in normal journal typesetting. Fonts are sans-serif
    (Helvetica/Arial where installed, otherwise a metric-compatible fallback such as
    Liberation Sans) in editable embedded TrueType, the palette is Okabe-Ito
    colourblind-safe, the three diagnostic panels are square with coplanar x-axes, and
    panel letters are placed in figure coordinates so a/b align vertically and b/c/d
    align horizontally.

    Any configured palaeoflood event is drawn as a translucent vertical BAR spanning its
    min-max envelope (a deliberately different visual grammar from the capped
    error-bar whiskers used for the statistical 95 % prediction intervals, so the
    non-probabilistic envelope cannot be mistaken for a confidence interval), with a
    diamond marking the central estimate. Any reconstructed year whose driving Q_d
    exceeds the calibration Q_d maximum is flagged as an extrapolation, both in the
    figure (open marker + in-panel annotation) and in the reconstructed-series table
    (``extrapolated`` column). This script performs NO flood-frequency or
    return-period estimation: the palaeoflood and perception-window elements are
    included for record assembly and visualisation only.

    The calibration is always a single stratum: one log-log fit over every concurrent
    (Q_d, Q_i) pair. The optional ``regulation`` block of the configuration does NOT
    stratify the fit. When ``regulated`` is true it only labels the years of the
    reservoir-commissioning transition in the panel-(a) data table and records them in
    the fit summary, and a warning is logged so that the single calibration is a
    conscious choice; when ``regulated`` is false the block is ignored.

    Central estimate vs prediction interval
    ---------------------------------------
    For each reconstructed year the plotted central estimate is the back-transformed
    conditional MEDIAN, exp(a + b·ln Q_d), which is the geometric centre of the 95 %
    prediction interval, so the marker and its whiskers are mutually consistent. The
    Duan-corrected MEAN (Eq. 2, Q_hat_i = phi·exp(a)·Q_d^b) is retained alongside it
    — as a thin reference line in panel (b) and as the column ``Qi_mean_duan`` in
    the reconstructed-series table.

    Layout
    ------
    - Panel (a) — full-width on top: assembled annual instantaneous peak series
      with the reconstructed conditional medians (vermillion squares) + 95 %
      prediction-interval whiskers, observed peaks, and gauged unrecoverable years
      rendered as vertical bars over the left-censored interval [0, Q_pc] (Q_pc
      annotated in-panel at the threshold line). Any configured palaeoflood event
      (drawn as its min–max envelope) and the perception window with its threshold
      Q_p are shown over a shaded pre-gauge band. The legend is placed above the
      axes to avoid intersecting the data points.
    - Panel (b) — log-log calibration (single stratum): the conditional-median
      predictor (centre of the PI), the Duan-corrected mean of Eq. 2 as a thin
      reference line, the 95 % PI envelope, the 95 % CI on the fitted line, a 1:1
      reference, and a Cook's-D influence annotation/check.
    - Panel (c) — homoscedasticity diagnostic: |residual| vs fitted ln Q_i,
      with median |residual| reference and Spearman rho annotation. An OLS trend
      is drawn only if Spearman p < 0.05.
    - Panel (d) — normal Q–Q plot of standardised log-space residuals with a
      95 % pointwise confidence envelope and Shapiro–Wilk W annotation.

    All numerical labels ≥ 1000 use a comma thousands separator throughout the
    figure, including the in-panel Q_pc value (rendered via mathtext's
    punctuation-safe ``{,}`` so no spurious extra space appears).

    Outputs
    -------
    Figure files (saved at the exact target-journal width — the saved raster width
    is read back from the PNG header and logged in mm as a check)
    - <OUTPUTS_DIR>/<prefix>_mosaic.png   (600 dpi raster preview; submit <=300 ppi TIFF to Nature)
    - <OUTPUTS_DIR>/<prefix>_mosaic.pdf   (vector, fonts embedded; submission file for
                                          Scientific Data/Science/PNAS)
    - <OUTPUTS_DIR>/<prefix>_mosaic.svg   (editable working copy; not a submission format)
    - <OUTPUTS_DIR>/<prefix>_mosaic.eps   (optional, with --eps: converted from the PDF by
                                          poppler's pdftops)
    - <OUTPUTS_DIR>/<prefix>_mosaic_caption_notes.txt   (suggested caption statements)

    Reproducibility tables (CSV + matching styled XLSX)
    - <prefix>_joint_table.{csv,xlsx}            year-by-year (Q_d, Q_i, class)
    - <prefix>_reconstructed_series.{csv,xlsx}   reconstructed Q_i: median + 95 % PI,
                                                 plus the Duan-corrected mean
    - <prefix>_fit_summary.{csv,xlsx}            one-record fit summary
    - <prefix>_panel_a_data.{csv,xlsx}           data actually plotted in panel (a)

    ``<prefix>`` is ``output.prefix`` in the site configuration (default ``figure3``).
    The CSV tables are byte-stable across runs; each XLSX holds the same values but also
    a save timestamp, so XLSX files are not byte-identical from run to run.

    Inputs
    ------
    Two annual-maximum series for the configured station (daily-mean and instantaneous
    peaks), either as CEDEX SpreadsheetML 2003 exports or as generic two-column CSV
    files (``inputs.format``). The filenames are taken from ``inputs.qd_file`` and
    ``inputs.qi_file`` in the site configuration and resolved from the first candidate
    directory that contains them (override with the PEAK_INPUT_DIR environment
    variable, or pass --qd-file / --qi-file).

    CEDEX files use Spanish-locale numeric formatting ("." thousands separator, ","
    decimal separator), trailing "*" flags for provisional values, and "- -" / "-"
    tokens for missing entries; when an export holds several stations, only the rows of
    ``station.code`` are used. CSV files may be comma-, semicolon- or tab-delimited, with
    or without a header row; with a semicolon or tab delimiter a decimal comma is
    accepted, and hydrological-year labels such as "1974-75" are read as 1974.

    References
    ----------
    - Cohn, T.A. et al., 1997. WRR 33, 2089-2096.
    - Cohn, T.A. et al., 2013. WRR 49, 5047-5058 (Multiple Grubbs–Beck).
    - Duan, N., 1983. JASA 78, 605-610 (smearing estimate).
    - England, J.F. et al., 2019. USGS Bulletin 17C, Techniques and Methods 4-B5.
    - Kling, H. et al., 2012. J. Hydrol. 424-425, 264-277 (modified KGE).

    Release notes
    -------------
    - v5.0.2: ``output.prefix`` is checked. It goes into the name of every output file,
      so it must be one word: text or a whole number, not empty, without white space
      and without a path separator. Through v5.0.1 a prefix such as ``../other/run``
      wrote every file outside the output directory, and an empty ``prefix:`` gave
      files named ``None_...``. A prefix that is one word gives the files that it gave
      before (the worked example is byte-identical to v5.0.1); a prefix with a space in
      it, which was accepted, is now refused.
    - v5.0.1: corrections for generic (any-station) use, with no change to the worked
      example's tables (byte-identical to v5.0.0). The regulation band is ignored unless
      ``regulated`` is true; a perception window that overlaps gauged data is rejected
      and gauged years without record inside it are folded in once; the Science-profile
      log axis takes its limits from the plotted values; the CSV reader no longer drops
      rows silently and accepts semicolon/decimal-comma files; a station code is no
      longer needed for CSV input; multi-station CEDEX exports are filtered by station
      code; text beginning with "=" stays text in the XLSX tables; the run log records
      the software versions and input checksums. See CHANGELOG.md for the full list.
    - v5.0.0: generalised to any gauging station. All site-specific values (station
      identity, inputs, palaeoflood/perception, regulation, Q_pc and output naming)
      now come from a YAML site configuration (--config); a generic two-column CSV
      input format is supported alongside CEDEX SpreadsheetML; multiple palaeoflood
      events within one perception window are supported. Running the bundled
      worked-example configuration reproduces the previous outputs byte-for-byte.
    - v4.0.0: prepared for public release. The CEDEX inputs, the output directory and
      the journal profile are now selected through a command-line interface (with
      environment-variable fallbacks); machine-specific paths were removed; an optional
      EPS export via poppler's pdftops was added; the code is released under the MIT
      licence. Computed outputs (reconstructed series, fit summary, panel-(a) data and
      the figure) are unchanged from the preceding revision.
    """
    # SPDX-License-Identifier: MIT
    # Copyright (c) 2026 Jose Maria Bodoque
    #
    # Companion code for the Scientific Data manuscript on instantaneous flood-peak
    # discharge reconstruction. The gauging station is described by a YAML site
    # configuration; an example configuration is provided under examples/.
    # Archived-release DOI: <PLACEHOLDER: add the Zenodo DOI once minted>.
    # from __future__ import annotations   (moved to the top of this file)

    import argparse
    import csv
    import hashlib
    import logging
    import math
    import os
    import platform
    import re
    import struct
    from dataclasses import dataclass
    from pathlib import Path

    import lxml.etree as ET
    import matplotlib
    import matplotlib.pyplot as plt
    import numpy as np
    import openpyxl
    import pandas as pd
    import scipy
    from matplotlib import font_manager, gridspec
    from matplotlib.patches import Rectangle
    from matplotlib.text import Text
    from matplotlib.ticker import FuncFormatter, LogFormatterSciNotation
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    from scipy import stats

    # This script only writes files. Selecting the non-interactive Agg backend means that no
    # display or GUI toolkit is needed and no window is opened (batch runs, servers, CI).
    # Set the MPLBACKEND environment variable to choose another backend.
    if not os.environ.get("MPLBACKEND"):
        matplotlib.use("Agg")

    __version__ = "5.0.2"
    __author__ = "Jose Maria Bodoque"
    __license__ = "MIT"

    # ------------------------------------------------------------------
    # Configuration
    # ------------------------------------------------------------------
    SS_NS = {"ss": "urn:schemas-microsoft-com:office:spreadsheet"}
    XML_NS_INDEX = "{urn:schemas-microsoft-com:office:spreadsheet}Index"

    # --- Site identity (populated from the site configuration; see configure_site) ---
    STATION_CODE = None
    STATION_NAME = None
    STATION_RIVER = None
    STATION_BASIN = None
    STATION_AGENCY = None

    # Output directory: defaults to ./outputs (relative to the working directory) and is
    # created when the pipeline runs. Override with --outdir or PEAK_OUTPUT_DIR.
    OUTPUTS_DIR = Path(os.environ.get("PEAK_OUTPUT_DIR", "outputs"))

    # Input files are resolved from the first candidate directory that contains
    # them, so the script runs unchanged whether the input files sit in ./data, next
    # to this script, or in a local working copy. Override explicitly with the
    # PEAK_INPUT_DIR environment variable.
    try:
        _SCRIPT_DIR = str(Path(__file__).resolve().parent)
    except NameError:  # __file__ is undefined in some interactive contexts
        _SCRIPT_DIR = os.getcwd()

    _INPUT_DIR_CANDIDATES = [
        os.environ.get("PEAK_INPUT_DIR"),
        "data",
        str(Path(_SCRIPT_DIR) / "data"),
        _SCRIPT_DIR,
        os.getcwd(),
    ]


    def resolve_input(filename: str, must_exist: bool = False) -> Path:
        """Return a path for ``filename``.

        The first candidate directory that actually contains the file wins. If none do
        and ``must_exist`` is False (the import-time default), the conventional ``data/``
        path is returned so the module imports cleanly without the inputs present; the
        real existence check is deferred to :func:`validate_inputs` at run time.
        """
        searched: list[str] = []
        for directory in _INPUT_DIR_CANDIDATES:
            if not directory:
                continue
            candidate = Path(directory) / filename
            searched.append(str(candidate))
            if candidate.exists():
                return candidate
        if must_exist:
            raise FileNotFoundError(
                f"Could not locate {filename!r}. Searched:\n  " + "\n  ".join(searched)
                + "\nPass --qd-file/--qi-file, set PEAK_INPUT_DIR, or place the file in ./data."
            )
        return Path("data") / filename


    # Input file paths and format are set from the site configuration (see configure_site)
    # and/or the CLI; existence is validated at run time, not import time.
    QD_PATH = None
    QI_PATH = None
    INPUT_FORMAT = "cedex_spreadsheetml"

    # Regulation metadata (populated from the configuration). The calibration is always a
    # single stratum. When REGULATED is True the reservoir-commissioning transition years
    # [TRANSITION_START, TRANSITION_END_EXCLUSIVE) are labelled in the panel-(a) data table
    # and recorded in the fit summary; when it is False the band is ignored entirely.
    TRANSITION_START = None
    TRANSITION_END_EXCLUSIVE = None
    REGULATED = False

    # Q_pc censoring. basis: "all_observed_qi" (percentile over all observed Qi) or
    # "calibration_qi" (percentile over concurrent positive Qi used in the fit); percentile:
    # the analyst-set percentile. Both come from the site configuration; the assumption text
    # (exported in the fit-summary table) is rebuilt from them in configure_site.
    QPC_BASIS = None
    QPC_PERCENTILE = None
    QPC_ASSUMPTION = None

    # ------------------------------------------------------------------
    # Target-journal profile
    # ------------------------------------------------------------------
    # One switch drives the few specifications that differ between target journals, so the same
    # script produces a compliant figure for each. Set with the PEAK_JOURNAL environment
    # variable ("nature" | "science" | "pnas"); default is Nature.
    #   - width_mm           : double-column print width (Nature 183 mm; Science 184 mm; PNAS 178 mm)
    #   - panel_letter_case  : Nature uses lower-case a, b, c; Science/PNAS use upper-case A, B, C
    #   - panel_letter_suffix: none of the three append a suffix (plain "a", "b", ...)
    #   - gridlines          : Science prohibits grid lines; Nature/PNAS tolerate light ones
    #   - minor_ticks        : Science prohibits minor tick marks
    #   - trim_axes_to_data  : Science asks that scales not extend beyond the plotted data
    # NOTE: every text element in the figure is rendered at >= 6 pt regardless of profile, which
    # satisfies the Science and PNAS 6 pt minimum and stays within the Nature 5-7 pt window.
    TARGET_JOURNAL = os.environ.get("PEAK_JOURNAL", "nature").strip().lower()

    JOURNAL_PROFILES = {
        "nature":  {"width_mm": 183.0, "panel_letter_case": "lower", "panel_letter_suffix": "",
                    "gridlines": True,  "minor_ticks": True,  "trim_axes_to_data": False},
        "science": {"width_mm": 184.0, "panel_letter_case": "upper", "panel_letter_suffix": "",
                    "gridlines": False, "minor_ticks": False, "trim_axes_to_data": True},
        "pnas":    {"width_mm": 178.0, "panel_letter_case": "upper", "panel_letter_suffix": "",
                    "gridlines": True,  "minor_ticks": True,  "trim_axes_to_data": False},
    }
    if TARGET_JOURNAL not in JOURNAL_PROFILES:
        raise ValueError(
            f"Unsupported PEAK_JOURNAL {TARGET_JOURNAL!r}; "
            f"choose one of {sorted(JOURNAL_PROFILES)}."
        )
    PROFILE = JOURNAL_PROFILES[TARGET_JOURNAL]

    # Minimum on-figure font size (pt): the Science/PNAS threshold. Every explicit font size
    # in this script is >= this value, and main() verifies it on the drawn figure (a warning
    # is logged if any text falls below it).
    MIN_FONT_PT = 6.0

    # Upper bound for the lower limit of the panel-(a) log y-axis used by the Science
    # profile (0 is undefined on a log scale). The limit actually used is lowered
    # automatically whenever plotted peaks fall below it (see _panel_a_log_limits).
    Y_LOG_FLOOR = 8.0

    # ------------------------------------------------------------------
    # Palaeoflood / perception window (populated from the site configuration)
    # ------------------------------------------------------------------
    # PALAEO_EVENTS: a list (possibly empty) of pre-gauge historical/palaeoflood events,
    # each a dict with keys year, central, lower, upper (a min-max envelope of plausible
    # peak discharge -- NOT a confidence interval). PERCEPTION: the single pre-gauge
    # perception window, or None; a dict with keys start, end_inclusive and threshold (Q_p).
    # Events are kept out of the calibration and the Q_pc basis; they are added only to
    # panel (a) and the output tables. PALAEO_UNCERTAINTY_BASIS / PALAEO_PROVENANCE annotate
    # the method in the fit-summary table. All are set in configure_site.
    PALAEO_EVENTS = []
    PERCEPTION = None
    PERCEPTION_BASIS = None
    PALAEO_UNCERTAINTY_BASIS = None
    PALAEO_PROVENANCE = None

    # Output basenames are derived from a configurable prefix in configure_site.
    OUTPUT_PREFIX = "figure3"
    JOINT_TABLE_BASENAME = None
    RECONSTRUCTED_BASENAME = None
    FIT_SUMMARY_BASENAME = None
    PANEL_A_DATA_BASENAME = None
    FIGURE_BASENAME = None

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%H:%M:%S",
    )
    log = logging.getLogger("reconstruct_peaks")

    # Keep the run log readable: matplotlib's font subsetter (fontTools) and Pillow
    # emit verbose INFO chatter ("glyf pruned", "cmap subsetted", ...) on every
    # savefig once the root logger is at INFO. Raise their thresholds to WARNING.
    for _noisy in ("matplotlib", "matplotlib.font_manager", "fontTools",
                   "fontTools.subset", "fontTools.ttLib", "PIL"):
        logging.getLogger(_noisy).setLevel(logging.WARNING)


    def _check_sans_font() -> None:
        """Warn if neither Helvetica nor Arial is available, so final artwork can be
        rendered on a machine that has them (the figure is metrically fine either way)."""
        try:
            names = list(plt.rcParams.get("font.sans-serif", [])) or ["DejaVu Sans"]
            resolved = Path(font_manager.findfont(font_manager.FontProperties(family=names))).stem
        except Exception:
            return
        if not any(pref.lower() in resolved.lower() for pref in ("Helvetica", "Arial")):
            log.warning(
                "Sans-serif resolved to %r; Helvetica/Arial not found on this system. The "
                "figure is metrically equivalent, but render final journal artwork on a "
                "machine with Helvetica or Arial installed so the embedded font matches the "
                "journal preference (and supply the font file where the journal asks).",
                resolved,
            )


    def _check_min_font(fig) -> None:
        """Verify that no text drawn on the figure is set below ``MIN_FONT_PT``.

        Nominal sizes are checked; mathematical sub/superscripts are reduced by the
        typesetter, as in normal journal typesetting. Call after the canvas has been drawn
        so that tick labels exist.
        """
        sizes = [t.get_fontsize() for t in fig.findobj(Text)
                 if t.get_visible() and t.get_text().strip()]
        if not sizes:
            return
        smallest = float(min(sizes))
        if smallest < MIN_FONT_PT - 1e-9:
            log.warning(
                "Font-size check: the smallest on-figure text is %.1f pt, below the %.0f pt "
                "minimum.", smallest, MIN_FONT_PT,
            )
        else:
            log.info("Font-size check: smallest on-figure text is %.1f pt (minimum %.0f pt).",
                     smallest, MIN_FONT_PT)


    def _sha256(path: Path) -> str:
        """SHA-256 of a file, for the provenance lines of the run log."""
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()


    # ------------------------------------------------------------------
    # Nature/Science publication style
    # ------------------------------------------------------------------
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "Liberation Sans", "DejaVu Sans"],
        # DejaVu Sans gives full maths coverage (incl. the superscript minus) and is
        # sans-serif, so in-figure maths matches the sans-serif labels. "stixsans" fell
        # back to serif STIXGeneral in some environments, breaking the single-typeface rule.
        "mathtext.fontset": "dejavusans",
        "mathtext.default": "regular",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "font.size": 7.0,
        "axes.labelsize": 7.0,
        "axes.titlesize": 7.0,  # <= Nature 7 pt ceiling for any axes title
        "axes.linewidth": 0.6,
        "xtick.labelsize": 6.0,
        "ytick.labelsize": 6.0,
        "xtick.major.size": 2.8,
        "ytick.major.size": 2.8,
        "xtick.minor.size": 1.6,
        "ytick.minor.size": 1.6,
        "xtick.major.width": 0.55,
        "ytick.major.width": 0.55,
        "xtick.minor.width": 0.45,
        "ytick.minor.width": 0.45,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.top": False,
        "ytick.right": False,
        "legend.fontsize": 6.0,
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "legend.handletextpad": 0.45,
        "legend.columnspacing": 1.1,
        "legend.borderaxespad": 0.4,
        "lines.linewidth": 0.9,
        "lines.markersize": 3.0,
        "patch.linewidth": 0.4,
        "savefig.dpi": 600,
        # A "tight" bbox trims the canvas and silently changes the physical width (and
        # therefore the on-page font sizes). Use the standard bbox so the saved figure is
        # exactly the figsize set in main() (the target-journal width); margins are
        # controlled explicitly via the GridSpec parameters there.
        "savefig.bbox": "standard",
        "savefig.pad_inches": 0.0,
        "figure.dpi": 150,
    })

    # Okabe–Ito colorblind-safe palette
    OI_BLACK = "#000000"
    OI_ORANGE = "#E69F00"
    OI_SKY = "#56B4E9"
    OI_GREEN = "#009E73"
    OI_YELLOW = "#F0E442"
    OI_BLUE = "#0072B2"
    OI_VERM = "#D55E00"
    OI_PURPLE = "#CC79A7"

    # Semantic role assignments
    C_ACCENT = OI_VERM
    C_OBSERVED = OI_BLACK
    C_CAL_POST = OI_BLUE  # concurrent calibration pairs, panel (b)
    C_REFERENCE = "0.35"
    C_THRESHOLD = "0.20"
    C_BAND = "0.85"
    C_CENSORED = "0.55"
    C_DIAG = OI_BLUE
    C_PALEO = OI_PURPLE  # palaeoflood point + perception threshold


    # ==================================================================
    # Formatting helpers
    # ==================================================================
    def format_thousands_int(value: float) -> str:
        """Format a numeric value as an integer with comma thousands separators."""
        return f"{value:,.0f}"


    def format_mathtext_thousands_int(value: float) -> str:
        """Format integer-like value for mathtext using punctuation-safe commas."""
        return format_thousands_int(value).replace(",", "{,}")


    def thousands_int_formatter(value: float, _: object) -> str:
        """Matplotlib tick formatter for integer ticks with comma separators."""
        return format_thousands_int(value)


    # ==================================================================
    # Data loading — Spanish-locale CEDEX SpreadsheetML
    # ==================================================================
    def parse_es_number(raw: str | None) -> tuple[float | None, str]:
        """Parse a Spanish-locale numeric string.

        Examples
        --------
        '1.542,00 *' -> (1542.0, '*')
        '-'          -> (None, '')
        '- -'        -> (None, '')

        Returns
        -------
        (value, flag)
            value : float or None
            flag  : '*' if provisional mark is present, else ''
        """
        if raw is None:
            return None, ""

        s = raw.strip()
        if s in {"", "-", "- -"}:
            return None, ""

        flag = "*" if "*" in s else ""
        s = s.replace("*", "").strip()
        s = s.replace(".", "").replace(",", ".")

        try:
            return float(s), flag
        except ValueError:
            log.warning("Could not parse numeric token %r; treating as missing.", raw)
            return None, ""


    def row_to_cells(row: ET._Element) -> list[str | None]:
        """Return SpreadsheetML row cell texts, respecting ss:Index when present."""
        out: list[str | None] = []
        current_col_1based = 1

        for cell in row.findall("ss:Cell", SS_NS):
            idx_attr = cell.get(XML_NS_INDEX)
            if idx_attr is not None:
                current_col_1based = int(idx_attr)

            while len(out) < current_col_1based - 1:
                out.append(None)

            data = cell.find("ss:Data", SS_NS)
            out.append(data.text if data is not None else None)
            current_col_1based += 1

        return out


    def validate_unique_years(df: pd.DataFrame, value_name: str, source_name: str) -> None:
        """Raise on duplicate hydrological-year starts."""
        dup_mask = df["year_start"].duplicated(keep=False)
        if dup_mask.any():
            dup_years = df.loc[dup_mask, "year_start"].tolist()
            raise ValueError(
                f"Duplicate year_start values in {source_name} ({value_name}): {dup_years}"
            )


    def load_cedex(path: Path, value_name: str) -> pd.DataFrame:
        """Load a CEDEX SpreadsheetML 2003 file keyed on hydrological-year start."""
        if not path.exists():
            raise FileNotFoundError(f"Input file not found: {path}")

        # The inputs are plain data files: entity expansion and network access are disabled.
        parser = ET.XMLParser(resolve_entities=False, no_network=True)
        root = ET.parse(str(path), parser).getroot()
        rows = root.findall(".//ss:Row", SS_NS)

        if len(rows) < 3:
            raise ValueError(f"{path.name} does not contain the expected header + data rows.")

        records = []
        other_stations: dict[str, int] = {}
        for row in rows[2:]:
            cells = row_to_cells(row)
            if len(cells) < 4:
                continue

            station, anio, fecha, val = cells[:4]
            if station is None and anio is None and fecha is None and val is None:
                continue

            station = (station or "").strip()
            if station != STATION_CODE:
                # A CEDEX export may hold several stations: keep only the configured one.
                other_stations[station] = other_stations.get(station, 0) + 1
                continue

            if not anio or "-" not in anio:
                raise ValueError(f"Malformed hydrological year token {anio!r} in {path.name}")

            try:
                year_start = int(anio.split("-")[0])
            except Exception as exc:
                raise ValueError(
                    f"Could not parse start year from hydrological year token {anio!r} in {path.name}"
                ) from exc

            value, flag = parse_es_number(val)
            records.append({
                "year_start": year_start,
                value_name: value,
                f"{value_name}_flag": flag,
                f"{value_name}_date": fecha,
            })

        if other_stations:
            log.warning(
                "%s: skipped %d row(s) belonging to other station code(s) %s; only station %s "
                "is used.",
                path.name, sum(other_stations.values()), sorted(other_stations), STATION_CODE,
            )
        if not records:
            raise ValueError(
                f"No usable records for station {STATION_CODE!r} were parsed from {path.name}"
                + (f" (station codes present: {sorted(other_stations)})" if other_stations else "")
                + ". Check station.code in the site configuration."
            )

        df = pd.DataFrame(records).sort_values("year_start").reset_index(drop=True)
        validate_unique_years(df, value_name, path.name)

        non_null = int(df[value_name].notna().sum())
        flagged = int((df[f"{value_name}_flag"] == "*").sum())
        log.info(
            "Loaded %s: %d rows (%d non-null, %d flagged provisional).",
            path.name, len(df), non_null, flagged,
        )
        return df


    _YEAR_TOKEN = re.compile(r"^(\d{4})(?:\s*[-/\u2013]\s*\d{2,4})?$")
    _MISSING_TOKENS = {"", "-", "- -", "na", "n/a", "nan", "null", "none"}


    def _parse_year_token(token: str | None) -> int | None:
        """Hydrological-year start from '1974', '1974.0', '1974-75' or '1974/1975'; else None."""
        if token is None:
            return None
        s = str(token).strip()
        match = _YEAR_TOKEN.match(s)
        if match:
            return int(match.group(1))
        try:
            number = float(s)
        except ValueError:
            return None
        if number.is_integer() and 1000 <= number <= 9999:
            return int(number)
        return None


    def _parse_csv_number(token: str | None, decimal_comma: bool) -> tuple[float, bool]:
        """Parse one CSV value. Returns ``(value, parsed_ok)``; a missing token is (nan, True)."""
        if token is None:
            return math.nan, True
        s = str(token).strip()
        if s.lower() in _MISSING_TOKENS:
            return math.nan, True
        if decimal_comma and "," in s:
            s = s.replace(".", "").replace(",", ".")
        try:
            value = float(s)
        except ValueError:
            return math.nan, False
        return (value, True) if math.isfinite(value) else (math.nan, True)


    def load_csv(path: Path, value_name: str) -> pd.DataFrame:
        """Load a generic two-column (hydrological-year start, value) CSV.

        The first two columns are read as the hydrological-year start and the annual peak;
        any further columns are ignored. The delimiter (comma, semicolon or tab) is detected
        from the first line; with a semicolon or tab delimiter a decimal comma is accepted,
        as written by Spanish-locale spreadsheets (with a comma delimiter the decimal mark
        must be a point). A header row is optional: the first row is taken as a header when
        its first cell is not a year. A year may be a plain year ('1974') or a
        hydrological-year label ('1974-75', '1974/1975'), of which the start year is kept.
        Rows whose year cannot be read are skipped and values that cannot be read are treated
        as missing -- both with a warning, never silently. Flag/date columns (present for
        CEDEX inputs) are left empty so the downstream schema matches :func:`load_cedex`.
        """
        if not path.exists():
            raise FileNotFoundError(f"Input file not found: {path}")
        raw_bytes = path.read_bytes()
        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:  # e.g. a spreadsheet export with an accented header
            text = raw_bytes.decode("latin-1")
        lines = [line for line in text.splitlines() if line.strip()]
        if not lines:
            raise ValueError(f"{path.name}: the file is empty.")
        delimiter = ";" if ";" in lines[0] else ("\t" if "\t" in lines[0] else ",")
        decimal_comma = delimiter != ","
        rows = list(csv.reader(lines, delimiter=delimiter))
        if len(rows[0]) < 2:
            raise ValueError(f"{path.name}: expected at least two columns (year, value).")

        first_data_row = 0
        if _parse_year_token(rows[0][0]) is None:
            first_data_row = 1
            log.info("%s: header row detected (%s).", path.name,
                     ", ".join(cell.strip() for cell in rows[0][:2]))

        years: list[int] = []
        values: list[float] = []
        bad_years: list[str] = []
        bad_values: list[str] = []
        for row in rows[first_data_row:]:
            year = _parse_year_token(row[0] if row else None)
            if year is None:
                bad_years.append((row[0] if row else "").strip())
                continue
            value, parsed_ok = _parse_csv_number(row[1] if len(row) > 1 else None, decimal_comma)
            if not parsed_ok:
                bad_values.append(f"{year}: {row[1].strip()!r}")
            years.append(year)
            values.append(value)

        if bad_years:
            log.warning(
                "%s: skipped %d row(s) whose first column is not a hydrological year (%s%s).",
                path.name, len(bad_years), ", ".join(repr(t) for t in bad_years[:5]),
                ", ..." if len(bad_years) > 5 else "",
            )
        if bad_values:
            log.warning(
                "%s: %d value(s) could not be read as numbers and are treated as missing (%s%s).",
                path.name, len(bad_values), "; ".join(bad_values[:5]),
                "; ..." if len(bad_values) > 5 else "",
            )
        if not years:
            raise ValueError(f"No usable records were parsed from {path.name}.")

        out = pd.DataFrame({
            "year_start": np.asarray(years, dtype=int),
            value_name: np.asarray(values, dtype=float),
            f"{value_name}_flag": "",
            f"{value_name}_date": pd.NA,
        }).sort_values("year_start").reset_index(drop=True)
        validate_unique_years(out, value_name, path.name)
        log.info("Loaded %s: %d rows (%d non-null).",
                 path.name, len(out), int(out[value_name].notna().sum()))
        return out


    def load_series(path: Path, value_name: str) -> pd.DataFrame:
        """Dispatch to the reader for the configured input format."""
        fmt = (INPUT_FORMAT or "cedex_spreadsheetml").lower()
        if fmt in ("cedex_spreadsheetml", "cedex", "xml"):
            return load_cedex(path, value_name)
        if fmt in ("csv", "two_column_csv"):
            return load_csv(path, value_name)
        raise ValueError(
            f"Unsupported inputs.format {INPUT_FORMAT!r}; choose 'cedex_spreadsheetml' or 'csv'."
        )


    def assemble_joint_table() -> pd.DataFrame:
        """Build the year-indexed joint table and classify each year."""
        qd = load_series(QD_PATH, "Qd")
        qi = load_series(QI_PATH, "Qi")

        joint = qd.merge(qi, on="year_start", how="outer")
        joint = joint.sort_values("year_start").reset_index(drop=True)

        def classify(row: pd.Series) -> str:
            if pd.notna(row["Qi"]):
                return "observed"
            if pd.notna(row["Qd"]):
                return "reconstructible"
            return "unrecoverable"

        joint["class"] = joint.apply(classify, axis=1)

        log.info(
            "Class counts -> %s (total=%d)",
            joint["class"].value_counts().to_dict(),
            len(joint),
        )
        return joint


    # ==================================================================
    # OLS algebra — log-log fit + Duan smearing
    # ==================================================================
    @dataclass
    class OLSFit:
        a: float
        b: float
        s: float
        R2: float
        n: int
        a_ci95: tuple[float, float]
        b_ci95: tuple[float, float]
        phi_duan: float
        lnQd_mean: float
        Sxx: float
        residuals: np.ndarray
        fitted_lnQi: np.ndarray
        t_crit: float

        def predict_central(self, qd_values: np.ndarray) -> np.ndarray:
            """Eq. 2: Q_hat_i = phi * exp(a) * Q_d^b — the Duan-corrected conditional
            MEAN, back-transformed to native units. This is NOT the centre of the
            back-transformed prediction interval (see predict_median)."""
            qd_values = np.asarray(qd_values, dtype=float)
            if np.any(~np.isfinite(qd_values)) or np.any(qd_values <= 0):
                raise ValueError("All Qd values must be finite and strictly positive.")
            return self.phi_duan * np.exp(self.a) * np.power(qd_values, self.b)

        def predict_median(self, qd_values: np.ndarray) -> np.ndarray:
            """Back-transformed conditional MEDIAN, exp(a + b ln Q_d). With normal
            log-space errors this is the geometric centre of the 95 % prediction
            interval, so a marker at this value is consistent with its PI whiskers.
            No Duan smearing factor is applied (smearing corrects the mean, not the
            median)."""
            qd_values = np.asarray(qd_values, dtype=float)
            if np.any(~np.isfinite(qd_values)) or np.any(qd_values <= 0):
                raise ValueError("All Qd values must be finite and strictly positive.")
            return np.exp(self.a + self.b * np.log(qd_values))

        def predict_pi95(self, qd_values: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            """Eq. 3: 95 % prediction interval in log space, back-transformed."""
            qd_values = np.asarray(qd_values, dtype=float)
            if np.any(~np.isfinite(qd_values)) or np.any(qd_values <= 0):
                raise ValueError("All Qd values must be finite and strictly positive.")

            ln_qd = np.log(qd_values)
            center_ln = self.a + self.b * ln_qd
            se = self.s * np.sqrt(
                1.0 + 1.0 / self.n + (ln_qd - self.lnQd_mean) ** 2 / self.Sxx
            )
            margin = self.t_crit * se
            return np.exp(center_ln - margin), np.exp(center_ln + margin)


    def fit_loglog_ols(qd: np.ndarray, qi: np.ndarray) -> OLSFit:
        """Fit ln(Qi) = a + b ln(Qd) + eps by OLS with explicit algebra."""
        qd = np.asarray(qd, dtype=float)
        qi = np.asarray(qi, dtype=float)

        if len(qd) != len(qi):
            raise ValueError("qd and qi must have the same length.")
        if len(qd) < 3:
            raise ValueError("Need at least 3 concurrent (Qi, Qd) pairs.")
        if np.any(~np.isfinite(qd)) or np.any(~np.isfinite(qi)):
            raise ValueError("qd and qi must contain only finite values.")
        if np.any(qd <= 0) or np.any(qi <= 0):
            raise ValueError("qd and qi must be strictly positive for log-log OLS.")

        x = np.log(qd)
        y = np.log(qi)
        n = len(x)

        x_mean = float(x.mean())
        y_mean = float(y.mean())

        Sxx = float(np.sum((x - x_mean) ** 2))
        if Sxx <= 0:
            raise ValueError("Degenerate calibration data: ln(Qd) has zero variance.")

        Sxy = float(np.sum((x - x_mean) * (y - y_mean)))
        b = Sxy / Sxx
        a = y_mean - b * x_mean

        yhat = a + b * x
        residuals = y - yhat
        s = float(np.sqrt(np.sum(residuals ** 2) / (n - 2)))

        Syy = float(np.sum((y - y_mean) ** 2))
        if Syy <= 0:
            raise ValueError("Degenerate calibration data: ln(Qi) has zero variance.")
        r_squared = 1.0 - float(np.sum(residuals ** 2)) / Syy

        se_b = s / np.sqrt(Sxx)
        se_a = s * np.sqrt(1.0 / n + x_mean ** 2 / Sxx)
        t_crit = float(stats.t.ppf(0.975, df=n - 2))

        a_ci = (a - t_crit * se_a, a + t_crit * se_a)
        b_ci = (b - t_crit * se_b, b + t_crit * se_b)
        phi = float(np.mean(np.exp(residuals)))

        return OLSFit(
            a=a,
            b=b,
            s=s,
            R2=r_squared,
            n=n,
            a_ci95=a_ci,
            b_ci95=b_ci,
            phi_duan=phi,
            lnQd_mean=x_mean,
            Sxx=Sxx,
            residuals=residuals,
            fitted_lnQi=yhat,
            t_crit=t_crit,
        )


    # ==================================================================
    # Helper utilities
    # ==================================================================
    def finite_positive_series(values: pd.Series) -> pd.Series:
        """Return only finite positive values from a pandas Series."""
        numeric = pd.to_numeric(values, errors="coerce")
        return numeric[np.isfinite(numeric) & (numeric > 0)]


    def safe_fmt(value: float | int | np.floating | None, ndigits: int = 3) -> str:
        """Safely format a scalar for annotations."""
        if value is None:
            return "NA"
        try:
            value = float(value)
        except Exception:
            return "NA"
        if not math.isfinite(value):
            return "NA"
        return f"{value:.{ndigits}f}"


    def build_fit_summary_row(
        fit: OLSFit,
        joint: pd.DataFrame,
        q_pc: float,
        q_pc_basis: str,
        n_calib_raw: int,
        n_calib_used: int,
        n_calib_dropped: int,
        n_reconstructible_candidate: int,
        n_reconstructible_used: int,
        n_reconstructible_dropped: int,
    ) -> pd.DataFrame:
        """Assemble one-row fit summary table for CSV/XLSX export."""
        counts = joint["class"].value_counts().to_dict()
        return pd.DataFrame([{
            "station_code": STATION_CODE,
            "transition_start": TRANSITION_START if REGULATED else None,
            "transition_end_inclusive": (TRANSITION_END_EXCLUSIVE - 1) if REGULATED else None,
            "q_pc_percentile": QPC_PERCENTILE,
            "q_pc_basis": q_pc_basis,
            "q_pc_value": q_pc,
            "n_total_years": len(joint),
            "n_observed": counts.get("observed", 0),
            "n_reconstructible": counts.get("reconstructible", 0),
            "n_unrecoverable": counts.get("unrecoverable", 0),
            "n_calibration_raw": n_calib_raw,
            "n_calibration_used": n_calib_used,
            "n_calibration_dropped": n_calib_dropped,
            "n_reconstructible_candidate": n_reconstructible_candidate,
            "n_reconstructible_used": n_reconstructible_used,
            "n_reconstructible_dropped": n_reconstructible_dropped,
            "a_log_intercept": fit.a,
            "b_log_slope": fit.b,
            "s_residual_sd": fit.s,
            "R2": fit.R2,
            "phi_duan": fit.phi_duan,
            "n_fit": fit.n,
            "a_ci95_low": fit.a_ci95[0],
            "a_ci95_high": fit.a_ci95[1],
            "b_ci95_low": fit.b_ci95[0],
            "b_ci95_high": fit.b_ci95[1],
            "lnQd_mean": fit.lnQd_mean,
            "Sxx": fit.Sxx,
            "t_crit_95_two_sided": fit.t_crit,
        }])


    # ==================================================================
    # Panel builders
    # ==================================================================
    def build_panel_a_table(joint: pd.DataFrame, recon: pd.DataFrame, q_pc: float) -> pd.DataFrame:
        """Build the year-by-year data table actually plotted in panel (a)."""
        out = joint[["year_start", "class", "Qd"]].copy()

        out["Qi_observed"] = np.where(
            joint["class"].to_numpy() == "observed",
            joint["Qi"].to_numpy(),
            np.nan,
        )

        out = out.merge(
            recon[["year_start", "Qi_median", "Qi_lower95", "Qi_upper95", "Qi_mean_duan",
                   "extrapolated"]],
            on="year_start",
            how="left",
        ).rename(columns={
            "Qi_median": "Qi_reconstructed_median",
            "Qi_lower95": "Qi_reconstructed_lower95",
            "Qi_upper95": "Qi_reconstructed_upper95",
            "Qi_mean_duan": "Qi_reconstructed_mean_duan",
            "extrapolated": "reconstructed_extrapolated",
        })
        out["reconstructed_extrapolated"] = out["reconstructed_extrapolated"].fillna(False)

        is_unrecoverable = (out["class"] == "unrecoverable").to_numpy()
        out["censored_low"] = np.where(is_unrecoverable, 0.0, np.nan)
        out["censored_high"] = np.where(is_unrecoverable, q_pc, np.nan)

        # Labelled only for a regulated station; otherwise the band is ignored entirely.
        if REGULATED:
            out["in_reservoir_commissioning"] = (
                (out["year_start"] >= TRANSITION_START) &
                (out["year_start"] < TRANSITION_END_EXCLUSIVE)
            )
        else:
            out["in_reservoir_commissioning"] = False
        out["Q_pc_threshold"] = q_pc
        return out


    def write_dataframe_to_xlsx(df: pd.DataFrame, path: Path, sheet_name: str) -> None:
        """Write a DataFrame to a styled XLSX file."""
        header_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", start_color="305496")
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
        body_font = Font(name="Arial", size=10)
        thin = Side(border_style="thin", color="BFBFBF")
        cell_border = Border(left=thin, right=thin, top=thin, bottom=thin)

        int_cols = {
            "year_start", "n_total_years", "n_observed", "n_reconstructible",
            "n_unrecoverable", "n_calibration_raw", "n_calibration_used",
            "n_calibration_dropped", "n_reconstructible_candidate",
            "n_reconstructible_used", "n_reconstructible_dropped", "n_fit",
            "station_code", "transition_start", "transition_end_inclusive",
        }

        def pick_format(col_name: str, series: pd.Series) -> str:
            name = col_name.lower()
            if name in int_cols:
                return "0"
            if pd.api.types.is_integer_dtype(series):
                return "0"
            if pd.api.types.is_bool_dtype(series):
                return "@"
            if pd.api.types.is_float_dtype(series):
                discharge_tokens = (
                    "q_pc_value", "q_pc_threshold", "qd", "qi", "censored", "perception_threshold",
                    "q_perception_value", "palaeoflood_central", "palaeoflood_envelope",
                )
                if any(token in name for token in discharge_tokens):
                    return "#,##0.00"
                return "0.00000"
            return "@"

        wb = Workbook()
        # Provenance in the workbook properties: which script and version wrote the table.
        wb.properties.creator = "reconstruct_peaks.py"
        wb.properties.title = sheet_name
        wb.properties.description = f"Written by reconstruct_peaks.py v{__version__}"
        ws = wb.active
        ws.title = sheet_name[:31]

        for col_idx, col_name in enumerate(df.columns, start=1):
            cell = ws.cell(row=1, column=col_idx, value=col_name)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_align
            cell.border = cell_border

        col_formats = {
            col_idx: pick_format(col_name, df[col_name])
            for col_idx, col_name in enumerate(df.columns, start=1)
        }

        for row_idx, (_, row) in enumerate(df.iterrows(), start=2):
            for col_idx, col_name in enumerate(df.columns, start=1):
                value = row[col_name]
                cell = ws.cell(row=row_idx, column=col_idx, value=(None if pd.isna(value) else value))
                if cell.data_type == "f":
                    # Text from the data or the configuration that happens to begin with "="
                    # must stay text: nothing here is meant to be evaluated as a formula.
                    cell.data_type = "s"
                cell.font = body_font
                cell.number_format = col_formats[col_idx]
                cell.alignment = Alignment(
                    horizontal=("right" if col_formats[col_idx] != "@" else "left"),
                    vertical="center",
                )
                cell.border = cell_border

        for col_idx, col_name in enumerate(df.columns, start=1):
            header_width = len(str(col_name))
            sample_values = df[col_name].head(50).tolist()
            body_width = max((len(str(value)) for value in sample_values), default=0)
            width = min(max(header_width, int(body_width) + 1, 9), 28)
            ws.column_dimensions[get_column_letter(col_idx)].width = width

        ws.row_dimensions[1].height = 28
        ws.freeze_panes = "A2"
        wb.save(path)


    def panel_label(ax, label: str) -> None:
        """Store panel letter for later placement in figure coordinates."""
        ax._panel_letter = label


    def place_panel_letters(fig, axes_by_letter: dict[str, plt.Axes], dx: float = 0.0, dy: float = 0.012) -> None:
        """Draw panel letters in figure coordinates so they align across panels."""
        fig.canvas.draw()
        for letter, ax in axes_by_letter.items():
            if not getattr(ax, "_panel_letter", None):
                continue
            bbox = ax.get_position()
            glyph = letter.upper() if PROFILE["panel_letter_case"] == "upper" else letter.lower()
            fig.text(
                bbox.x0 + dx,
                bbox.y1 + dy,
                f"{glyph}{PROFILE['panel_letter_suffix']}",
                fontsize=8.0,  # Nature: 8 pt bold panel letters
                fontweight="bold",
                va="bottom",
                ha="left",
                zorder=20,
            )


    def style_linear_axes(ax) -> None:
        """Apply consistent styling to linear-scale panels."""
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_linewidth(0.6)
        if PROFILE["gridlines"]:
            ax.grid(which="major", color="0.85", linewidth=0.35, alpha=0.6, zorder=0)
        if not PROFILE["minor_ticks"]:
            ax.minorticks_off()
        ax.set_axisbelow(True)


    def style_log_axes(ax) -> None:
        """Apply consistent styling to log-scale panels."""
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_linewidth(0.6)
        if PROFILE["gridlines"]:
            ax.grid(which="major", color="0.82", linewidth=0.35, alpha=0.7, zorder=0)
            ax.grid(which="minor", color="0.90", linewidth=0.25, alpha=0.6, zorder=0)
        if not PROFILE["minor_ticks"]:
            ax.minorticks_off()
        ax.set_axisbelow(True)
        # Mirror major ticks to the top/right (tick marks only, not grid lines).
        ax.tick_params(which="major", top=True, right=True)
        ax.tick_params(which="minor", top=PROFILE["minor_ticks"], right=PROFILE["minor_ticks"])


    def _panel_a_log_limits(joint: pd.DataFrame, recon: pd.DataFrame, q_pc: float,
                            events: list, perception: dict | None) -> tuple[float, float]:
        """Limits of the panel-(a) log y-axis (Science profile), from the plotted values.

        The lower limit is ``Y_LOG_FLOOR`` unless plotted peaks fall below it, in which case
        it drops to 0.6 x the smallest plotted positive value, so no point or whisker is
        hidden. The upper limit clears the largest plotted value (observed peak, upper
        prediction bound, palaeoflood envelope or threshold) by 18 %.
        """
        observed = finite_positive_series(joint.loc[joint["class"] == "observed", "Qi"])
        lows = [float(observed.min())] if len(observed) else []
        tops = [float(q_pc)] + [float(e["upper"]) for e in events]
        if len(observed):
            tops.append(float(observed.max()))
        if perception is not None:
            tops.append(float(perception["threshold"]))
        if recon is not None and len(recon):
            lows.append(float(recon["Qi_lower95"].min()))
            tops.append(float(recon["Qi_upper95"].max()))
        floor = min([Y_LOG_FLOOR] + [0.6 * value for value in lows if value > 0])
        return floor, max(tops) * 1.18


    def build_panel_a(ax, joint: pd.DataFrame, recon: pd.DataFrame, q_pc: float,
                      events: list | None = None, perception: dict | None = None) -> None:
        """Panel (a): assembled instantaneous-peak series."""
        events = events or []
        # Science uses a log y-axis here (set below); censored/perception bars then start
        # at the axis floor rather than 0.
        log_limits = (_panel_a_log_limits(joint, recon, q_pc, events, perception)
                      if PROFILE["trim_axes_to_data"] else None)
        y_bar_floor = log_limits[0] if log_limits else 0.0
        unrecoverable = joint[joint["class"] == "unrecoverable"]
        if not unrecoverable.empty:
            ax.vlines(
                unrecoverable["year_start"],
                ymin=y_bar_floor,
                ymax=q_pc,
                colors=C_CENSORED,
                linewidth=0.7,
                alpha=0.7,
                zorder=1,
                label=r"No data (censored $\leq Q_{pc}$)",
            )

        if not recon.empty:
            # Split reconstructed years into those driven by an in-range Q_d and those whose
            # Q_d exceeds the calibration maximum (flagged upstream in main()).
            if "extrapolated" in recon.columns:
                is_ext = recon["extrapolated"].fillna(False).to_numpy(dtype=bool)
            else:
                is_ext = np.zeros(len(recon), dtype=bool)
            in_range = recon.loc[~is_ext]
            extrap = recon.loc[is_ext]

            if not in_range.empty:
                ax.errorbar(
                    in_range["year_start"],
                    in_range["Qi_median"],
                    yerr=[
                        in_range["Qi_median"] - in_range["Qi_lower95"],
                        in_range["Qi_upper95"] - in_range["Qi_median"],
                    ],
                    fmt="s", markersize=3.0, mfc=C_ACCENT, mec=C_ACCENT, ecolor=C_ACCENT,
                    elinewidth=0.55, capsize=1.4, capthick=0.55, linestyle="none", zorder=3,
                    label=r"Reconstructed $Q_i$ (median, 95 % PI)",
                )

            if not extrap.empty:
                # Open marker signals a qualitatively different, out-of-calibration estimate;
                # an in-panel note labels it (kept out of the legend to avoid crowding).
                ax.errorbar(
                    extrap["year_start"],
                    extrap["Qi_median"],
                    yerr=[
                        extrap["Qi_median"] - extrap["Qi_lower95"],
                        extrap["Qi_upper95"] - extrap["Qi_median"],
                    ],
                    fmt="s", markersize=3.6, mfc="white", mec=C_ACCENT, mew=0.7, ecolor=C_ACCENT,
                    elinewidth=0.55, capsize=1.4, capthick=0.55, linestyle="none", zorder=3,
                    label="_nolegend_",
                )
                for _, r in extrap.iterrows():
                    ax.annotate(
                        f"{int(r['year_start'])}: extrapolated\nabove calibration maximum",
                        xy=(r["year_start"], r["Qi_median"] if PROFILE["trim_axes_to_data"] else r["Qi_upper95"]),
                        xytext=(-30, 0) if PROFILE["trim_axes_to_data"] else (-3, 9), textcoords="offset points",
                        ha="right", va="center" if PROFILE["trim_axes_to_data"] else "bottom", fontsize=6.0, color=C_ACCENT,
                        linespacing=0.95,
                        arrowprops=dict(arrowstyle="-", lw=0.45, color=C_ACCENT),
                    )

        observed = joint[joint["class"] == "observed"]
        if not observed.empty:
            ax.scatter(
                observed["year_start"],
                observed["Qi"],
                s=11,
                facecolor=C_OBSERVED,
                edgecolor=C_OBSERVED,
                linewidth=0.0,
                zorder=4,
                label=r"Observed $Q_i$",
            )

        # ---- palaeoflood event(s) + perception window ----
        if perception is not None and events:
            win_lo = perception["start"] - 0.6
            win_hi = perception["end_inclusive"] + 0.6
            q_p = perception["threshold"]
            # demarcate the pre-gauge perception window
            ax.axvspan(win_lo, win_hi, facecolor=C_BAND, alpha=0.55, linewidth=0.0, zorder=0)
            # perception threshold Q_p over the window (distinct style/colour from Q_pc)
            ax.hlines(
                q_p, xmin=win_lo, xmax=win_hi,
                colors=C_PALEO, linewidth=0.85, linestyle=(0, (3, 1, 1, 1)), zorder=2,
            )
            # window years that did not exceed Q_p: left-censored [0, Q_p]
            event_years = {e["year"] for e in events}
            ne_years = [y for y in range(perception["start"], perception["end_inclusive"] + 1)
                        if y not in event_years]
            if ne_years:
                ax.vlines(ne_years, ymin=y_bar_floor, ymax=q_p, colors=C_CENSORED,
                          linewidth=0.7, alpha=0.7, zorder=1)
            # each event's min-max envelope drawn as a translucent vertical BAR -- a
            # deliberately different glyph from the capped error-bar whiskers used for the
            # statistical 95 % PIs, so the non-probabilistic envelope cannot be read as a CI.
            # A diamond marks the central estimate. Only the first event carries a legend label.
            bar_w = 0.9
            palaeo_label = (f"Palaeoflood {events[0]['year']} (min\u2013max envelope)"
                            if len(events) == 1 else "Palaeoflood events (min\u2013max envelope)")
            for _i, e in enumerate(events):
                ax.add_patch(Rectangle(
                    (e["year"] - bar_w / 2.0, e["lower"]),
                    bar_w, e["upper"] - e["lower"],
                    facecolor=C_PALEO, alpha=0.30, edgecolor=C_PALEO, linewidth=0.5, zorder=4,
                    label=(palaeo_label if _i == 0 else None),
                ))
                ax.plot(
                    [e["year"]], [e["central"]],
                    marker="D", markersize=3.4, mfc=C_PALEO, mec="black", mew=0.35,
                    linestyle="none", zorder=5,
                )
            # annotate Q_p just to the right of the window
            qp_str = format_mathtext_thousands_int(q_p)
            ax.annotate(
                rf"$Q_p={qp_str}\,\mathrm{{m}}^3\,\mathrm{{s}}^{{-1}}$",
                xy=(win_hi, q_p), xycoords="data", xytext=(2, 1), textcoords="offset points",
                ha="left", va="bottom", fontsize=6.0, color=C_PALEO,
            )

        # Q_pc governs only the systematic gauged record; clip the line to those years so it
        # does not cross the pre-gauge perception window.
        sys_mask = ~joint["class"].isin(["palaeoflood", "perception_nonexceedance"])
        if bool(sys_mask.any()):
            x_sys_lo = float(joint.loc[sys_mask, "year_start"].min())
            x_sys_hi = float(joint.loc[sys_mask, "year_start"].max())
        else:
            x_sys_lo = (float(perception["end_inclusive"]) + 0.6
                        if perception is not None else float(joint["year_start"].min()))
            x_sys_hi = float(joint["year_start"].max())
        ax.hlines(q_pc, xmin=x_sys_lo, xmax=x_sys_hi,
                  color=C_THRESHOLD, linewidth=0.7, linestyle=(0, (4, 2)), zorder=2)
        q_pc_str = format_mathtext_thousands_int(q_pc)
        ax.annotate(
            rf"$Q_{{pc}}={q_pc_str}\,\mathrm{{m}}^3\,\mathrm{{s}}^{{-1}}$",
            xy=(0.985, q_pc),
            xycoords=("axes fraction", "data"),
            xytext=(0, 2),
            textcoords="offset points",
            ha="right",
            va="bottom",
            fontsize=6.0,
            color="0.15",
        )

        ax.set_xlabel("Hydrological year")
        ax.set_ylabel(r"$Q_i$ (m$^3$ s$^{-1}$)")
        if PROFILE["trim_axes_to_data"]:
            # Science: a log y-axis spreads the gauged-era peaks over more vertical space
            # and removes the large empty band between them and any palaeoflood envelope
            # (Science asks that the data area be maximised). Power-of-10 tick labels are
            # the Science preference; the censored/perception bars start at the axis floor
            # (0 is undefined on a log axis). The limits come from the plotted values.
            ax.set_yscale("log")
            ax.set_ylim(*log_limits)
            ax.yaxis.set_major_formatter(LogFormatterSciNotation())
            n_not_drawable = int((pd.to_numeric(observed["Qi"], errors="coerce") <= 0).sum())
            if n_not_drawable:
                log.warning(
                    "%d observed peak(s) <= 0 cannot be drawn on the logarithmic y-axis of "
                    "panel (a).", n_not_drawable,
                )
        else:
            ax.set_ylim(bottom=0)
            ax.yaxis.set_major_formatter(FuncFormatter(thousands_int_formatter))
        ax.margins(x=0.01)
        if perception is not None:
            ax.set_xlim(perception["start"] - 0.9, float(joint["year_start"].max()) + 0.8)

        style_linear_axes(ax)
        panel_label(ax, "a")

        ax.legend(
            loc="lower right",
            bbox_to_anchor=(1.0, 1.045),
            ncol=4,
            frameon=False,
            fontsize=6.0,
            handletextpad=0.4,
            columnspacing=1.1,
            borderpad=0.0,
            labelspacing=0.32,
        )


    def build_panel_b(ax, fit: OLSFit, qd: np.ndarray, qi: np.ndarray) -> None:
        """Panel (b): log-log calibration (single stratum). The solid predictor is the
        conditional median (the centre of the 95 % PI); the Duan-corrected mean of Eq. 2
        is drawn as a thin reference."""
        qd_grid = np.logspace(np.log10(qd.min() * 0.85), np.log10(qd.max() * 1.15), 300)
        qi_pred_median = fit.predict_median(qd_grid)
        qi_pred_mean = fit.predict_central(qd_grid)
        qi_low_pi, qi_up_pi = fit.predict_pi95(qd_grid)

        ln_grid = np.log(qd_grid)
        se_line = fit.s * np.sqrt(1.0 / fit.n + (ln_grid - fit.lnQd_mean) ** 2 / fit.Sxx)
        center_ln = fit.a + fit.b * ln_grid
        qi_low_ci = np.exp(center_ln - fit.t_crit * se_line)
        qi_up_ci = np.exp(center_ln + fit.t_crit * se_line)

        # PI as an unfilled dashed envelope, CI as a solid translucent fill: the two no
        # longer differ by transparency alone, so they stay distinct in greyscale and under
        # colour-vision-deficiency simulation (the unfilled PI also avoids the "screen
        # shading" Science discourages). Both remain vector (alpha-faithful) in PDF/SVG.
        ax.fill_between(
            qd_grid,
            qi_low_pi,
            qi_up_pi,
            facecolor="none",
            edgecolor=C_ACCENT,
            linewidth=0.5,
            linestyle=(0, (3, 1.5)),
            label="95 % PI (Eq. 3)",
            zorder=1,
        )
        ax.fill_between(
            qd_grid,
            qi_low_ci,
            qi_up_ci,
            facecolor=C_ACCENT,
            alpha=0.28,
            edgecolor="none",
            label="95 % CI on line",
            zorder=2,
        )
        ax.plot(qd_grid, qi_pred_median, color=C_ACCENT, linewidth=1.0,
                label="Median predictor", zorder=4)
        ax.plot(qd_grid, qi_pred_mean, color=C_ACCENT, linewidth=0.8,
                linestyle=(0, (1, 1)), label=r"Duan mean (Eq. 2)", zorder=4)

        # Axis padding: generous by default; trimmed close to the data for Science, which asks
        # that scales not extend beyond the plotted range. The 1:1 line spans the axis range.
        pad_lo, pad_hi = (0.88, 1.14) if PROFILE["trim_axes_to_data"] else (0.62, 1.62)
        lo = float(min(qd.min(), qi.min()) * pad_lo)
        hi = float(max(qd.max(), qi.max()) * pad_hi)
        ax.plot(
            [lo, hi],
            [lo, hi],
            color=C_REFERENCE,
            linewidth=0.5,
            linestyle=(0, (4, 2)),
            label="1:1 line",
            zorder=3,
        )

        # Single calibration stratum: all concurrent (Q_d, Q_i) pairs are plotted and
        # fitted together; no regulation-regime split is applied.
        ax.scatter(
            qd,
            qi,
            s=16,
            marker="o",
            facecolor="white",
            edgecolor=C_CAL_POST,
            linewidth=0.55,
            zorder=5,
            label=f"Concurrent $(Q_d, Q_i)$\npairs (n = {len(qd)})",
        )

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_box_aspect(1.0)
        ax.set_xlabel(r"$Q_d$ (m$^3$ s$^{-1}$)")
        ax.set_ylabel(r"$Q_i$ (m$^3$ s$^{-1}$)")
        # Science prefers powers of 10 on log scales; Nature/PNAS keep the compact
        # comma-integer ticks (plain numbers read well over the few decades a calibration spans).
        if PROFILE["trim_axes_to_data"]:
            ax.xaxis.set_major_formatter(LogFormatterSciNotation())
            ax.yaxis.set_major_formatter(LogFormatterSciNotation())
        else:
            ax.xaxis.set_major_formatter(FuncFormatter(thousands_int_formatter))
            ax.yaxis.set_major_formatter(FuncFormatter(thousands_int_formatter))

        x = np.log(qd)
        y = np.log(qi)
        yhat = fit.a + fit.b * x
        residuals = y - yhat
        hii = 1.0 / fit.n + (x - fit.lnQd_mean) ** 2 / fit.Sxx
        mse = float(np.sum(residuals ** 2) / (fit.n - 2))
        cook_d = (residuals ** 2 / (2 * mse)) * (hii / (1.0 - hii) ** 2)
        n_flag = int((cook_d > 4.0 / fit.n).sum())

        eq_text = (
            rf"$\ln Q_i = {fit.a:.3f} + {fit.b:.3f}\,\ln Q_d$"
            "\n"
            rf"$R^2 = {fit.R2:.3f}$, $\varphi = {fit.phi_duan:.3f}$"
            "\n"
            rf"Cook's $D > 4/n$: {n_flag}/{fit.n}"
        )
        ax.text(
            0.035,
            0.965,
            eq_text,
            transform=ax.transAxes,
            va="top",
            ha="left",
            fontsize=6.0,
            color="0.15",
            bbox=dict(
                facecolor="white",
                edgecolor="0.75",
                boxstyle="round,pad=0.28",
                linewidth=0.4,
                alpha=0.92,
            ),
            zorder=6,
        )

        style_log_axes(ax)
        panel_label(ax, "b")

        legend = ax.legend(
            loc="lower right",
            bbox_to_anchor=(0.995, 0.02),
            ncol=1,
            frameon=True,
            fancybox=False,
            fontsize=6.0,
            handlelength=1.0,
            handletextpad=0.4,
            labelspacing=0.18,
            borderpad=0.26,
        )
        legend.get_frame().set_facecolor("white")
        legend.get_frame().set_edgecolor("0.75")
        legend.get_frame().set_linewidth(0.4)
        legend.get_frame().set_alpha(0.92)


    def build_panel_c(ax, fit: OLSFit) -> None:
        """Panel (c): homoscedasticity check — |residual| vs fitted ln Q_i."""
        abs_residuals = np.abs(fit.residuals)
        median_abs_residual = float(np.median(abs_residuals))

        rho = np.nan
        p_rho = np.nan
        try:
            rho_result = stats.spearmanr(abs_residuals, fit.fitted_lnQi)
            rho = float(rho_result.statistic)
            p_rho = float(rho_result.pvalue)
        except Exception:
            pass

        ax.scatter(
            fit.fitted_lnQi,
            abs_residuals,
            s=14,
            facecolor="white",
            edgecolor=C_DIAG,
            linewidth=0.55,
            zorder=3,
        )
        ax.axhline(
            median_abs_residual,
            color=C_ACCENT,
            linewidth=0.8,
            linestyle=(0, (4, 2)),
            zorder=2,
        )
        # Label the median line directly; a one-item legend here duplicated the Spearman
        # box. The legend now appears only when an OLS heteroscedasticity trend is drawn.
        ax.annotate(
            f"median = {median_abs_residual:.3f}",
            xy=(0.02, median_abs_residual), xycoords=("axes fraction", "data"),
            xytext=(2, 8), textcoords="offset points", ha="left", va="bottom",
            fontsize=6.0, color=C_ACCENT,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.4, alpha=0.85),
        )

        x = fit.fitted_lnQi
        trend_drawn = False
        if len(x) >= 2 and np.std(x) > 0 and math.isfinite(p_rho) and p_rho < 0.05:
            slope, intercept = np.polyfit(x, abs_residuals, 1)
            x_line = np.linspace(x.min(), x.max(), 100)
            ax.plot(
                x_line,
                slope * x_line + intercept,
                color="0.45",
                linewidth=0.7,
                linestyle=(0, (1, 1.5)),
                label="OLS trend (p < 0.05)",
                zorder=2,
            )
            trend_drawn = True

        ax.set_xlabel(r"Fitted $\ln Q_i$")
        ax.set_ylabel("|residual| (log space)")
        ax.set_box_aspect(1.0)

        # headroom so the annotation boxes sit clearly above all scattered points
        _amax = float(np.max(abs_residuals)) if len(abs_residuals) else 0.5
        ax.set_ylim(0.0, _amax * 1.28)
        ax.margins(x=0.04)

        ax.text(
            0.03,
            0.97,
            f"Spearman \u03c1 = {safe_fmt(rho, 2)}\n"
            f"p = {safe_fmt(p_rho, 2)}",
            transform=ax.transAxes,
            va="top",
            ha="left",
            fontsize=6.0,
            color="0.15",
            bbox=dict(
                facecolor="white",
                edgecolor="0.75",
                boxstyle="round,pad=0.28",
                linewidth=0.4,
                alpha=0.92,
            ),
            zorder=6,
        )

        style_linear_axes(ax)
        panel_label(ax, "c")

        if trend_drawn:
            legend = ax.legend(
                loc="upper right",
                bbox_to_anchor=(0.985, 0.98),
                fontsize=6.0,
                frameon=True,
                fancybox=False,
                handletextpad=0.4,
                borderpad=0.32,
            )
            legend.get_frame().set_facecolor("white")
            legend.get_frame().set_edgecolor("0.75")
            legend.get_frame().set_linewidth(0.4)
            legend.get_frame().set_alpha(0.92)


    def build_panel_d(ax, fit: OLSFit) -> None:
        """Panel (d): normal Q-Q plot of standardised log-space residuals."""
        z = fit.residuals / fit.s
        z_sorted = np.sort(z)
        n = len(z_sorted)

        p = (np.arange(1, n + 1) - 0.5) / n
        z_theoretical = stats.norm.ppf(p)

        lo = float(min(z_theoretical.min(), z_sorted.min())) - 0.4
        hi = float(max(z_theoretical.max(), z_sorted.max())) + 0.4

        se = np.sqrt(p * (1 - p)) / (np.sqrt(n) * stats.norm.pdf(z_theoretical))
        ax.fill_between(
            z_theoretical,
            z_theoretical - 1.96 * se,
            z_theoretical + 1.96 * se,
            facecolor=C_ACCENT,
            alpha=0.18,
            edgecolor="none",
            label="95 % pointwise envelope",
            zorder=1,
        )
        ax.plot([lo, hi], [lo, hi], color=C_REFERENCE, linewidth=0.6, linestyle="-", label="Identity line", zorder=2)
        ax.scatter(
            z_theoretical,
            z_sorted,
            s=14,
            facecolor="white",
            edgecolor=C_DIAG,
            linewidth=0.55,
            zorder=3,
            label=f"Std. residuals (n = {n})",
        )

        shapiro_w = np.nan
        shapiro_p = np.nan
        try:
            shapiro = stats.shapiro(z)
            shapiro_w = float(shapiro.statistic)
            shapiro_p = float(shapiro.pvalue)
        except Exception:
            pass

        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
        ax.set_box_aspect(1.0)
        ax.set_xlabel("Theoretical quantiles")
        ax.set_ylabel("Standardised residuals")

        ax.text(
            0.97,
            0.04,
            f"Shapiro\u2013Wilk W = {safe_fmt(shapiro_w, 3)}\n"
            f"p = {safe_fmt(shapiro_p, 2)}",
            transform=ax.transAxes,
            va="bottom",
            ha="right",
            fontsize=6.0,
            color="0.15",
            bbox=dict(
                facecolor="white",
                edgecolor="0.75",
                boxstyle="round,pad=0.28",
                linewidth=0.4,
                alpha=0.92,
            ),
            zorder=6,
        )

        style_linear_axes(ax)
        panel_label(ax, "d")

        legend = ax.legend(
            loc="upper left",
            bbox_to_anchor=(0.03, 0.97),
            fontsize=6.0,
            frameon=True,
            fancybox=False,
            handletextpad=0.4,
            labelspacing=0.28,
            borderpad=0.32,
        )
        legend.get_frame().set_facecolor("white")
        legend.get_frame().set_edgecolor("0.75")
        legend.get_frame().set_linewidth(0.4)
        legend.get_frame().set_alpha(0.92)


    # ==================================================================
    # Main workflow
    # ==================================================================
    def main(write_eps: bool = False) -> None:
        if FIGURE_BASENAME is None:
            raise RuntimeError(
                "Site not configured: call configure_site(load_site_config(path)) before main() "
                "(the command-line entry point does this automatically via --config)."
            )
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        validate_inputs()
        _site = ", ".join(str(part) for part in (STATION_RIVER, STATION_BASIN, STATION_AGENCY) if part)
        log.info("=== Instantaneous-peak reconstruction: %s (station %s%s) ===",
                 STATION_NAME or "unnamed station", STATION_CODE or "n/a",
                 f"; {_site}" if _site else "")
        log.info(
            "reconstruct_peaks.py v%s | Python %s | numpy %s | scipy %s | pandas %s | "
            "matplotlib %s | openpyxl %s | lxml %s",
            __version__, platform.python_version(), np.__version__, scipy.__version__,
            pd.__version__, matplotlib.__version__, openpyxl.__version__, ET.__version__,
        )
        for _label, _path in (("Q_d", QD_PATH), ("Q_i", QI_PATH)):
            log.info("Input %s: %s (SHA-256 %s)", _label, _path, _sha256(Path(_path)))
        log.info("Output directory: %s", OUTPUTS_DIR.resolve())
        log.info(
            "Target journal = %s (width %.0f mm, panel letters %s-case, gridlines=%s, "
            "minor_ticks=%s, axes trimmed=%s); all on-figure text >= %.0f pt.",
            TARGET_JOURNAL, PROFILE["width_mm"], PROFILE["panel_letter_case"],
            PROFILE["gridlines"], PROFILE["minor_ticks"], PROFILE["trim_axes_to_data"], MIN_FONT_PT,
        )
        log.info("Q_pc basis = %s ; percentile = %.1f", QPC_BASIS, QPC_PERCENTILE)
        if REGULATED:
            log.warning(
                "regulation.regulated is true: years %d-%d are labelled as the "
                "reservoir-commissioning transition in the tables, but the calibration is NOT "
                "stratified by regulation regime (one log-log fit over all concurrent pairs). "
                "Check that a single calibration is defensible for this station.",
                TRANSITION_START, TRANSITION_END_EXCLUSIVE - 1,
            )
        _check_sans_font()

        joint = assemble_joint_table()

        qi_observed_all = finite_positive_series(joint["Qi"])
        if len(qi_observed_all) == 0:
            raise ValueError("No positive observed Qi values available for Q_pc calculation.")

        pairs = joint[(joint["class"] == "observed") & joint["Qd"].notna()].copy()
        n_calib_raw = len(pairs)

        valid_calib = (
            pairs["Qd"].notna() &
            pairs["Qi"].notna() &
            np.isfinite(pairs["Qd"]) &
            np.isfinite(pairs["Qi"]) &
            (pairs["Qd"] > 0) &
            (pairs["Qi"] > 0)
        )
        n_calib_dropped = int((~valid_calib).sum())
        if n_calib_dropped > 0:
            log.warning(
                "Dropping %d of %d raw calibration pairs with missing, non-finite, or non-positive Qd/Qi.",
                n_calib_dropped,
                n_calib_raw,
            )

        pairs = pairs.loc[valid_calib].copy()
        n_calib_used = len(pairs)
        if n_calib_used < 3:
            raise ValueError(
                f"Only {n_calib_used} usable calibration pairs remain after filtering; need at least 3."
            )

        qd = pairs["Qd"].to_numpy(dtype=float)
        qi = pairs["Qi"].to_numpy(dtype=float)

        # Data check only: the annual instantaneous maximum cannot be below the annual
        # daily-mean maximum of the same year. Such pairs are reported and kept.
        inconsistent = pairs.loc[pairs["Qi"] < pairs["Qd"], "year_start"].tolist()
        if inconsistent:
            log.warning(
                "%d calibration pair(s) have Q_i < Q_d (years %s). An annual instantaneous "
                "maximum below the annual daily-mean maximum is physically inconsistent and "
                "usually means an incomplete instantaneous record for that year; the pairs are "
                "kept in the calibration, but check them.", len(inconsistent), inconsistent,
            )

        fit = fit_loglog_ols(qd, qi)
        log.info(
            "Fit: a=%.5f  b=%.5f  s=%.5f  R²=%.5f  phi=%.5f  n=%d",
            fit.a, fit.b, fit.s, fit.R2, fit.phi_duan, fit.n,
        )

        reconstructible_candidate = joint["class"] == "reconstructible"
        n_reconstructible_candidate = int(reconstructible_candidate.sum())

        reconstructible_mask = (
            reconstructible_candidate &
            joint["Qd"].notna() &
            np.isfinite(joint["Qd"]) &
            (joint["Qd"] > 0)
        )
        n_reconstructible_used = int(reconstructible_mask.sum())
        n_reconstructible_dropped = n_reconstructible_candidate - n_reconstructible_used

        if n_reconstructible_dropped > 0:
            log.warning(
                "Skipping %d reconstructible rows with missing, non-finite, or non-positive Qd.",
                n_reconstructible_dropped,
            )

        rec_qd = joint.loc[reconstructible_mask, "Qd"].to_numpy(dtype=float)
        rec_median = fit.predict_median(rec_qd)       # plotted central = centre of the 95 % PI
        rec_mean_duan = fit.predict_central(rec_qd)   # Eq. 2 Duan-corrected mean (retained)
        rec_low, rec_up = fit.predict_pi95(rec_qd)

        # Flag any reconstructed year whose driving Q_d exceeds the calibration Q_d maximum.
        # The prediction interval widens with leverage but still assumes the log-linear relation
        # holds out of range, so these estimates carry model-form risk the PI cannot express.
        calib_qd_max = float(qd.max())
        calib_qd_min = float(qd.min())
        rec_extrapolated = rec_qd > calib_qd_max

        recon = pd.DataFrame({
            "year_start": joint.loc[reconstructible_mask, "year_start"].to_numpy(dtype=int),
            "Qd": rec_qd,
            "Qi_median": rec_median,        # back-transformed conditional median (plotted)
            "Qi_lower95": rec_low,
            "Qi_upper95": rec_up,
            "Qi_mean_duan": rec_mean_duan,  # Duan-corrected mean, Eq. 2 (reference)
            "extrapolated": rec_extrapolated,          # Q_d above the calibration maximum
            "calibration_qd_max": calib_qd_max,
        }).sort_values("year_start").reset_index(drop=True)
        log.info(
            "Reconstructed central estimate = back-transformed conditional median "
            "(centre of the 95 %% PI); Duan-corrected mean retained as Qi_mean_duan."
        )
        n_extrap = int(rec_extrapolated.sum())
        if n_extrap:
            extrap_years = recon.loc[recon["extrapolated"], "year_start"].tolist()
            log.warning(
                "EXTRAPOLATION: %d reconstructed year(s) %s have Q_d > calibration max (%.1f m³/s) "
                "and are flagged in the figure and the reconstructed-series table.",
                n_extrap, extrap_years, calib_qd_max,
            )

        if QPC_BASIS == "all_observed_qi":
            qpc_source = qi_observed_all.to_numpy(dtype=float)
        elif QPC_BASIS == "calibration_qi":
            qpc_source = qi
        else:
            raise ValueError(f"Unsupported QPC_BASIS: {QPC_BASIS!r}")

        q_pc = float(np.percentile(qpc_source, QPC_PERCENTILE, method="linear"))
        log.info("Q_pc = Q%.0f(%s) = %.4f m³/s", QPC_PERCENTILE, QPC_BASIS, q_pc)

        # ----------------------------------------------------------------
        # Pre-gauge palaeoflood event(s) + perception window (kept fully out
        # of the calibration and the Q_pc basis computed above).
        # ----------------------------------------------------------------
        events = PALAEO_EVENTS
        perception = PERCEPTION
        q_p = perception["threshold"] if perception is not None else None
        event_years = {e["year"] for e in events}

        if perception is not None:
            # The perception window is pre-gauge. Gauged years inside it that carry no record
            # (neither Q_d nor Q_i) are folded out of the systematic record, so each is counted
            # once, as a pre-gauge non-exceedance censored at Q_p rather than as a
            # gauged-unrecoverable year censored at Q_pc. A gauged year WITH data inside the
            # window is a configuration error: a year cannot be both observed and censored.
            # Done AFTER the fit and Q_pc (the folded years carry no data, so neither changes).
            in_window = joint["year_start"].between(perception["start"], perception["end_inclusive"])
            with_data = joint.loc[
                in_window & (joint["class"] != "unrecoverable"), "year_start"
            ].tolist()
            if with_data:
                raise ValueError(
                    f"The perception window {perception['start']}-{perception['end_inclusive']} "
                    f"overlaps gauged year(s) that carry data: {with_data}. The window must be "
                    "pre-gauge: set palaeoflood.perception_window.end_inclusive to the last year "
                    "before the systematic record (gauged years with no record inside the window "
                    "are folded into it automatically)."
                )
            folded = joint.loc[in_window, "year_start"].tolist()
            if folded:
                joint = joint.loc[~in_window].reset_index(drop=True)
                log.info(
                    "Folded gauged year(s) with no record %s out of the systematic record into "
                    "the perception window.", folded,
                )
        log.info("Systematic record now: %s (total=%d)",
                 joint["class"].value_counts().to_dict(), len(joint))

        if perception is not None:
            ne_years = [y for y in range(perception["start"], perception["end_inclusive"] + 1)
                        if y not in event_years]
        else:
            ne_years = []
        for e in events:
            log.info(
                "Palaeoflood %d: central %.2f m³/s; min-max envelope [%.2f, %.2f] (not a CI)",
                e["year"], e["central"], e["lower"], e["upper"],
            )
        if perception is not None:
            log.info(
                "Perception window %d-%d: Q_p = %.1f m³/s; exceedances=%d, non-exceedances=%d",
                perception["start"], perception["end_inclusive"], q_p, len(events), len(ne_years),
            )

        # Pre-gauge rows for the joint table (raw Qd/Qi left null by design).
        pre_joint_rows = [{
            "year_start": e["year"], "class": "palaeoflood",
            "Qi_palaeo_central": e["central"],
            "Qi_palaeo_envelope_lower": e["lower"],
            "Qi_palaeo_envelope_upper": e["upper"],
            "perception_threshold": q_p, "exceeds_perception_threshold": True,
            "in_perception_window": True,
        } for e in events] + [{
            "year_start": y, "class": "perception_nonexceedance",
            "perception_threshold": q_p, "exceeds_perception_threshold": False,
            "in_perception_window": True,
        } for y in ne_years]
        pre_joint = pd.DataFrame(pre_joint_rows)

        # Pre-gauge rows for the panel-(a) data table (mirrors plotted geometry).
        pre_panel_rows = [{
            "year_start": e["year"], "class": "palaeoflood",
            "Qi_palaeo_central": e["central"],
            "Qi_palaeo_envelope_lower": e["lower"],
            "Qi_palaeo_envelope_upper": e["upper"], "perception_threshold": q_p,
            "in_perception_window": True,
        } for e in events] + [{
            "year_start": y, "class": "perception_nonexceedance",
            "censored_low": 0.0, "censored_high": q_p, "perception_threshold": q_p,
            "in_perception_window": True,
        } for y in ne_years]
        pre_panel = pd.DataFrame(pre_panel_rows)

        joint_csv = OUTPUTS_DIR / f"{JOINT_TABLE_BASENAME}.csv"
        recon_csv = OUTPUTS_DIR / f"{RECONSTRUCTED_BASENAME}.csv"
        summary_csv = OUTPUTS_DIR / f"{FIT_SUMMARY_BASENAME}.csv"
        panel_a_csv = OUTPUTS_DIR / f"{PANEL_A_DATA_BASENAME}.csv"

        joint_xlsx = OUTPUTS_DIR / f"{JOINT_TABLE_BASENAME}.xlsx"
        recon_xlsx = OUTPUTS_DIR / f"{RECONSTRUCTED_BASENAME}.xlsx"
        summary_xlsx = OUTPUTS_DIR / f"{FIT_SUMMARY_BASENAME}.xlsx"
        panel_a_xlsx = OUTPUTS_DIR / f"{PANEL_A_DATA_BASENAME}.xlsx"

        joint_out = (
            pd.concat([joint, pre_joint], ignore_index=True)
            .sort_values("year_start")
            .reset_index(drop=True)
        )
        joint_out["year_start"] = joint_out["year_start"].astype(int)
        if "in_perception_window" in joint_out:
            joint_out["in_perception_window"] = joint_out["in_perception_window"].fillna(False)
        else:
            joint_out["in_perception_window"] = False
        joint_out.to_csv(joint_csv, index=False)
        recon.to_csv(recon_csv, index=False)

        summary = build_fit_summary_row(
            fit=fit,
            joint=joint,
            q_pc=q_pc,
            q_pc_basis=QPC_BASIS,
            n_calib_raw=n_calib_raw,
            n_calib_used=n_calib_used,
            n_calib_dropped=n_calib_dropped,
            n_reconstructible_candidate=n_reconstructible_candidate,
            n_reconstructible_used=n_reconstructible_used,
            n_reconstructible_dropped=n_reconstructible_dropped,
        )
        if PALAEO_EVENTS:
            _first = PALAEO_EVENTS[0]
            summary["palaeoflood_year"] = _first["year"]
            summary["palaeoflood_central"] = _first["central"]
            summary["palaeoflood_envelope_lower"] = _first["lower"]
            summary["palaeoflood_envelope_upper"] = _first["upper"]
        else:
            summary["palaeoflood_year"] = None
            summary["palaeoflood_central"] = None
            summary["palaeoflood_envelope_lower"] = None
            summary["palaeoflood_envelope_upper"] = None
        summary["palaeoflood_uncertainty_basis"] = PALAEO_UNCERTAINTY_BASIS
        summary["palaeoflood_provenance"] = PALAEO_PROVENANCE
        if PERCEPTION is not None:
            summary["perception_window_start"] = PERCEPTION["start"]
            summary["perception_window_end_inclusive"] = PERCEPTION["end_inclusive"]
        else:
            summary["perception_window_start"] = None
            summary["perception_window_end_inclusive"] = None
        summary["q_perception_value"] = q_p
        summary["q_perception_basis"] = PERCEPTION_BASIS
        summary["perception_n_exceedances"] = len(PALAEO_EVENTS)
        summary["perception_n_nonexceedances"] = len(ne_years)

        # The gauged-unrecoverable censoring is an assumption, not a measured bound.
        summary["q_pc_censoring_assumption"] = QPC_ASSUMPTION

        # Be explicit that no frequency / return-period estimation is performed here.
        summary["frequency_analysis_performed"] = False
        summary["scope_note"] = (
            "This script assembles and reconstructs the annual instantaneous-peak series and "
            "reports OLS calibration diagnostics only; it performs no flood-frequency or "
            "return-period estimation. The palaeoflood and perception-window elements are "
            "included for record assembly and visualisation."
        )

        # Record the extrapolation flag and the calibration range it is judged against.
        summary["calibration_qd_min"] = calib_qd_min
        summary["calibration_qd_max"] = calib_qd_max
        summary["n_reconstructible_extrapolated"] = n_extrap
        summary["extrapolated_years"] = (
            ",".join(str(y) for y in recon.loc[recon["extrapolated"], "year_start"].tolist())
            or "none"
        )
        summary["extrapolation_note"] = (
            "Reconstructed years whose Q_d exceeds the calibration maximum are flagged "
            "'extrapolated'; their prediction intervals do not capture model-form risk outside "
            "the fitted range."
        )

        # Disclose retained provisional values and quantify their (data-driven) effect.
        n_provisional_calib = int((pairs["Qi_flag"] == "*").sum())
        provisional_note = f"{n_provisional_calib} provisional ('*') value(s) retained in the calibration."
        if 0 < n_provisional_calib and (n_calib_used - n_provisional_calib) >= 3:
            _keep = (pairs["Qi_flag"] != "*").to_numpy()
            _fit_np = fit_loglog_ols(qd[_keep], qi[_keep])
            _rec_med_np = _fit_np.predict_median(rec_qd)
            _max_rel = float(np.max(np.abs(_rec_med_np - rec_median) / rec_median)) if len(rec_median) else 0.0
            provisional_note += (
                f" Excluding them shifts the reconstructed medians by at most {100 * _max_rel:.2f}% "
                f"(leave-provisional-out check)."
            )
            summary["provisional_max_rel_change_in_recon"] = _max_rel
        summary["n_provisional_in_calibration"] = n_provisional_calib
        summary["provisional_note"] = provisional_note

        summary.to_csv(summary_csv, index=False)

        panel_a_data = build_panel_a_table(joint, recon, q_pc)
        panel_a_out = (
            pd.concat([panel_a_data, pre_panel], ignore_index=True)
            .sort_values("year_start")
            .reset_index(drop=True)
        )
        panel_a_out["year_start"] = panel_a_out["year_start"].astype(int)
        if "in_perception_window" in panel_a_out:
            panel_a_out["in_perception_window"] = panel_a_out["in_perception_window"].fillna(False)
        else:
            panel_a_out["in_perception_window"] = False
        panel_a_out["in_reservoir_commissioning"] = (
            panel_a_out["in_reservoir_commissioning"].fillna(False)
        )
        panel_a_out.to_csv(panel_a_csv, index=False)

        write_dataframe_to_xlsx(joint_out, joint_xlsx, sheet_name="joint_table")
        write_dataframe_to_xlsx(recon, recon_xlsx, sheet_name="reconstructed_series")
        write_dataframe_to_xlsx(summary, summary_xlsx, sheet_name="fit_summary")
        write_dataframe_to_xlsx(panel_a_out, panel_a_xlsx, sheet_name="panel_a_data")

        mm_per_in = 25.4
        # Physical width from the target-journal profile (Nature 183 mm by default).
        # Height is held at the original 3:4 (height:width) proportion so panel shapes are
        # preserved; for every profile this stays within the Nature 170 mm height limit.
        fig_w_mm = PROFILE["width_mm"]
        fig_h_mm = fig_w_mm * (135.0 / 180.0)
        fig_w_in = fig_w_mm / mm_per_in
        fig_h_in = fig_h_mm / mm_per_in

        fig = plt.figure(figsize=(fig_w_in, fig_h_in))
        gs = gridspec.GridSpec(
            2,
            3,
            figure=fig,
            # Tight inter-row and inter-column gaps reduce wasted white space
            # (Science/PNAS both ask that the data area be maximised).
            height_ratios=[0.84, 1.0],
            hspace=0.34,
            wspace=0.34,
            left=0.075,
            right=0.985,
            top=0.915,
            bottom=0.130,
        )

        ax_a = fig.add_subplot(gs[0, :])
        ax_b = fig.add_subplot(gs[1, 0])
        ax_c = fig.add_subplot(gs[1, 1])
        ax_d = fig.add_subplot(gs[1, 2])

        build_panel_a(ax_a, joint, recon, q_pc, events, perception)
        build_panel_b(ax_b, fit, qd, qi)
        build_panel_c(ax_c, fit)
        build_panel_d(ax_d, fit)

        place_panel_letters(
            fig,
            {"a": ax_a, "b": ax_b, "c": ax_c, "d": ax_d},
            dx=-0.012,
            dy=0.014,
        )
        _check_min_font(fig)

        png_path = OUTPUTS_DIR / f"{FIGURE_BASENAME}.png"
        pdf_path = OUTPUTS_DIR / f"{FIGURE_BASENAME}.pdf"
        svg_path = OUTPUTS_DIR / f"{FIGURE_BASENAME}.svg"

        # PDF is the vector submission file: alpha-faithful, fonts embedded, accepted by
        # Scientific Data, Science and PNAS. PNG is a 600 dpi preview; SVG is an editable
        # working copy (not a submission format). If a journal strictly requires EPS,
        # convert the PDF with a transparency-aware tool, e.g.
        #     pdftops -eps -level3 <prefix>_mosaic.pdf <prefix>_mosaic.eps
        # (matplotlib's direct EPS export flattens the layered transparency to opaque and
        # bloats the file, so it is intentionally not produced here).
        fig.savefig(png_path, dpi=600)
        fig.savefig(pdf_path)
        fig.savefig(svg_path)
        if write_eps:
            _write_eps_via_pdftops(pdf_path, OUTPUTS_DIR / f"{FIGURE_BASENAME}.eps")
        plt.close(fig)

        # Confirm the saved raster is exactly the intended physical width.
        # (PNG header: 8-byte signature, then the IHDR chunk whose width/height are
        # big-endian uint32 at byte offsets 16 and 20.)
        target_w_mm = fig_w_in * mm_per_in
        with open(png_path, "rb") as _fh:
            _png_w_px, _png_h_px = struct.unpack(">II", _fh.read(24)[16:24])
        saved_w_mm = _png_w_px / 600.0 * mm_per_in
        log.info(
            "Figure width check: target %.1f mm; saved PNG %d px @ 600 dpi = %.2f mm "
            "(%.2f%% of target).",
            target_w_mm, _png_w_px, saved_w_mm, 100.0 * saved_w_mm / target_w_mm,
        )

        for path in (
            joint_csv, recon_csv, summary_csv, panel_a_csv,
            joint_xlsx, recon_xlsx, summary_xlsx, panel_a_xlsx,
            png_path, pdf_path, svg_path,
        ):
            log.info("Wrote %s (%.1f kB)", path, path.stat().st_size / 1024)

        # ----------------------------------------------------------------
        # Caption guidance: ready-to-paste sentences so the disclosures the figure
        # depends on travel with it into the manuscript. Written to a notes file and logged.
        # ----------------------------------------------------------------
        if n_extrap == 0:
            extrap_phrase = (
                "no reconstructed year is driven by a Q_d above the calibration maximum "
                f"({calib_qd_max:.1f} m3/s)"
            )
        else:
            _yrs = ", ".join(str(y) for y in recon.loc[recon["extrapolated"], "year_start"].tolist())
            _plural = n_extrap > 1
            extrap_phrase = (
                f"{n_extrap} reconstructed year{'s' if _plural else ''} ({_yrs}) "
                f"{'are' if _plural else 'is'} driven by a Q_d above the calibration maximum "
                f"({calib_qd_max:.1f} m3/s); "
                f"{'these are extrapolations' if _plural else 'this is an extrapolation'}, "
                f"shown with {'open markers' if _plural else 'an open marker'}"
            )
        statements = []
        if PALAEO_EVENTS:
            years = ", ".join(str(e["year"]) for e in PALAEO_EVENTS)
            palaeo_note = (
                f"The palaeoflood record ({years}) is shown as a min-max envelope (shaded bar), "
                "with the diamond marking the central estimate. This envelope is a deterministic "
                "range of plausible peak discharge and is NOT a confidence interval; it is therefore "
                "drawn differently from the statistical 95 % prediction intervals (capped whiskers)."
            )
            if PALAEO_PROVENANCE:
                palaeo_note += f" Provenance: {PALAEO_PROVENANCE}."
            if PALAEO_UNCERTAINTY_BASIS:
                palaeo_note += f" Uncertainty basis: {PALAEO_UNCERTAINTY_BASIS}."
            statements.append(palaeo_note)
        if perception is not None and ne_years:
            # The legend entry for censored years names Q_pc; the bars inside the perception
            # window rise to Q_p instead, so the caption has to say what they are.
            statements.append(
                "Grey bars inside the shaded pre-gauge perception window "
                f"({perception['start']}-{perception['end_inclusive']}) are years in which the "
                f"perception threshold Q_p = {q_p:,.0f} m3/s was not exceeded (left-censored on "
                "[0, Q_p]); grey bars in the gauged record are years with no record "
                "(left-censored on [0, Q_pc])."
            )
        statements.append(
            "Reconstructed instantaneous peaks are back-transformed conditional medians from the "
            "log-log OLS calibration, with 95 % prediction intervals; " + extrap_phrase + "."
        )
        statements.append(QPC_ASSUMPTION)
        statements.append(
            "This figure reports the reconstruction and the OLS calibration diagnostics; no "
            "flood-frequency or return-period analysis is performed here."
        )
        caption_notes = ["Suggested caption / methods statements (edit to taste):"] + [
            f"{i}. {s}" for i, s in enumerate(statements, 1)
        ]
        notes_path = OUTPUTS_DIR / f"{FIGURE_BASENAME}_caption_notes.txt"
        notes_path.write_text("\n\n".join(caption_notes), encoding="utf-8")
        log.info("Wrote %s (%.1f kB)", notes_path, notes_path.stat().st_size / 1024)
        for line in caption_notes:
            log.info("CAPTION | %s", line)


    # ------------------------------------------------------------------
    # Command-line interface
    # ------------------------------------------------------------------
    def _write_eps_via_pdftops(pdf_path: Path, eps_path: Path) -> None:
        """Convert the vector PDF to EPS with poppler's ``pdftops`` if it is available.

        matplotlib's own EPS export cannot represent the figure's layered transparency
        (it flattens to opaque and bloats the file), so EPS is produced from the clean
        PDF instead. If ``pdftops`` is not installed the step is skipped with a warning
        and every other output is unaffected.
        """
        import shutil
        import subprocess

        exe = shutil.which("pdftops")
        if exe is None:
            log.warning(
                "EPS requested but 'pdftops' (poppler-utils) was not found on PATH; skipping "
                "EPS. Install poppler, or convert the PDF manually: pdftops -eps -level3 %s %s",
                pdf_path, eps_path,
            )
            return
        try:
            subprocess.run([exe, "-eps", "-level3", str(pdf_path), str(eps_path)], check=True)
            log.info("Wrote %s (%.1f kB)", eps_path, eps_path.stat().st_size / 1024)
        except (subprocess.CalledProcessError, OSError) as exc:  # pragma: no cover
            log.warning("pdftops failed (%s); EPS not written.", exc)


    def validate_inputs() -> None:
        """Fail early, with an actionable message, if the input files are unset or missing."""
        unset = [name for name, p in (("Q_d", QD_PATH), ("Q_i", QI_PATH)) if p is None]
        if unset:
            raise ValueError(
                "Input path(s) not configured: " + ", ".join(unset)
                + ".\nSet inputs.qd_file / inputs.qi_file in the site configuration, or pass "
                "--qd-file / --qi-file on the command line."
            )
        missing = [str(p) for p in (QD_PATH, QI_PATH) if not Path(p).exists()]
        if missing:
            fmt = INPUT_FORMAT or "cedex_spreadsheetml"
            raise FileNotFoundError(
                f"Required input file(s) not found (inputs.format = {fmt}):\n  "
                + "\n  ".join(missing)
                + "\n\nProvide them with --qd-file / --qi-file, set PEAK_INPUT_DIR, or place "
                "them in ./data (see data/DATA.md for the worked example's filenames and checksums)."
            )


    def load_site_config(path: Path) -> dict:
        """Load and lightly validate a site configuration (YAML)."""
        try:
            import yaml
        except ModuleNotFoundError as exc:  # pragma: no cover
            raise SystemExit(
                "PyYAML is required to read site configurations. Install it with "
                "`pip install pyyaml` (it is listed in requirements.txt)."
            ) from exc
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(
                f"Site configuration not found: {path}. Pass --config PATH "
                f"(see examples/site.template.yaml for the schema)."
            )
        with open(path, encoding="utf-8") as fh:
            cfg = yaml.safe_load(fh) or {}
        if not isinstance(cfg, dict):
            raise ValueError(f"{path}: the configuration must be a YAML mapping (key: value).")
        if "station" not in cfg or "inputs" not in cfg:
            raise ValueError(
                f"{path}: configuration must contain at least 'station' and 'inputs' sections."
            )
        return cfg


    def configure_site(cfg: dict) -> None:
        """Populate and validate the module-level site configuration from a config dict.

        Raises ValueError with an actionable message on any malformed or inconsistent
        field, so configuration errors are caught up front rather than mid-run.
        """
        global STATION_CODE, STATION_NAME, STATION_RIVER, STATION_BASIN, STATION_AGENCY
        global QD_PATH, QI_PATH, INPUT_FORMAT
        global QPC_BASIS, QPC_PERCENTILE, QPC_ASSUMPTION
        global TRANSITION_START, TRANSITION_END_EXCLUSIVE, REGULATED
        global PALAEO_EVENTS, PERCEPTION, PERCEPTION_BASIS
        global PALAEO_UNCERTAINTY_BASIS, PALAEO_PROVENANCE
        global OUTPUT_PREFIX, JOINT_TABLE_BASENAME, RECONSTRUCTED_BASENAME
        global FIT_SUMMARY_BASENAME, PANEL_A_DATA_BASENAME, FIGURE_BASENAME

        def _req(mapping, key, where):
            if not isinstance(mapping, dict) or key not in mapping or mapping[key] is None:
                raise ValueError(f"Site configuration: missing required key '{key}' in {where}.")
            return mapping[key]

        def _file_token(value, name):
            # v5.0.2: a value that goes into the name of every output file must be one
            # word. With a path separator in it the files left the output directory.
            text = value if isinstance(value, str) else (
                str(value) if isinstance(value, int) and not isinstance(value, bool) else None
            )
            if (not text or any(ch.isspace() for ch in text)
                    or "/" in text or "\\" in text):
                raise ValueError(
                    f"Site configuration: {name} must be one word without spaces or path "
                    f"separators (text or a whole number), got {value!r}. It goes into the "
                    f"name of every output file, and the files belong in the output directory."
                )
            return text

        def _num(value, name):
            try:
                return float(value)
            except (TypeError, ValueError):
                raise ValueError(
                    f"Site configuration: {name} must be a number, got {value!r}."
                ) from None

        def _year(value, name):
            try:
                number = float(value)
            except (TypeError, ValueError):
                number = math.nan
            if isinstance(value, bool) or not number.is_integer():
                raise ValueError(f"Site configuration: {name} must be a whole year, got {value!r}.")
            return int(number)

        station = cfg.get("station", {}) or {}
        STATION_CODE = str(station["code"]).strip() if station.get("code") is not None else None
        STATION_NAME = station.get("name")
        STATION_RIVER = station.get("river")
        STATION_BASIN = station.get("basin")
        STATION_AGENCY = station.get("agency")

        inputs = cfg.get("inputs", {}) or {}
        INPUT_FORMAT = inputs.get("format", "cedex_spreadsheetml")
        _allowed_formats = {"cedex_spreadsheetml", "cedex", "xml", "csv", "two_column_csv"}
        if INPUT_FORMAT not in _allowed_formats:
            raise ValueError(
                f"Site configuration: inputs.format {INPUT_FORMAT!r} is not supported; "
                f"choose one of {sorted(_allowed_formats)}."
            )
        if INPUT_FORMAT in ("cedex_spreadsheetml", "cedex", "xml") and not STATION_CODE:
            raise ValueError(
                "Site configuration: station.code is required for CEDEX input "
                "(it identifies the station's rows in the SpreadsheetML file)."
            )
        if inputs.get("qd_file"):
            QD_PATH = resolve_input(inputs["qd_file"])
        if inputs.get("qi_file"):
            QI_PATH = resolve_input(inputs["qi_file"])

        qpc = cfg.get("qpc", {}) or {}
        QPC_BASIS = qpc.get("basis", "all_observed_qi")
        if QPC_BASIS not in ("all_observed_qi", "calibration_qi"):
            raise ValueError(
                f"Site configuration: qpc.basis {QPC_BASIS!r} is not supported; "
                "choose 'all_observed_qi' or 'calibration_qi'."
            )
        QPC_PERCENTILE = _num(qpc.get("percentile", 80.0), "qpc.percentile")
        if not 0.0 < QPC_PERCENTILE < 100.0:
            raise ValueError(
                f"Site configuration: qpc.percentile must be in (0, 100), got {QPC_PERCENTILE}."
            )
        QPC_ASSUMPTION = (
            f"Gauged years with no record are represented as left-censored on [0, Q_pc], where "
            f"Q_pc = the {QPC_PERCENTILE:.0f}th percentile of observed gauged-era instantaneous peaks "
            f"({QPC_BASIS}). Q_pc is an analyst-set upper bound expressing the assumption that the "
            f"unrecorded annual maximum did not exceed that percentile; it is not a measured bound."
        )

        reg = cfg.get("regulation", {}) or {}
        REGULATED = bool(reg.get("regulated", False))
        _t_start, _t_end = reg.get("transition_start"), reg.get("transition_end_exclusive")
        if REGULATED and (_t_start is None or _t_end is None):
            raise ValueError(
                "Site configuration: regulation.regulated is true, so regulation.transition_start "
                "and regulation.transition_end_exclusive are both required."
            )
        TRANSITION_START = (_year(_t_start, "regulation.transition_start")
                            if _t_start is not None else None)
        TRANSITION_END_EXCLUSIVE = (_year(_t_end, "regulation.transition_end_exclusive")
                                    if _t_end is not None else None)
        if (TRANSITION_START is not None and TRANSITION_END_EXCLUSIVE is not None
                and TRANSITION_END_EXCLUSIVE <= TRANSITION_START):
            raise ValueError(
                "Site configuration: regulation.transition_end_exclusive must be greater than "
                f"transition_start ({TRANSITION_START})."
            )

        pal = cfg.get("palaeoflood", {}) or {}
        events = []
        for i, ev in enumerate(pal.get("events") or []):
            where = f"palaeoflood.events[{i}]"
            year = _year(_req(ev, "year", where), f"{where}.year")
            central = _num(_req(ev, "central", where), f"{where}.central")
            lower = _num(_req(ev, "lower", where), f"{where}.lower")
            upper = _num(_req(ev, "upper", where), f"{where}.upper")
            if not (lower <= central <= upper):
                raise ValueError(
                    f"Site configuration: {where} must satisfy lower <= central <= upper, "
                    f"got lower={lower}, central={central}, upper={upper}."
                )
            if lower <= 0.0:
                raise ValueError(
                    f"Site configuration: {where}.lower must be a positive discharge, got {lower}."
                )
            events.append({"year": year, "central": central, "lower": lower, "upper": upper})
        PALAEO_EVENTS = events
        PALAEO_UNCERTAINTY_BASIS = pal.get("uncertainty_basis")
        PALAEO_PROVENANCE = pal.get("provenance")

        win = pal.get("perception_window")
        if win and events:
            start = _year(_req(win, "start", "palaeoflood.perception_window"),
                          "palaeoflood.perception_window.start")
            end_inclusive = _year(_req(win, "end_inclusive", "palaeoflood.perception_window"),
                                  "palaeoflood.perception_window.end_inclusive")
            if end_inclusive < start:
                raise ValueError(
                    "Site configuration: palaeoflood.perception_window.end_inclusive must be "
                    f">= start ({start}), got {end_inclusive}."
                )
            thr = win.get("threshold")
            threshold = (_num(thr, "palaeoflood.perception_window.threshold")
                         if thr is not None else min(e["lower"] for e in events))
            if threshold <= 0.0:
                raise ValueError(
                    "Site configuration: palaeoflood.perception_window.threshold (Q_p) must be "
                    f"positive, got {threshold}."
                )
            for e in events:
                if not (start <= e["year"] <= end_inclusive):
                    raise ValueError(
                        f"Site configuration: palaeoflood event year {e['year']} is outside the "
                        f"perception window [{start}, {end_inclusive}]. Every event must lie within "
                        "the single perception window."
                    )
            PERCEPTION = {"start": start, "end_inclusive": end_inclusive, "threshold": threshold}
            PERCEPTION_BASIS = win.get("threshold_basis")
        elif win and not events:
            raise ValueError(
                "Site configuration: palaeoflood.perception_window is set but no events are "
                "defined. Add at least one event, or remove the perception window."
            )
        else:
            PERCEPTION = None
            PERCEPTION_BASIS = None

        out = cfg.get("output", {}) or {}
        OUTPUT_PREFIX = _file_token(out.get("prefix", "figure3"), "output.prefix")
        JOINT_TABLE_BASENAME = f"{OUTPUT_PREFIX}_joint_table"
        RECONSTRUCTED_BASENAME = f"{OUTPUT_PREFIX}_reconstructed_series"
        FIT_SUMMARY_BASENAME = f"{OUTPUT_PREFIX}_fit_summary"
        PANEL_A_DATA_BASENAME = f"{OUTPUT_PREFIX}_panel_a_data"
        FIGURE_BASENAME = f"{OUTPUT_PREFIX}_mosaic"


    def build_arg_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(
            prog="reconstruct_peaks.py",
            description=(
                "Reconstruct instantaneous flood-peak discharge for a gauging station from "
                "concurrent daily-mean peaks, and render the publication figure plus the "
                "accompanying CSV/XLSX tables. The station is described by a YAML site "
                "configuration (see --config)."
            ),
            formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        )
        parser.add_argument(
            "--qd-file", "--qd-xml", dest="qd_file", default=None,
            help="Daily-mean maximum (Q_d) input file (CEDEX SpreadsheetML or CSV, per "
                 "inputs.format). Default: search ./data, the script directory and the "
                 "working directory (or PEAK_INPUT_DIR). (--qd-xml is a legacy alias.)",
        )
        parser.add_argument(
            "--qi-file", "--qi-xml", dest="qi_file", default=None,
            help="Instantaneous maximum (Q_i) input file. Default: as for --qd-file. "
                 "(--qi-xml is a legacy alias.)",
        )
        parser.add_argument(
            "--outdir", default=None,
            help="Directory for all outputs. Default: ./outputs (or PEAK_OUTPUT_DIR).",
        )
        parser.add_argument(
            "--journal", choices=sorted(JOURNAL_PROFILES), default=None,
            help="Journal style profile. Default: nature (or PEAK_JOURNAL).",
        )
        parser.add_argument(
            "--eps", action="store_true",
            help="Also write an EPS via poppler's pdftops; skipped with a warning if pdftops "
                 "is absent. The figure itself is unchanged.",
        )
        parser.add_argument(
            "--config", required=True,
            help="Site configuration file (YAML). Required. Defines the station, inputs, "
                 "palaeoflood/perception, regulation, Q_pc and output naming "
                 "(see examples/site.template.yaml).",
        )
        parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
        return parser


    def apply_cli_config(args) -> None:
        """Override the module-level configuration from parsed CLI arguments."""
        global OUTPUTS_DIR, QD_PATH, QI_PATH, TARGET_JOURNAL, PROFILE
        if args.qd_file:
            QD_PATH = Path(args.qd_file)
        if args.qi_file:
            QI_PATH = Path(args.qi_file)
        if args.outdir:
            OUTPUTS_DIR = Path(args.outdir)
        if args.journal:
            TARGET_JOURNAL = args.journal
            PROFILE = JOURNAL_PROFILES[TARGET_JOURNAL]


    if __name__ == "__main__":
        _args = build_arg_parser().parse_args()
        _cfg_path = Path(_args.config)
        configure_site(load_site_config(_cfg_path))
        apply_cli_config(_args)
        main(write_eps=_args.eps)
# <<<<< STAGE SECTION END: reconstruct <<<<<


# >>>>> STAGE SECTION BEGIN: screen >>>>>
# =============================================================================
# STAGE 2 OF 3 -- statistical_screening_prior_to_ffa.py 6.1.3
#
# The script as it stands in its own file (2,954 lines, SHA-256
# cdb373cf688873d22d988933fbe06730d8b479c5c7602ee14f9988a1fd1b7f83),
# every line moved four columns to the right. Do not edit this section:
# change the script and assemble this file again ("Rebuilding" in the header).
# Line L of this file is line L - 4129 of statistical_screening_prior_to_ffa.py.
# =============================================================================
if _PIPELINE_STAGE == "screen":
    #!/usr/bin/env python3
    """statistical_screening_prior_to_ffa.py
    =========================================

    Stationarity, homogeneity and independence screening of an annual
    instantaneous peak-flow record before a flood-frequency analysis, and
    assembly of the Bulletin 17C / EMA input workbook that the screening
    supports. Stage 2 of the pipeline

        reconstruct_peaks.py  ->  this script  ->  EMA flood-frequency analysis

    Version    : 6.1.3 (2026-12-26)
    Author     : José María Bodoque del Pozo (ORCID 0000-0002-7865-5141)
                 Universidad de Castilla-La Mancha (UCLM), Spain
    Input from : reconstruct_peaks.py,
                 https://github.com/Jota05101973/instantaneous-peak-discharge-reconstruction
    Licence    : see the LICENSE file distributed with this script
    DOI        : to be assigned with the archived release

    Single file: statistical primitives, figure rendering and workbook
    builder are all included. The only inputs are the table written by
    stage 1 (sheet ``panel_a_data``; ``figure3_panel_a_data.xlsx`` in the
    worked example) and the scientific Python stack (numpy, scipy, pandas,
    matplotlib, openpyxl). The station is named with ``--station``.

    The screening is the initial data analysis that Bulletin 17C asks for
    before a frequency curve is fitted (England et al., 2019, appendix 4:
    autocorrelation, trends and shifts).

    INPUT TABLE
    -----------
    One row per hydrological year, columns as written by stage 1. Read
    here: ``year_start``; ``class`` (observed, reconstructible,
    unrecoverable, perception_nonexceedance or palaeoflood);
    ``Qi_observed``; ``Qi_reconstructed_median`` / ``_lower95`` /
    ``_upper95``; ``censored_low`` / ``censored_high``;
    ``Qi_palaeo_central`` / ``Qi_palaeo_envelope_lower`` / ``_upper``;
    ``perception_threshold``; ``in_perception_window``; and, if present,
    ``reconstructed_extrapolated``. Other columns are ignored. The table
    is checked before anything is computed (validate_table): an unknown
    class, a repeated year, a missing or non-positive value or an
    inconsistent perception window stops the run with a message that
    names the years. A station needs no perception window, no palaeoflood
    and no reconstructed or censored years, and the columns of a class
    that the table does not hold may be absent; it needs at least 10
    observed years.

    PIPELINE
    --------
    1. Load the assembled annual peak-flow series (``--xlsx``, sheet
       ``--sheet``) and partition it into:
         - S_obs  = directly-observed years (class 'observed'; n derived
                    from the data, here 33), point values Qi_observed;
         - S_comb = observed + reconstructible years (here 42), with
                    log-normal 95 % intervals (lower, median, upper) for
                    the reconstructed portion.
       DEFAULT DECISION 1: the central estimate of reconstructed years is
       Qi_reconstructed_median, not the Duan smearing mean - the
       interval-aware test and the multiple-imputation draws assume
       log-median centring of the 95 % interval.
       DEFAULT DECISION 2: rows of class 'palaeoflood',
       'perception_nonexceedance' and 'unrecoverable' carry no point value
       and are excluded from all three screening analyses; they enter only
       the FFA workbook.

    2. Run three screening analyses:
         (a) Mann-Kendall stationarity test, with Theil-Sen slope. Four
             rows: S_obs baseline; S_comb best-estimate; S_comb
             interval-aware (Kendall's S for interval-censored values,
             after Helsel, 2012; the variance used for overlapping
             intervals is an approximation of this script, see
             mann_kendall_interval_aware); S_comb
             multiple-imputation Monte Carlo. With no reconstructed year
             the three S_comb rows are omitted. Whiskers on the first three
             rows are 95 % moving-block-bootstrap reference intervals
             (L = 3, B = 1000): block resampling of the series scrambles
             any trend, so each interval is an exchangeability (null) band
             against which the observed statistic is compared - it is NOT
             a confidence interval centred on the estimate. The MI row's
             whiskers are the 2.5-97.5 % range across imputations.
         (b) Pettitt change-point test on S_comb (MC permutation p-value,
             10,000 permutations). Reports K, candidate change-point year,
             and the U_t trajectory.
         (c) Gap-aware sample autocorrelation on S_obs up to lag 10, using
             only exact year-difference pairs. Descriptive 95 % band
             +/- 1.96 / sqrt(n_k); Bonferroni 99.5 % band reported in text.

    3. Render the three-panel mosaic at 180 mm width (inside the 183 mm
       double column of Nature), with the Arial-stack font, bold
       lower-case panel letters aligned vertically in figure coordinates,
       shading over the pre-systematic perception window where there is
       one, and four programmatic layout checks: label against label,
       label against graphic content, annotation connector against label,
       text against the edge of the canvas. Panel (b) is first drawn as in
       v6. If that layout fails a check for the record at hand, the panel
       is drawn again with one band of the frame reserved for the captions
       and one for the legend, without the connector. If a check still
       fails the figure is not saved (``--allow-overlap`` saves it
       regardless); the workbook and the report are written in every case.

    4. Build the Bulletin 17C / EMA flood-frequency-analysis input workbook
       (ffa_input_bulletin17c.xlsx). Every hydrological year of the record
       is listed: systematic point peaks and, as far as the record has
       them, reconstructed interval peaks, perception-window
       non-exceedance years, palaeoflood intervals and years without a
       record. The last enter as non-exceedance intervals below the
       censoring threshold of stage 1, which is an assumption of the
       analyst and is described as such (Bulletin 17C represents a year
       without information as missing). The README names the distribution
       that the frequency analysis fits (``--distribution``). A second
       sheet classifies all years with their EMA treatment.

    USAGE
    -----
        python statistical_screening_prior_to_ffa.py \
            --xlsx ./figure3_panel_a_data.xlsx --outdir ./out \
            --station "Navaluenga (CEDEX 3231), río Alberche" \
            --distribution ln2

        --sheet NAME      sheet that holds the table (default panel_a_data)
        --station TEXT    station name and code, for the report and the
                          workbook README
        --distribution lp3|ln2
                          distribution that the frequency analysis fits,
                          named in the workbook README: log-Pearson Type
                          III (default) or two-parameter lognormal
        --seed N          seed of the single random stream (default 42)
        --n-boot N, --n-mi N, --n-perm N
                          Monte Carlo sizes (defaults 1000, 1000, 10000)
        --basename WORD   name of the figure files, without extension
                          (default statistical_screening_mosaic): one
                          word, without spaces or path separators
        --summary         also write <basename>_summary.csv
        --allow-overlap   save the figure even if a layout check fails
        --version, --help

    With --xlsx and --outdir alone, and the library set of the regression
    reference (see REPRODUCIBILITY), the three figure files are those of
    v6 byte for byte, and every number, label and year of the workbook is
    that of v6; the workbook differs from v6 in the texts corrected in
    v6.1.1 (C31, C33, C34). Exit status: 0 success; 2 input or usage
    error; 3 figure not saved because a layout check failed (workbook and
    report written). The report goes to the standard output in the encoding
    of the console; a character that the console cannot encode is written
    as an ASCII stand-in and never stops the run (C35).

    REPRODUCIBILITY
    ---------------
    All random numbers come from one numpy Generator (PCG64) seeded with
    ``--seed`` and consumed in a fixed order, so a run repeats to the last
    byte on the same machine. Across machines with the same Matplotlib
    release and fonts the SVG compares byte for byte, while the PNG, PDF
    and XLSX files can differ in their compressed bytes (zlib build)
    although pixels, page content and cells are the same. The figure
    depends on the Matplotlib release and on the fonts installed. The
    regression reference of this release (v6 and v6.1.0 compared byte for
    byte) was run with Python 3.13, numpy 2.4.4, scipy 1.17.1, pandas
    3.0.2, matplotlib 3.10.8, openpyxl 3.1.5 and Liberation Sans; Arial or
    Helvetica take precedence where installed. The report and the workbook
    cells are the same under numpy 2.5.3, scipy 1.18.1, pandas 3.0.5 and
    matplotlib 3.11.2, and under Python 3.11 with numpy 1.26.4, scipy
    1.11.4, pandas 2.2.3, matplotlib 3.8.4 and openpyxl 3.1.2. The figure
    has the same pixels under Matplotlib 3.8.4 and 3.10.8; under 3.11.2 it
    differs in the rendering of text only.

    CHANGELOG - CORRECTED VERSION (technical-validation pass)
    ---------------------------------------------------------
    C1  pettitt_test(): trajectory now spans the full canonical candidate
        range t = 1..n-1 (previously t = 0..n-2: the trivial t = 0 split
        was included and the final candidate t = n-1 was excluded, in
        both the observed and the permuted statistics). cp_idx convention
        documented: x[cp_idx] is the first post-change observation. For
        this dataset K, the change-point year and p are numerically
        unchanged (|U_{n-1}| = 17 << K = 86 for S42; 16 << 96 for S33);
        panel (b) now plots U_t at years[1:] instead of years[:-1].
    C2  gap_aware_acf(): the pair-sum is now normalised per pair and
        scaled by the sample variance, making the estimator consistent
        with the documented +/-1.96/sqrt(n_k) descriptive band (Monte-
        Carlo coverage 0.954-0.958 vs 0.974-0.999 before). RESULT CHANGE:
        lag 8 (r_8 = -0.412, band +/-0.409) now falls marginally outside
        the descriptive band -> verdict 9/10 (Bonferroni 99.5 % band:
        still 10/10).
    C3  Bootstrap Theil-Sen replicates now use the fixed calendar-year
        grid (previously index steps 0..n-1, i.e. units of m3/s per
        1.44-yr (S33) / 1.12-yr (S42) mean step, inconsistent with the
        per-calendar-year point estimate).
    C4  Wording: the moving-block-bootstrap whiskers are documented and
        reported as block-resampled null reference intervals, not
        confidence intervals (block resampling scrambles the trend, so
        the interval is centred near Z = 0 regardless of the observed Z);
        intervals are now also printed in the console report. The
        underlying resampling scheme is deliberately unchanged.
    C5  Panel (a): the interval-aware row's slope is labelled
        'best-estimate slope' (the Theil-Sen estimate comes from the
        best-estimate series; no interval-aware slope is computed).
    C6  Artwork compliance: PDF fonts embedded as TrueType (Type 42,
        editable; previously Type 3), SVG keeps text as text
        (svg.fonttype = 'none'; previously outlined to paths), Liberation
        Sans added as a metric-compatible Arial fallback, tight-bbox
        cropping removed so the saved canvas is exactly 180 x 215 mm
        (previously ~172 x 208 mm after cropping), and unit strings
        ('m3 s-1 yr-1') set in mathtext rather than Unicode superscripts,
        which are missing from several common sans fonts (incl. U+207B in
        Liberation Sans and some Arial versions).

    CHANGELOG - V2 (post-verification update)
    -----------------------------------------
    C7  Mathtext unified with the body face (fixes mixed typefaces: all
        statistics, unit strings and sub/superscripts previously rendered
        in Matplotlib's default DejaVu mathtext while body text used the
        Arial stack). setup_plotting() now resolves the first available
        member of the Arial stack at runtime and points a custom mathtext
        set (rm/it/bf/cal) at it; on systems without Arial the whole
        figure renders in the documented fallback (e.g. Liberation Sans).
        Comma-chained family lists do not resolve inside mathtext, hence
        the runtime single-name resolution. The benign fontTools
        'timestamp seems very low' warning (epoch-zero head timestamps in
        the Liberation font files, emitted during PDF subsetting) is
        silenced so the console report stays diff-stable.
    C8  Station identifier hoisted into the single module-level constant
        STATION_LABEL (Part 2), used by the console-report header and the
        workbook README (title and Purpose section). Set it once before
        archiving; the shipped value is still the placeholder.
    C9  Panel (a): the '% / decade' annotation now divides each row's
        slope by that row's own sample mean (S33 row: S33 mean; S42 rows:
        S42 mean). RESULT CHANGE: S33 row +15.1 -> +16.5 % / decade
        (mean 237.40 vs the previously shared S42 mean of 258.46 m3/s);
        the three S42 rows are unchanged. Console output unaffected.
    C10 Byte-stable outputs across runs: svg.hashsalt pinned (SVG
        element ids were previously uuid-based) and volatile timestamps
        stripped from the exports (PDF CreationDate, SVG dc:date), so
        consecutive runs now produce byte-identical PNG, PDF and SVG
        files.

    CHANGELOG - V3 (second verification pass)
    -----------------------------------------
    C11 The FFA workbook is now also byte-stable across runs: openpyxl
        stamps the save time into docProps/core.xml (dcterms:created /
        dcterms:modified), the single remaining run-to-run byte
        difference among the four outputs after C10 (sheet content was
        already identical). Both properties are pinned, so all FOUR
        outputs are now byte-identical across consecutive runs.
    C12 Panel (b): the in-panel caption 'systematic + reconstructed
        record ...' was centred over the span (perc_x1, x_max), which
        placed the change-point annotation connector (x = 1993) inside
        the caption's horizontal extent - it missed the glyphs only by
        threading a word gap. The caption is now right-aligned at the
        panel edge. The escape route is closed structurally: annotation
        arrows are invisible to both existing checks (hiding an
        Annotation removes its arrow from the label-vs-graphic frame;
        _text_only_extent excludes arrows from label-vs-label boxes), so
        a third programmatic check (check_annotation_arrows) now samples
        each connector segment against every other label box and blocks
        the save on any crossing. Verified to FAIL on the pre-C12 layout
        and PASS after it. No statistic, console value, or workbook cell
        is affected by C11-C12.

    CHANGELOG - V4 (author revisions, panel b)
    ------------------------------------------
    C13 (a) The 'perception window (threshold ...)' label no longer
        overlays the shaded perception-window band: it is now
        left-aligned immediately to the RIGHT of the band (perc_x1 +
        0.4 yr) instead of starting at perc_x0 on top of it. (b) The
        change-point annotation spells out its abbreviations:
        'p_MC = 0.847 (10,000 perm.)' becomes
        'Monte Carlo p = 0.847 (10,000 permutations)'. The console
        report (which is a plain-text log, not artwork) retains the
        p_MC symbol; the printed value is unchanged. No statistic,
        console value, or workbook cell is affected.

    CHANGELOG - V5 (author revisions, panel b)
    ------------------------------------------
    C14 (a) The panel-(b) legend no longer overlays the shaded
        perception-window band (the axvspan covers the full panel
        height, so the previous lower-left anchor at 0.01 axes fraction
        sat on top of it): its lower-left anchor is now derived from the
        band's right edge ((perc_x1 - x_min)/(x_max - x_min) + 0.012),
        so it tracks the data rather than a hard-coded offset. (b) The
        perception-threshold label uses a thousands separator:
        '1090' -> '1,090' m3/s. The workbook README still writes the
        threshold without a separator (three occurrences); left as is
        pending the author's preference for prose consistency. No
        statistic, console value, or workbook cell is affected.

    CHANGELOG - V6 (author revisions, panel labels)
    -----------------------------------------------
    C15 Panel letters render as bare bold lower-case 'a' / 'b' / 'c'
        (strict Nature house style) instead of 'a)' / 'b)' / 'c)'. The
        panel_letter() origin is left-aligned at a fixed figure x with
        ha='left', so dropping the parenthesis shortens each string
        rightward and the three letters remain on one vertical line.
        Prose panel cross-references in this docstring and the console
        report keep the conventional '(a)/(b)/(c)' form. No statistic,
        console value, or workbook cell is affected.

    CHANGELOG - V6.1.0 (pre-publication audit)
    ------------------------------------------
    With default options and the library set of the regression reference
    (see REPRODUCIBILITY) the three figure files are byte-identical to
    those of v6 and every part of the workbook except docProps/core.xml
    (C29) is byte-identical. The statistical method is unchanged.

    C16 Input table validated before anything is computed. v6 dropped a
        row with an unknown class from FFA_input while the README still
        counted it, accepted a year listed twice, turned a blank
        perception flag into TRUE (so that the README prescribed the
        perception threshold over the whole record) and let a
        reconstructed lower bound of zero corrupt the multiple-imputation
        row. Each of these now stops the run and names the years. A
        table needs only the columns of the classes that it holds (v6
        stopped with a KeyError on a table of observed years alone), and
        a flag may be a boolean, 0/1 or text (TRUE/FALSE, yes/no); any
        other content stops the run.
    C17 A station without a perception window is processed (v6 stopped
        with 'cannot convert float NaN to integer'): no shading, no
        perception caption, README without the perception clauses.
    C18 README statements read from the rows: the palaeoflood years and
        the non-exceedance years are listed as they are (v6 took the
        first year of the window for the palaeoflood and all the others
        for non-exceedance), singular and plural agree, and the input
        file and sheet are those actually read.
    C19 Thresholds and slopes keep their significant digits on small
        streams (v6 printed a perception threshold of 5.45 m3/s as 5 and
        a slope of 0.0196 m3/s/yr as +0.02); a p-value below 0.0005 is
        printed as '< 0.001', not '= 0.000'.
    C20 With no reconstructed year, panel (a) shows the observed row
        alone, the caption of panel (b) reads 'systematic record' and the
        report and README speak of one sample.
    C21 Panel (a): the Z axis covers the plotted statistics, not only the
        reference bands and +/-1.96.
    C22 Panel (b) no longer holds the outputs hostage. v6 raised an error
        before writing anything whenever a layout check failed, which on
        synthetic records of the worked example's shape happened in 43 of
        60 cases. The v6 layout is tried first; if it fails, the panel is
        drawn with reserved caption and legend bands and no connector.
        The workbook and the report are written whatever the figure.
    C23 Fourth layout check: text cut by the edge of the canvas.
    C24 Lags with fewer than four pairs are not assessed and not drawn
        (their band would exceed +/-0.98); the verdict counts the lags
        assessed. Year ticks are whole years.
    C25 Options --station, --sheet, --seed, --n-boot, --n-mi, --n-perm,
        --summary, --allow-overlap, --version; main() takes an argument
        list and returns the exit status. STATION_LABEL remains the
        default so that v6 is reproduced; a warning says so.
    C26 Matplotlib 3.11: 'mathtext.default' is set to 'normal' where it
        exists (3.11 italicises digits under 'it'), and the spurious
        'No TeX to Unicode mapping' message that 3.11 logs for a square
        root is filtered. A warning names the substituted font.
    C27 Text beginning with '=' is stored in the workbook as text.
    C28 --help prints a short description, not this docstring reflowed.
    C29 Workbook properties record the script, its version, the input
        file with its SHA-256 and the seed. The report ends with the
        same provenance and the library versions.
    C30 Tidiness: unreachable silent 'continue' replaced by an error;
        newline at end of file.
    D1-D9 Docstring: purpose, author and version header, input table,
        options, reproducibility, references; the chapter pointer for the
        interval-aware test (chapter 14 of Helsel, 2012, is 'The NADA for
        R Software') removed; 'Nature double-column' corrected (Nature's
        is 183 mm); stale 'parenthesised panel letters' removed.

    CHANGELOG - V6.1.1 (author decisions F1-F3 of the audit)
    --------------------------------------------------------
    The figure, the report and every number, label and year of the
    workbook are unchanged. OUTPUT CHANGE: texts of the workbook, as
    listed.

    C31 README, 'Recommended FFA': the two pointers to Bulletin 17C
        corrected. The Multiple Grubbs-Beck test is in appendix 6 (v6:
        'section 6'), and Bulletin 17C gives no regional skew map: it
        does not recommend the estimates of plate 1 of Bulletin 17B (v6:
        'the original B17C regional skew map').
    C32 Option --distribution. lp3 (default, as in v6) names the
        log-Pearson Type III distribution in the README; ln2 names the
        two-parameter lognormal, which is the log-Pearson Type III with
        the skew fixed at zero, and leaves out the regional-skew step.
        The choice is recorded in the workbook properties and in the
        summary.
    C33 Years without a record (class 'unrecoverable') are described as
        what they are: non-exceedance intervals entered on the assumption
        that the peak stayed below the censoring threshold of stage 1,
        which the analyst sets. v6 wrote 'Daily record present' and 'the
        peak is known not to exceed the upper bound'. Changed: the notes
        of those rows in FFA_input, their ema_treatment in
        Full_record_classified and, in the README, the cells 'Recommended
        FFA' and 'Record treatment' and the definitions of data_type and
        peak_upper_cms. The data_type label 'Censored non-exceedance' and
        the bounds are unchanged.
    C34 Notes of the reconstructed rows: 'calibration of stage 1' in
        place of 'rating relationship' (the relation is a regression of
        instantaneous on daily peaks, not a stage-discharge rating).
    D10 Docstring: step 4, usage and this changelog.

    CHANGELOG - V6.1.2 (console report under a legacy encoding)
    -----------------------------------------------------------
    The figure, the workbook and, on a console that can show it, the
    report are unchanged.

    C35 The report holds the square-root sign. Where the standard output
        could not encode it - output sent to a file or a pipe under
        Windows with Python 3.14 or earlier, which then writes in the
        ANSI code page - print() raised UnicodeEncodeError: the run ended
        with a traceback and exit status 1 after the figure and the
        workbook had been saved, without the end of the report, the
        'Saved:' lines, the provenance block and the summary file.
        main() now puts a second error handler behind the one that the
        standard output has (_keep_report_printable). Where the stream's
        own handler gives up, the character is written as an ASCII
        stand-in ('sqrt ' for the square-root sign, '+/-' for the
        plus-minus sign, '-' for a dash) or, without one, as a backslash
        escape. Whatever a stream could write before, it writes as
        before: the report is unchanged on a UTF-8 or interactive
        console. --help, which holds an accented letter, is covered too.
    D11 Docstring: header, usage and this changelog.

    CHANGELOG - V6.1.3 (--basename)
    -------------------------------
    The figure, the workbook and the report of a run that was accepted
    before are unchanged.

    C36 --basename goes into the names of the figure files and of the
        summary file, which belong in --outdir. A basename that held a
        path separator ('../other/figure') wrote the three figure files
        and the summary outside that folder. main() now accepts one
        word only: not empty, without white space, without a slash and
        without a backslash. Anything else ends the run with exit
        status 2 before the input is read.
    D12 Docstring: header, usage and this changelog.

    OUTPUTS
    -------
    Four files in ``--outdir``:
        statistical_screening_mosaic.png   600 dpi raster
        statistical_screening_mosaic.pdf   vector (preferred for typesetting)
        statistical_screening_mosaic.svg   vector, editable in Illustrator/Inkscape
        ffa_input_bulletin17c.xlsx         FFA-ready dataset for B17C / EMA
    and, with ``--summary``, <basename>_summary.csv: every reported
    statistic at full precision, with the provenance of the run.

    REFERENCES
    ----------
    Each record was resolved at Crossref or OpenAlex (title, first author,
    year). Kendall's Rank Correlation Methods, the customary second
    reference for the trend test, could not be matched at a registry and
    is left for the author to add from his own copy.

    Anderson, R.L. (1942). Distribution of the serial correlation
        coefficient. Ann. Math. Stat. 13(1), 1-13.
        doi:10.1214/aoms/1177731638
    England, J.F., Jr., Cohn, T.A., Faber, B.A., Stedinger, J.R., Thomas,
        W.O., Jr., Veilleux, A.G., Kiang, J.E., Mason, R.R., Jr. (2019).
        Guidelines for determining flood flow frequency - Bulletin 17C
        (ver. 1.1, May 2019; first released 2018). U.S. Geological Survey
        Techniques and Methods, book 4, chap. B5. doi:10.3133/tm4B5
    Helsel, D.R. (2012). Statistics for Censored Environmental Data Using
        Minitab and R. Wiley. doi:10.1002/9781118162729
    Künsch, H.R. (1989). The jackknife and the bootstrap for general
        stationary observations. Ann. Stat. 17(3), 1217-1241.
        doi:10.1214/aos/1176347265
    Mann, H.B. (1945). Nonparametric tests against trend. Econometrica
        13(3), 245. doi:10.2307/1907187
    Önöz, B., Bayazit, M. (2012). Block bootstrap for Mann-Kendall trend
        test of serially dependent data. Hydrol. Process. 26(23),
        3552-3560. doi:10.1002/hyp.8438
    Pettitt, A.N. (1979). A non-parametric approach to the change-point
        problem. Appl. Stat. 28(2), 126. doi:10.2307/2346729
    Sen, P.K. (1968). Estimates of the regression coefficient based on
        Kendall's tau. J. Am. Stat. Assoc. 63(324), 1379-1389.
        doi:10.1080/01621459.1968.10480934
    Theil, H. (1950). A rank-invariant method of linear and polynomial
        regression analysis. Reprinted 1992 in Henri Theil's Contributions
        to Economics and Econometrics, Springer.
        doi:10.1007/978-94-011-2546-8_20
    """
    # from __future__ import annotations   (moved to the top of this file)

    import argparse
    import codecs
    import csv
    import hashlib
    import logging
    import platform
    import re
    import sys
    import zipfile
    from pathlib import Path

    import numpy as np
    import pandas as pd
    from scipy.stats import norm, rankdata

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.gridspec as gridspec
    import matplotlib.text as mtext
    import matplotlib.patheffects as pe
    import matplotlib.transforms as mtrans
    from matplotlib.ticker import MaxNLocator, MultipleLocator

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    __version__ = "6.1.3"
    __date__ = "2026-12-24"


    # ===========================================================================
    # PART 1 — STATISTICAL PRIMITIVES
    # ===========================================================================

    # ---------------------------------------------------------------------------
    # Data loader
    # ---------------------------------------------------------------------------
    COLUMNS_BY_CLASS = {
        "observed": ("Qi_observed",),
        "reconstructible": ("Qi_reconstructed_median",
                            "Qi_reconstructed_lower95",
                            "Qi_reconstructed_upper95"),
        "unrecoverable": ("censored_low", "censored_high"),
        "perception_nonexceedance": ("censored_low", "censored_high",
                                     "perception_threshold",
                                     "in_perception_window"),
        "palaeoflood": ("Qi_palaeo_central", "Qi_palaeo_envelope_lower",
                        "Qi_palaeo_envelope_upper", "perception_threshold",
                        "in_perception_window"),
    }
    # Bulletin 17C addresses systematic records of at least 10 years.
    MIN_OBSERVED_YEARS = 10
    _TRUE = {"true", "t", "yes", "y", "1", "verdadero", "si", "sí"}
    _FALSE = {"false", "f", "no", "n", "0", "falso", ""}


    def _years(values):
        """Years as text: [1971, 1972, 1973, 1980] -> '1971-1973, 1980'."""
        ys = sorted(int(v) for v in values)
        out, i = [], 0
        while i < len(ys):
            j = i
            while j + 1 < len(ys) and ys[j + 1] == ys[j] + 1:
                j += 1
            out.append(str(ys[i]) if j == i else f"{ys[i]}-{ys[j]}")
            i = j + 1
        return ", ".join(out)


    def _parse_flags(series, where, column="in_perception_window"):
        """Booleans from a flag column. A blank cell counts as FALSE: v6
        took it for TRUE (bool(nan)), which put the whole record inside
        the perception window."""
        out = []
        for v in series.tolist():
            if v is None or (not isinstance(v, str) and pd.isna(v)):
                out.append(False)
            elif isinstance(v, (bool, np.bool_)):
                out.append(bool(v))
            elif (isinstance(v, (int, float, np.integer, np.floating))
                  and float(v) in (0.0, 1.0)):
                out.append(bool(v))
            elif isinstance(v, str) and v.strip().lower() in (_TRUE | _FALSE):
                out.append(v.strip().lower() in _TRUE)
            else:
                raise ValueError(
                    f"{where}: column '{column}' holds {v!r}; "
                    "use TRUE or FALSE (a blank cell counts as FALSE)")
        return np.array(out, dtype=bool)


    def read_table(xlsx_path, sheet="panel_a_data"):
        """Read the stage-1 table; a missing file or sheet is reported in
        plain words, with the sheets that the workbook does hold."""
        path = Path(xlsx_path)
        if not path.is_file():
            raise ValueError(f"input file not found: {path}")
        try:
            return pd.read_excel(path, sheet_name=sheet)
        except Exception as exc:
            try:
                names = pd.ExcelFile(path).sheet_names
            except Exception:
                raise ValueError(f"{path.name}: cannot be read as an Excel "
                                 f"workbook ({exc})") from exc
            if sheet not in names:
                raise ValueError(
                    f"{path.name}: no sheet named '{sheet}' (sheets: "
                    f"{', '.join(map(str, names))}); use --sheet") from exc
            raise ValueError(f"{path.name} [{sheet}]: {exc}") from exc


    def validate_table(df, where):
        """Check the stage-1 table and return (table, notes).

        The table comes back sorted by year, with class labels normalised
        and the perception flags as booleans. Nothing is repaired or
        dropped silently: rows without a year are counted in ``notes``;
        anything else that the screening or the workbook cannot use raises
        ValueError with the years concerned.
        """
        notes = []
        missing = [c for c in ("year_start", "class") if c not in df.columns]
        if missing:
            raise ValueError(f"{where}: column(s) missing: "
                             f"{', '.join(missing)}")
        n_blank = int(df["year_start"].isna().sum())
        df = df[df["year_start"].notna()].copy()
        if n_blank:
            notes.append(f"{n_blank} row(s) without a year ignored")
        if df.empty:
            raise ValueError(f"{where}: no row carries a year")
        years = pd.to_numeric(df["year_start"], errors="coerce")
        if years.isna().any() or (years != years.round()).any():
            raise ValueError(f"{where}: 'year_start' must hold whole years")
        df["year_start"] = years.astype(int)
        df["class"] = df["class"].astype(str).str.strip().str.lower()
        df = df.sort_values("year_start").reset_index(drop=True)

        unknown = sorted(set(df["class"]) - set(COLUMNS_BY_CLASS))
        if unknown:
            bad = df.loc[df["class"].isin(unknown), "year_start"]
            raise ValueError(
                f"{where}: unknown class label(s) {unknown} in year(s) "
                f"{_years(bad)}; expected one of {sorted(COLUMNS_BY_CLASS)}")
        dup = df.loc[df["year_start"].duplicated(keep=False), "year_start"]
        if len(dup):
            raise ValueError(f"{where}: year(s) listed more than once: "
                             f"{_years(set(dup))}")
        need = list(dict.fromkeys(
            c for cls in sorted(set(df["class"]))
            for c in COLUMNS_BY_CLASS[cls] if c not in df.columns))
        if need:
            raise ValueError(f"{where}: column(s) missing: {', '.join(need)}")

        if "in_perception_window" in df.columns:
            flags = _parse_flags(df["in_perception_window"], where)
        else:
            flags = np.zeros(len(df), dtype=bool)
        df["in_perception_window"] = flags
        if "reconstructed_extrapolated" in df.columns:
            df["reconstructed_extrapolated"] = _parse_flags(
                df["reconstructed_extrapolated"], where,
                "reconstructed_extrapolated")

        def num(col):
            return pd.to_numeric(df[col], errors="coerce").to_numpy(float)

        def fail(mask, what):
            if mask.any():
                raise ValueError(f"{where}: {what} in year(s) "
                                 f"{_years(df.loc[mask, 'year_start'])}")

        is_cls = {c: (df["class"] == c).to_numpy() for c in COLUMNS_BY_CLASS}
        window_cls = is_cls["palaeoflood"] | is_cls["perception_nonexceedance"]
        fail(flags != window_cls,
             "'in_perception_window' disagrees with 'class' (the window must "
             "hold exactly the palaeoflood and perception_nonexceedance rows)")
        if is_cls["observed"].any():
            q = num("Qi_observed")
            fail(is_cls["observed"] & ~(np.isfinite(q) & (q >= 0)),
                 "observed year without a valid 'Qi_observed'")
        if is_cls["reconstructible"].any():
            md = num("Qi_reconstructed_median")
            lo = num("Qi_reconstructed_lower95")
            hi = num("Qi_reconstructed_upper95")
            with np.errstate(invalid="ignore"):
                ok = (np.isfinite(md) & np.isfinite(lo) & np.isfinite(hi)
                      & (lo > 0) & (lo <= md) & (md <= hi))
            fail(is_cls["reconstructible"] & ~ok,
                 "reconstructed 95 % interval missing, not positive or not "
                 "ordered (lower <= median <= upper)")
        censored = is_cls["unrecoverable"] | is_cls["perception_nonexceedance"]
        if censored.any():
            lo, hi = num("censored_low"), num("censored_high")
            with np.errstate(invalid="ignore"):
                ok = np.isfinite(lo) & np.isfinite(hi) & (lo >= 0) & (lo <= hi)
            fail(censored & ~ok,
                 "non-exceedance year without valid 'censored_low' <= "
                 "'censored_high'")
        if is_cls["palaeoflood"].any():
            ce = num("Qi_palaeo_central")
            lo = num("Qi_palaeo_envelope_lower")
            hi = num("Qi_palaeo_envelope_upper")
            with np.errstate(invalid="ignore"):
                ok = (np.isfinite(ce) & np.isfinite(lo) & np.isfinite(hi)
                      & (lo >= 0) & (lo <= ce) & (ce <= hi))
            fail(is_cls["palaeoflood"] & ~ok,
                 "palaeoflood envelope missing or not ordered (lower <= "
                 "central <= upper)")
        if flags.any():
            wy = df.loc[flags, "year_start"].to_numpy()
            if len(wy) != int(wy.max() - wy.min()) + 1:
                raise ValueError(f"{where}: the perception window must be one "
                                 f"run of consecutive years; found {_years(wy)}")
            thr = num("perception_threshold")[flags]
            if not np.isfinite(thr).all() or (thr <= 0).any():
                raise ValueError(f"{where}: perception-window year without a "
                                 "positive 'perception_threshold'")
            if not np.allclose(thr, thr[0]):
                raise ValueError(
                    f"{where}: more than one perception threshold in the "
                    f"window ({sorted(set(thr.tolist()))}); one is supported")
        n_obs = int(is_cls["observed"].sum())
        if n_obs < MIN_OBSERVED_YEARS:
            raise ValueError(
                f"{where}: {n_obs} observed year(s); the screening needs at "
                f"least {MIN_OBSERVED_YEARS}")
        return df, notes


    def summarise_record(raw_df):
        """Counts, years and thresholds of a validated record, read from
        its rows (not from positions inside the perception window)."""
        cls = raw_df["class"]

        def years_of(name):
            return raw_df.loc[cls == name, "year_start"].astype(int).tolist()

        win = raw_df["in_perception_window"].to_numpy(bool)
        rec = {
            "n_obs": len(years_of("observed")),
            "n_rec": len(years_of("reconstructible")),
            "n_unr": len(years_of("unrecoverable")),
            "n_per": len(years_of("perception_nonexceedance")),
            "n_pal": len(years_of("palaeoflood")),
            "n_all": int(len(raw_df)),
            "y0": int(raw_df["year_start"].min()),
            "y1": int(raw_df["year_start"].max()),
            "per_years": years_of("perception_nonexceedance"),
            "pal_years": years_of("palaeoflood"),
            "unr_years": years_of("unrecoverable"),
            "has_window": bool(win.any()),
            "win_y0": None, "win_y1": None, "perc_thr": None,
            "pal_at_threshold": False, "unr_bounds": None,
        }
        if rec["has_window"]:
            wy = raw_df.loc[win, "year_start"].astype(int)
            rec["win_y0"], rec["win_y1"] = int(wy.min()), int(wy.max())
            rec["perc_thr"] = float(
                raw_df.loc[win, "perception_threshold"].astype(float).iloc[0])
            if rec["n_pal"]:
                pal_lo = raw_df.loc[cls == "palaeoflood",
                                    "Qi_palaeo_envelope_lower"].astype(float)
                rec["pal_at_threshold"] = bool(
                    np.allclose(pal_lo, rec["perc_thr"]))
        if rec["n_unr"]:
            ub = raw_df.loc[cls == "unrecoverable",
                            "censored_high"].astype(float)
            rec["unr_bounds"] = (float(ub.min()), float(ub.max()))
        return rec


    def _decimals(v, sig):
        """Decimals that show ``sig`` significant digits of v."""
        v = abs(float(v))
        if v == 0 or not np.isfinite(v):
            return 2
        return max(0, sig - 1 - int(np.floor(np.log10(v))))


    def fmt_q(v, sep=False):
        """Discharge for labels and README text: whole numbers as they
        are, otherwise four significant digits without trailing zeros
        (1090 -> '1090', 349.944 -> '349.9', 5.45 -> '5.45')."""
        v = float(v)
        if v == round(v):
            return f"{v:,.0f}" if sep else f"{v:.0f}"
        s = f"{v:,.{_decimals(v, 4)}f}" if sep else f"{v:.{_decimals(v, 4)}f}"
        return s.rstrip("0").rstrip(".") if "." in s else s


    def fmt_slope(v):
        """Signed slope with two decimals from 1 upwards (as in v6) and
        three significant digits below (0.0196 -> '+0.0196')."""
        v = float(v)
        if abs(v) >= 1 or v == 0 or not np.isfinite(v):
            return f"{v:+.2f}"
        return f"{v:+.{_decimals(v, 3)}f}"


    def fmt_p(p):
        """'= 0.271', or '< 0.001' where three decimals would print zero."""
        return "< 0.001" if float(p) < 0.0005 else f"= {float(p):.3f}"


    def load_data(xlsx_path, sheet="panel_a_data"):
        """Load the stage-1 table and return (raw, s_obs_df, s_comb_df).

        s_obs_df:  directly-observed years (class 'observed'), columns
                   [year_start, Qi]; Qi is the observed annual
                   instantaneous peak (source column 'Qi_observed').
        s_comb_df: observed + reconstructible years, columns
                   [year_start, val, low, high, observed], where
                   val/low/high are the point Qi for observed rows and
                   (median, lower95, upper95) of the log-normal
                   reconstruction interval for reconstructible rows
                   (source columns 'Qi_reconstructed_median',
                   'Qi_reconstructed_lower95', 'Qi_reconstructed_upper95').
                   The Duan smearing mean ('Qi_reconstructed_mean_duan')
                   is deliberately NOT used: the interval-aware test and
                   the multiple-imputation draws assume log-median
                   centring of the 95 % interval.

        Rows of class 'palaeoflood', 'perception_nonexceedance' and
        'unrecoverable' carry no point value; they are excluded from the
        screening samples and enter only the FFA workbook.
        """
        df = read_table(xlsx_path, sheet)
        df, notes = validate_table(df, f"{Path(xlsx_path).name} [{sheet}]")
        for note in notes:
            print(f"      note: {note}")

        obs = df[df["class"] == "observed"].copy()
        s_obs_df = (
            obs[["year_start", "Qi_observed"]]
            .rename(columns={"Qi_observed": "Qi"})
            .reset_index(drop=True)
        )

        comb_mask = df["class"].isin(["observed", "reconstructible"])
        comb = df[comb_mask].copy()

        def col(name):
            """Column as floats; NaN where the table has no such column or
            the cell holds no number (validate_table has checked the cells
            that each class needs)."""
            if name not in comb.columns:
                return np.full(len(comb), np.nan)
            return pd.to_numeric(comb[name], errors="coerce").to_numpy(float)

        is_obs = (comb["class"] == "observed").values
        qi = col("Qi_observed")
        qi_c = col("Qi_reconstructed_median")
        qi_lo = col("Qi_reconstructed_lower95")
        qi_hi = col("Qi_reconstructed_upper95")

        val = np.where(is_obs, qi, qi_c)
        low = np.where(is_obs, qi, qi_lo)
        high = np.where(is_obs, qi, qi_hi)

        s_comb_df = pd.DataFrame({
            "year_start": comb["year_start"].values.astype(int),
            "val": val,
            "low": low,
            "high": high,
            "observed": is_obs,
        }).reset_index(drop=True)

        return df, s_obs_df, s_comb_df


    # ---------------------------------------------------------------------------
    # Mann-Kendall (standard)
    # ---------------------------------------------------------------------------
    def _mk_S_and_ties(x):
        x = np.asarray(x, dtype=float)
        n = len(x)
        diff = x[None, :] - x[:, None]
        sign = np.sign(diff)
        S = float(np.sum(np.triu(sign, k=1)))
        _, counts = np.unique(x, return_counts=True)
        ties = counts[counts > 1]
        tie_term = float(np.sum(ties * (ties - 1) * (2 * ties + 5)))
        var = (n * (n - 1) * (2 * n + 5) - tie_term) / 18.0
        return S, var, n


    def mann_kendall(x):
        """Standard Mann-Kendall trend test with tie-corrected variance
        and continuity correction. Returns (S, Z, p_two_sided)."""
        S, var, n = _mk_S_and_ties(x)
        if var <= 0 or n < 3:
            return S, 0.0, 1.0
        if S > 0:
            Z = (S - 1) / np.sqrt(var)
        elif S < 0:
            Z = (S + 1) / np.sqrt(var)
        else:
            Z = 0.0
        p = 2.0 * (1.0 - norm.cdf(abs(Z)))
        return float(S), float(Z), float(p)


    # ---------------------------------------------------------------------------
    # Interval-aware Mann-Kendall (interval-censored values, after Helsel 2012)
    # ---------------------------------------------------------------------------
    def mann_kendall_interval_aware(lows, highs):
        """Mann-Kendall on interval data: pairs whose intervals do not
        overlap contribute +/- 1; overlapping pairs contribute 0.

        Variance: the n_overlap overlapping pairs enter the tie correction
        as the ties of one group of equivalent size t, where
        t (t - 1) / 2 = n_overlap. This is an approximation of this
        script, not a published variance for interval-censored data. On
        the worked example the permutation variance of S is 1.5 % smaller
        and the permutation p-value agrees within 0.001 (audit of v6.1.0).
        Returns (S, Z, p_two_sided, n_overlap, var)."""
        lo = np.asarray(lows, dtype=float)
        hi = np.asarray(highs, dtype=float)
        n = len(lo)
        if n < 3:
            return 0.0, 0.0, 1.0, 0, 0.0

        lo_j = lo[None, :]
        hi_j = hi[None, :]
        lo_i = lo[:, None]
        hi_i = hi[:, None]
        pos = lo_j > hi_i
        neg = hi_j < lo_i
        sign = pos.astype(int) - neg.astype(int)
        iu = np.triu_indices(n, k=1)
        pair_signs = sign[iu]
        S = float(pair_signs.sum())
        n_overlap = int((pair_signs == 0).sum())

        if n_overlap > 0:
            t = 0.5 * (1.0 + np.sqrt(1.0 + 8.0 * n_overlap))
            tie_term = t * (t - 1) * (2 * t + 5)
        else:
            tie_term = 0.0
        var = (n * (n - 1) * (2 * n + 5) - tie_term) / 18.0
        if var <= 0:
            return S, 0.0, 1.0, n_overlap, float(var)
        if S > 0:
            Z = (S - 1) / np.sqrt(var)
        elif S < 0:
            Z = (S + 1) / np.sqrt(var)
        else:
            Z = 0.0
        p = 2.0 * (1.0 - norm.cdf(abs(Z)))
        return float(S), float(Z), float(p), n_overlap, float(var)


    # ---------------------------------------------------------------------------
    # Theil-Sen slope
    # ---------------------------------------------------------------------------
    def theil_sen_slope(x, t=None):
        """Median of pairwise slopes (x_j - x_i) / (t_j - t_i) for j > i."""
        x = np.asarray(x, dtype=float)
        n = len(x)
        if n < 2:
            return 0.0
        if t is None:
            t = np.arange(n, dtype=float)
        else:
            t = np.asarray(t, dtype=float)
        iu = np.triu_indices(n, k=1)
        dt = t[iu[1]] - t[iu[0]]
        dx = x[iu[1]] - x[iu[0]]
        mask = dt != 0
        if not mask.any():
            return 0.0
        slopes = dx[mask] / dt[mask]
        return float(np.median(slopes))


    # ---------------------------------------------------------------------------
    # Pettitt change-point test (rank-based, MC permutation p-value)
    # ---------------------------------------------------------------------------
    def pettitt_test(x, N, rng):
        """Pettitt nonparametric change-point test.

        U_t = 2 * sum(rank(x)[:t]) - t*(n+1), evaluated over the full
        canonical candidate range t = 1..n-1 (split {1..t} | {t+1..n}).
        Returns (K, cp_idx, p_perm, U_traj) where:
          - K       = max_{1<=t<=n-1} |U_t|
          - cp_idx  = t* = argmax_t |U_t|; as a 0-based year-axis index,
                      x[cp_idx] is the FIRST observation of the
                      post-change regime (the change falls between
                      x[cp_idx - 1] and x[cp_idx])
          - p_perm  = (1 + #{K_perm >= K}) / (N + 1)
          - U_traj  = length-(n-1) trajectory for t = 1..n-1;
                      U_traj[i] = U_{t=i+1}.
        """
        x = np.asarray(x, dtype=float)
        n = len(x)
        ranks = rankdata(x, method="average")

        def _U_traj_from_ranks(r):
            cumr = np.cumsum(r)
            ts = np.arange(1, n)
            return 2.0 * cumr[:-1] - ts * (n + 1)

        U_traj = _U_traj_from_ranks(ranks)
        abs_U = np.abs(U_traj)
        cp_idx = int(np.argmax(abs_U)) + 1
        K = float(abs_U[cp_idx - 1])

        K_perm = np.empty(N)
        for b in range(N):
            r_perm = ranks.copy()
            rng.shuffle(r_perm)
            K_perm[b] = np.max(np.abs(_U_traj_from_ranks(r_perm)))
        p_perm = float((1 + int((K_perm >= K).sum())) / (N + 1))

        return K, cp_idx, p_perm, U_traj


    # ---------------------------------------------------------------------------
    # Gap-aware sample autocorrelation
    # ---------------------------------------------------------------------------
    def gap_aware_acf(years, vals, max_lag=10):
        """Per-lag sample ACF using only pairs (i, j) with
        years[j] - years[i] == k exactly. The pair-sum is normalised per
        pair and scaled by the sample variance,
            r_k = [ (1/n_k) * sum_pairs (x_i - xbar)(x_j - xbar) ]
                  / [ (1/n) * sum (x - xbar)^2 ],
        so that under the iid null SD(r_k) ~ 1/sqrt(n_k) and the
        descriptive band +/- 1.96/sqrt(n_k) has nominal coverage
        (Monte-Carlo verified: 0.954-0.958 across lags 1-10 on this
        station-year pattern). Returns a list of dicts:
          {lag: int, r_k: float, n_k: int}
        """
        years = np.asarray(years, dtype=int)
        x = np.asarray(vals, dtype=float)
        n = len(x)
        xbar = float(x.mean())
        c0 = float(np.sum((x - xbar) ** 2))

        out = []
        dy = years[None, :] - years[:, None]
        centred = (x - xbar)
        prod = centred[:, None] * centred[None, :]
        for k in range(1, max_lag + 1):
            mask = (dy == k)
            n_k = int(mask.sum())
            if n_k == 0 or c0 == 0:
                r_k = np.nan
            else:
                r_k = float((prod[mask].sum() / n_k) / (c0 / n))
            out.append({"lag": int(k), "r_k": r_k, "n_k": n_k})
        return out


    # ---------------------------------------------------------------------------
    # Moving-block bootstrap
    # ---------------------------------------------------------------------------
    def moving_block_bootstrap(x, stat_fn, L, B, rng):
        """Standard moving-block bootstrap. For each replicate, draw
        ceil(n/L) random block starts in [0, n - L], concatenate the blocks
        of length L, truncate to length n, then apply stat_fn. Returns
        np.ndarray of length B."""
        x = np.asarray(x)
        n = len(x)
        if n < L:
            L = max(1, n)
        n_blocks = int(np.ceil(n / L))
        out = np.empty(B, dtype=float)
        for b in range(B):
            starts = rng.integers(0, n - L + 1, size=n_blocks)
            idx = np.concatenate([np.arange(s, s + L) for s in starts])[:n]
            out[b] = float(stat_fn(x[idx]))
        return out


    # ===========================================================================
    # PART 2 — PLOTTING CONFIGURATION
    # ===========================================================================

    # Station identity. Name the station with --station. This placeholder
    # is what v6 wrote; it remains the default so that a run without the
    # option reproduces v6, and a warning says so (C8, C25).
    STATION_LABEL = "[STATION NAME / CODE]"

    B_BOOT = 1000
    B_MI = 1000
    L_BLOCK = 3
    N_PETTITT = 10000

    Z_CRIT_95 = 1.96
    Z_BONF_995 = 2.807

    # A lag is assessed only with at least this many pairs: with fewer the
    # descriptive band 1.96 / sqrt(n_k) exceeds 0.98 and says nothing (C24).
    MIN_PAIRS_PER_LAG = 4
    # Reserved-band layout of panel (b): shares of the frame kept free of
    # the trajectory for the captions (top) and the legend (bottom) (C22).
    BAND_TOP = 0.16
    BAND_BOTTOM = 0.23

    OK_GREEN   = "#009E73"
    OK_VERM    = "#D55E00"
    OK_BLUE    = "#0072B2"
    OK_ORANGE  = "#E69F00"
    GREY_DARK  = "#3D3D3D"
    GREY_MID   = "#7A7A7A"
    GREY_LIGHT = "#CFCFCF"

    # Perception-window shading (panel b). Kept inside the background
    # palette recognised by check_label_vs_graphic().
    PERC_WINDOW_FILL = "#FBEFE0"

    PANEL_LETTER_X_FIG = 0.165


    class _RadicalNoise(logging.Filter):
        """Drops one spurious Matplotlib 3.11 message. For a square root
        under a custom font set, 3.11 logs 'No TeX to Unicode mapping' for
        the sized radical and then takes the glyph from the Computer
        Modern fallback, exactly as earlier releases did without comment.
        Every other message passes."""

        def filter(self, record):
            return "radical" not in record.getMessage()


    def setup_plotting() -> str:
        """Set the figure style and return the name of the body font."""
        plt.rcParams.update({
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans",
                                "DejaVu Sans"],
            "font.size": 7,
            "axes.labelsize": 8,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "legend.fontsize": 7,
            "lines.linewidth": 1.0,
            "lines.markersize": 5,
            "axes.grid": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.5,
            "xtick.major.width": 0.5,
            "ytick.major.width": 0.5,
            "xtick.major.size": 3.0,
            "ytick.major.size": 3.0,
            "xtick.direction": "out",
            "ytick.direction": "out",
            # Journal artwork compliance: embed editable TrueType fonts in
            # the PDF (Type 42, not Type 3) and keep SVG text as text so
            # the file is editable in Illustrator/Inkscape. The canvas is
            # saved at its exact nominal size (no tight cropping), so the
            # delivered width is precisely 180 mm.
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            # Byte-stable SVG element ids across runs (C10).
            "svg.hashsalt": "statistical-screening-prior-to-ffa",
        })
        # Unify mathtext with the body face: resolve the first available
        # member of the Arial stack and point the custom mathtext set at
        # it (C7). Comma-chained family lists do not resolve inside
        # mathtext, hence the runtime single-name resolution.
        from matplotlib import font_manager as fm
        avail = {f.name for f in fm.fontManager.ttflist}
        body = next(f for f in ["Arial", "Helvetica", "Liberation Sans",
                                "DejaVu Sans"] if f in avail)
        plt.rcParams.update({
            "mathtext.fontset": "custom",
            "mathtext.rm": body,
            "mathtext.it": body + ":italic",
            "mathtext.bf": body + ":bold",
            "mathtext.cal": body + ":italic",
        })
        # Letters italic, digits and operators upright: that is 'it' up to
        # Matplotlib 3.10 and 'normal' from 3.11 on, where 'it' italicises
        # the digits as well (C26).
        try:
            plt.rcParams["mathtext.default"] = "normal"
        except (ValueError, KeyError):
            plt.rcParams["mathtext.default"] = "it"
        if body not in ("Arial", "Helvetica"):
            print("WARNING: neither Arial nor Helvetica is installed; the "
                  f"figure uses {body}.", file=sys.stderr)
        # The Liberation font files carry epoch-zero 'created'/'modified'
        # head-table timestamps, which fontTools reports as a benign
        # warning while subsetting fonts into the PDF; silence it so the
        # console report stays diff-stable across machines (C7).
        logging.getLogger("fontTools.ttLib").setLevel(logging.ERROR)
        mathtext_log = logging.getLogger("matplotlib.mathtext")
        if not any(isinstance(f, _RadicalNoise) for f in mathtext_log.filters):
            mathtext_log.addFilter(_RadicalNoise())
        return body


    def panel_letter(fig, ax, letter, x_fig=PANEL_LETTER_X_FIG, dy=0.005):
        """Place panel letter in figure coordinates so the three letters lie
        on a single vertical line regardless of each panel's width."""
        y_fig = ax.get_position().y1 + dy
        return fig.text(x_fig, y_fig, letter,
                        fontsize=9, fontweight="bold",
                        ha="left", va="bottom", color="black")


    # ===========================================================================
    # PART 3 — OVERLAP-CHECK HELPERS
    # ===========================================================================

    def _text_only_extent(artist, renderer=None):
        """Window extent of just the text portion of a Text/Annotation."""
        if isinstance(artist, mtext.Annotation):
            return mtext.Text.get_window_extent(artist, renderer)
        return artist.get_window_extent(renderer)


    def _collect_panel_labels(ax):
        from matplotlib.legend import Legend
        ticklabels = (
            set(ax.xaxis.get_ticklabels(which="both"))
            | set(ax.yaxis.get_ticklabels(which="both"))
        )
        skip = {ax.title, ax.xaxis.label, ax.yaxis.label}
        labels = []
        for child in ax.get_children():
            if isinstance(child, mtext.Text):
                if not child.get_text().strip():
                    continue
                if child in ticklabels or child in skip:
                    continue
                try:
                    bbox = _text_only_extent(child)
                    ax_bbox = ax.get_window_extent()
                    if bbox.y0 >= ax_bbox.y1 - 1:
                        continue
                    if bbox.y1 <= ax_bbox.y0 + 1:
                        continue
                except Exception:
                    pass
                labels.append(child)
            elif isinstance(child, Legend):
                labels.append(child)
        return labels


    def _label_text(artist):
        if hasattr(artist, "get_text"):
            return artist.get_text()
        return "<legend>"


    def check_label_vs_label(ax_list, panel_names, fig, tol_px=2.0):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        results = {}
        for ax, name in zip(ax_list, panel_names):
            labels = _collect_panel_labels(ax)
            bboxes = [_text_only_extent(t, renderer) for t in labels]
            coll = []
            for i, b1 in enumerate(bboxes):
                sb1 = mtrans.Bbox.from_bounds(
                    b1.x0 + tol_px, b1.y0 + tol_px,
                    max(0, b1.width - 2 * tol_px),
                    max(0, b1.height - 2 * tol_px),
                )
                if sb1.width <= 0 or sb1.height <= 0:
                    continue
                for j in range(i + 1, len(bboxes)):
                    b2 = bboxes[j]
                    sb2 = mtrans.Bbox.from_bounds(
                        b2.x0 + tol_px, b2.y0 + tol_px,
                        max(0, b2.width - 2 * tol_px),
                        max(0, b2.height - 2 * tol_px),
                    )
                    if sb2.width <= 0 or sb2.height <= 0:
                        continue
                    if sb1.overlaps(sb2):
                        coll.append((
                            _label_text(labels[i])[:32],
                            _label_text(labels[j])[:32],
                        ))
            results[name] = (len(labels), coll)
        return results


    def check_label_vs_graphic(ax_list, panel_names, fig,
                               tol_px=3, min_graphic_px=20):
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        labels_per_panel = {}
        bboxes_per_label = {}
        for ax, name in zip(ax_list, panel_names):
            ls = _collect_panel_labels(ax)
            labels_per_panel[name] = (ax, ls)
            for t in ls:
                bboxes_per_label[id(t)] = _text_only_extent(t, renderer)

        hidden = []
        for _, (_, ls) in labels_per_panel.items():
            for t in ls:
                t.set_visible(False)
                hidden.append(t)
        fig.canvas.draw()
        img = np.asarray(fig.canvas.buffer_rgba()).copy()
        for t in hidden:
            t.set_visible(True)
        fig.canvas.draw()

        H, W = img.shape[:2]
        grid_rgb = np.array([204, 204, 204], dtype=np.int16)

        def _blend(base, alpha=0.4):
            return tuple(
                (grid_rgb * alpha + np.asarray(base) * (1 - alpha))
                .round()
                .astype(int)
            )

        bg_base = [
            (255, 255, 255),
            (245, 245, 245),
            (251, 239, 224),
            (234, 242, 249),
        ]
        bg = np.array(bg_base + [_blend(c) for c in bg_base], dtype=np.int16)

        def n_graphic(crop):
            if crop.size == 0:
                return 0
            c = crop.astype(np.int16)
            is_bg = np.zeros(c.shape[:2], dtype=bool)
            for color in bg:
                is_bg |= np.all(np.abs(c - color) <= 14, axis=-1)
            spread = c.max(axis=-1) - c.min(axis=-1)
            light = (c.min(axis=-1) >= 210) & (spread <= 20)
            is_bg |= light
            return int(np.sum(~is_bg))

        results = {}
        for name, (_, ls) in labels_per_panel.items():
            coll = []
            for t in ls:
                bb = bboxes_per_label[id(t)]
                x0 = int(bb.x0) + tol_px
                x1 = int(bb.x1) - tol_px
                y0 = int(bb.y0) + tol_px
                y1 = int(bb.y1) - tol_px
                if x1 <= x0 or y1 <= y0:
                    continue
                x0 = max(0, x0)
                x1 = min(W, x1)
                y0 = max(0, y0)
                y1 = min(H, y1)
                row0 = H - y1
                row1 = H - y0
                crop = img[row0:row1, x0:x1, :3]
                n = n_graphic(crop)
                if n > min_graphic_px:
                    coll.append((_label_text(t)[:40], n))
            results[name] = (len(ls), coll)
        return results


    def check_annotation_arrows(ax_list, panel_names, fig, tol_px=2.0,
                                n_samples=400):
        """Annotation connectors vs label text (C12).

        Annotation arrows escape the other two checks: hiding an
        Annotation for the label-vs-graphic frame removes its arrow from
        the 'graphics' image, and _text_only_extent deliberately excludes
        the arrow from the label-vs-label boxes. This check closes that
        blind spot geometrically: for every Annotation that carries an
        arrow, the straight segment from the annotated point (xy) to the
        nearest edge of the annotation's own text box is sampled densely
        and tested against every OTHER label's text box (inflated by
        tol_px) in the same panel. Any hit blocks the save.
        """
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        results = {}
        for ax, name in zip(ax_list, panel_names):
            labels = _collect_panel_labels(ax)
            coll = []
            # The annotation text itself may sit above the axes (and is
            # then rightly excluded from _collect_panel_labels), but its
            # arrow still descends through the panel - gather annotations
            # straight from the axes children.
            anns = [child for child in ax.get_children()
                    if isinstance(child, mtext.Annotation)
                    and getattr(child, "arrow_patch", None) is not None]
            n_arrows = len(anns)
            for ann in anns:
                xyc = ann.xycoords
                if hasattr(xyc, "transform"):
                    p0 = np.asarray(xyc.transform(ann.xy), float).ravel()[:2]
                elif xyc == "data":
                    p0 = np.asarray(ax.transData.transform(ann.xy),
                                    float).ravel()[:2]
                else:
                    p0 = np.asarray(ann._get_position_xy(renderer),
                                    float).ravel()[:2]
                tb = _text_only_extent(ann, renderer)
                p1 = np.array([
                    np.clip(p0[0], tb.x0, tb.x1),
                    np.clip(p0[1], tb.y0, tb.y1),
                ])
                seg = (p0[None, :]
                       + np.linspace(0.0, 1.0, n_samples)[:, None]
                       * (p1 - p0)[None, :])
                for other in labels:
                    if other is ann:
                        continue
                    ob = _text_only_extent(other, renderer)
                    inside = (
                        (seg[:, 0] >= ob.x0 - tol_px)
                        & (seg[:, 0] <= ob.x1 + tol_px)
                        & (seg[:, 1] >= ob.y0 - tol_px)
                        & (seg[:, 1] <= ob.y1 + tol_px)
                    )
                    if inside.any():
                        coll.append((_label_text(ann)[:40],
                                     _label_text(other)[:40]))
            results[name] = (n_arrows, coll)
        return results


    def _drawn_texts(fig):
        """Every text that the figure draws: figure-level texts, titles,
        axis labels, labels of the ticks inside the view, free texts and
        annotations, legend entries."""
        from matplotlib.legend import Legend
        texts = list(fig.texts)
        for ax in fig.axes:
            texts += [c for c in ax.get_children() if isinstance(c, mtext.Text)]
            for child in ax.get_children():
                if isinstance(child, Legend):
                    texts += list(child.get_texts())
            if not ax.axison:
                continue
            for axis in (ax.xaxis, ax.yaxis):
                texts.append(axis.label)
                lo, hi = sorted(axis.get_view_interval())
                for tick in axis.get_major_ticks():
                    if lo <= tick.get_loc() <= hi:
                        texts += [tick.label1, tick.label2]
        seen, out = set(), []
        for t in texts:
            if id(t) not in seen and t.get_visible() and t.get_text().strip():
                seen.add(id(t))
                out.append(t)
        return out


    def check_text_inside_canvas(fig, tol_px=1.0):
        """Text cut by the edge of the canvas (C23).

        The figure is saved at its exact size, without a tight bounding
        box, so text that runs past the canvas is cut off without notice,
        and the three per-panel checks do not look there. Returns
        (n_texts, [(text, mm cut, axes or None), ...]).
        """
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        width, height = fig.bbox.width, fig.bbox.height
        n, cut = 0, []
        for t in _drawn_texts(fig):
            bb = _text_only_extent(t, renderer)
            if bb.width <= 0 or bb.height <= 0:
                continue
            n += 1
            over = max(-bb.x0, bb.x1 - width, -bb.y0, bb.y1 - height)
            if over > tol_px:
                cut.append((t.get_text().replace("\n", " ")[:40],
                            over * 25.4 / fig.dpi, t.axes))
        return n, cut


    def failing_panels(*results):
        """Names of the panels with at least one collision."""
        return sorted({panel for res in results
                       for panel, (_, coll) in res.items() if coll})


    def print_check_results(label_vs_label, label_vs_graphic,
                            arrow_vs_label=None, canvas=None):
        all_pass = True
        for panel in label_vs_label:
            n, coll = label_vs_label[panel]
            status = "PASS" if not coll else "FAIL"
            if coll:
                all_pass = False
            print(f"[panel {panel}] label-vs-label   check: {status} "
                  f"({n} labels, {len(coll)} collisions)")
            for a, b in coll[:6]:
                print(f"   '{a}'  <->  '{b}'")
            n, coll = label_vs_graphic[panel]
            status = "PASS" if not coll else "FAIL"
            if coll:
                all_pass = False
            print(f"[panel {panel}] label-vs-graphic check: {status} "
                  f"({n} labels, {len(coll)} collisions)")
            for txt, n_px in coll[:6]:
                print(f"   '{txt}'  ({n_px} graphic px under bbox)")
            if arrow_vs_label is not None:
                n, coll = arrow_vs_label[panel]
                status = "PASS" if not coll else "FAIL"
                if coll:
                    all_pass = False
                print(f"[panel {panel}] arrow-vs-label   check: {status} "
                      f"({n} arrows, {len(coll)} crossings)")
                for a, b in coll[:6]:
                    print(f"   arrow of '{a}'  ->  crosses  '{b}'")
        if canvas is not None:
            n, cut = canvas
            status = "PASS" if not cut else "FAIL"
            if cut:
                all_pass = False
            print(f"[figure]  text-inside-canvas check: {status} "
                  f"({n} texts, {len(cut)} cut)")
            for txt, mm, _ in cut[:6]:
                print(f"   '{txt}'  (cut by {mm:.1f} mm)")
        return all_pass


    # ===========================================================================
    # PART 4 — FFA EXCEL WORKBOOK BUILDER
    # ===========================================================================

    _BODY_FONT = "Arial"
    _HDR_FILL  = PatternFill("solid", start_color="1F4E78")
    _HDR_FONT  = Font(name=_BODY_FONT, size=11, bold=True, color="FFFFFF")
    _BODY_F    = Font(name=_BODY_FONT, size=10)
    _BODY_F_B  = Font(name=_BODY_FONT, size=10, bold=True)
    _TITLE_F   = Font(name=_BODY_FONT, size=14, bold=True, color="1F4E78")
    _SECT_F    = Font(name=_BODY_FONT, size=11, bold=True, color="1F4E78")
    _HIST_FILL = PatternFill("solid", start_color="FFF1D6")
    _SYS_FILL  = PatternFill("solid", start_color="E8F1FB")
    _EXC_FILL  = PatternFill("solid", start_color="F5F5F5")
    _THIN      = Side(border_style="thin", color="BFBFBF")
    _BORDER    = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
    _CENTER    = Alignment(horizontal="center", vertical="center")
    _LEFT_W    = Alignment(horizontal="left", vertical="top", wrap_text=True)


    def _water_year_label(y):
        """Hydrological-year label, '1954/55' style."""
        return f"{y}/{(y + 1) % 100:02d}"


    def _put_text(cell, text):
        """Write text into a cell. openpyxl stores a string that begins
        with '=' as a formula; a label is text whatever it begins with
        (C27)."""
        cell.value = text
        if isinstance(text, str) and text.startswith("="):
            cell.data_type = "s"
        return cell


    def _s(count):
        """Plural ending: '' for one, 's' otherwise."""
        return "" if count == 1 else "s"


    def _set_col_widths(ws, widths):
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w


    def _write_header_row(ws, row, headers):
        for j, h in enumerate(headers, start=1):
            c = ws.cell(row=row, column=j, value=h)
            c.font = _HDR_FONT
            c.fill = _HDR_FILL
            c.alignment = _CENTER
            c.border = _BORDER


    def _build_ffa_input_rows(raw_df):
        """Construct the FFA_input table. Every hydrological year in the
        record carries information for EMA: a point peak, an
        interval-valued peak, or a non-exceedance interval."""
        rows = []
        for _, r in raw_df.iterrows():
            y = int(r["year_start"])
            cls = str(r["class"])
            base = {
                "water_year_start": y,
                "water_year_label": _water_year_label(y),
                "record_class": cls,
            }
            if cls == "observed":
                q = float(r["Qi_observed"])
                base.update({
                    "data_type": "Systematic",
                    "peak_cms": q,
                    "peak_lower_cms": q,
                    "peak_upper_cms": q,
                    "notes": "Observed annual instantaneous maximum "
                             "(point value).",
                })
            elif cls == "reconstructible":
                flag = r.get("reconstructed_extrapolated", False)
                extrap = bool(flag) if pd.notna(flag) else False
                note = ("Instantaneous peak reconstructed from the annual "
                        "maximum daily discharge with the calibration of "
                        "stage 1; log-normal 95 % interval "
                        "(lower, median, upper).")
                if extrap:
                    note += (" Reconstruction extrapolated beyond the "
                             "range of that calibration.")
                base.update({
                    "data_type": "Reconstructed interval",
                    "peak_cms": float(r["Qi_reconstructed_median"]),
                    "peak_lower_cms": float(r["Qi_reconstructed_lower95"]),
                    "peak_upper_cms": float(r["Qi_reconstructed_upper95"]),
                    "notes": note,
                })
            elif cls == "unrecoverable":
                base.update({
                    "data_type": "Censored non-exceedance",
                    "peak_cms": None,
                    "peak_lower_cms": float(r["censored_low"]),
                    "peak_upper_cms": float(r["censored_high"]),
                    "notes": ("Year of the gauged period with no observed "
                              "and no reconstructed peak. Entered as a "
                              "non-exceedance interval on the assumption "
                              "that the annual peak did not exceed the "
                              "censoring threshold of stage 1, which is "
                              "set by the analyst and is not a "
                              "measurement."),
                })
            elif cls == "perception_nonexceedance":
                base.update({
                    "data_type": "Perception non-exceedance",
                    "peak_cms": None,
                    "peak_lower_cms": float(r["censored_low"]),
                    "peak_upper_cms": float(r["censored_high"]),
                    "notes": ("Pre-systematic year inside the perception "
                              "window; no flood exceeding the perception "
                              "threshold was recorded, so the peak is "
                              "treated as a non-exceedance interval below "
                              "that threshold."),
                })
            elif cls == "palaeoflood":
                base.update({
                    "data_type": "Palaeoflood interval",
                    "peak_cms": float(r["Qi_palaeo_central"]),
                    "peak_lower_cms": float(r["Qi_palaeo_envelope_lower"]),
                    "peak_upper_cms": float(r["Qi_palaeo_envelope_upper"]),
                    "notes": ("Palaeoflood evidence within the perception "
                              "window; discharge envelope (lower, central, "
                              "upper) bounded below by the perception "
                              "threshold."),
                })
            else:
                # validate_table admits the five classes above only; a row
                # must never leave this table without notice (C16, C30).
                raise ValueError(f"year {y}: class '{cls}' has no EMA treatment")
            rows.append(base)

        return (
            pd.DataFrame(rows)
            .sort_values("water_year_start")
            .reset_index(drop=True)
        )


    def _build_full_record_rows(raw_df):
        """Construct the Full_record_classified table. Every year in the
        record is included in the FFA input; the ema_treatment column
        states how the row enters the Expected Moments Algorithm."""
        treatment = {
            "observed": "Point-valued systematic peak.",
            "reconstructible": ("Interval-valued peak: log-normal 95 % "
                                "reconstruction interval (lower, median, "
                                "upper)."),
            "unrecoverable": ("Non-exceedance interval [0, censoring "
                              "threshold of stage 1]: the peak is assumed, "
                              "not known, to lie below the upper bound."),
            "perception_nonexceedance": ("Non-exceedance interval "
                                         "[0, perception threshold] inside "
                                         "the perception window."),
            "palaeoflood": ("Interval-valued palaeoflood peak inside the "
                            "perception window; envelope bounded below by "
                            "the perception threshold."),
        }
        out = []
        for _, r in raw_df.iterrows():
            y = int(r["year_start"])
            cls = str(r["class"])
            if cls == "observed":
                c = float(r["Qi_observed"])
                lo = hi = c
            elif cls == "reconstructible":
                c = float(r["Qi_reconstructed_median"])
                lo = float(r["Qi_reconstructed_lower95"])
                hi = float(r["Qi_reconstructed_upper95"])
            elif cls in ("unrecoverable", "perception_nonexceedance"):
                c = None
                lo = float(r["censored_low"])
                hi = float(r["censored_high"])
            elif cls == "palaeoflood":
                c = float(r["Qi_palaeo_central"])
                lo = float(r["Qi_palaeo_envelope_lower"])
                hi = float(r["Qi_palaeo_envelope_upper"])
            else:
                raise ValueError(f"year {y}: class '{cls}' has no EMA treatment")
            out.append({
                "water_year_start": y,
                "water_year_label": _water_year_label(y),
                "class": cls,
                "peak_central_cms": c,
                "peak_lower_cms": lo,
                "peak_upper_cms": hi,
                "included_in_FFA": "Yes",
                "ema_treatment": treatment.get(cls, ""),
            })
        return pd.DataFrame(out).sort_values("water_year_start").reset_index(drop=True)


    def _write_readme_sheet(ws, raw_df, station=None,
                            source="figure3_panel_a_data.xlsx",
                            sheet="panel_a_data", distribution="lp3"):
        """Populate the README sheet with purpose, recommended FFA workflow,
        sheet descriptions, and column definitions. Counts, years and
        thresholds are read from the rows (summarise_record); the input
        file and sheet are those actually read (C18)."""
        station = STATION_LABEL if station is None else station
        rec = summarise_record(raw_df)
        n_obs, n_rec, n_unr = rec["n_obs"], rec["n_rec"], rec["n_unr"]
        n_per, n_pal, n_all = rec["n_per"], rec["n_pal"], rec["n_all"]
        y0, y1 = rec["y0"], rec["y1"]

        _put_text(ws["A1"], f"{station} - Bulletin 17C / EMA "
                            "flood-frequency analysis input")
        ws["A1"].font = _TITLE_F
        ws.merge_cells("A1:H1")
        ws.row_dimensions[1].height = 22

        def _section(row, label, text):
            ws.cell(row=row, column=1, value=label).font = _BODY_F_B
            ws.cell(row=row, column=1).alignment = _LEFT_W
            _put_text(ws.cell(row=row, column=2), text).font = _BODY_F
            ws.cell(row=row, column=2).alignment = _LEFT_W
            ws.merge_cells(start_row=row, start_column=2,
                           end_row=row, end_column=8)

        _section(3, "Purpose",
            f"This workbook contains the dataset recommended for an at-site "
            f"flood-frequency analysis at {station} under USGS "
            "Bulletin 17C (England et al., 2019), using the Expected "
            "Moments Algorithm (EMA) to combine the systematic record with "
            "interval-valued and censored (non-exceedance) observations.")

        _section(5, "Source data",
            f"{source}, sheet '{sheet}' ({n_all} "
            f"hydrological years, {y0}-{y1}: {n_pal} palaeoflood + {n_per} "
            f"perception non-exceedance + {n_obs} observed + {n_rec} "
            f"reconstructible + {n_unr} unrecoverable-censored).")

        if n_rec:
            samples = (f"directly-observed sample (S{n_obs}) and the combined "
                       f"observed + reconstructed sample (S{n_obs + n_rec}) "
                       "were ")
        else:
            samples = f"directly-observed sample (S{n_obs}) were "
        _section(7, "Screening basis",
            "Stationarity, homogeneity, and independence of the "
            + samples +
            "examined using Mann-Kendall, Pettitt, and the gap-aware "
            "autocorrelation function, respectively. See the accompanying "
            "figure and console report for the outcomes.")

        thr = fmt_q(rec["perc_thr"]) if rec["has_window"] else ""
        parts = [f"{n_obs} systematic point peak{_s(n_obs)}"]
        if n_rec:
            parts.append(f"{n_rec} reconstructed interval-valued "
                         f"peak{_s(n_rec)}")
        if n_unr:
            b_lo, b_hi = rec["unr_bounds"]
            if np.isclose(b_lo, b_hi):
                bound = f"[0, {fmt_q(b_hi)}] m3/s"
            else:
                bound = (f"[0, upper bound of each row, {fmt_q(b_lo)} to "
                         f"{fmt_q(b_hi)}] m3/s")
            parts.append(f"{n_unr} year{_s(n_unr)} without a record as "
                         f"assumed non-exceedance interval{_s(n_unr)} "
                         f"{bound}")
        if n_per:
            parts.append(f"{n_per} perception-window year{_s(n_per)} "
                         f"({_years(rec['per_years'])}) as non-exceedance "
                         f"interval{_s(n_per)} [0, {thr}] m3/s")
        if n_pal:
            tail = (" bounded below by the perception threshold "
                    f"({thr} m3/s)" if rec["pal_at_threshold"] else "")
            parts.append(f"{n_pal} palaeoflood interval{_s(n_pal)} "
                         f"({_years(rec['pal_years'])}){tail}")
        listing = (parts[0] if len(parts) == 1
                   else "; ".join(parts[:-1]) + "; and " + parts[-1])
        fitted = {
            "lp3": "a log-Pearson Type III distribution",
            "ln2": ("a two-parameter lognormal distribution (log-Pearson "
                    "Type III with the skew fixed at zero)"),
        }[distribution]
        recommended = (f"Fit {fitted} by EMA to the "
                       f"{n_all} records in the 'FFA_input' sheet: {listing}.")
        if rec["has_window"]:
            span = (f"over {rec['win_y0']}-{rec['win_y1']}"
                    if rec["win_y1"] > rec["win_y0"] else f"in {rec['win_y0']}")
            recommended += (f" Specify a perception threshold of {thr} m3/s "
                            f"{span}.")
        low_floods = ("the Multiple Grubbs-Beck test for potentially "
                      "influential low floods (Bulletin 17C, appendix 6)")
        if distribution == "lp3":
            recommended += (
                f" Two pre-fit steps remain: (i) {low_floods}; (ii) a "
                "regional skew to weight the station skew. Bulletin 17C "
                "gives no skew map and does not recommend the estimates "
                "of plate 1 of Bulletin 17B, so the regional value has to "
                "come from a regional study.")
        else:
            recommended += (
                f" One pre-fit step remains: {low_floods}. No regional "
                "skew is needed, because the skew is fixed at zero.")
        _section(10, "Recommended FFA", recommended)

        if n_unr:
            # A year without a record enters on an assumption (C33).
            one = n_unr == 1
            treatment = (
                f"No years are excluded: all {n_all} hydrological years "
                "enter EMA, as point values, interval-valued peaks, or "
                f"non-exceedance intervals. The {n_unr} year{_s(n_unr)} "
                f"without a record ({_years(rec['unr_years'])}) "
                f"{'carries' if one else 'carry'} an assumption, not an "
                "observation: the upper bound is the censoring threshold "
                "that the analyst set in stage 1. Bulletin 17C represents "
                "a year without information by perception thresholds set "
                "to infinity, that is, as missing; whether "
                f"{'this year stays' if one else 'these years stay'} in "
                f"the fit or {'is' if one else 'are'} left out is a "
                "decision of the frequency analysis. ")
        else:
            treatment = (
                f"No years are excluded: all {n_all} hydrological years carry "
                "information for EMA, as point values, interval-valued peaks, "
                "or non-exceedance intervals. ")
        _section(14, "Record treatment",
            treatment + "The "
            "'Full_record_classified' sheet lists every year with its "
            "class and EMA treatment.")

        ws["A18"] = "Sheets in this workbook"
        ws["A18"].font = _SECT_F
        ws.merge_cells("A18:H18")
        _section(19, "FFA_input",
            f"{n_all}-row dataset ready for Bulletin 17C / EMA. Each row "
            "is a systematic peak (point value), an interval-valued peak "
            "(reconstructed or palaeoflood), or a non-exceedance interval "
            "(censored or perception window). Sorted by hydrological "
            "year.")
        _section(21, "Full_record_classified",
            f"All {n_all} hydrological years with classification, peak "
            "value(s), an inclusion flag, and the treatment of the row "
            "within the Expected Moments Algorithm.")

        ws["A24"] = "Column definitions - FFA_input"
        ws["A24"].font = _SECT_F
        ws.merge_cells("A24:H24")
        col_defs = [
            ("water_year_start",
             "Hydrological year start (integer, e.g. 1978 = year starting "
             "1 Oct 1978)."),
            ("water_year_label",
             "Hydrological year label (e.g. '1978/79')."),
            ("data_type",
             "'Systematic' (observed point peak); 'Reconstructed interval' "
             "(95 % bounds); 'Censored non-exceedance' (year without a "
             "record, assumed below the censoring threshold of stage 1); "
             "'Perception non-exceedance'; or 'Palaeoflood interval'."),
            ("record_class",
             "Record class as given in the source data file."),
            ("peak_cms",
             "Annual instantaneous peak discharge (m3/s). Systematic rows: "
             "observed value. Interval rows: central estimate (log-normal "
             "median, or palaeoflood central). Blank for non-exceedance "
             "rows."),
            ("peak_lower_cms",
             "Lower bound (m3/s). Systematic rows: equal to peak_cms "
             "(exact). Reconstructed rows: 2.5th percentile. "
             "Non-exceedance rows: 0. Palaeoflood: envelope lower bound "
             "(perception threshold)."),
            ("peak_upper_cms",
             "Upper bound (m3/s). Systematic rows: equal to peak_cms "
             "(exact). Reconstructed rows: 97.5th percentile. "
             "Non-exceedance rows: censoring threshold of stage 1 (an "
             "assumed bound) or perception threshold. Palaeoflood: "
             "envelope upper bound."),
            ("notes", "Free-text per-row context."),
        ]
        for i, (col, desc) in enumerate(col_defs):
            r = 25 + i
            ws.cell(row=r, column=1, value=col).font = _BODY_F_B
            ws.cell(row=r, column=1).alignment = _LEFT_W
            ws.cell(row=r, column=2, value=desc).font = _BODY_F
            ws.cell(row=r, column=2).alignment = _LEFT_W
            ws.merge_cells(start_row=r, start_column=2,
                           end_row=r, end_column=8)

        _set_col_widths(ws, [20, 14, 14, 14, 14, 14, 14, 18])
        ws.sheet_view.showGridLines = False


    def _write_ffa_input_sheet(ws, ffa_df, num_fmt="0.0"):
        headers = ["water_year_start", "water_year_label", "data_type",
                   "record_class", "peak_cms", "peak_lower_cms",
                   "peak_upper_cms", "notes"]
        _write_header_row(ws, 1, headers)
        nonexceed = {"Censored non-exceedance", "Perception non-exceedance"}
        for i, row in enumerate(ffa_df.itertuples(index=False), start=2):
            vals = [row.water_year_start, row.water_year_label, row.data_type,
                    row.record_class, row.peak_cms, row.peak_lower_cms,
                    row.peak_upper_cms, row.notes]
            if row.data_type == "Systematic":
                fill = _SYS_FILL
            elif row.data_type in nonexceed:
                fill = _EXC_FILL
            else:
                fill = _HIST_FILL
            for j, v in enumerate(vals, start=1):
                c = ws.cell(row=i, column=j, value=v)
                c.font = _BODY_F
                c.fill = fill
                c.border = _BORDER
                if j == 1:
                    c.number_format = "0"
                    c.alignment = _CENTER
                elif j in (5, 6, 7):
                    c.number_format = num_fmt
                    c.alignment = Alignment(horizontal="right")
                elif j == 8:
                    c.alignment = _LEFT_W
                else:
                    c.alignment = Alignment(horizontal="left", vertical="center")
        _set_col_widths(ws, [12, 14, 24, 24, 12, 14, 14, 64])
        ws.freeze_panes = "A2"
        ws.sheet_view.showGridLines = False


    def _write_full_record_sheet(ws, full_df, num_fmt="0.0"):
        headers = ["water_year_start", "water_year_label", "class",
                   "peak_central_cms", "peak_lower_cms", "peak_upper_cms",
                   "included_in_FFA", "ema_treatment"]
        _write_header_row(ws, 1, headers)

        for i, row in enumerate(full_df.to_dict(orient="records"), start=2):
            cls = row["class"]
            vals = [row["water_year_start"], row["water_year_label"], cls,
                    row["peak_central_cms"], row["peak_lower_cms"],
                    row["peak_upper_cms"], row["included_in_FFA"],
                    row["ema_treatment"]]
            if cls == "observed":
                fill = _SYS_FILL
            elif cls in ("reconstructible", "palaeoflood"):
                fill = _HIST_FILL
            else:
                fill = _EXC_FILL

            for j, v in enumerate(vals, start=1):
                c = ws.cell(row=i, column=j, value=v)
                c.font = _BODY_F
                c.fill = fill
                c.border = _BORDER
                if j == 1:
                    c.number_format = "0"
                    c.alignment = _CENTER
                elif j in (4, 5, 6):
                    c.number_format = num_fmt
                    c.alignment = Alignment(horizontal="right")
                elif j == 7:
                    c.alignment = _CENTER
                    if v == "Yes":
                        c.font = Font(name=_BODY_FONT, size=10, bold=True,
                                      color="1F7A1F")
                    else:
                        c.font = Font(name=_BODY_FONT, size=10, color="8C2323")
                elif j == 8:
                    c.alignment = _LEFT_W
                else:
                    c.alignment = Alignment(horizontal="left", vertical="center")

        _set_col_widths(ws, [12, 14, 24, 14, 14, 14, 14, 80])
        ws.freeze_panes = "A2"
        ws.sheet_view.showGridLines = False


    def _pin_workbook_bytes(path):
        """Byte-stable workbook across runs (C11).

        Two volatile timestamps remain after a normal openpyxl save:
        (i) save_workbook() stamps the save instant into
        docProps/core.xml (dcterms:modified; dcterms:created carries the
        Workbook() instantiation instant), and (ii) every zip member
        header carries the local save time. Both are pinned here by a
        deterministic in-place repack, so consecutive runs produce
        byte-identical files. Cell content is untouched.
        """
        with zipfile.ZipFile(path) as z:
            items = [(n, z.read(n)) for n in z.namelist()]
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for n, data in items:
                if n == "docProps/core.xml":
                    for tag in (b"created", b"modified"):
                        data = re.sub(
                            b"(<dcterms:" + tag + b"[^>]*>)[^<]*"
                            b"(</dcterms:" + tag + b">)",
                            rb"\g<1>2000-01-01T00:00:00Z\g<2>", data)
                zi = zipfile.ZipInfo(n, date_time=(2000, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o600 << 16
                z.writestr(zi, data)


    def build_ffa_workbook(raw_df, outdir,
                           basename="ffa_input_bulletin17c",
                           station=None,
                           source="figure3_panel_a_data.xlsx",
                           sheet="panel_a_data", provenance=None,
                           distribution="lp3"):
        """Assemble and save the FFA input workbook.

        Returns (Path, n_systematic, n_interval, n_nonexceedance), where
        n_interval counts reconstructed + palaeoflood interval peaks and
        n_nonexceedance counts censored + perception-window years.
        """
        ffa = _build_ffa_input_rows(raw_df)
        full = _build_full_record_rows(raw_df)
        if len(ffa) != len(raw_df) or len(full) != len(raw_df):
            raise ValueError("FFA_input does not hold every year of the record")

        # One decimal as in v6 unless the record has flows below 1 m3/s,
        # which one decimal would show as 0.0 or round beyond use (C19).
        flows = pd.concat([ffa["peak_cms"], ffa["peak_lower_cms"],
                           ffa["peak_upper_cms"]]).astype(float)
        positive = flows[flows > 0]
        num_fmt = "0.0" if (positive.empty or positive.min() >= 1.0) else "0.000"

        wb = Workbook()
        _write_readme_sheet(wb.active, raw_df, station, source, sheet,
                            distribution)
        wb.active.title = "README"
        _write_ffa_input_sheet(wb.create_sheet("FFA_input"), ffa, num_fmt)
        _write_full_record_sheet(wb.create_sheet("Full_record_classified"),
                                 full, num_fmt)
        # Provenance in the workbook properties (C29); the cells are those
        # of v6.
        wb.properties.creator = ("statistical_screening_prior_to_ffa.py "
                                 f"{__version__}")
        if provenance:
            wb.properties.description = provenance

        out_path = Path(outdir) / f"{basename}.xlsx"
        wb.save(out_path)
        _pin_workbook_bytes(out_path)

        n_sys = int((ffa["data_type"] == "Systematic").sum())
        n_int = int(ffa["data_type"].isin(
            ["Reconstructed interval", "Palaeoflood interval"]).sum())
        n_nonex = int(ffa["data_type"].isin(
            ["Censored non-exceedance", "Perception non-exceedance"]).sum())
        return out_path, n_sys, n_int, n_nonex


    # ===========================================================================
    # PART 5 — MAIN: STATISTICS + RENDERING + FFA WORKBOOK
    # ===========================================================================
    # ASCII stand-ins for the symbols of the report, used only where the
    # standard output cannot encode them (C35).
    _ASCII_STAND_INS = {
        "\u221a": "sqrt ",      # square-root sign
        "\u00b1": "+/-",        # plus-minus sign
        "\u2014": "-",          # em dash
        "\u2013": "-",          # en dash
    }
    _FALLBACK_AFTER = "screening_report_after_"     # + the stream's handler


    def _keep_report_printable(stream=None):
        """Let the report reach a standard output that cannot encode it (C35).

        A second error handler is put behind the one that the stream has
        ('strict' as a rule, 'surrogateescape' under Python's UTF-8 mode).
        Where the stream's own handler gives up, each character is written
        as its ASCII stand-in or, without one, as a backslash escape.
        Whatever the stream could write before, it writes exactly as
        before. A stream that is not a text wrapper is left as it is.
        """
        stream = sys.stdout if stream is None else stream
        own = getattr(stream, "errors", None)
        if not isinstance(own, str) or own.startswith(_FALLBACK_AFTER):
            return
        try:
            own_handler = codecs.lookup_error(own)
        except LookupError:
            return

        def fallback(exc):
            if not isinstance(exc, UnicodeEncodeError):
                raise exc
            try:
                return own_handler(exc)
            except UnicodeError:
                pass
            text = "".join(
                _ASCII_STAND_INS.get(ch)
                or ch.encode("ascii", "backslashreplace").decode("ascii")
                for ch in exc.object[exc.start:exc.end])
            return text, exc.end

        try:
            codecs.register_error(_FALLBACK_AFTER + own, fallback)
            stream.reconfigure(errors=_FALLBACK_AFTER + own)
        except (AttributeError, ValueError, OSError):
            pass


    def build_parser():
        """Command line (C25, C28)."""
        parser = argparse.ArgumentParser(
            prog="statistical_screening_prior_to_ffa.py",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            description=(
                "Stationarity, homogeneity and independence screening of an "
                "annual\npeak-flow record (Mann-Kendall with Theil-Sen slope, "
                "Pettitt, gap-aware\nautocorrelation) and assembly of the "
                "Bulletin 17C / EMA input workbook."),
            epilog=(
                "Example:\n"
                "  python statistical_screening_prior_to_ffa.py \\\n"
                "      --xlsx figure3_panel_a_data.xlsx --outdir out \\\n"
                '      --station "Navaluenga (CEDEX 3231), río Alberche" \\\n'
                "      --distribution ln2\n\n"
                "Exit status: 0 success; 2 input or usage error; 3 figure not "
                "saved because\na layout check failed (the workbook and the "
                "report are still written).\nMethod, input columns and "
                "references: see the docstring of the script."))
        parser.add_argument("--xlsx", default="./figure3_panel_a_data.xlsx",
                            help="workbook written by reconstruct_peaks.py "
                                 "(default: %(default)s)")
        parser.add_argument("--sheet", default="panel_a_data",
                            help="sheet that holds the table "
                                 "(default: %(default)s)")
        parser.add_argument("--outdir", default="./out",
                            help="folder for the outputs (default: %(default)s)")
        parser.add_argument("--basename", default="statistical_screening_mosaic",
                            help="basename of the figure files: one word, "
                                 "without spaces or path separators "
                                 "(default: %(default)s)")
        parser.add_argument("--station", default=None,
                            help="station name and code, for the report and "
                                 "the workbook README")
        parser.add_argument("--distribution", choices=("lp3", "ln2"),
                            default="lp3",
                            help="distribution that the frequency analysis "
                                 "fits, named in the workbook README: lp3, "
                                 "log-Pearson Type III; ln2, two-parameter "
                                 "lognormal (default: %(default)s)")
        parser.add_argument("--seed", type=int, default=42,
                            help="seed of the random stream "
                                 "(default: %(default)s)")
        parser.add_argument("--n-boot", type=int, default=B_BOOT,
                            help="block-bootstrap replicates "
                                 "(default: %(default)s)")
        parser.add_argument("--n-mi", type=int, default=B_MI,
                            help="multiple-imputation draws "
                                 "(default: %(default)s)")
        parser.add_argument("--n-perm", type=int, default=N_PETTITT,
                            help="permutations of the Pettitt test "
                                 "(default: %(default)s)")
        parser.add_argument("--summary", action="store_true",
                            help="also write <basename>_summary.csv with every "
                                 "reported statistic")
        parser.add_argument("--allow-overlap", action="store_true",
                            help="save the figure even if a layout check fails")
        parser.add_argument("--version", action="version",
                            version=f"%(prog)s {__version__}")
        return parser


    def main(argv=None):
        """Run the screening; return the exit status (0, 2 or 3)."""
        _keep_report_printable()
        args = build_parser().parse_args(argv)
        for opt in ("n_boot", "n_mi", "n_perm"):
            if getattr(args, opt) < 100:
                print(f"ERROR: --{opt.replace('_', '-')} must be at least 100.",
                      file=sys.stderr)
                return 2
        # The basename goes into file names in --outdir: one word (C36).
        args.basename = args.basename.strip()
        if (not args.basename or any(ch.isspace() for ch in args.basename)
                or "/" in args.basename or "\\" in args.basename):
            print("ERROR: --basename must be one word without spaces or path "
                  f"separators (got {args.basename!r}). It goes into the names "
                  "of the figure files, which belong in --outdir.",
                  file=sys.stderr)
            return 2
        b_boot, b_mi, n_perm = args.n_boot, args.n_mi, args.n_perm
        if args.station is None:
            station = STATION_LABEL
            print("WARNING: no --station given; the report and the workbook "
                  f"README carry the placeholder '{STATION_LABEL}'.",
                  file=sys.stderr)
        else:
            station = " ".join(args.station.split())
            if not station:
                print("ERROR: --station is empty.", file=sys.stderr)
                return 2

        xlsx_path = Path(args.xlsx).expanduser().resolve()
        outdir = Path(args.outdir).expanduser().resolve()

        print("[1/5] Loading data and computing statistics ...")
        try:
            raw_df, s_obs_df, s_comb_df = load_data(xlsx_path, args.sheet)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        input_sha256 = hashlib.sha256(xlsx_path.read_bytes()).hexdigest()
        outdir.mkdir(parents=True, exist_ok=True)

        body_font = setup_plotting()
        rng = np.random.default_rng(args.seed)

        n_obs = len(s_obs_df)
        n_comb = len(s_comb_df)
        name_obs = f"S{n_obs}"
        name_comb = f"S{n_comb}"

        # Perception window, if the record has one (C17).
        rec = summarise_record(raw_df)
        has_window = rec["has_window"]
        perc_x0 = rec["win_y0"]
        perc_x1 = rec["win_y1"] + 1 if has_window else None
        perc_thr = rec["perc_thr"]
        x_min = int(raw_df["year_start"].min()) - 1
        x_max = int(raw_df["year_start"].max()) + 1

        s_obs_years = s_obs_df["year_start"].values.astype(int)
        s_obs_vals = s_obs_df["Qi"].values.astype(float)

        s_comb_years = s_comb_df["year_start"].values.astype(int)
        s_comb_vals = s_comb_df["val"].values.astype(float)
        s_comb_lows = s_comb_df["low"].values.astype(float)
        s_comb_highs = s_comb_df["high"].values.astype(float)
        s_comb_obs = s_comb_df["observed"].values.astype(bool)

        _, Z_obs, p_obs = mann_kendall(s_obs_vals)
        slope_obs = theil_sen_slope(s_obs_vals, t=s_obs_years.astype(float))
        _, Z_comb, p_comb = mann_kendall(s_comb_vals)
        slope_comb = theil_sen_slope(s_comb_vals, t=s_comb_years.astype(float))
        _, Z_comb_int, p_comb_int, n_overlap, _ = mann_kendall_interval_aware(
            s_comb_lows, s_comb_highs
        )

        boot_Z_obs = moving_block_bootstrap(
            s_obs_vals, lambda x: mann_kendall(x)[1], L_BLOCK, b_boot, rng
        )
        boot_Z_comb = moving_block_bootstrap(
            s_comb_vals, lambda x: mann_kendall(x)[1], L_BLOCK, b_boot, rng
        )

        n_comb = len(s_comb_vals)
        boot_Z_comb_int = np.empty(b_boot)
        n_blocks = int(np.ceil(n_comb / L_BLOCK))
        for b in range(b_boot):
            starts = rng.integers(0, n_comb - L_BLOCK + 1, size=n_blocks)
            idx = np.concatenate([np.arange(s, s + L_BLOCK) for s in starts])[:n_comb]
            _, Zb, _, _, _ = mann_kendall_interval_aware(
                s_comb_lows[idx], s_comb_highs[idx]
            )
            boot_Z_comb_int[b] = Zb

        ci_Z_obs = np.percentile(boot_Z_obs, [2.5, 97.5])
        ci_Z_comb = np.percentile(boot_Z_comb, [2.5, 97.5])
        ci_Z_comb_int = np.percentile(boot_Z_comb_int, [2.5, 97.5])

        boot_slope_obs = moving_block_bootstrap(
            s_obs_vals,
            lambda x: theil_sen_slope(x, t=s_obs_years.astype(float)),
            L_BLOCK, b_boot, rng
        )
        boot_slope_comb = moving_block_bootstrap(
            s_comb_vals,
            lambda x: theil_sen_slope(x, t=s_comb_years.astype(float)),
            L_BLOCK, b_boot, rng
        )
        ci_slope_obs = np.percentile(boot_slope_obs, [2.5, 97.5])
        ci_slope_comb = np.percentile(boot_slope_comb, [2.5, 97.5])

        recon_mask = ~s_comb_obs
        n_recon = recon_mask.sum()
        has_recon = bool(n_recon > 0)
        sigma_ln = np.zeros(n_comb)
        sigma_ln[recon_mask] = (
            np.log(s_comb_highs[recon_mask]) - np.log(s_comb_lows[recon_mask])
        ) / (2.0 * Z_CRIT_95)
        log_med = np.zeros(n_comb)
        log_med[recon_mask] = np.log(s_comb_vals[recon_mask])

        Z_rep = np.empty(b_mi)
        slope_rep = np.empty(b_mi)
        p_rep = np.empty(b_mi)
        for b in range(b_mi):
            x_b = s_comb_vals.copy()
            z_draw = rng.standard_normal(n_recon)
            x_b[recon_mask] = np.exp(
                log_med[recon_mask] + sigma_ln[recon_mask] * z_draw
            )
            _, Zb, pb = mann_kendall(x_b)
            Z_rep[b] = Zb
            slope_rep[b] = theil_sen_slope(x_b, t=s_comb_years.astype(float))
            p_rep[b] = pb

        Z_MI_med = float(np.median(Z_rep))
        Z_MI_lo, Z_MI_hi = np.percentile(Z_rep, [2.5, 97.5])
        slope_MI_med = float(np.median(slope_rep))
        slope_MI_lo, slope_MI_hi = np.percentile(slope_rep, [2.5, 97.5])
        p_MI_med = float(np.median(p_rep))
        n_reject = int((p_rep < 0.05).sum())

        K_comb, cp_idx_comb, p_pet_comb, U_traj_comb = pettitt_test(
            s_comb_vals, n_perm, rng
        )
        cp_year_comb = int(s_comb_years[cp_idx_comb])
        cp_year_axis_comb = s_comb_years[1:]

        K_obs, cp_idx_obs, p_pet_obs, _ = pettitt_test(
            s_obs_vals, n_perm, rng
        )
        cp_year_obs = int(s_obs_years[cp_idx_obs])

        long_mean = float(s_comb_vals.mean())
        mean_obs = float(s_obs_vals.mean())

        acf = gap_aware_acf(s_obs_years, s_obs_vals, max_lag=10)
        for row in acf:
            nk = row["n_k"]
            row["assessed"] = nk >= MIN_PAIRS_PER_LAG
            row["bound_descr"] = Z_CRIT_95 / np.sqrt(nk) if nk > 0 else np.nan
            row["bound_bonf"] = Z_BONF_995 / np.sqrt(nk) if nk > 0 else np.nan
            row["inside_descr"] = (row["assessed"]
                                   and abs(row["r_k"]) <= row["bound_descr"])
            row["inside_bonf"] = (row["assessed"]
                                  and abs(row["r_k"]) <= row["bound_bonf"])
        n_assessed = sum(1 for r in acf if r["assessed"])
        lags_skipped = [r["lag"] for r in acf if not r["assessed"]]
        if n_assessed == 0:
            print("ERROR: no lag from 1 to 10 years has at least "
                  f"{MIN_PAIRS_PER_LAG} pairs of observed years; the "
                  "autocorrelation cannot be assessed.", file=sys.stderr)
            return 2
        n_inside_descr = sum(1 for r in acf if r["inside_descr"])
        n_inside_bonf = sum(1 for r in acf if r["inside_bonf"])

        def pct_per_decade(slope, ref_mean):
            """Slope as a percentage of the given sample mean per decade (C9)."""
            return (slope * 10.0) / ref_mean * 100.0

        print("[2/5] Building three-panel mosaic ...")

        fig_w_in = 180 / 25.4
        fig_h_in = 215 / 25.4
        fig = plt.figure(figsize=(fig_w_in, fig_h_in), dpi=100)

        gs_outer = gridspec.GridSpec(
            5, 1, figure=fig,
            height_ratios=[1.05, 0.42, 1.00, 0.18, 0.85],
            left=0.19, right=0.97, top=0.95, bottom=0.07,
            hspace=0.0,
        )
        gs_a = gridspec.GridSpecFromSubplotSpec(
            1, 2, subplot_spec=gs_outer[0, 0],
            width_ratios=[1.0, 1.20], wspace=0.04,
        )
        ax_a = fig.add_subplot(gs_a[0, 0])
        ax_a_txt = fig.add_subplot(gs_a[0, 1], sharey=ax_a)
        ax_a_txt.axis("off")

        ax_b = fig.add_subplot(gs_outer[2, 0])
        ax_c = fig.add_subplot(gs_outer[4, 0])

        outline = [pe.withStroke(linewidth=2.0, foreground="white")]

        rows = [
            (rf"$S_{{{n_obs}}}$",
             Z_obs, ci_Z_obs, slope_obs, ci_slope_obs, p_obs,
             "bootstrap", OK_BLUE, "standard"),
            (rf"$S_{{{n_comb}}}$, best-estimate",
             Z_comb, ci_Z_comb, slope_comb, ci_slope_comb, p_comb,
             "bootstrap", OK_ORANGE, "standard"),
            (rf"$S_{{{n_comb}}}$, interval-aware",
             Z_comb_int, ci_Z_comb_int, slope_comb, ci_slope_comb, p_comb_int,
             "bootstrap", OK_VERM,
             "interval-aware-test_best-estimate-slope"),
            (rf"$S_{{{n_comb}}}$, MI Monte Carlo",
             Z_MI_med, (Z_MI_lo, Z_MI_hi),
             slope_MI_med, (slope_MI_lo, slope_MI_hi), p_MI_med,
             "MI", GREY_DARK, "mi"),
        ]
        # Per-row reference means for the % / decade annotation (C9): the
        # S_obs row uses its own mean; the three S_comb rows share the
        # S_comb mean.
        row_means = [mean_obs, long_mean, long_mean, long_mean]
        if not has_recon:
            # No reconstructed year: S_comb is S_obs, and the three S_comb
            # rows would repeat the first one under other names (C20).
            rows, row_means = rows[:1], row_means[:1]
        y_pos = np.arange(len(rows))[::-1]

        ax_a.axvline(0.0, color="black", lw=0.7, zorder=2)

        # Limits from the rows that are drawn. The statistics count too: a
        # Z beyond every band and beyond +/-1.96, which is a significant
        # trend, must stay on the axis (C21).
        all_lo = min([float(r[2][0]) for r in rows]
                     + [float(r[1]) for r in rows] + [-Z_CRIT_95])
        all_hi = max([float(r[2][1]) for r in rows]
                     + [float(r[1]) for r in rows] + [+Z_CRIT_95])
        span = all_hi - all_lo
        pad = 0.10 * span
        ax_a.set_xlim(all_lo - pad, all_hi + pad)

        y_ref_top = len(rows) - 0.45 + 0.10
        ax_a.vlines(+Z_CRIT_95, -0.55, y_ref_top,
                    color=GREY_MID, lw=0.6, ls=(0, (4, 2)), zorder=2)
        ax_a.vlines(-Z_CRIT_95, -0.55, y_ref_top,
                    color=GREY_MID, lw=0.6, ls=(0, (4, 2)), zorder=2)

        cap_half = 0.12
        for y, (lab, Z, ci, slope, ci_slope, p, kind, color, row_kind) in zip(y_pos, rows):
            ax_a.plot([ci[0], ci[1]], [y, y],
                      color=color, lw=1.2, alpha=0.55,
                      solid_capstyle="butt", zorder=3)
            ax_a.plot([ci[0], ci[0]], [y - cap_half, y + cap_half],
                      color=color, lw=1.0, alpha=0.85, zorder=3)
            ax_a.plot([ci[1], ci[1]], [y - cap_half, y + cap_half],
                      color=color, lw=1.0, alpha=0.85, zorder=3)
            ax_a.plot(Z, y, "o", color=color, markersize=5,
                      markeredgecolor="white", markeredgewidth=0.6, zorder=5)

        ax_a.set_yticks(y_pos)
        ax_a.set_yticklabels([r[0] for r in rows])
        ax_a.set_ylim(-0.55, len(rows) - 0.45 + 0.55)
        ax_a.xaxis.set_major_locator(MaxNLocator(7))
        ax_a.set_xlabel("Mann–Kendall  $Z$  statistic")

        y_alpha = len(rows) - 0.45 + 0.30
        ax_a.text(-Z_CRIT_95, y_alpha, "$\\alpha = 0.05$",
                  ha="center", va="bottom",
                  fontsize=6.5, color=GREY_MID, style="italic",
                  path_effects=outline)
        ax_a.text(+Z_CRIT_95, y_alpha, "$\\alpha = 0.05$",
                  ha="center", va="bottom",
                  fontsize=6.5, color=GREY_MID, style="italic",
                  path_effects=outline)

        txt_trans = mtrans.blended_transform_factory(
            ax_a_txt.transAxes, ax_a_txt.transData
        )
        for y, (lab, Z, ci, slope, ci_slope, p, kind, color, row_kind), ref_mean \
                in zip(y_pos, rows, row_means):
            pct = pct_per_decade(slope, ref_mean)
            slope_prefix = ("best-estimate slope"
                            if row_kind == "interval-aware-test_best-estimate-slope"
                            else "slope")
            slope_str = (
                f"{slope_prefix} = {fmt_slope(slope)} "
                r"$\mathregular{m^3\,s^{-1}\,yr^{-1}}$"
                f"   ({pct:+.1f} % / decade)"
            )
            if row_kind == "interval-aware-test_best-estimate-slope":
                stat_str = f"interval-aware $Z$ = {Z:+.2f},   $p$ {fmt_p(p)}"
            elif kind == "bootstrap":
                stat_str = f"$Z$ = {Z:+.2f},   $p$ {fmt_p(p)}"
            else:
                stat_str = (f"median $Z$ = {Z:+.2f},   $p$ {fmt_p(p)},   "
                            f"{n_reject}/{b_mi} reject")
            ax_a_txt.text(
                0.03, y, f"{slope_str}\n{stat_str}",
                transform=txt_trans,
                ha="left", va="center",
                fontsize=6.8, color=color, zorder=6,
            )

        panel_letter(fig, ax_a, "a")

        def draw_panel_b(ax_b, reserved):
            """Pettitt panel (C22).

            reserved=False is the v6 layout, statement for statement.
            reserved=True is the layout for records that the v6 layout
            does not fit: the trajectory is kept out of a band at the top
            of the frame (captions) and of one at the bottom (legend), the
            connector is not drawn, the annotation stays inside the width
            of the axes and the legend takes the lower corner that the
            dotted guide does not cross.
            """
            if has_window:
                ax_b.axvspan(perc_x0, perc_x1, color=PERC_WINDOW_FILL,
                             alpha=1.0, zorder=0)

            U_min = float(U_traj_comb.min())
            U_max = float(U_traj_comb.max())
            if not reserved:
                # Sign-robust frame: the original formula assumed a
                # positive-dominant trajectory; here K lies on the negative
                # side, so pad both margins relative to K and keep headroom
                # for the captions.
                y_bot = min(U_min, 0.0) - 0.12 * K_comb
                y_top = max(U_max, 0.0) + 0.45 * K_comb
            else:
                lo, hi = min(U_min, 0.0), max(U_max, 0.0)
                unit = (hi - lo) / (1.0 - BAND_TOP - BAND_BOTTOM)
                y_bot = lo - BAND_BOTTOM * unit
                y_top = hi + BAND_TOP * unit
            if not y_top > y_bot:           # constant series: K = 0
                y_bot, y_top = y_bot - 1.0, y_top + 1.0

            ax_b.axhline(0.0, color="black", lw=0.7, zorder=2)
            ax_b.fill_between(cp_year_axis_comb, 0, U_traj_comb,
                              color=OK_BLUE, alpha=0.10, zorder=3, linewidth=0)
            ax_b.plot(cp_year_axis_comb, U_traj_comb,
                      color=OK_BLUE, lw=1.3, zorder=4,
                      label=rf"$U_t$ trajectory  ($S_{{{n_comb}}}$)")
            ax_b.vlines(cp_year_comb, y_bot, U_max,
                        color=OK_VERM, lw=0.7, ls=":", zorder=4)

            U_at_cp = float(U_traj_comb[cp_idx_comb - 1])
            ax_b.plot(cp_year_comb, U_at_cp, "o",
                      color=OK_VERM, markersize=5,
                      markeredgecolor="white", markeredgewidth=0.6, zorder=6,
                      label=f"max $|U_t|$ = $K$ = {K_comb:.0f}")

            ax_b.set_ylim(y_bot, y_top)
            ax_b.set_xlim(x_min, x_max)
            ax_b.set_xlabel("Candidate change-point year")
            ax_b.set_ylabel(rf"Pettitt $U_t$ statistic  ($S_{{{n_comb}}}$)")
            # Whole years on the axis, whatever the length of the record (C24).
            ax_b.xaxis.set_major_locator(MaxNLocator(9, integer=True))
            ax_b.yaxis.set_major_locator(MaxNLocator(5))

            connector = None if reserved else dict(
                arrowstyle="-|>", mutation_scale=6,
                lw=0.5, color=OK_VERM,
                shrinkA=0, shrinkB=3)
            ann = ax_b.annotate(
                f"candidate change-point: {cp_year_comb}   "
                f"$K$ = {K_comb:.0f},   Monte Carlo $p$ {fmt_p(p_pet_comb)}  "
                f"({n_perm:,} permutations)",
                xy=(cp_year_comb, U_at_cp),
                xycoords=ax_b.transData,
                xytext=(cp_year_comb, 1.06),
                textcoords=mtrans.blended_transform_factory(
                    ax_b.transData, ax_b.transAxes
                ),
                ha="center", va="bottom",
                fontsize=7, color=OK_VERM, fontweight="bold",
                arrowprops=connector,
                annotation_clip=False, zorder=8,
            )

            reg_trans = mtrans.blended_transform_factory(
                ax_b.transData, ax_b.transAxes
            )
            captions = []
            if has_window:
                # Label placed immediately to the RIGHT of the shaded
                # perception window (C13): previously left-aligned at
                # perc_x0, which overlaid the shading.
                captions.append(
                    (perc_x1 + 0.4, "left",
                     f"perception window\n(threshold {fmt_q(perc_thr, sep=True)} "
                     r"$\mathregular{m^3\,s^{-1}}$" ")"))
            # Right-aligned at the panel edge (C12): the previous centred
            # position straddled the change-point connector's x-position,
            # which threaded the caption's word gap only by luck.
            record = ("systematic + reconstructed record" if has_recon
                      else "systematic record")
            captions.append(
                (x_max - 0.4, "right",
                 f"{record} "
                 f"{int(s_comb_years.min())}–{int(s_comb_years.max())}"))
            for x_lbl, ha_lbl, txt in captions:
                ax_b.text(
                    x_lbl, 0.93, txt,
                    transform=reg_trans,
                    ha=ha_lbl, va="center",
                    fontsize=6.8, style="italic", color=GREY_DARK,
                    zorder=5, clip_on=False,
                    path_effects=outline,
                )

            # Legend anchored just to the RIGHT of the perception-window
            # shading (C14): the axvspan covers the full panel height, so
            # the previous 0.01 axes-fraction anchor overlaid the band. The
            # anchor is derived from the band's right edge, not hard-coded.
            # Without a window the anchor is the plain lower-left corner.
            if has_window:
                leg_x = (perc_x1 - x_min) / (x_max - x_min) + 0.012
            else:
                leg_x = 0.01
            legend_style = dict(frameon=False, fontsize=7,
                                handletextpad=0.4, borderpad=0.3)
            leg = ax_b.legend(
                loc="lower left", bbox_to_anchor=(leg_x, 0.03),
                **legend_style,
            )
            if reserved:
                fig.canvas.draw()
                renderer = fig.canvas.get_renderer()
                frame = ax_b.get_window_extent(renderer)
                # annotation kept inside the width of the axes
                tb = ann.get_window_extent(renderer)
                if tb.width >= frame.width:
                    shift = (frame.x0 + frame.x1 - tb.x0 - tb.x1) / 2.0
                elif tb.x0 < frame.x0:
                    shift = frame.x0 - tb.x0
                elif tb.x1 > frame.x1:
                    shift = frame.x1 - tb.x1
                else:
                    shift = 0.0
                if shift:
                    x_disp = ax_b.transData.transform((cp_year_comb, 0.0))[0]
                    x_new = ax_b.transData.inverted().transform(
                        (x_disp + shift, 0.0))[0]
                    ann.set_position((x_new, 1.06))
                # legend in the lower corner that the dotted guide leaves free
                lb = leg.get_window_extent(renderer)
                guide = ax_b.transData.transform((cp_year_comb, 0.0))[0]
                if lb.x0 - 4.0 <= guide <= lb.x1 + 4.0 or lb.x1 > frame.x1:
                    leg.remove()
                    ax_b.legend(
                        loc="lower right", bbox_to_anchor=(0.99, 0.03),
                        **legend_style,
                    )

        draw_panel_b(ax_b, reserved=False)
        letter_b = panel_letter(fig, ax_b, "b")

        lags = np.array([r["lag"] for r in acf])
        assessed = np.array([r["assessed"] for r in acf], dtype=bool)
        r_vals = np.array([r["r_k"] if r["assessed"] else np.nan for r in acf])
        bounds = np.array([r["bound_descr"] if r["assessed"] else np.nan
                           for r in acf])
        inside = np.array([r["inside_descr"] for r in acf], dtype=bool)
        all_inside = bool(inside[assessed].all())

        lag_edges = np.concatenate([
            [lags[0] - 0.5], lags[:-1] + 0.5, [lags[-1] + 0.5]
        ])
        band_top = np.concatenate([bounds, bounds[-1:]])
        band_bottom = -band_top

        ax_c.step(lag_edges, band_top, where="post",
                  color=GREY_DARK, lw=0.6, ls=(0, (4, 2)), zorder=3,
                  label="descriptive 95 % band  "
                        "$\\pm 1.96 / \\sqrt{n_k}$")
        ax_c.step(lag_edges, band_bottom, where="post",
                  color=GREY_DARK, lw=0.6, ls=(0, (4, 2)), zorder=3)
        ax_c.axhline(0, color="black", lw=0.7, zorder=2)

        if all_inside:
            stem_colors = [OK_GREEN] * len(lags)
        else:
            stem_colors = [OK_GREEN if ok else OK_VERM for ok in inside]

        for lag, r, c in zip(lags, r_vals, stem_colors):
            if not np.isfinite(r):
                continue                    # lag not assessed (C24)
            ax_c.vlines(lag, 0, r, color=c, lw=1.2, zorder=4)
            ax_c.plot(lag, r, "o", color=c, markersize=4,
                      markeredgecolor="white", markeredgewidth=0.5, zorder=5)

        # Padding 1.85 (was 1.30): with n_k ~ 21-30 the descriptive band is
        # wide, so extra headroom keeps it clear of the verdict text and
        # legend. For narrow bands (< 0.30) the 0.55 floor still governs.
        y_min = min(-0.55, float(min(np.nanmin(r_vals),
                                     -np.nanmax(bounds))) * 1.85)
        y_max = max(+0.55, float(max(np.nanmax(r_vals),
                                     np.nanmax(bounds))) * 1.85)
        ax_c.set_xlim(0.5, lags[-1] + 0.5)
        ax_c.set_ylim(y_min, y_max)
        ax_c.xaxis.set_major_locator(MultipleLocator(1))
        ax_c.yaxis.set_major_locator(MultipleLocator(0.2))
        ax_c.set_xlabel("Lag  $k$  (years)")
        ax_c.set_ylabel("Sample autocorrelation  $r_k$")

        verdict_color = OK_GREEN if all_inside else OK_VERM
        ax_c.text(
            0.98, 0.95,
            f"{n_inside_descr}/{n_assessed} lags inside\n"
            f"descriptive 95 % band",
            transform=ax_c.transAxes,
            ha="right", va="top",
            fontsize=7.5, fontweight="bold", color=verdict_color,
            path_effects=outline, zorder=6,
        )

        ax_c.legend(
            loc="lower right", frameon=False, fontsize=7,
            handletextpad=0.4, borderpad=0.3,
        )
        panel_letter(fig, ax_c, "c")

        print("[3/5] Running per-panel overlap checks ...")
        names = ["a:data", "a:annot", "b", "c"]

        def run_checks():
            ax_list = [ax_a, ax_a_txt, ax_b, ax_c]
            lvl = check_label_vs_label(ax_list, names, fig)
            lvg = check_label_vs_graphic(ax_list, names, fig)
            ava = check_annotation_arrows(ax_list, names, fig)
            canvas = check_text_inside_canvas(fig)
            ok = print_check_results(lvl, lvg, ava, canvas)
            failed = failing_panels(lvl, lvg, ava)
            if any(owner is ax_b for _, _, owner in canvas[1]):
                failed.append("b")          # a text of panel (b) is cut
            return ok, failed

        all_pass, failed = run_checks()
        layout_b = "as in v6"
        if not all_pass and "b" in failed:
            # The v6 layout of panel (b) does not fit this record: draw the
            # panel again with reserved bands and check again (C22).
            print("      panel (b): the v6 layout does not fit this record; "
                  "drawn again with reserved caption and legend bands.")
            ax_b.remove()
            letter_b.remove()
            ax_b = fig.add_subplot(gs_outer[2, 0])
            draw_panel_b(ax_b, reserved=True)
            letter_b = panel_letter(fig, ax_b, "b")
            layout_b = "reserved bands"
            all_pass, failed = run_checks()

        png_path = outdir / f"{args.basename}.png"
        pdf_path = outdir / f"{args.basename}.pdf"
        svg_path = outdir / f"{args.basename}.svg"
        figure_saved = all_pass or args.allow_overlap
        if figure_saved:
            if not all_pass:
                print("WARNING: a layout check failed; the figure is saved "
                      "because --allow-overlap was given.", file=sys.stderr)
            print("[4/5] Saving outputs ...")
            fig.savefig(png_path, dpi=600)
            # Strip volatile timestamps so the vector exports are byte-stable
            # across runs (C10; the PNG carries no timestamp).
            fig.savefig(pdf_path, metadata={"CreationDate": None})
            fig.savefig(svg_path, metadata={"Date": None})
        else:
            # The numbers do not depend on the artwork: the workbook and the
            # report follow whatever the figure (C22).
            print("[4/5] Figure NOT saved: a layout check failed (see above); "
                  "--allow-overlap saves it regardless. Figure files already "
                  "in the output folder are from an earlier run.")
        plt.close(fig)

        print("[5/5] Building FFA input workbook (Bulletin 17C / EMA) ...")
        provenance = (
            f"statistical_screening_prior_to_ffa.py {__version__}; input "
            f"{xlsx_path.name} [{args.sheet}], SHA-256 {input_sha256}; seed "
            f"{args.seed}; Monte Carlo sizes {b_boot}/{b_mi}/{n_perm}; "
            f"README distribution {args.distribution}")
        xlsx_out, n_sys, n_int, n_nonex = build_ffa_workbook(
            raw_df, outdir, station=station, source=xlsx_path.name,
            sheet=args.sheet, provenance=provenance,
            distribution=args.distribution)

        print()
        print("=" * 72)
        print(f"STATISTICAL SCREENING — {station}")
        print("(stationarity, homogeneity, independence)")
        print("=" * 72)
        if has_recon:
            print("a) stationarity (Mann-Kendall, four rows on the Z axis):")
            print(f"   {name_obs} baseline               : Z = {Z_obs:+.3f}, "
                  f"slope = {fmt_slope(slope_obs)} m3/s/yr, p {fmt_p(p_obs)}")
            print(f"   {name_comb} best-est substitution  : Z = {Z_comb:+.3f}, "
                  f"slope = {fmt_slope(slope_comb)} m3/s/yr, p {fmt_p(p_comb)}")
            print(f"   {name_comb} interval-aware (Helsel): Z = {Z_comb_int:+.3f}, "
                  f"slope = {fmt_slope(slope_comb)} m3/s/yr, "
                  f"p {fmt_p(p_comb_int)}, "
                  f"n_overlap = {n_overlap}")
            print(f"   {name_comb} MI Monte Carlo  (B={b_mi}): median Z = {Z_MI_med:+.3f}, "
                  f"95% MI Z [{Z_MI_lo:+.3f}, {Z_MI_hi:+.3f}]")
            print(f"                              : median slope = {fmt_slope(slope_MI_med)}, "
                  f"95% MI slope [{fmt_slope(slope_MI_lo)}, {fmt_slope(slope_MI_hi)}], "
                  f"{n_reject}/{b_mi} reject")
            print(f"   MBB 95% reference intervals (block-resampled null, "
                  f"L={L_BLOCK}, B={b_boot}):")
            print(f"      Z     : {name_obs} [{ci_Z_obs[0]:+.2f}, {ci_Z_obs[1]:+.2f}], "
                  f"{name_comb} [{ci_Z_comb[0]:+.2f}, {ci_Z_comb[1]:+.2f}], "
                  f"{name_comb} int.-aware [{ci_Z_comb_int[0]:+.2f}, {ci_Z_comb_int[1]:+.2f}]")
            print(f"      slope : {name_obs} [{fmt_slope(ci_slope_obs[0])}, "
                  f"{fmt_slope(ci_slope_obs[1])}], "
                  f"{name_comb} [{fmt_slope(ci_slope_comb[0])}, "
                  f"{fmt_slope(ci_slope_comb[1])}]  (m3/s/yr)")
            print()
            print(f"b) homogeneity (Pettitt, MC perm n = {n_perm:,}):")
            print(f"   {name_comb}: K = {K_comb:.0f}, cp_year = {cp_year_comb}, "
                  f"p_MC {fmt_p(p_pet_comb)}")
            print(f"   {name_obs}: K = {K_obs:.0f}, cp_year = {cp_year_obs}, "
                  f"p_MC {fmt_p(p_pet_obs)}  (reported in text only)")
        else:
            # One sample: no reconstructed year (C20).
            print("a) stationarity (Mann-Kendall):")
            print(f"   {name_obs}: Z = {Z_obs:+.3f}, "
                  f"slope = {fmt_slope(slope_obs)} m3/s/yr, p {fmt_p(p_obs)}")
            print(f"   MBB 95% reference intervals (block-resampled null, "
                  f"L={L_BLOCK}, B={b_boot}):")
            print(f"      Z     : [{ci_Z_obs[0]:+.2f}, {ci_Z_obs[1]:+.2f}]")
            print(f"      slope : [{fmt_slope(ci_slope_obs[0])}, "
                  f"{fmt_slope(ci_slope_obs[1])}]  (m3/s/yr)")
            print()
            print(f"b) homogeneity (Pettitt, MC perm n = {n_perm:,}):")
            print(f"   {name_comb}: K = {K_comb:.0f}, cp_year = {cp_year_comb}, "
                  f"p_MC {fmt_p(p_pet_comb)}")
        print()
        print(f"c) independence (gap-aware ACF on {name_obs}):")
        print(f"   {n_inside_descr}/{n_assessed} lags inside descriptive 95% band "
              f"(±{Z_CRIT_95:.2f}/√n_k, Anderson 1942)")
        print(f"   {n_inside_bonf}/{n_assessed} lags inside Bonferroni 99.5% band "
              "(reported in text only)")
        if lags_skipped:
            print(f"   lags not assessed (fewer than {MIN_PAIRS_PER_LAG} pairs): "
                  f"{', '.join(map(str, lags_skipped))}")
        print()
        if figure_saved:
            print(f"Saved: {png_path}")
            print(f"Saved: {pdf_path}")
            print(f"Saved: {svg_path}")
        n_years = n_sys + n_int + n_nonex
        if rec["n_unr"]:
            closing = (f"{n_years} years, {rec['n_unr']} of them without a "
                       "record and entered on an assumption")
        else:
            closing = f"all {n_years} years carry information"
        print(f"Saved: {xlsx_out}  "
              f"({n_sys} systematic + {n_int} interval-valued + "
              f"{n_nonex} non-exceedance records; {closing})")

        # Every reported statistic at full precision, on request (C25).
        if args.summary:
            summary = [
                ("stationarity", name_obs, "n", n_obs),
                ("stationarity", name_obs, "Z", Z_obs),
                ("stationarity", name_obs, "p", p_obs),
                ("stationarity", name_obs, "theil_sen_slope_m3s_per_year",
                 slope_obs),
                ("stationarity", name_obs, "slope_percent_of_mean_per_decade",
                 pct_per_decade(slope_obs, mean_obs)),
                ("stationarity", name_obs, "Z_reference_band_lower", ci_Z_obs[0]),
                ("stationarity", name_obs, "Z_reference_band_upper", ci_Z_obs[1]),
                ("stationarity", name_obs, "slope_reference_band_lower",
                 ci_slope_obs[0]),
                ("stationarity", name_obs, "slope_reference_band_upper",
                 ci_slope_obs[1]),
            ]
            if has_recon:
                best, intv, mi = (f"{name_comb} best-estimate",
                                  f"{name_comb} interval-aware",
                                  f"{name_comb} multiple imputation")
                summary += [
                    ("stationarity", best, "n", n_comb),
                    ("stationarity", best, "Z", Z_comb),
                    ("stationarity", best, "p", p_comb),
                    ("stationarity", best, "theil_sen_slope_m3s_per_year",
                     slope_comb),
                    ("stationarity", best, "slope_percent_of_mean_per_decade",
                     pct_per_decade(slope_comb, long_mean)),
                    ("stationarity", best, "Z_reference_band_lower", ci_Z_comb[0]),
                    ("stationarity", best, "Z_reference_band_upper", ci_Z_comb[1]),
                    ("stationarity", best, "slope_reference_band_lower",
                     ci_slope_comb[0]),
                    ("stationarity", best, "slope_reference_band_upper",
                     ci_slope_comb[1]),
                    ("stationarity", intv, "Z", Z_comb_int),
                    ("stationarity", intv, "p", p_comb_int),
                    ("stationarity", intv, "n_overlapping_pairs", n_overlap),
                    ("stationarity", intv, "Z_reference_band_lower",
                     ci_Z_comb_int[0]),
                    ("stationarity", intv, "Z_reference_band_upper",
                     ci_Z_comb_int[1]),
                    ("stationarity", mi, "draws", b_mi),
                    ("stationarity", mi, "Z_median", Z_MI_med),
                    ("stationarity", mi, "Z_2.5_percent", Z_MI_lo),
                    ("stationarity", mi, "Z_97.5_percent", Z_MI_hi),
                    ("stationarity", mi, "p_median", p_MI_med),
                    ("stationarity", mi, "slope_median", slope_MI_med),
                    ("stationarity", mi, "slope_2.5_percent", slope_MI_lo),
                    ("stationarity", mi, "slope_97.5_percent", slope_MI_hi),
                    ("stationarity", mi, "draws_rejecting_at_0.05", n_reject),
                ]
            summary += [
                ("homogeneity", name_comb, "pettitt_K", K_comb),
                ("homogeneity", name_comb, "candidate_change_point_year",
                 cp_year_comb),
                ("homogeneity", name_comb, "p_monte_carlo", p_pet_comb),
                ("homogeneity", name_comb, "permutations", n_perm),
            ]
            if has_recon:
                summary += [
                    ("homogeneity", name_obs, "pettitt_K", K_obs),
                    ("homogeneity", name_obs, "candidate_change_point_year",
                     cp_year_obs),
                    ("homogeneity", name_obs, "p_monte_carlo", p_pet_obs),
                ]
            for row in acf:
                lag = f"lag_{row['lag']}"
                summary += [
                    ("independence", name_obs, f"{lag}_r", row["r_k"]),
                    ("independence", name_obs, f"{lag}_pairs", row["n_k"]),
                    ("independence", name_obs, f"{lag}_band_95",
                     row["bound_descr"]),
                    ("independence", name_obs, f"{lag}_assessed",
                     int(row["assessed"])),
                ]
            summary += [
                ("independence", name_obs, "lags_assessed", n_assessed),
                ("independence", name_obs, "lags_inside_95_band", n_inside_descr),
                ("independence", name_obs, "lags_inside_bonferroni_band",
                 n_inside_bonf),
                ("provenance", "", "script_version", __version__),
                ("provenance", "", "station", station),
                ("provenance", "", "input_file", xlsx_path.name),
                ("provenance", "", "input_sheet", args.sheet),
                ("provenance", "", "input_sha256", input_sha256),
                ("provenance", "", "seed", args.seed),
                ("provenance", "", "block_length", L_BLOCK),
                ("provenance", "", "bootstrap_replicates", b_boot),
                ("provenance", "", "layout_panel_b", layout_b),
                ("provenance", "", "readme_distribution", args.distribution),
            ]
            csv_path = outdir / f"{args.basename}_summary.csv"
            with open(csv_path, "w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                writer.writerow(["analysis", "sample", "quantity", "value"])
                for analysis, sample, quantity, value in summary:
                    if isinstance(value, (float, np.floating)):
                        value = repr(float(value))
                    elif isinstance(value, (np.integer,)):
                        value = int(value)
                    writer.writerow([analysis, sample, quantity, value])
            print(f"Saved: {csv_path}")

        # Provenance of the run (C29).
        import openpyxl
        import scipy
        print()
        print(f"Provenance: statistical_screening_prior_to_ffa.py {__version__}; "
              f"seed {args.seed}; Monte Carlo sizes {b_boot} (bootstrap), "
              f"{b_mi} (imputation), {n_perm:,} (permutation)")
        print(f"            Python {platform.python_version()}, numpy "
              f"{np.__version__}, scipy {scipy.__version__}, pandas "
              f"{pd.__version__}, matplotlib {matplotlib.__version__}, openpyxl "
              f"{openpyxl.__version__}; font {body_font}")
        print(f"            input {xlsx_path.name} [{args.sheet}], SHA-256 "
              f"{input_sha256}")
        print(f"            panel (b) layout: {layout_b}")
        return 0 if figure_saved else 3


    if __name__ == "__main__":
        sys.exit(main())
# <<<<< STAGE SECTION END: screen <<<<<


# >>>>> STAGE SECTION BEGIN: fit >>>>>
# =============================================================================
# STAGE 3 OF 3 -- ema_ffa.py 4.15.1
#
# The script as it stands in its own file (6,875 lines, SHA-256
# 34171fd887369c45f351fc1ed43345b8ddd987505de43a5c2f22447372690259),
# every line moved four columns to the right. Do not edit this section:
# change the script and assemble this file again ("Rebuilding" in the header).
# Line L of this file is line L - 7097 of ema_ffa.py.
# =============================================================================
if _PIPELINE_STAGE == "fit":
    #!/usr/bin/env python3
    # -*- coding: utf-8 -*-
    """
    ema_ffa.py -- flood-frequency analysis of annual instantaneous peaks by
    Bulletin 17C / the Expected Moments Algorithm (EMA).

    Purpose
    -------
    Fits a flood-frequency curve to a record that mixes exactly observed annual
    peaks, interval-valued peaks and years known or assumed to lie below a bound,
    and writes design quantiles with 95 % confidence intervals, goodness-of-fit
    tests, figures and a results workbook.

    Pipeline stage
    --------------
    Stage 3 of three:
      1. reconstruct_peaks.py                   rebuilds the annual instantaneous
                                                peaks from the gauging record;
      2. statistical_screening_prior_to_ffa.py  screens them (trend, shift, serial
                                                dependence) and writes the input
                                                workbook, ffa_input_bulletin17c.xlsx;
      3. ema_ffa.py (this script)               fits the frequency curve.
    The script is station-agnostic: the station is named on the command line and
    none is assumed. The worked example of the three stages is Navaluenga (CEDEX
    gauging station 3231, río Alberche, Tagus basin, hydrological years
    1970-2020).

    Author       José María Bodoque del Pozo
    ORCID        https://orcid.org/0000-0002-7865-5141
    Affiliation  Department of Mining and Geological Engineering,
                 University of Castilla-La Mancha (UCLM), Spain
    Licence      see the LICENSE file distributed with this script
    Version      4.15.1; the history of the script is in CHANGELOG.md
    DOI          10.5281/zenodo.XXXXXXX  (placeholder until the release is archived)
    Repository   https://github.com/Jota05101973/instantaneous-peak-discharge-reconstruction

    Input
    -----
    One sheet (default name FFA_input) of an .xlsx workbook, one row per
    hydrological year, with the columns
      data_type        record type (below; capitals and outer spaces are ignored)
      peak_cms         the peak, m3/s (exact peaks)
      peak_lower_cms   lower bound, m3/s
      peak_upper_cms   upper bound, m3/s
    and, optionally, water_year_start (a whole year; used to refuse a year that
    is listed twice and to report the years that have no row) and
    regulation_regime (see --regime).
    Record types:
      Systematic                 exact peak (peak_cms).
      Reconstructed interval     two-sided interval [lower, upper], read as a
      Palaeoflood interval       95 % lognormal interval when the record is
      Historical interval        resampled. The three labels are treated alike.
      Perception non-exceedance  year KNOWN to lie in [0, upper]: a year of a
                                 documentary or palaeoflood perception window in
                                 which the perception threshold was not exceeded.
      Censored non-exceedance    year ASSUMED to lie in [0, upper]: a gauged year
                                 without a record, bounded by the censoring
                                 threshold that the analyst set in stage 1. This
                                 is an assumption, not a measurement;
                                 --leave-out-type gives the analysis without it.
    The table is checked before anything is computed. A fault stops the run with
    a message that names the row and the year, and nothing is written. What
    --leave-out-type and --regime leave of the table is checked too (v4.15.1):
    fewer than two different systematic peaks stop the run there.

    Method
    ------
      1. Low-outlier screen on the systematic peaks: a Multiple Grubbs-Beck test
         in one sweep from the median downwards at the 5 % level, with critical
         values obtained by simulation (20,000 samples, fixed seed). The flagged
         peaks are censored at the largest flagged peak.
      2. EMA fit in natural-log space. By default the skew is fixed at zero,
         which is the two-parameter lognormal distribution; --fix-skew G fixes
         it at another value and --estimate-skew estimates the station skew
         (log-Pearson Type III). A fit whose upper bound lies below an
         observation stops the run.
      3. Design quantiles at T = 2, 5, 10, 25, 50, 100, 200 and 500 years
         (--return-periods changes the set).
      4. 95 % confidence intervals: a parametric bootstrap (B = 10,000
         replicates, each drawn with the observation structure of the record and
         refitted by steps 1 and 2) and the closed form of Bulletin 17B,
         appendix 9 (Stedinger, 1983), with n = systematic peaks - censored low
         peaks + interval records.
      5. Anderson-Darling and Kolmogorov-Smirnov statistics on the systematic
         peaks, with Monte Carlo p-values (M = 1,000 replicates, refitted).
      6. Sensitivities: the fit without the low-outlier screen, and the
         log-Pearson Type III fits with the station skew.

    Where the method departs from Bulletin 17C (England et al., 2019). The
    Bulletin runs the Multiple Grubbs-Beck test in two sweeps (0.5 % outwards
    from the median, 10 % inwards from the smallest peak; appendix 6) and enters
    the low floods as intervals from zero to the smallest retained peak; it
    defines its own bias-correction factors for the EMA moments (appendix 7,
    eqs. 7-4 and 7-5); it weights the station skew with a regional skew; it
    treats zero flows as low floods within EMA; and it gives its own confidence
    intervals (appendix 7) and threshold-exceedance plotting positions
    (appendix 5). This script does none of these: it uses the screen and the
    bound of step 1, the factor n/(n-1) on the variance with n the number of
    records, no regional skew, the intervals of step 4 and the plotting
    positions described under Outputs, and it refuses zero flows. The audit
    ledger of release 4.15.0 gives the size of each difference for the worked
    example.

    Outputs (written to --outdir; <tag> is --file-tag)
    -------
      flood_frequency_quantiles_<tag>.csv    quantiles and the two sets of bounds
      flood_frequency_diagnostics_<tag>.csv  fit, screen, tests, counts and seeds
      flood_frequency_results_<tag>.xlsx     the same as a workbook, with a
                                             Provenance sheet (--no-xlsx skips it)
      figure1_flood_frequency_curve_<tag>    curve with both intervals
                                             (--no-figure1 skips it)
      figure_bootstrap_confidence_interval_<tag>
      figure_stedinger_confidence_interval_<tag>
                                             curve with one interval each
      figure2_quantile_quantile_diagnostic_<tag>
                                             Q-Q diagnostic
      with --figure-bbox full --mosaics:
      figure2_quantile_quantile_diagnostic_stedinger_<tag>,
      mosaic_bootstrap_ci_qq_<tag> and mosaic_stedinger_ci_qq_<tag>
      with --run-record: flood_frequency_run_<tag>.json
    Every figure is written as PNG (600 dpi), PDF and SVG. The plotting
    positions are Weibull positions on the whole record. In the frequency
    curves, interval records are drawn at their conditional mean under the
    fitted curve and non-exceedance records at their bound; in the Q-Q
    diagnostic both are drawn at their conditional mean. These markers lie close
    to the curve by construction and are not independent evidence of fit. The
    bands are exact at the tabulated return periods and interpolated between
    them. The workbook holds its derived columns as formulas without cached
    values: Excel and LibreOffice compute them on opening; a program that does
    not calculate shows them empty.
    The sheet 'Read me' of the workbook states, for the run, the distribution
    fitted, how the records that are not exact peaks entered, the low-outlier
    screen, the support check, the replicates lost, the sensitivity runs and
    where the method departs from Bulletin 17C; --run-record writes the same
    statements to the JSON file (v4.15.1).
    Every file above is required once its option asks for it, except the PDF
    of a mosaic, which needs the pypdf package and is skipped with a warning
    without it. A run that cannot write a required file (one that is open in
    another program, for instance) names it in its last lines and ends with
    exit status 3 (v4.15.1; through v4.15.0 a workbook that could not be
    written left a warning and exit status 0).

    Usage
    -----
      python ema_ffa.py --xlsx ffa_input_bulletin17c.xlsx --outdir out \\
          --station-label "Navaluenga (CEDEX 3231)" \\
          --station-longname "Navaluenga (CEDEX 3231), río Alberche" \\
          --file-tag navaluenga
      python ema_ffa.py --help       every option
      python ema_ffa.py --version

    Reproducibility
    ---------------
    The results are a function of the input table, the options and --seed
    (default 20260522). They do not depend on --workers or on the way the
    worker processes are started. Each run records the script version, the
    input file with its SHA-256, the options, the seed and the library versions
    on the console and in the workbook (sheet Provenance and document
    properties) and, with --run-record, in a JSON file; the two CSV files carry
    no such record and are byte-identical to those of v4.14.3. Reference
    library set (requirements.txt): Python 3.13, numpy 2.4.4, scipy 1.17.1,
    pandas 3.0.2, matplotlib 3.10.8, openpyxl 3.1.5.

    References
    ----------
    Cohn, T.A., Lane, W.L., Baier, W.G. (1997). An algorithm for computing
        moments-based flood quantile estimates when historical flood information
        is available. Water Resources Research 33(9), 2089-2096.
        https://doi.org/10.1029/97WR01640
    Cohn, T.A., Lane, W.L., Stedinger, J.R. (2001). Confidence intervals for
        expected moments algorithm flood quantile estimates. Water Resources
        Research 37(6), 1695-1706. https://doi.org/10.1029/2001WR900016
    Cohn, T.A., England, J.F., Berenbrock, C.E., Mason, R.R., Stedinger, J.R.,
        Lamontagne, J.R. (2013). A generalized Grubbs-Beck test statistic for
        detecting multiple potentially influential low outliers in flood series.
        Water Resources Research 49(8), 5047-5058.
        https://doi.org/10.1002/wrcr.20392
    England, J.F., Jr., Cohn, T.A., Faber, B.A., Stedinger, J.R., Thomas, W.O.,
        Jr., Veilleux, A.G., Kiang, J.E., Mason, R.R., Jr. (2019). Guidelines
        for determining flood flow frequency - Bulletin 17C (ver. 1.1, May
        2019; first released 2018). U.S. Geological Survey Techniques and
        Methods, book 4, chap. B5. https://doi.org/10.3133/tm4B5
    Interagency Advisory Committee on Water Data (1982). Guidelines for
        determining flood flow frequency: Bulletin 17B of the Hydrology
        Subcommittee. U.S. Geological Survey, Reston, Virginia.
    Stedinger, J.R. (1983). Confidence intervals for design events. Journal of
        Hydraulic Engineering 109(1), 13-27.
        https://doi.org/10.1061/(ASCE)0733-9429(1983)109:1(13)
    """
    # from __future__ import annotations   (moved to the top of this file)

    import argparse
    import hashlib
    import json
    import math
    import multiprocessing as mp
    import os
    import platform
    import sys
    import time
    import warnings
    from dataclasses import dataclass, field
    from typing import Optional

    import numpy as np
    import pandas as pd
    from scipy import stats
    from scipy.special import gammaln, gammainc, gammaincinv, ndtr, ndtri
    from scipy.stats import beta as betadist
    from scipy.interpolate import interp1d
    # v4.9.1 audit note: scipy.interpolate.interp1d is "legacy" in scipy
    # >= 1.14 but NOT deprecated and emits no warning. It is retained here
    # (rather than replaced by np.interp) because build_figure1 below uses
    # `fill_value="extrapolate"` on log-log linear interpolation, and
    # T_fine spans [1.01, T_csv.max()] while T_csv.min() = 2.0, so the
    # (1.05, 2.0) range of the plot relies on linear extrapolation of the
    # log-log band. np.interp holds endpoint values outside the knot range
    # rather than extrapolating, which would visibly alter the left edge
    # of the CI band on Figure 1.

    import matplotlib as mpl
    import matplotlib.pyplot as plt
    from matplotlib.ticker import LogLocator, NullLocator

    # -----------------------------------------------------------------------------
    # 1. Configuration
    # -----------------------------------------------------------------------------

    # v4.14.0 R1: single source of truth for the release identifier, stamped
    # into the results-workbook Read-me provenance line (write_xlsx_outputs).
    # Through v4.13.4 that line carried a hardcoded "v4.12.3".
    SCRIPT_VERSION = "4.15.1"
    SCRIPT_NAME = "ema_ffa.py"

    # v4.15.0 C14: --help printed the whole module docstring (1,854 lines in
    # v4.14.3, most of them revision history). It now prints this description,
    # the options and an example.
    _CLI_DESCRIPTION = (
        "Flood-frequency analysis by Bulletin 17C / the Expected Moments Algorithm\n"
        "for a record of exact peaks, interval-valued peaks and non-exceedance\n"
        "years. Stage 3 of the pipeline: reads the workbook written by\n"
        "statistical_screening_prior_to_ffa.py (or one with the same columns) and\n"
        "writes design quantiles with 95 % confidence intervals, goodness-of-fit\n"
        "tests, figures and a results workbook. The module docstring and README.md\n"
        "describe the input table, the method and the outputs.")
    _CLI_EPILOG = (
        "example (the worked example, Navaluenga):\n"
        "  python ema_ffa.py --xlsx ffa_input_bulletin17c.xlsx --outdir out \\\n"
        "      --station-label \"Navaluenga (CEDEX 3231)\" \\\n"
        "      --station-longname \"Navaluenga (CEDEX 3231), r\u00edo Alberche\" \\\n"
        "      --file-tag navaluenga\n"
        "publication figures:  add  --figure-bbox full --mosaics\n"
        "quick trial:          add  --B 200 --M 100 --no-figures\n"
        "exit status: 0 done, every file of the run written; 2 the command line\n"
        "or the input table was refused, or the fit cannot be used (nothing is\n"
        "written); 3 the analysis was done but a file of the run could not be\n"
        "written (the last lines name it).")

    # v3: default to the canonical Bulletin 17C return-period set.
    # The paper-specific set [1.4, 2, 3, 5, 10, 50, 100, 300, 500] is now
    # selectable via --return-periods-paper (or any custom list via
    # --return-periods). The module-level constant defines the *default*
    # used by the API when no override is supplied; main() will set this
    # from the CLI before invoking the analysis pipeline.
    RETURN_PERIODS_CANONICAL = np.array(
        [2.0, 5.0, 10.0, 25.0, 50.0, 100.0, 200.0, 500.0])
    RETURN_PERIODS_PAPER = np.array(
        [1.4, 2.0, 3.0, 5.0, 10.0, 50.0, 100.0, 300.0, 500.0])
    RETURN_PERIODS = RETURN_PERIODS_CANONICAL

    # Identity of the station for which the script was first written (v4.11.0
    # N2). The three identity options are REQUIRED since v4.13.0 (N7), so
    # nothing defaults to it. A run that passes exactly this label together
    # with --file-tag toro prints the banner and the Read-me line of that first
    # application (legacy_toro_identity in main()); any other run carries no
    # trace of it.
    _STATION_LABEL_DEFAULT    = "Toro (N.2062)"
    _STATION_LONGNAME_DEFAULT = "Toro gauging station (N.2062), Duero River"

    # Significance level of the script's one-sweep Multiple Grubbs-Beck screen
    # (critical values eta_k after Cohn et al., 2013). v4.15.0 D4: the level and
    # the single sweep are the script's own choice. Bulletin 17C (appendix 6,
    # p. 79) runs two sweeps, at 0.5 % outwards from the median and at 10 %
    # inwards from the smallest peak.
    MGB_ALPHA = 0.05

    # Numerical solver / iteration tolerances.
    # v4.10.0 C1: this constant caps the INNER EMA moment-matching loop in
    # `ema_fit`, NOT the outer MGB-EMA loop (that is MGB_EMA_MAX_ITER below).
    # It was named EMA_MAX_OUTER_ITER through v4.9.2, which actively misled:
    # the runtime non-convergence warning told users to raise
    # "EMA_MAX_OUTER_ITER" when the loop that was actually saturating is the
    # inner one. Renamed to EMA_MAX_INNER_ITER and raised from 100 to 2000.
    # Rationale: on the documented Toro pipeline the default of 100 left ~85 %
    # of parametric-bootstrap and GOF-Monte-Carlo replicates non-converged
    # (they hit the cap on the strongly-negative-skew, near-bounded resamples
    # and were then DROPPED), so the published 95 % CI bounds and AD/KS
    # p-values were computed on a ~15 % conditional subsample and were biased
    # by selection, not merely noisier. Raising the inner cap restores ~100 %
    # convergence (validated: 99.9 % at 2000). The central fit is unaffected
    # (it converges in ~48 iterations, well under either cap), so the central
    # design quantiles are bit-identical; only the resampling stages change.
    EMA_MAX_INNER_ITER     = 2000
    # v4.10.0 C1: second-chance cap. A replicate whose inner loop fails to
    # converge within EMA_MAX_INNER_ITER is RETRIED once at this larger cap
    # before being counted as non-converged and dropped (see _bootstrap_worker
    # / _gof_worker). This removes the selection mechanism that biased the
    # v4.9.x CI/p-values rather than merely lowering its frequency: the
    # replicates that previously failed were disproportionately the
    # high-|skew| tail, so dropping them truncated the resampling distribution.
    EMA_MAX_INNER_ITER_RETRY = 10000
    EMA_TOL_MEAN           = 1e-6     # relative tolerance on log-space mean
    EMA_TOL_SIGMA          = 1e-6     # relative tolerance on log-space sigma
    EMA_TOL_GAMMA          = 1e-5     # absolute tolerance on skew

    # Joint MGB - EMA iteration.
    MGB_EMA_MAX_ITER       = 50
    MGB_EMA_THRESH_RELTOL  = 1e-4

    # Default bootstrap and Monte Carlo replicate counts (override via CLI).
    DEFAULT_B_BOOT         = 10_000   # parametric bootstrap for quantile CIs
    DEFAULT_M_GOF          = 1000     # Monte Carlo replicates for AD / KS p-values

    # v4.9.2 R2: surface a RuntimeWarning when the bootstrap or GOF MC loses
    # more than this fraction of replicates to non-convergence or exceptions.
    # Dropped replicates produce a CONDITIONAL distribution -- if the
    # replicates that survive are correlated with the parameter excursion
    # (e.g. clipped-gamma replicates fail more often, and clipping is itself
    # correlated with the tail), the percentile / null-statistic estimates
    # can be BIASED, not just noisier. The aggregated counts are already
    # written to the diagnostics CSV (v4.7 R1); this surfaces them at the
    # stderr level where the user is more likely to notice.
    NONCONVERGENCE_WARN_FRAC = 0.05

    # Skew clipping (defensive: extreme |gamma| can blow up the Pearson III).
    # Tightened from the v1 value of 6.0 to 3.0, because the LP-III
    # quantile function is unstable at large |gamma|. A clip event raises a
    # one-time warning so the user knows the fit hit the boundary.
    # v4.15.0 D10: until v4.14.3 this comment and two warnings said that
    # Bulletins 17B and 17C discourage |gamma| > 2. No such limit was found
    # in the pages of Bulletin 17C read for this release (pp. 23-31), which
    # speak of reasonable models for log-space skews such as |gamma| <= 1.414
    # (p. 24); the attribution was removed.
    GAMMA_CLIP = 3.0

    # v4.11.0 N1: numerical "negative infinity" in log space for the lower bound
    # of left-censored records (works in the quadrature without overflow). No
    # physical flood peak has Q < 1e-6 m^3/s, so this is the implicit "zero"
    # surrogate for left-censored support; the GL quadrature in
    # conditional_moments_batch clips this to the LP-III support edge (tau) when
    # the current-iteration parameters place the support above 1e-6 m^3/s, so the
    # constant is never integration-limiting in any realistic regime (v4.7 d6
    # disclosure). Hoisted from a local in encode_sample (same value, no
    # numerical change) because v4.11.0 also needs it for the non-exceedance
    # conditional means used by the figures.
    LN_LEFT_CENSOR_FLOOR = math.log(1e-6)  # ~ -13.8


    # -----------------------------------------------------------------------------
    # C1 predicate helper (v4.9.1)
    # -----------------------------------------------------------------------------
    #
    # The v4.x C1 review fix rejects systematic peaks that are NaN, +/-inf, or
    # non-positive before they reach `np.log` or `stats.skew`. In `encode_sample`
    # the fix is row-by-row (`np.isfinite(q) and q > 0`), but the same logical
    # filter is also applied at array level in five other places:
    #
    #   - mgb_threshold                            (sort + MGB sweep input)
    #   - mgb_ema_joint initial-moments path       (mu_init, sigma_init, gamma_init)
    #   - mgb_ema_joint n_sys_eff count            (FFAResult.n_systematic)
    #   - _filter_replication_inputs systematic    (bootstrap / GOF sample-size)
    #   - _gof_edf_systematic_only                 (AD / KS EDF)
    #
    # Prior to v4.9.1, those five array-based filters used `q > 0` alone. This
    # catches NaN by False propagation (NaN > 0 is False) but does NOT catch
    # +inf: `np.inf > 0` is True. A +inf entry therefore leaked into
    # np.log(+inf) = +inf, contaminated np.std / stats.skew with NaN, produced
    # a spurious "invalid value encountered in subtract" RuntimeWarning, and
    # left the reported n_systematic disagreeing with the encoded-sample size
    # by the number of +inf rows.
    #
    # This helper centralises the correct predicate so all six call sites
    # (including `encode_sample`'s row-by-row check, which now reuses it via
    # np.isfinite + the > 0 scalar comparison) share one canonical definition.
    # Any future filter site MUST go through `_c1_keep_mask`; do not reintroduce
    # bare `> 0` predicates on raw systematic_q arrays.
    #
    # Inactive on the documented Toro pipeline: `load_ffa_input` rejects
    # non-finite peaks via `~np.isfinite(sys_q_raw)` at load time, so the only
    # values reaching the downstream filters are already finite. The fix is
    # defensive against direct-API use with malformed input.

    def _c1_keep_mask(q: np.ndarray) -> np.ndarray:
        """Boolean mask of systematic-peak entries that are finite AND positive.

        The canonical C1 predicate. Use this at every site that filters a raw
        systematic_q array before log-transform, moment computation, or
        sample-size counting. See the comment block above for the full
        rationale and the list of call sites.

        Parameters
        ----------
        q : array_like
            1-D array of peak discharges in m^3/s (raw, possibly containing
            NaN, +/-inf, zero, or negative values).

        Returns
        -------
        mask : ndarray of bool, same shape as q
            True where the entry is finite and strictly positive.
        """
        q = np.asarray(q, dtype=float)
        return np.isfinite(q) & (q > 0)

    # v3: counter (not one-shot latch) for gamma-clip events. A long bootstrap
    # can hit the clip on many replicates; the v2 latch hid that. The counter
    # is reset by reset_gamma_clip_counter() and reported at end-of-run.
    _gamma_clip_count = 0
    _gamma_clip_warned_once = False  # retained for the one-time stderr warning

    # v4.9.2 R1: flag set by `_mp_worker_init` in worker subprocesses. When True,
    # `_clip_gamma` skips its per-event RuntimeWarning so the user does not see
    # up to `n_workers` near-duplicate warnings (one per worker per analysis
    # stage). The clip COUNT continues to accumulate in `_gamma_clip_count` and
    # is propagated to the parent via the worker return value, so the
    # diagnostics CSV is unchanged. main() emits a single consolidated warning
    # at the end of each parallel stage (bootstrap, GOF) when the aggregated
    # clip count is > 0. The main fit runs in the parent (this flag is False)
    # and emits at most one warning, same as v4.9.1.
    _in_worker = False

    # v3: natural-log base for reporting conversion.
    LN10 = math.log(10.0)


    def reset_gamma_clip_counter() -> None:
        """Reset the module-level gamma-clip event counter and one-time warning
        latch. Called at the start of main() and at the start of each bootstrap /
        GOF MC loop, so the counter reflects the most recent analysis stage."""
        global _gamma_clip_count, _gamma_clip_warned_once
        _gamma_clip_count = 0
        _gamma_clip_warned_once = False


    def gamma_clip_count() -> int:
        """Read the gamma-clip event counter (calls to _clip_gamma where the
        clip was actually applied, not no-ops)."""
        return _gamma_clip_count


    def _clip_gamma(g: float) -> float:
        """Clip gamma to [-GAMMA_CLIP, +GAMMA_CLIP], count clip events, and
        warn once per analysis stage if active. v3: counter replaces the
        process-lifetime latch so bootstrap-driven clip rates are visible.

        v4.9.2 R1: when called inside a multiprocessing worker (`_in_worker`
        True; set by `_mp_worker_init`), suppress the per-event
        RuntimeWarning. The clip count is still accumulated and propagated
        to the parent via the worker return value; main() emits a single
        consolidated warning at the end of each parallel stage.
        """
        global _gamma_clip_count, _gamma_clip_warned_once
        if abs(g) > GAMMA_CLIP:
            _gamma_clip_count += 1
            if not _gamma_clip_warned_once and not _in_worker:
                warnings.warn(
                    f"Skew |gamma| = {abs(g):.2f} exceeds GAMMA_CLIP = {GAMMA_CLIP}; "
                    f"clipping. If this "
                    f"reflects a systematic feature of the record rather than a "
                    f"transient bootstrap excursion, inspect the input for "
                    f"pathological PILFs. Subsequent clip events in this "
                    f"analysis stage are counted silently and reported at the end.",
                    RuntimeWarning,
                )
                _gamma_clip_warned_once = True
        return float(np.clip(g, -GAMMA_CLIP, GAMMA_CLIP))

    # -----------------------------------------------------------------------------
    # 2. Pearson III utilities (log-space; Y = ln Q ~ P3(mu, sigma, gamma))
    # -----------------------------------------------------------------------------
    #
    # Parameterisation (Bulletin 17C):
    #   Y has mean mu, standard deviation sigma, skew gamma.
    #   - If gamma != 0:
    #       shape alpha = 4 / gamma^2
    #       scale beta  = sigma * gamma / 2          (signed, so signed support)
    #       location tau = mu - 2 * sigma / gamma
    #     Then (Y - tau) / beta ~ Gamma(alpha, 1) when gamma > 0,
    #     and -(Y - tau) / |beta| ~ Gamma(alpha, 1) when gamma < 0.
    #   - If gamma == 0:  Y ~ Normal(mu, sigma^2).
    #
    # The frequency factor K(gamma, p) is the standardised P3 quantile such
    # that Y_p = mu + K * sigma at exceedance probability p (i.e. CDF = 1 - p).

    _SQRT_2 = math.sqrt(2.0)
    _INV_SQRT_2PI = 1.0 / math.sqrt(2.0 * math.pi)


    def _norm_ppf(p):
        """Standard-normal quantile via scipy.special.ndtri (no scipy.stats overhead)."""
        return ndtri(p)


    def _gamma_pdf_fast(z, a):
        """Gamma(a, 1) PDF, evaluated via gammaln. Vectorised, avoids the
        scipy.stats dispatch overhead which dominated v3 per-call cost.
        Inputs assumed real; z <= 0 maps to 0."""
        with np.errstate(divide='ignore', invalid='ignore'):
            out = np.exp((a - 1.0) * np.log(z) - z - gammaln(a))
        return np.where(z > 0, out, 0.0)


    def p3_quantile(mu: float, sigma: float, gamma: float, p_excd: float) -> float:
        """Pearson III quantile in log space at exceedance probability p_excd.

        Returns the value y such that P(Y > y) = p_excd, i.e. CDF(y) = 1 - p_excd.

        v4: routed through scipy.special.gammaincinv / ndtri to skip the
        scipy.stats dispatch overhead. Numerically identical to v3.
        """
        if sigma <= 0:
            return mu
        g = float(np.clip(gamma, -GAMMA_CLIP, GAMMA_CLIP))
        if abs(g) < 1e-8:
            # Normal limit.
            return mu + sigma * _norm_ppf(1.0 - p_excd)
        alpha = 4.0 / (g * g)
        beta  = sigma * g / 2.0
        tau   = mu - 2.0 * sigma / g
        if g > 0:
            x = gammaincinv(alpha, 1.0 - p_excd)
            return tau + beta * x
        else:
            x = gammaincinv(alpha, p_excd)
            return tau - abs(beta) * x


    def p3_quantile_array(mu: float, sigma: float, gamma: float,
                          p_excd: np.ndarray) -> np.ndarray:
        """Vectorised Pearson III quantile.

        v4: uses scipy.special.gammaincinv / ndtri directly.
        """
        p_excd = np.asarray(p_excd, dtype=float)
        if sigma <= 0:
            return np.full_like(p_excd, mu)
        g = float(np.clip(gamma, -GAMMA_CLIP, GAMMA_CLIP))
        if abs(g) < 1e-8:
            return mu + sigma * _norm_ppf(1.0 - p_excd)
        alpha = 4.0 / (g * g)
        beta  = sigma * g / 2.0
        tau   = mu - 2.0 * sigma / g
        if g > 0:
            x = gammaincinv(alpha, 1.0 - p_excd)
            return tau + beta * x
        else:
            x = gammaincinv(alpha, p_excd)
            return tau - abs(beta) * x


    def p3_cdf(y, mu: float, sigma: float, gamma: float):
        """Pearson III CDF in log space.

        v4: routed through scipy.special.gammainc / ndtr-equivalent (via
        0.5*erfc) to skip scipy.stats dispatch overhead.
        """
        y = np.asarray(y, dtype=float)
        if sigma <= 0:
            return np.where(y >= mu, 1.0, 0.0)
        g = float(np.clip(gamma, -GAMMA_CLIP, GAMMA_CLIP))
        if abs(g) < 1e-8:
            # Normal CDF via scipy.special.ndtr (top-level import).
            return ndtr((y - mu) / sigma)
        alpha = 4.0 / (g * g)
        beta  = sigma * g / 2.0
        tau   = mu - 2.0 * sigma / g
        if g > 0:
            z = (y - tau) / beta
            cdf = np.where(z > 0, gammainc(alpha, np.where(z > 0, z, 1.0)), 0.0)
            return cdf
        else:
            z = (tau - y) / abs(beta)
            cdf = np.where(z > 0, 1.0 - gammainc(alpha, np.where(z > 0, z, 1.0)),
                            1.0)
            return cdf


    def p3_pdf(y, mu: float, sigma: float, gamma: float):
        """Pearson III PDF in log space.

        v4: uses gammaln-based direct evaluation; ~10-30x faster than
        stats.gamma.pdf for the small-array calls in the EMA quadrature.
        """
        y = np.asarray(y, dtype=float)
        if sigma <= 0:
            return np.zeros_like(y)
        g = float(np.clip(gamma, -GAMMA_CLIP, GAMMA_CLIP))
        if abs(g) < 1e-8:
            z = (y - mu) / sigma
            return _INV_SQRT_2PI / sigma * np.exp(-0.5 * z * z)
        alpha = 4.0 / (g * g)
        beta  = sigma * g / 2.0
        tau   = mu - 2.0 * sigma / g
        if g > 0:
            z = (y - tau) / beta
            return np.where(z > 0, _gamma_pdf_fast(z, alpha) / beta, 0.0)
        else:
            ab = abs(beta)
            z = (tau - y) / ab
            return np.where(z > 0, _gamma_pdf_fast(z, alpha) / ab, 0.0)


    # -----------------------------------------------------------------------------
    # 3. Conditional moments E[Y^k | a <= Y <= b] under current LP-III parameters
    # -----------------------------------------------------------------------------
    #
    # For interval-valued and left-censored records the EMA fit replaces the
    # unknown Y_i by its conditional moments under the current P3 parameters.
    # We compute these by Gauss-Legendre quadrature on the truncated density.

    # Pre-cache Gauss-Legendre nodes (64 points is comfortably accurate for the
    # smooth P3 densities and bounded support we encounter here).
    _GL_N = 64
    _GL_X, _GL_W = np.polynomial.legendre.leggauss(_GL_N)

    def conditional_moments(a: float, b: float,
                            mu: float, sigma: float, gamma: float,
                            kmax: int = 3) -> np.ndarray:
        """Return E[Y^k | a <= Y <= b] for k = 1..kmax under P3(mu, sigma, gamma).

        NOTE (v4.9.2 d1): the analysis pipeline calls `conditional_moments_batch`
        exclusively; this scalar helper is retained for direct-API use, unit
        tests, and readability of the vectorised implementation below. No
        production code path in this script invokes it.

        Numerical Gauss-Legendre quadrature on the interval [a, b], with
        rescaling. Robust to b -> infinity by mapping to the LP-III support.

        v2 fix: the integration interval is clipped to the LP-III support
        [tau, +inf) for gamma > 0 or (-inf, tau] for gamma < 0. Without this
        clip, heavily left-censored records (e.g. MGB-flagged peaks encoded
        as [0, T_c] with a ~ -13.8, b ~ ln T_c) wasted ~70 % of the 64 GL
        nodes on the dead zone below tau, where p3_pdf is identically zero.

        v4.3 fix (F1): the degenerate / underflow fallbacks now use the
        support edge tau when the support clipping has STRICTLY INVERTED
        [a, b] (a > b after clipping), mirroring conditional_moments_batch
        (lines 692-711 in the batched routine). The midpoint of the clipped
        interval can lie outside the LP-III support and bias the next EMA
        iteration. True point records (a == b on input) still use the input
        value, as before.
        """
        # Cache tau for the degenerate / underflow fallbacks (None when we're
        # in the Normal limit or sigma <= 0, in which case the midpoint is the
        # right fallback anyway -- there is no finite support edge to use).
        _tau = None
        if not np.isfinite(b):
            # Use the 1 - 1e-12 quantile as a numerical upper limit.
            b = p3_quantile(mu, sigma, gamma, p_excd=1e-12)

        # Clip [a, b] to the LP-III support before placing GL nodes.
        if sigma > 0 and abs(gamma) >= 1e-8:
            _tau = mu - 2.0 * sigma / float(np.clip(gamma, -GAMMA_CLIP, GAMMA_CLIP))
            if gamma > 0:
                # Support is [tau, +inf); raise the lower bound.
                a = max(a, _tau)
            else:
                # Support is (-inf, tau]; lower the upper bound.
                b = min(b, _tau)

        if a >= b:
            # Degenerate interval -> point fallback. v4.3 F1: when the support
            # clipping STRICTLY inverted [a, b] (a > b), use the support edge
            # tau, which is inside the LP-III support by construction. For a
            # true point (a == b on entry) the midpoint equals the input value
            # and is fine. Falls back to the midpoint when there is no finite
            # support edge (sigma <= 0 or |gamma| < 1e-8 -> Normal limit).
            ymid = (_tau if (_tau is not None and a > b) else 0.5 * (a + b))
            return np.array([ymid ** k for k in range(1, kmax + 1)])

        # Affine map [-1, 1] -> [a, b].
        half = 0.5 * (b - a)
        mid  = 0.5 * (b + a)
        y    = mid + half * _GL_X
        w    = half * _GL_W
        f    = p3_pdf(y, mu, sigma, gamma)
        Z    = np.sum(w * f)
        if Z <= 0:
            # Numerical underflow: same fallback policy as the degenerate-
            # interval branch above (tau on inversion, midpoint otherwise).
            ymid = (_tau if (_tau is not None and a > b) else 0.5 * (a + b))
            return np.array([ymid ** k for k in range(1, kmax + 1)])
        moms = np.empty(kmax)
        wf = w * f
        yk = np.ones_like(y)
        for k in range(1, kmax + 1):
            yk = yk * y
            moms[k - 1] = np.sum(wf * yk) / Z
        return moms


    def conditional_moments_batch(a_arr: np.ndarray, b_arr: np.ndarray,
                                  mu: float, sigma: float, gamma: float,
                                  kmax: int = 3) -> np.ndarray:
        """Vectorised conditional moments for N records (v4).

        Returns array of shape (N, kmax) where row i is
        E[Y^k | a_arr[i] <= Y <= b_arr[i]] for k = 1..kmax under
        P3(mu, sigma, gamma).

        This replaces the per-record Python loop in ema_fit with a single
        vectorised quadrature evaluation. The dominant cost was the per-call
        scipy/quadrature dispatch; batching amortises that across all
        non-point records in one EMA iteration. Numerically identical to
        looping conditional_moments() per record.
        """
        a_arr = np.asarray(a_arr, dtype=float).copy()
        b_arr = np.asarray(b_arr, dtype=float).copy()
        N = len(a_arr)
        if N == 0:
            return np.zeros((0, kmax))

        # Replace any +inf upper bounds with the LP-III tail quantile.
        inf_mask = ~np.isfinite(b_arr)
        if inf_mask.any():
            b_inf = p3_quantile(mu, sigma, gamma, p_excd=1e-12)
            b_arr[inf_mask] = b_inf

        # Clip [a, b] to the LP-III support before placing GL nodes (same
        # tau / orientation for every record since mu, sigma, gamma are
        # global).
        if sigma > 0 and abs(gamma) >= 1e-8:
            g_clip = float(np.clip(gamma, -GAMMA_CLIP, GAMMA_CLIP))
            tau = mu - 2.0 * sigma / g_clip
            if gamma > 0:
                a_arr = np.maximum(a_arr, tau)
            else:
                b_arr = np.minimum(b_arr, tau)

        half = 0.5 * (b_arr - a_arr)              # (N,)
        mid  = 0.5 * (b_arr + a_arr)              # (N,)
        degen_mask = (half <= 0)

        # GL grid: (N, n_nodes).
        y_grid = mid[:, None] + half[:, None] * _GL_X[None, :]
        w_grid = half[:, None] * _GL_W[None, :]

        # Evaluate p3_pdf on the flat grid in one shot.
        f_flat = p3_pdf(y_grid.ravel(), mu, sigma, gamma)
        f_grid = f_flat.reshape(N, -1)

        wf = w_grid * f_grid                      # (N, n_nodes)
        Z  = wf.sum(axis=1)                       # (N,)

        moms = np.empty((N, kmax))
        yk = np.ones_like(y_grid)
        safe_Z = np.where(Z > 0, Z, 1.0)
        for k in range(1, kmax + 1):
            yk = yk * y_grid
            moms[:, k - 1] = (wf * yk).sum(axis=1) / safe_Z

        # Fall back to midpoint for degenerate / underflowing rows.
        bad = (Z <= 0) | degen_mask
        if bad.any():
            # v4.1: for rows where the LP-III support clipping inverted [a, b]
            # (current-iteration parameters give zero probability to the
            # record's interval), the midpoint of the clipped interval can lie
            # OUTSIDE the LP-III support and biases the next EMA iteration. Use
            # the support edge (tau) when available, which is the limiting
            # conditional moment as the parameters approach a viable region;
            # this gives the iteration a stable foothold and lets it recover.
            # Falls back to the midpoint when sigma <= 0 or |gamma| < 1e-8.
            ymid = 0.5 * (a_arr + b_arr)
            if sigma > 0 and abs(gamma) >= 1e-8:
                g_clip = float(np.clip(gamma, -GAMMA_CLIP, GAMMA_CLIP))
                tau = mu - 2.0 * sigma / g_clip
                # Out-of-support rows: half < 0 after clipping means a > b, i.e.
                # the record interval does not intersect [tau, +inf) (gamma > 0)
                # or (-inf, tau] (gamma < 0). Use tau as the fallback "expected"
                # value -- conservative and inside the support by construction.
                inverted = (half < 0)
                ymid = np.where(inverted, tau, ymid)
            ymid_bad = ymid[bad]
            yk_bad = np.ones_like(ymid_bad)
            for k in range(1, kmax + 1):
                yk_bad = yk_bad * ymid_bad
                moms[bad, k - 1] = yk_bad
        return moms


    # -----------------------------------------------------------------------------
    # 3b. Iteration-invariant quadrature fast path (v4.14.0 T3)
    # -----------------------------------------------------------------------------
    #
    # Under the frozen-skew NORMAL limit (|fix_gamma| < 1e-8) the
    # support-clipping branch of conditional_moments_batch is unreachable (its
    # guard requires |gamma| >= 1e-8, and ema_fit holds gamma at fix_gamma on
    # every iteration), and when every encoded bound is finite there is no
    # +inf upper bound to re-map through the parameter-dependent tail
    # quantile. The integration bounds, the Gauss-Legendre node and weight
    # grids, and the degenerate-row mask are then IDENTICAL at every EMA
    # iteration; only the density values change with (mu, sigma). ema_fit
    # prepares these invariants once per fit and re-evaluates only the
    # density and the moment reductions per iteration. The prepared path
    # replicates the post-grid operation sequence of conditional_moments_batch
    # verbatim on the same float arrays (same p3_pdf dispatch, same cumulative
    # power products, same reductions, same fallback), so its outputs are
    # byte-identical to the general routine on every input it accepts. All
    # other regimes -- free skew, nonzero fixed skew, any non-finite bound --
    # fall through to the unmodified conditional_moments_batch.

    def _prepare_invariant_gl_grid(a_arr: np.ndarray, b_arr: np.ndarray) -> tuple:
        """v4.14.0 T3: precompute the iteration-invariant pieces of
        conditional_moments_batch for the frozen-skew normal limit with finite
        bounds. Returns (y_grid, w_grid, degen_mask, ymid); see the section
        comment above for the validity conditions, which the CALLER must
        guarantee (ema_fit checks |fix_gamma| < 1e-8 and bound finiteness)."""
        a_arr = np.asarray(a_arr, dtype=float).copy()
        b_arr = np.asarray(b_arr, dtype=float).copy()
        half = 0.5 * (b_arr - a_arr)              # (N,)
        mid  = 0.5 * (b_arr + a_arr)              # (N,)
        degen_mask = (half <= 0)
        y_grid = mid[:, None] + half[:, None] * _GL_X[None, :]
        w_grid = half[:, None] * _GL_W[None, :]
        # Fallback midpoints (the |gamma| < 1e-8 regime never reaches the
        # support-inversion branch, so the plain midpoint is the only
        # fallback value, exactly as in conditional_moments_batch).
        ymid = 0.5 * (a_arr + b_arr)
        return y_grid, w_grid, degen_mask, ymid


    def _conditional_moments_prepared(prep: tuple,
                                      mu: float, sigma: float, gamma: float,
                                      kmax: int = 3) -> np.ndarray:
        """v4.14.0 T3: conditional moments on a precomputed invariant grid.
        Operation-for-operation identical to the post-grid portion of
        conditional_moments_batch (density evaluation, cumulative power
        products, weighted reductions, degenerate/underflow fallback)."""
        y_grid, w_grid, degen_mask, ymid = prep
        N = y_grid.shape[0]
        f_flat = p3_pdf(y_grid.ravel(), mu, sigma, gamma)
        f_grid = f_flat.reshape(N, -1)

        wf = w_grid * f_grid                      # (N, n_nodes)
        Z  = wf.sum(axis=1)                       # (N,)

        moms = np.empty((N, kmax))
        yk = np.ones_like(y_grid)
        safe_Z = np.where(Z > 0, Z, 1.0)
        for k in range(1, kmax + 1):
            yk = yk * y_grid
            moms[:, k - 1] = (wf * yk).sum(axis=1) / safe_Z

        bad = (Z <= 0) | degen_mask
        if bad.any():
            ymid_bad = ymid[bad]
            yk_bad = np.ones_like(ymid_bad)
            for k in range(1, kmax + 1):
                yk_bad = yk_bad * ymid_bad
                moms[bad, k - 1] = yk_bad
        return moms


    # -----------------------------------------------------------------------------
    # 4. EMA fit (one pass at given censoring threshold)
    # -----------------------------------------------------------------------------

    @dataclass
    class EncodedSample:
        """Encoded EMA input: each record is either a point or an interval."""
        # Each row: (ln_a, ln_b, is_point)
        # Point: ln_a == ln_b. Interval: ln_a < ln_b.
        # Censored-below by threshold T_c: ln_a = -inf (numerically very small), ln_b = ln(T_c).
        ln_a: np.ndarray
        ln_b: np.ndarray
        is_point: np.ndarray  # bool

        def n(self) -> int:
            return len(self.ln_a)


    def encode_sample(systematic_q: np.ndarray,
                      interval_low_q: np.ndarray,
                      interval_high_q: np.ndarray,
                      censor_threshold_q: Optional[float] = None,
                      nonexceed_upper_q: Optional[np.ndarray] = None,
                      extra_point_q: Optional[np.ndarray] = None,
                      ) -> EncodedSample:
        """Build the encoded EMA input.

        - systematic_q: n_s observed point peaks (m^3/s).
        - interval_low_q, interval_high_q: n_i lower and upper bounds (m^3/s).
        - censor_threshold_q: MGB low-outlier threshold (m^3/s). Records (point
          or interval) whose entire support lies at or below this value are
          re-encoded as left-censored intervals [0, T_c] following Cohn et al.
          (2013). For interval records straddling T_c, the original encoding
          is retained (Section 3.2.3).
        - nonexceed_upper_q (v4.11.0 N1): n_c upper bounds (m^3/s) of
          left-censored NON-EXCEEDANCE records [0, U_j] -- years whose peak is
          known (perception window) or assumed (gauged year without a record,
          bounded by the analyst's censoring threshold of stage 1) not to have
          exceeded U_j. Each is encoded as
          [LN_LEFT_CENSOR_FLOOR, ln(U_j)] with is_point = False, i.e. the same
          left-censored encoding the MGB re-encoding path already uses. MGB
          interaction follows the existing below-threshold rule: if
          ln(U_j) <= ln(T_c) the record's entire support lies below the MGB
          threshold and it is re-encoded as [0, T_c] (Cohn et al., 2013);
          otherwise the record keeps its own upper bound. This reinstates, at
          record level, the left-censored support removed in v4.9 (the v4.9
          per-period perception_thresholds_q machinery is NOT restored; the
          input file carries the censoring per row instead).
        - extra_point_q (v4.11.0 N3): additional EXACT point peaks appended to
          the encoded sample but deliberately kept OUT of the MGB systematic
          pool by the caller (mgb_threshold operates on systematic_q only).
          Used by the bootstrap / GOF replicate generators for simulated
          non-exceedance years whose drawn peak EXCEEDED the censoring bound
          and would therefore have been observed as a historical point record.
          The below-threshold re-encoding rule is applied to these points the
          same way as to systematic points (the script treats every record
          whose support lies below T_c alike).
        """
        ln_a_list = []
        ln_b_list = []
        is_pt_list = []

        # v4.11.0 N1: the local LN_NEG_INF constant (log(1e-6), v4.7 d6) is now
        # the module-level LN_LEFT_CENSOR_FLOOR -- same value, no numerical
        # change -- so the figures and conditional-mean computations can share it.
        LN_NEG_INF = LN_LEFT_CENSOR_FLOOR

        # Convert MGB threshold to log space (None => no censoring).
        ln_tc = math.log(censor_threshold_q) if (censor_threshold_q is not None
                                                 and censor_threshold_q > 0) else None

        # Systematic point peaks.
        for q in systematic_q:
            # REVIEW-FIX [MAJOR] C1: reject non-finite peaks in addition to the
            # sign-only guard. `q = NaN` slipped past `q <= 0` (NaN comparisons
            # return False), then `math.log(NaN) = NaN` propagated into the
            # encoded sample and downstream conditional-moments quadrature,
            # producing NaN parameters with `converged = False`. The defensive
            # counter in `mgb_ema_joint` (the n_int_eff block) and
            # `_filter_replication_inputs` already required `np.isfinite & > 0`;
            # this aligns `encode_sample` with the same predicate. On the
            # documented Toro pipeline `load_ffa_input` rejects bad rows up
            # front, so this is a no-op there; on direct-API use with malformed
            # input it converts silent NaN propagation into a skipped row.
            if not (np.isfinite(q) and q > 0):
                continue
            ly = math.log(q)
            if ln_tc is not None and ly <= ln_tc:
                # Below threshold -> left-censored interval [0, T_c].
                ln_a_list.append(LN_NEG_INF)
                ln_b_list.append(ln_tc)
                is_pt_list.append(False)
            else:
                ln_a_list.append(ly)
                ln_b_list.append(ly)
                is_pt_list.append(True)

        # Historical intervals.
        for lo, hi in zip(interval_low_q, interval_high_q):
            # REVIEW-FIX [MAJOR] C1: reject non-finite bounds in addition to the
            # sign / order guards. `lo = NaN` slipped past `lo <= 0` and
            # `hi = +inf` past `hi <= 0` (NaN/inf `<=` comparisons return False
            # in the unwanted direction), then `math.log(NaN) = NaN` /
            # `math.log(inf) = inf` propagated into the encoded sample. The
            # defensive counter in `mgb_ema_joint` (the n_int_eff block) and
            # `_filter_replication_inputs` already required
            # `np.isfinite & > 0 & hi >= lo`; this aligns `encode_sample` with
            # the same predicate. On the Toro pipeline this is a no-op
            # (load_ffa_input rejects bad rows up front).
            if not (np.isfinite(lo) and np.isfinite(hi)
                    and lo > 0 and hi > 0 and hi >= lo):
                continue
            lna = math.log(lo)
            lnb = math.log(hi)
            if ln_tc is not None and lnb <= ln_tc:
                # Entire support below threshold -> left-censor.
                ln_a_list.append(LN_NEG_INF)
                ln_b_list.append(ln_tc)
                is_pt_list.append(False)
            else:
                # Above (or straddling) threshold -> keep original encoding.
                # If interval straddles, Bulletin 17C keeps the original; we
                # do not truncate (Section 3.2.3).
                ln_a_list.append(lna)
                ln_b_list.append(lnb)
                is_pt_list.append(False)

        # v4.11.0 N1: non-exceedance records [0, U_j] (left-censored). Same
        # row-wise C1 predicate as elsewhere; the below-threshold rule mirrors
        # the interval branch above (support entirely below T_c -> [0, T_c]).
        if nonexceed_upper_q is not None:
            for u in nonexceed_upper_q:
                if not (np.isfinite(u) and u > 0):
                    continue
                lnu = math.log(u)
                ln_a_list.append(LN_NEG_INF)
                ln_b_list.append(ln_tc if (ln_tc is not None and lnu <= ln_tc)
                                 else lnu)
                is_pt_list.append(False)

        # v4.11.0 N3: extra exact points (replicate-generator channel; see
        # docstring). Same predicate and below-threshold re-encoding as the
        # systematic loop, but the caller keeps these OUT of mgb_threshold.
        if extra_point_q is not None:
            for q in extra_point_q:
                if not (np.isfinite(q) and q > 0):
                    continue
                ly = math.log(q)
                if ln_tc is not None and ly <= ln_tc:
                    ln_a_list.append(LN_NEG_INF)
                    ln_b_list.append(ln_tc)
                    is_pt_list.append(False)
                else:
                    ln_a_list.append(ly)
                    ln_b_list.append(ly)
                    is_pt_list.append(True)

        return EncodedSample(
            ln_a=np.asarray(ln_a_list, dtype=float),
            ln_b=np.asarray(ln_b_list, dtype=float),
            is_point=np.asarray(is_pt_list, dtype=bool),
        )


    def ema_fit(sample: EncodedSample,
                mu0: float, sigma0: float, gamma0: float,
                max_iter: int = EMA_MAX_INNER_ITER,
                tol_mu: float = EMA_TOL_MEAN,
                tol_sigma: float = EMA_TOL_SIGMA,
                tol_gamma: float = EMA_TOL_GAMMA,
                fix_gamma: Optional[float] = None,
                verbose: bool = False) -> tuple[float, float, float, int, bool]:
        """Fit LP-III parameters by EMA iteration on the encoded sample.

        Iteration:
          1. With current (mu, sigma, gamma), compute the per-record expected
             first three moments of Y = ln Q.
          2. Aggregate to sample mean, variance and skew across all n records.
          3. Update (mu, sigma, gamma) by method-of-moments matching.
          4. Iterate to convergence.

        v4.12.0 S1: when `fix_gamma` is supplied the log-space skew is HELD
        FIXED at that value throughout the iteration (gamma0 is ignored): the
        third-moment update and its _clip_gamma call are bypassed entirely, so
        the EMA matches mu and sigma only and the convergence test reduces to
        the mu/sigma tolerances (d_gamma == 0 identically). fix_gamma=0.0
        gives the two-parameter lognormal (the Pearson III degenerates to the
        normal in log space; all P3 primitives have the |gamma| < 1e-8 normal
        branch). Interval and left-censored records still contribute through
        their conditional moments under the current (mu, sigma, fix_gamma).
        With fix_gamma=None (default) the function is bit-identical to
        v4.11.0.

        Returns (mu, sigma, gamma, n_iter, converged).
        """
        n = sample.n()
        if n == 0:
            raise ValueError("EMA: empty encoded sample.")

        # v4: pre-split records by type once per fit.
        pt_mask = sample.is_point
        int_idx = np.where(~pt_mask)[0]
        pt_idx  = np.where(pt_mask)[0]
        ln_a_pt = sample.ln_a[pt_idx]
        ln_a_int = sample.ln_a[int_idx]
        ln_b_int = sample.ln_b[int_idx]

        mu, sigma = float(mu0), float(sigma0)
        # v4.12.0 S1: frozen skew takes precedence over gamma0.
        gamma = float(fix_gamma) if fix_gamma is not None else float(gamma0)
        converged = False
        # v4.14.0 T2: with a frozen skew the third moment never influences
        # (mu, sigma), the convergence test, or any output (the skew update
        # that consumed it is bypassed; see the fix_gamma branch below), so
        # the m3 buffer and the kmax = 3 quadrature request are dead weight.
        # Frozen-skew fits run the quadrature at kmax = 2 and never allocate
        # m3/S3; the free-skew path is unchanged (kmax = 3).
        _kmax = 3 if fix_gamma is None else 2
        m1 = np.empty(n)
        m2 = np.empty(n)
        # Point records have fixed contributions across iterations.
        m1[pt_idx] = ln_a_pt
        m2[pt_idx] = ln_a_pt * ln_a_pt
        if fix_gamma is None:
            m3 = np.empty(n)
            m3[pt_idx] = ln_a_pt * ln_a_pt * ln_a_pt
        # v4.14.0 T3: in the frozen-skew NORMAL limit with all-finite bounds
        # the GL grid is iteration-invariant; prepare it once (see the
        # section-3b comment block for the exact validity argument).
        _prep = None
        if (int_idx.size > 0 and fix_gamma is not None
                and abs(fix_gamma) < 1e-8
                and np.all(np.isfinite(ln_a_int))
                and np.all(np.isfinite(ln_b_int))):
            _prep = _prepare_invariant_gl_grid(ln_a_int, ln_b_int)
        for it in range(1, max_iter + 1):
            # Interval / censored records: batched quadrature in one call.
            if int_idx.size > 0:
                if _prep is not None:
                    moms = _conditional_moments_prepared(
                        _prep, mu, sigma, gamma, kmax=_kmax,
                    )
                else:
                    moms = conditional_moments_batch(
                        ln_a_int, ln_b_int, mu, sigma, gamma, kmax=_kmax,
                    )
                m1[int_idx] = moms[:, 0]
                m2[int_idx] = moms[:, 1]
                if fix_gamma is None:
                    m3[int_idx] = moms[:, 2]

            # Aggregate with the variance factor n/(n-1) and the Fisher-Pearson
            # skew factor n^2/((n-1)(n-2)), n = all encoded records (v1 divided
            # by n). v4.15.0 D6: this is the script's own form of the bias
            # correction. Bulletin 17C defines its factors c2 and c3 in
            # appendix 7 (eqs. 7-4 and 7-5) from the systematic record length
            # and the number of historical floods, not from n; the audit ledger
            # of v4.15.0 gives the size of the difference for the worked
            # example. (The earlier pointer here, "B17C Sec. 6.1", named a
            # section that the Bulletin does not have.)
            S0 = float(n)
            S1 = float(np.sum(m1))
            S2 = float(np.sum(m2))
            M  = S1 / S0                              # sample mean (unbiased)
            if S0 < 2.0:
                # Degenerate; cannot form unbiased variance.
                if verbose:
                    print(f"  EMA iter {it}: n < 2; stopping.")
                break
            var = (S2 - M * S1) / (S0 - 1.0)          # unbiased variance
            if var <= 0:
                # Numerical pathology; bail.
                if verbose:
                    print(f"  EMA iter {it}: non-positive variance ({var:.3e}); stopping.")
                break
            sd = math.sqrt(var)

            if fix_gamma is None:
                # Third central moment: m3 = E[(Y-M)^3] estimated by the
                # bias-uncorrected (1/N)*sum form, then Fisher-Pearson corrected.
                # v4.14.0 T2: S3 is aggregated only on this free-skew path
                # (it was previously summed unconditionally and discarded
                # under a frozen skew).
                S3 = float(np.sum(m3))
                m3c_biased = (S3 - 3.0 * M * S2 + 2.0 * S0 * M ** 3) / S0
                if S0 >= 3.0:
                    fp = (S0 * S0) / ((S0 - 1.0) * (S0 - 2.0))   # F-P factor
                else:
                    fp = 1.0
                # Skewness = fp * m3_biased / s^3, where s is the unbiased SD.
                g_new = fp * m3c_biased / (sd ** 3)
                g_new = _clip_gamma(g_new)
            else:
                # v4.12.0 S1: skew frozen -- no skew estimation, no clip event.
                g_new = gamma

            # Aggregate central first moment (mu) is just M.
            E1 = M

            # Convergence check.
            d_mu     = abs(E1 - mu) / max(abs(mu), 1e-9)
            d_sigma  = abs(sd - sigma) / max(abs(sigma), 1e-9)
            d_gamma  = abs(g_new - gamma)

            mu, sigma, gamma = E1, sd, g_new
            if verbose:
                print(f"  EMA iter {it:3d}: mu={mu:.5f}, sigma={sigma:.5f}, "
                      f"gamma={gamma:+.4f}, d_mu={d_mu:.2e}, d_sigma={d_sigma:.2e}, "
                      f"d_gamma={d_gamma:.2e}")
            if d_mu < tol_mu and d_sigma < tol_sigma and d_gamma < tol_gamma:
                converged = True
                return mu, sigma, gamma, it, converged

        # v4.3 fix (F2): report the actual iteration on which the loop ended.
        # On a clean loop exhaustion, `it == max_iter` so this matches the
        # previous return value. On an early break (S0 < 2 or var <= 0 above),
        # `it` is the iteration of the break -- previously this path returned
        # `max_iter`, masking early-break diagnostics as a cap-exhausted
        # non-convergence in the reported n_inner_iter.
        return mu, sigma, gamma, it, converged


    # -----------------------------------------------------------------------------
    # 5. Multiple Grubbs-Beck (MGB) low-outlier screen
    # -----------------------------------------------------------------------------
    #
    # v2: implements the true Cohn et al. (2013) MGB critical values eta_k(N, alpha).
    # Under H_0 (all y_i iid from a common location-scale family), the test
    # statistic
    #     omega_k = ( mean(y_{k+1..N}) - y_{(k)} ) / sd(y_{k+1..N})
    # is location-scale invariant, so its null distribution can be simulated
    # from N(0,1). The critical value eta_k(N, alpha) is the (1 - alpha)
    # quantile of omega_k under that null. We tabulate the full vector
    # {eta_k : k = 1, ..., N//2} by Monte Carlo on first request and cache.
    #
    # v1 used the standard one-sided Grubbs critical value, which is the
    # correct value only for k = 1 and is systematically too conservative
    # for k > 1. (v4.15.0 D10: the comparison made here with Bulletin 17C and
    # PeakFQ was dropped; the script's sweep is not the Bulletin's, see MGB_ALPHA.)

    # Cache: (N, alpha, M) -> eta_k vector of length N//2
    _MGB_ETA_CACHE: dict = {}

    # Default number of MC replicates used to estimate eta_k. 20 000 gives
    # the (1 - alpha) quantile to ~0.5% accuracy for alpha = 0.05, which is
    # adequate; raise M_eta for tighter critical values at small extra cost
    # (the cache means the cost is paid once per (N, alpha)).
    DEFAULT_M_ETA = 20_000


    def _mgb_eta_vector(N: int, alpha: float = MGB_ALPHA,
                        M: int = DEFAULT_M_ETA,
                        seed: int = 0xC04A2013) -> np.ndarray:
        """Cohn et al. (2013) MGB critical values eta_k for k = 1, ..., N//2.

        Simulated under the location-scale invariant null (N(0,1) is a
        convenient reference distribution). Returns a vector of length
        N//2; element k-1 is eta_k(N, alpha).
        """
        key = (int(N), float(alpha), int(M))
        if key in _MGB_ETA_CACHE:
            return _MGB_ETA_CACHE[key]
        kmax = N // 2
        if kmax < 1:
            eta = np.array([], dtype=float)
            _MGB_ETA_CACHE[key] = eta
            return eta
        rng = np.random.default_rng(seed ^ (N * 7919 + int(alpha * 1e9)))
        # Sample M samples of size N from N(0,1), sort each ascending.
        Y = rng.standard_normal(size=(M, N))
        Y.sort(axis=1)
        omega = np.empty((M, kmax), dtype=float)
        for k in range(1, kmax + 1):
            upper = Y[:, k:]                          # M x (N-k)
            m_up = upper.mean(axis=1)
            s_up = upper.std(axis=1, ddof=1)
            with np.errstate(divide="ignore", invalid="ignore"):
                w = (m_up - Y[:, k - 1]) / s_up
            w[~np.isfinite(w)] = -np.inf
            omega[:, k - 1] = w
        # eta_k = (1 - alpha) quantile of omega_k under H_0.
        eta = np.quantile(omega, 1.0 - alpha, axis=0)
        _MGB_ETA_CACHE[key] = eta
        return eta


    # v4.14.0 T1: single-entry memo for mgb_threshold. The function is a pure
    # deterministic map of (systematic_q, alpha): the eta_k(N, alpha) critical
    # values come from the fixed-seed, cached Monte Carlo in _mgb_eta_vector,
    # and no other state enters the sweep. mgb_ema_joint nevertheless calls it
    # TWICE per fit with the same array (initial threshold + the outer
    # safety-net re-check, which by construction returns new_tc == tc -- see
    # the v4 comment in mgb_ema_joint). One memo slot keyed on (array bytes,
    # alpha) collapses the duplicate evaluation -- and the bootstrap base fit
    # and sensitivity refits on the unchanged observed record -- to a lookup.
    # Byte-identical by purity; per-process state (each multiprocessing worker
    # keeps its own slot, exactly as with _MGB_ETA_CACHE).
    _MGB_THRESH_MEMO: tuple | None = None   # ((q_bytes, alpha), threshold)


    def mgb_threshold(systematic_q: np.ndarray, alpha: float = MGB_ALPHA) -> float:
        """Multiple Grubbs-Beck low-outlier threshold (log space, then back-transform).

        Operates on the log-transformed systematic peaks. Sequential procedure:
          - Sort y = ln(Q) ascending.
          - For k = floor(n/2), floor(n/2)-1, ..., 1:
              - omega_k = (mean(y_{k+1..n}) - y_k) / sd(y_{k+1..n}).
              - If omega_k > eta_k(n, alpha), flag y_1..y_k as low outliers
                and return y_k as the threshold (descending sweep, first
                rejection = largest k that rejects = step-down).
          - If no k is flagged, return 0 (no censoring).

        eta_k comes from _mgb_eta_vector (Cohn et al., 2013), cached.

        v4.14.0 T1: results are memoised in a single slot keyed on the raw
        input bytes and alpha (see the comment block above); repeated calls
        on the same array -- the dominant pattern in mgb_ema_joint and the
        replicate loops -- return the stored value without re-sweeping.
        """
        global _MGB_THRESH_MEMO
        q = np.asarray(systematic_q, dtype=float)
        _memo_key = (q.tobytes(), float(alpha))
        if _MGB_THRESH_MEMO is not None and _MGB_THRESH_MEMO[0] == _memo_key:
            return _MGB_THRESH_MEMO[1]
        # v4.9.1 C1: centralised predicate. See `_c1_keep_mask` and its
        # comment block. Bare `q > 0` previously let +inf through, producing
        # log(inf) = inf, a NaN std, and a spurious RuntimeWarning here.
        q = q[_c1_keep_mask(q)]
        n = len(q)
        if n < 5:
            _MGB_THRESH_MEMO = (_memo_key, 0.0)
            return 0.0
        y = np.log(np.sort(q))
        kmax = n // 2
        eta = _mgb_eta_vector(n, alpha=alpha)
        for k in range(kmax, 0, -1):
            upper = y[k:]
            n_up = len(upper)
            # v3: Cohn et al. (2013) recommend n_up >= 5 for stable variance
            # estimation in the upper subsample. v2 used n_up >= 3.
            if n_up < 5:
                continue
            s_up = float(np.std(upper, ddof=1))
            if s_up <= 0:
                continue
            m_up = float(np.mean(upper))
            omega_k = (m_up - y[k - 1]) / s_up
            if omega_k > eta[k - 1]:
                _thr = float(math.exp(y[k - 1]))      # back-transform: m^3/s
                # v4.15.0 C2: the threshold must not fall below the largest
                # flagged peak. y comes from NumPy's vectorised logarithm,
                # whereas encode_sample decides with math.log(q) <=
                # math.log(T_c). Where the two logarithms differ in the last
                # bit (NumPy 1.26 on AVX-512 processors: 1.2 % of values),
                # exp(y_k) fell just below q_k and the largest flagged peak
                # stayed in the fit as an exact low value, while the run
                # reported it as censored. Nothing changes where
                # exp(y_k) >= q_k.
                _q_k = float(np.sort(q)[k - 1])
                if _thr < _q_k:
                    _thr = _q_k
                _MGB_THRESH_MEMO = (_memo_key, _thr)
                return _thr
        _MGB_THRESH_MEMO = (_memo_key, 0.0)
        return 0.0


    # -----------------------------------------------------------------------------
    # 6. Joint MGB - EMA iteration  (station skew only)
    # -----------------------------------------------------------------------------
    #
    # Although v1 advertised a "joint MGB - EMA iteration", the MGB threshold
    # depends only on the SYSTEMATIC peaks (not on the current EMA parameters),
    # so the outer loop converges in exactly one substantive iteration. The
    # loop is retained below as a defensive safety net (in case a future
    # variant makes MGB parameter-dependent) but in practice exits with
    # rel_tol satisfied at outer = 2.
    #
    # v4.9: the regional skew weighting of Bulletin 17C (Weighted Skew
    # Coefficient Estimator, p. 25) is no longer supported;
    # the helpers _weighted_skew, _mse_station_skew_b17c_n_eff, and
    # _mse_station_skew_b17b have been removed. The fitted gamma reported by
    # mgb_ema_joint is the EMA station-skew estimator on the augmented
    # systematic + interval sample, taken directly without any MSE-weighted
    # combination against a regional value.


    @dataclass
    class FFAResult:
        """Result of a joint MGB-EMA fit on systematic + interval records.

        Fields
        ------
        mu, sigma, gamma : float
            Fitted LP-III parameters in natural-log space (Y = ln Q).
        threshold_q : float
            MGB low-outlier threshold in m^3/s (0.0 if no censoring was
            applied).
        n_censored : int
            Count of systematic peaks at or below threshold_q in log space,
            i.e. records that `encode_sample` re-encoded as left-censored
            [0, T_c].
        n_total : int
            Total number of encoded records the EMA was fit on (n_systematic
            + n_intervals after filtering; equals `encoded_sample.n()`).
        n_systematic, n_intervals : int
            Per-class counts after the same input filtering that
            `encode_sample` applies (drop non-finite / non-positive systematic
            peaks; drop interval rows with non-finite / non-positive / inverted
            bounds).
        n_outer_iter : int
            Joint MGB-EMA outer iterations actually executed (>= 1).
        n_inner_iter : int
            EMA inner iterations executed in the FINAL outer pass (1..
            EMA_MAX_INNER_ITER). `converged == True` implies the inner loop
            hit convergence tolerances; `False` indicates max_iter or an
            early break (S0 < 2 or var <= 0).
        converged : bool
            Whether the FINAL inner EMA iteration met the convergence
            tolerances (EMA_TOL_MEAN, EMA_TOL_SIGMA, EMA_TOL_GAMMA).
        encoded_sample : Optional[EncodedSample]
            The encoded sample the EMA was fit on (carried through for
            figure construction and bootstrap-base derivation). Optional
            because the dataclass default is None; populated by
            `mgb_ema_joint` on a successful return.
        """
        mu: float
        sigma: float
        gamma: float
        threshold_q: float        # MGB threshold in m^3/s (0 if no censoring)
        n_censored: int
        n_total: int
        n_systematic: int
        n_intervals: int
        n_outer_iter: int = 0
        n_inner_iter: int = 0
        converged: bool = False
        # v4.11.0 N1: count of left-censored NON-EXCEEDANCE records [0, U_j]
        # included in the encoded sample (after the same finite/positive
        # filtering encode_sample applies). Distinct from n_censored, which
        # remains the MGB/PILF re-encoding count on the systematic peaks.
        n_nonexceedance: int = 0
        encoded_sample: Optional[EncodedSample] = field(default=None, repr=False)


    def mgb_ema_joint(systematic_q: np.ndarray,
                      interval_low_q: np.ndarray,
                      interval_high_q: np.ndarray,
                      alpha_mgb: float = MGB_ALPHA,
                      max_iter: int = MGB_EMA_MAX_ITER,
                      rel_tol: float = MGB_EMA_THRESH_RELTOL,
                      ema_max_iter: int = EMA_MAX_INNER_ITER,
                      nonexceed_upper_q: Optional[np.ndarray] = None,
                      extra_point_q: Optional[np.ndarray] = None,
                      fix_gamma: Optional[float] = None,
                      verbose: bool = False) -> FFAResult:
        """Joint MGB - EMA fit (Section 3.2.3).

        Procedure:
          - Apply the Cohn et al. (2013) MGB low-outlier screen to the
            SYSTEMATIC peaks. This is parameter-free with respect to the EMA
            fit, so it is computed once; the outer loop below is retained as
            a defensive safety net only.
          - Encode the sample: interval records that lie entirely at or below
            the MGB threshold are re-encoded as [0, T_c] (Cohn et al., 2013).
          - Refit by EMA on the censored series.

        v4.9: per-period documentary perception censoring and the regional
        skew weighting of Bulletin 17C (p. 25) are not supported (censoring is
        carried per record since v4.11.0, see below). The returned gamma is
        the EMA station-skew estimator on the augmented systematic + interval
        sample.

        v4.11.0 N1/N3: two optional record channels are forwarded to
        encode_sample -- `nonexceed_upper_q` (left-censored non-exceedance
        records [0, U_j], e.g. unreconstructible or perception-window years)
        and `extra_point_q` (exact point peaks excluded from the MGB pool;
        replicate-generator channel). MGB initialisation and the threshold
        itself remain functions of the SYSTEMATIC peaks only, matching B17C
        practice (the MGBT screen operates on the gauged record; historical /
        censored records do not enter the screen). With both channels empty
        the function is bit-identical to v4.10.5.

        v4.12.0 S1: `fix_gamma` freezes the log-space skew throughout the EMA
        (0.0 = two-parameter lognormal; see ema_fit). The MGBT screen is
        unaffected (it is parameter-free), so the result is the
        MGBT-screened, fixed-skew fit. The returned FFAResult.gamma equals
        fix_gamma. fix_gamma=None (default) is bit-identical to v4.11.0.
        """
        # Initial moments from systematic peaks only (Section 3.2.3).
        # v4.9.1 C1: centralised predicate. See `_c1_keep_mask` and its
        # comment block. Bare `systematic_q > 0` previously let +inf through;
        # log(inf) leaks into stats.skew and triggers a RuntimeWarning with
        # gamma_init = NaN. The EMA recovers within one iteration (NaN gamma
        # makes p3_pdf return zeros, the conditional-moments fallback uses
        # the interval midpoint, and the next iteration computes finite
        # moments), so the final fit is finite -- but the warning is
        # spurious and the initial parameters were undefined.
        sys_arr = np.asarray(systematic_q, dtype=float)
        y0 = np.log(sys_arr[_c1_keep_mask(sys_arr)])
        mu_init    = float(np.mean(y0))
        sigma_init = float(np.std(y0, ddof=1))
        if fix_gamma is not None:
            # v4.12.0 S1: frozen skew -- skip the sample-skew initialisation
            # (and its potential _clip_gamma event); ema_fit pins gamma anyway.
            gamma_init = float(fix_gamma)
        else:
            gamma_init = float(stats.skew(y0, bias=False))
            gamma_init = _clip_gamma(gamma_init)

        # v4.9.1: removed the previously unused `prev_tc` accumulator. It was
        # assigned to 0.0 here and rotated through `tc, prev_tc = new_tc, tc`
        # below but never read elsewhere in the function. Dead state.
        tc       = mgb_threshold(systematic_q, alpha=alpha_mgb)
        if verbose:
            print(f"  Initial MGB threshold: {tc:.2f} m^3/s")

        mu, sigma, gamma = mu_init, sigma_init, gamma_init
        sample = encode_sample(systematic_q, interval_low_q, interval_high_q,
                               censor_threshold_q=(tc if tc > 0 else None),
                               nonexceed_upper_q=nonexceed_upper_q,
                               extra_point_q=extra_point_q)
        mu, sigma, gamma, inner_iters, conv = ema_fit(
            sample, mu, sigma, gamma, max_iter=ema_max_iter,
            fix_gamma=fix_gamma, verbose=verbose,
        )

        outer_iters = 1
        for outer in range(2, max_iter + 1):
            new_tc = mgb_threshold(systematic_q, alpha=alpha_mgb)
            # v4 short-circuit: MGB depends only on the systematic peaks
            # (parameter-free wrt the EMA fit), so new_tc == tc by construction.
            # The original v2/v3 code burned a full EMA refit here for safety;
            # detect the no-change case and break BEFORE doing that work.
            # The safety net is preserved: if a future variant makes MGB
            # parameter-dependent, the original refit path is restored below.
            if new_tc == tc:
                outer_iters = outer
                break
            rel = abs(new_tc - tc) / max(abs(tc), 1e-9) if tc > 0 else abs(new_tc - tc)
            tc = new_tc
            sample = encode_sample(systematic_q, interval_low_q, interval_high_q,
                                   censor_threshold_q=(tc if tc > 0 else None),
                                   nonexceed_upper_q=nonexceed_upper_q,
                                   extra_point_q=extra_point_q)
            mu, sigma, gamma, inner_iters, conv = ema_fit(
                sample, mu, sigma, gamma, max_iter=ema_max_iter,
                fix_gamma=fix_gamma, verbose=False,
            )
            outer_iters = outer
            if verbose:
                print(f"  MGB-EMA outer iter {outer}: T_c = {tc:.2f}, "
                      f"rel = {rel:.2e}")
            if rel < rel_tol:
                break

        if tc > 0:
            # v4.1 fix: count in log space to match encode_sample's censoring
            # decision (ly = log(q) <= ln_tc = log(tc)). Linear-space comparison
            # `q <= tc = exp(log(q_k))` can return False by 1 ULP when q == q_k
            # exactly (e.g. exp(log(5.0)) = 4.999...), producing an off-by-one
            # in n_cens vs the actual number of records encoded as left-censored.
            # The fit is unaffected (encode_sample drives it); only the reported
            # count and the downstream effective-n values (Stedinger CI) were
            # sensitive to this 1-ULP boundary.
            q_pos = np.asarray(systematic_q, dtype=float)
            q_pos = q_pos[q_pos > 0]
            # v4.15.0 C2: counted with math.log, the function with which
            # encode_sample decides, so that the count is the number of peaks
            # that the fit treated as censored (np.log can differ from
            # math.log in the last bit).
            _ln_tc = math.log(tc)
            n_cens = int(sum(1 for _q in q_pos if math.log(_q) <= _ln_tc))
        else:
            n_cens = 0
        # v4.9.1 C1: centralised predicate. See `_c1_keep_mask` and its
        # comment block. Bare `np.sum(systematic_q > 0)` previously counted
        # +inf entries as valid, leaving n_systematic disagreeing with the
        # encoded-sample size on malformed input.
        n_sys_eff = int(np.sum(_c1_keep_mask(systematic_q)))

        # v4.4 F4: count intervals the same way encode_sample filters them
        # (drop non-finite, non-positive, or inverted bounds; encode_sample's
        # zip(...) implicitly truncates to the common length when the two
        # arrays disagree, so we mirror that here). Without this, malformed
        # input would over-count n_intervals in FFAResult and bias the
        # Stedinger n_eff downstream. Valid inputs are unaffected (the v3
        # parser enforces matching lengths and 0 < lower < upper).
        _lo_arr = np.asarray(interval_low_q, dtype=float)
        _hi_arr = np.asarray(interval_high_q, dtype=float)
        _n_common = min(len(_lo_arr), len(_hi_arr))
        if _n_common > 0:
            _lo_a = _lo_arr[:_n_common]
            _hi_a = _hi_arr[:_n_common]
            n_int_eff = int(np.sum(np.isfinite(_lo_a) & np.isfinite(_hi_a)
                                    & (_lo_a > 0) & (_hi_a > 0)
                                    & (_hi_a >= _lo_a)))
        else:
            n_int_eff = 0

        # v4.11.0 N1: count non-exceedance records the same way encode_sample
        # filters them (finite, positive upper bound). Symmetric with the
        # n_sys_eff / n_int_eff counters above.
        if nonexceed_upper_q is not None:
            _u_arr = np.asarray(nonexceed_upper_q, dtype=float)
            n_nonexc_eff = int(np.sum(np.isfinite(_u_arr) & (_u_arr > 0)))
        else:
            n_nonexc_eff = 0

        return FFAResult(
            mu=mu, sigma=sigma, gamma=gamma,
            threshold_q=tc,
            n_censored=n_cens,
            n_total=sample.n(),
            n_systematic=n_sys_eff,
            n_intervals=n_int_eff,
            n_outer_iter=outer_iters,
            n_inner_iter=inner_iters,
            converged=conv,
            n_nonexceedance=n_nonexc_eff,
            encoded_sample=sample,
        )


    # -----------------------------------------------------------------------------
    # 7. Design quantiles
    # -----------------------------------------------------------------------------


    def fit_lp3_unscreened(systematic_q: np.ndarray,
                           interval_low_q: np.ndarray,
                           interval_high_q: np.ndarray,
                           ema_max_iter: int = EMA_MAX_INNER_ITER,
                           nonexceed_upper_q: Optional[np.ndarray] = None,
                           fix_gamma: Optional[float] = None,
                           ) -> tuple[float, float, float, int, bool]:
        """v4.10.0 P4: EMA LP-III fit with the MGBT low-outlier screen DISABLED
        (no PILF censoring), used only to report the sensitivity of the design
        quantiles to the MGBT decision. Mirrors mgb_ema_joint's initialisation
        and EMA call but encodes the sample with censor_threshold_q=None so no
        systematic peak is left-censored.

        v4.11.0 N1: forwards `nonexceed_upper_q` so the unscreened sensitivity
        refit is performed on the SAME record set as the screened fit when
        non-exceedance records are present (empty channel => bit-identical to
        v4.10.5).

        v4.12.0 S1: forwards `fix_gamma` so that under a fixed-skew adoption
        the MGBT sensitivity compares like with like (screened vs unscreened
        fits of the SAME estimator).

        Returns (mu, sigma, gamma, n_inner_iter, converged).
        """
        sys_arr = np.asarray(systematic_q, dtype=float)
        y0 = np.log(sys_arr[_c1_keep_mask(sys_arr)])
        mu0 = float(np.mean(y0))
        sigma0 = float(np.std(y0, ddof=1))
        if fix_gamma is not None:
            gamma0 = float(fix_gamma)
        else:
            gamma0 = _clip_gamma(float(stats.skew(y0, bias=False)))
        sample = encode_sample(systematic_q, interval_low_q, interval_high_q,
                               censor_threshold_q=None,
                               nonexceed_upper_q=nonexceed_upper_q)
        return ema_fit(sample, mu0, sigma0, gamma0, max_iter=ema_max_iter,
                       fix_gamma=fix_gamma)

    def design_quantile(mu: float, sigma: float, gamma: float, T: float) -> float:
        """Q(T) = exp( mu + K(gamma, p) * sigma ), p = 1/T."""
        p = 1.0 / T
        y_p = p3_quantile(mu, sigma, gamma, p_excd=p)
        return float(math.exp(y_p))


    def design_quantiles(mu: float, sigma: float, gamma: float,
                         Ts: np.ndarray = RETURN_PERIODS) -> np.ndarray:
        """Q(T) at every return period in Ts. v4: vectorised via
        p3_quantile_array (was a Python list comp over p3_quantile)."""
        Ts = np.asarray(Ts, dtype=float)
        p = 1.0 / Ts
        y = p3_quantile_array(mu, sigma, gamma, p)
        return np.exp(y)


    # -----------------------------------------------------------------------------
    # 7b. Stedinger (1983) / B17B App. 9 confidence intervals (v3 cross-check)
    # -----------------------------------------------------------------------------
    #
    # Bulletin 17B Appendix 9 / Stedinger (1983) provides the closed-form
    # (1 - 2*alpha) two-sided confidence interval on the log-space quantile
    # Y_p = mu + K_p * sigma:
    #
    #     K_p^{U,L} = ( K_p +/- sqrt( K_p^2 - a*b ) ) / a
    #       with
    #         a = 1 - z_{1-alpha}^2 / (2 * (n - 1))
    #         b = K_p^2 - z_{1-alpha}^2 / n
    #
    # For mixed data (systematic + interval with PILFs censored) we use
    # n_eff = (n_sys - n_pilf) + n_int as the sample size. This intentionally
    # over-counts information (intervals are less informative than point
    # peaks), so the resulting CI is narrower than one that allowed for the
    # censoring would be. (Bulletin 17C gives its own intervals in appendix 7,
    # Confidence Intervals with EMA; its appendix 9, cited here until v4.14.3,
    # is Weighting of Independent Estimates.) The bootstrap CI in Section 8 is
    # the headline value;
    # Stedinger is reported as a cheap sanity check that does not require
    # Monte Carlo.
    #
    # v4.6 L1: the default alpha is 0.025 so the two-sided coverage is 95 %,
    # matching the bootstrap. v4.5 and earlier used alpha=0.05 (90 % CI),
    # which made the "cross-check" compare two different nominal coverages
    # because the bootstrap was always 95 % (despite the misleading "90 %"
    # labels around it; see v4.6 L1 in the revision history).
    #
    # v4.9: the n_eff +n_perception term is gone (no perception records);
    # the v4.8 d3 caveat about reduced gamma variance under regional skew
    # weighting no longer applies (no regional weighting).

    def stedinger_ci_quantile(mu: float, sigma: float, gamma: float,
                              T: float, n_eff: int,
                              alpha: float = 0.025) -> tuple[float, float, float]:
        """Stedinger (1983) equal-tailed (1 - 2*alpha) two-sided confidence interval on Q(T).

        Returns (Q_lower, Q_central, Q_upper). The coverage of the *two-sided*
        interval [Q_lower, Q_upper] is (1 - 2*alpha) by construction; for
        alpha=0.025 (the v4.6 default) this matches the 95 % bootstrap CI
        reported by the parametric bootstrap. v4.5 and earlier used
        alpha=0.05 (90 % CI); see v4.6 L1 in the revision history.

        Falls back to a symmetric normal approximation when the Stedinger
        discriminant goes negative (small n, large |K_p|).

        v4.9.2 d2: the fallback (`a <= 0 or disc < 0`) is UNREACHABLE at the
        default alpha = 0.025. Because
            disc = K_p^2 (1 - a) + a z^2 / n
        with both summands non-negative whenever a > 0 (and a > 0 for
        n_eff >= 3, which is enforced by the n_eff < 3 short-circuit above),
        the fallback can fire only when alpha is small enough to make a
        negative for n_eff >= 3, e.g. alpha = 0.001 needs n_eff <= 5 to reach
        the fallback. Retained as defensive code for non-default alphas.
        """
        p = 1.0 / T
        y_p = p3_quantile(mu, sigma, gamma, p_excd=p)
        K_p = (y_p - mu) / sigma if sigma > 0 else 0.0
        # v4.1: use scipy.special.ndtri directly (consistent with v4's hot-path
        # convention; one-shot call, perf-neutral).
        z = float(ndtri(1.0 - alpha))
        if n_eff < 3:
            # Cannot form a CI; return central value with zero width.
            Q_c = math.exp(y_p)
            return Q_c, Q_c, Q_c
        a = 1.0 - z * z / (2.0 * (n_eff - 1.0))
        b = K_p * K_p - z * z / float(n_eff)
        disc = K_p * K_p - a * b
        if a <= 0 or disc < 0:
            # Symmetric normal-approximation fallback.
            se_Kp = math.sqrt(K_p * K_p / (2.0 * (n_eff - 1.0)) + 1.0 / n_eff)
            K_U = K_p + z * se_Kp
            K_L = K_p - z * se_Kp
        else:
            s = math.sqrt(disc)
            K_U = (K_p + s) / a
            K_L = (K_p - s) / a
        Q_L = math.exp(mu + K_L * sigma)
        Q_C = math.exp(mu + K_p * sigma)
        Q_U = math.exp(mu + K_U * sigma)
        return Q_L, Q_C, Q_U


    def stedinger_ci_quantiles(mu: float, sigma: float, gamma: float,
                               T_array: np.ndarray, n_eff: int,
                               alpha: float = 0.025) -> np.ndarray:
        """Vector form of stedinger_ci_quantile. Returns array of shape
        (len(T_array), 3) with columns [Q_lower, Q_central, Q_upper]."""
        out = np.empty((len(T_array), 3), dtype=float)
        for i, T in enumerate(T_array):
            out[i, :] = stedinger_ci_quantile(mu, sigma, gamma, T, n_eff, alpha)
        return out


    # -----------------------------------------------------------------------------
    # 8. Parametric bootstrap for 95 % quantile confidence intervals
    # -----------------------------------------------------------------------------

    # v4: shared multiprocessing helpers.
    # Workers pre-load the MGB eta cache at startup (passed in via initargs)
    # so they don't each re-do the 20k-replicate Monte Carlo on first call.

    def _mp_worker_init(eta_cache_items):
        """Pool initializer: seed the worker's _MGB_ETA_CACHE so every worker
        skips the cold-start Monte Carlo for eta_k(N, alpha). v4.9.2 R1: also
        set the `_in_worker` flag so `_clip_gamma` suppresses its per-event
        RuntimeWarning in the worker; main() emits a single summary warning
        at the end of each parallel stage based on the aggregated clip count."""
        global _MGB_ETA_CACHE, _in_worker
        _in_worker = True
        for k, v in eta_cache_items:
            _MGB_ETA_CACHE[k] = v


    def _bootstrap_worker(args):
        """Compute one chunk of bootstrap replicates and return their quantile
        matrix plus failure / recovery / clip counters.

        v4.10.0 C1/P2: the worker now receives a LIST of per-replicate
        np.random.SeedSequence objects (one per replicate it owns) instead of a
        single stream state + a replicate count. A fresh np.random.default_rng
        is built per replicate, so replicate i consumes the SAME entropy
        regardless of how the B replicates are partitioned across workers --
        i.e. the bootstrap output is now a deterministic function of (seed, B)
        ALONE, independent of n_workers. (Through v4.9.2 the per-replicate
        stream depended on n_workers via SeedSequence(seed).spawn(n_workers),
        so finite-B results shifted with the core count; that reproducibility
        wart is now closed.)

        v4.10.0 C1: each replicate is fit at `ema_max_iter`; if its inner EMA
        loop does not converge it is RETRIED ONCE at `ema_max_iter_retry`
        before being counted as non-converged and dropped. `n_recovered`
        counts replicates saved by the retry. This removes the selection bias
        that truncated the v4.9.x resampling distribution.

        args = (seed_seq_list, mu_hat, sigma_hat, gamma_hat,
                n_sys, n_int, n_nonexc, sigma_y_int, nonexc_upper,
                T_array, alpha_mgb, fix_gamma, ema_max_iter, ema_max_iter_retry).

        v4.12.0 S3: `fix_gamma` is forwarded to every replicate refit so the
        bootstrap resamples the SAME estimator as the central fit (frozen-skew
        EMA when set). The draws themselves come from the fitted parameters
        (gamma_hat == fix_gamma in that case); with fix_gamma=None the worker
        is bit-identical to v4.11.0.

        v4.11.0 N3 (non-exceedance resampling rule): each replicate draws
        n_sys + n_int + n_nonexc "true" peaks from the fitted LP-III. The
        last n_nonexc draws are passed through the OBSERVATION PROCESS the
        censoring implies: a drawn peak at or below its record's bound U_j is
        re-censored to the non-exceedance interval [0, U_j] (the year would
        again have been recorded only as a non-exceedance), while a drawn
        peak ABOVE U_j enters the replicate as an exact point record (the
        flood would have been observed / documented) via the
        `extra_point_q` channel of mgb_ema_joint, which keeps it OUT of the
        replicate's MGB systematic pool -- mirroring how historical records
        are excluded from the MGBT screen on the real data. This is the same
        "above-threshold reclassification" the pre-v4.9 perception-period
        bootstrap used, applied per record. It propagates censoring-outcome
        variability into the CI; the structure-conditioned alternative
        (every censored row fixed at [0, U_j]) would understate it. With
        n_nonexc == 0 the draw size, RNG consumption, and refit inputs are
        bit-identical to v4.10.5.
        """
        (seed_seq_list, mu_hat, sigma_hat, gamma_hat,
         n_sys, n_int, n_nonexc, sigma_y_int, nonexc_upper,
         T_array, alpha_mgb, fix_gamma, ema_max_iter, ema_max_iter_retry) = args

        n_rep = len(seed_seq_list)
        n_total = n_sys + n_int + n_nonexc
        nT = len(T_array)
        Q_mat = np.full((n_rep, nT), np.nan)
        n_exc, n_nonconv, n_recovered = 0, 0, 0
        reset_gamma_clip_counter()

        # Precompute invariants.
        if n_int > 0:
            ci_half_width = 1.96 * sigma_y_int

        for b in range(n_rep):
            rng = np.random.default_rng(seed_seq_list[b])
            u = rng.uniform(size=n_total)
            Y_draws = p3_quantile_array(mu_hat, sigma_hat, gamma_hat, 1.0 - u)
            Q_draws = np.exp(Y_draws)

            sys_b   = Q_draws[:n_sys]
            true_int = Q_draws[n_sys:n_sys + n_int]

            if n_int > 0:
                noise = rng.standard_normal(size=n_int) * sigma_y_int
                ln_obs = np.log(true_int) + noise
                int_lo_b = np.exp(ln_obs - ci_half_width)
                int_hi_b = np.exp(ln_obs + ci_half_width)
            else:
                int_lo_b = _EMPTY_ARR
                int_hi_b = _EMPTY_ARR

            # v4.11.0 N3: apply the censoring observation process to the
            # non-exceedance slots (see docstring). No additional RNG is
            # consumed here, so the n_nonexc == 0 path is stream-identical
            # to v4.10.5.
            if n_nonexc > 0:
                true_nonexc = Q_draws[n_sys + n_int:]
                exceed = true_nonexc > nonexc_upper
                extra_pts_b = true_nonexc[exceed]
                nonexc_b = nonexc_upper[~exceed]
            else:
                extra_pts_b = _EMPTY_ARR
                nonexc_b = _EMPTY_ARR

            try:
                result = mgb_ema_joint(
                    systematic_q=sys_b,
                    interval_low_q=int_lo_b,
                    interval_high_q=int_hi_b,
                    alpha_mgb=alpha_mgb,
                    ema_max_iter=ema_max_iter,
                    nonexceed_upper_q=nonexc_b,
                    extra_point_q=extra_pts_b,
                    fix_gamma=fix_gamma,
                    verbose=False,
                )
                if not result.converged and ema_max_iter_retry > ema_max_iter:
                    # v4.10.0 C1: second chance at a larger inner cap before
                    # we give up on this replicate. The draw (sys_b/int_*) is
                    # reused unchanged so the retry is on the SAME resample.
                    result = mgb_ema_joint(
                        systematic_q=sys_b,
                        interval_low_q=int_lo_b,
                        interval_high_q=int_hi_b,
                        alpha_mgb=alpha_mgb,
                        ema_max_iter=ema_max_iter_retry,
                        nonexceed_upper_q=nonexc_b,
                        extra_point_q=extra_pts_b,
                        fix_gamma=fix_gamma,
                        verbose=False,
                    )
                    if result.converged:
                        n_recovered += 1
                if not result.converged:
                    n_nonconv += 1
                    continue
                Q_mat[b, :] = design_quantiles(result.mu, result.sigma,
                                               result.gamma, T_array)
            except Exception:
                n_exc += 1
                continue
        return Q_mat, n_exc, n_nonconv, n_recovered, gamma_clip_count()


    def _gof_worker(args):
        """Compute one chunk of GOF Monte Carlo replicates. Returns
        (AD_null_chunk, KS_null_chunk, n_exc, n_nonconv, n_recovered, clip_count).

        v4.10.0 C1/P2: same per-replicate-seed + retry-before-drop scheme as
        `_bootstrap_worker` (see its docstring). The GOF null is now a
        deterministic function of (seed, M) alone, independent of n_workers,
        and replicates whose inner EMA loop saturates at `ema_max_iter` are
        retried once at `ema_max_iter_retry` before being dropped.

        args = (seed_seq_list, mu, sigma, gamma,
                n_sys, n_int, n_nonexc, sigma_y_int, nonexc_upper,
                alpha_mgb, fix_gamma, ema_max_iter, ema_max_iter_retry).

        v4.12.0 S3: `fix_gamma` is forwarded to every replicate refit (see
        _bootstrap_worker); fix_gamma=None is bit-identical to v4.11.0.

        v4.11.0 N3: non-exceedance slots are resampled with the same
        threshold-respecting observation-process rule as `_bootstrap_worker`
        (drawn peak <= U_j -> non-exceedance [0, U_j]; drawn peak > U_j ->
        exact point via the extra_point_q channel, outside the MGB pool).
        The null AD/KS statistic is still computed on the FIRST n_sys draws
        only: those are the replicate's systematic-year peaks, so the null
        EDF keeps the same size and construction as the observed EDF (v4.6
        m1 invariant). Above-bound reclassified records correspond to
        historical/documentary observations and, like interval records,
        contribute to the refit but never to the EDF. n_nonexc == 0 is
        bit-identical to v4.10.5.
        """
        (seed_seq_list, mu, sigma, gamma,
         n_sys, n_int, n_nonexc, sigma_y_int, nonexc_upper,
         alpha_mgb, fix_gamma, ema_max_iter, ema_max_iter_retry) = args

        n_rep = len(seed_seq_list)
        n_total = n_sys + n_int + n_nonexc
        AD_null = np.full(n_rep, np.nan)
        KS_null = np.full(n_rep, np.nan)
        n_exc, n_nonconv, n_recovered = 0, 0, 0
        reset_gamma_clip_counter()

        if n_int > 0:
            ci_half_width = 1.96 * sigma_y_int

        for m in range(n_rep):
            rng = np.random.default_rng(seed_seq_list[m])
            u = rng.uniform(size=n_total)
            Y_draws = p3_quantile_array(mu, sigma, gamma, 1.0 - u)
            Q_draws = np.exp(Y_draws)

            sys_b   = Q_draws[:n_sys]
            true_int = Q_draws[n_sys:n_sys + n_int]

            if n_int > 0:
                noise = rng.standard_normal(size=n_int) * sigma_y_int
                ln_obs_int = np.log(true_int) + noise
                int_lo_b = np.exp(ln_obs_int - ci_half_width)
                int_hi_b = np.exp(ln_obs_int + ci_half_width)
            else:
                int_lo_b = _EMPTY_ARR
                int_hi_b = _EMPTY_ARR

            # v4.11.0 N3: censoring observation process on the non-exceedance
            # slots; no additional RNG consumed (see _bootstrap_worker).
            if n_nonexc > 0:
                true_nonexc = Q_draws[n_sys + n_int:]
                exceed = true_nonexc > nonexc_upper
                extra_pts_b = true_nonexc[exceed]
                nonexc_b = nonexc_upper[~exceed]
            else:
                extra_pts_b = _EMPTY_ARR
                nonexc_b = _EMPTY_ARR

            try:
                res_m = mgb_ema_joint(
                    systematic_q=sys_b,
                    interval_low_q=int_lo_b,
                    interval_high_q=int_hi_b,
                    alpha_mgb=alpha_mgb,
                    ema_max_iter=ema_max_iter,
                    nonexceed_upper_q=nonexc_b,
                    extra_point_q=extra_pts_b,
                    fix_gamma=fix_gamma,
                    verbose=False,
                )
                if not res_m.converged and ema_max_iter_retry > ema_max_iter:
                    res_m = mgb_ema_joint(
                        systematic_q=sys_b,
                        interval_low_q=int_lo_b,
                        interval_high_q=int_hi_b,
                        alpha_mgb=alpha_mgb,
                        ema_max_iter=ema_max_iter_retry,
                        nonexceed_upper_q=nonexc_b,
                        extra_point_q=extra_pts_b,
                        fix_gamma=fix_gamma,
                        verbose=False,
                    )
                    if res_m.converged:
                        n_recovered += 1
            except Exception:
                n_exc += 1
                continue
            if not res_m.converged:
                n_nonconv += 1
                continue

            # v4.6 m1: the null AD/KS statistic is computed on the n_sys
            # simulated systematic draws so the null EDF has the same size
            # as the observed EDF. v4.11.0 N3: `sys_b` is Q_draws[:n_sys]
            # by construction, so simulated non-exceedance years -- whether
            # re-censored or reclassified above their bound -- never enter
            # the EDF, exactly as interval records do not. The refit (above)
            # uses the full systematic + interval + non-exceedance sample,
            # so parameter uncertainty is unchanged.
            y_m_obs = _gof_edf_systematic_only(sys_b)
            AD_null[m] = anderson_darling_stat(y_m_obs, res_m.mu, res_m.sigma,
                                               res_m.gamma)
            KS_null[m] = ks_stat(y_m_obs, res_m.mu, res_m.sigma, res_m.gamma)
        return AD_null, KS_null, n_exc, n_nonconv, n_recovered, gamma_clip_count()


    # Module-level constant array reused by the workers (avoids per-call
    # allocation when n_int == 0 or n_perc == 0).
    _EMPTY_ARR = np.empty(0, dtype=float)


    def _split_seed_sequence(seed, n_chunks: int) -> list:
        """Split a base seed into n_chunks independent SeedSequence states.

        v4.6 m5: `seed` may be an integer (legacy) OR an np.random.SeedSequence;
        in the latter case the .spawn() is called directly without going through
        a fresh SeedSequence(int(...)) round-trip (which would silently truncate
        a 128-bit SeedSequence state to a uint32).

        v4.10.0 P2: SUPERSEDED and no longer called by the pipeline. The
        bootstrap and GOF dispatch now spawn one SeedSequence PER REPLICATE
        (`_spawn_per_replicate`) and chunk that list across workers, so the
        output is worker-count-invariant. This per-chunk splitter (one stream
        per worker) is retained only for direct-API/back-compat callers; using
        it reintroduces the worker-count dependence and should be avoided.
        """
        ss = seed if isinstance(seed, np.random.SeedSequence) else np.random.SeedSequence(seed)
        return ss.spawn(n_chunks)


    def _as_seedsequence(seed) -> np.random.SeedSequence:
        """Return a SeedSequence for `seed`, accepting either int or SeedSequence.
        Used by the serial-path bootstrap and GOF MC to construct the worker RNG
        without losing entropy. v4.6 m5."""
        return seed if isinstance(seed, np.random.SeedSequence) else np.random.SeedSequence(seed)


    def _spawn_per_replicate(seed, n: int) -> list:
        """v4.10.0 P2: spawn exactly `n` child SeedSequences -- one per
        replicate -- from `seed` (int or SeedSequence). Replicate i is then
        seeded with child i regardless of which worker processes it, so the
        bootstrap / GOF output depends only on (seed, n) and NOT on the worker
        count. Previously the per-replicate stream was derived from
        SeedSequence(seed).spawn(n_workers), which made finite-B/M results a
        function of os.cpu_count() unless --workers was pinned."""
        return _as_seedsequence(seed).spawn(int(n))


    def _chunk_sizes(total: int, n_chunks: int) -> list[int]:
        """Distribute `total` items across `n_chunks` as evenly as possible."""
        base, rem = divmod(total, n_chunks)
        return [base + (1 if i < rem else 0) for i in range(n_chunks)]


    def _filter_replication_inputs(
        systematic_q: np.ndarray,
        interval_low_q: np.ndarray,
        interval_high_q: np.ndarray,
        nonexceed_upper_q: np.ndarray | None = None,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, int, int, int]:
        """v4.8 R1: filter replication-input arrays the same way mgb_ema_joint
        / encode_sample filter their inputs, and return the filtered arrays
        together with the per-record counts the bootstrap and GOF Monte
        Carlo must use to size each replicate.

        Why this exists: v4.2 F1 and v4.4 F4 made the FFAResult.n_intervals
        count robust to malformed input by filtering at the point of
        construction. parametric_bootstrap_quantiles and gof_monte_carlo,
        however, derived n_sys / n_int from raw len() of the input arrays
        and built the per-row sigma_y_int vector from the unfiltered values.
        On valid input (Toro: load_ffa_input rejects bad rows up front)
        these are identical to the filtered counts; on malformed input the
        bootstrap would size each replicate's draw with the unfiltered
        count while mgb_ema_joint internally filtered, producing inconsistent
        sample sizes between the central fit and the replicates. This helper
        closes that gap symmetrically with the FFAResult path.

        The filtering predicates mirror encode_sample and the v4.4 F4 / v4.2
        F1 counters in mgb_ema_joint:
          * systematic: drop rows that are NaN, +inf, or non-positive
            (`np.isfinite & > 0`). v4.9.1 C1 follow-up: prior versions used
            `> 0` alone, which dropped NaN by False propagation but let +inf
            through; the encoded sample's row-wise C1 fix already used the
            full `np.isfinite & > 0` predicate, so this aligns the array
            filter with it.
          * intervals: truncate to the common length min(len(lo), len(hi));
            within the common prefix, drop rows where either bound is
            non-finite or non-positive or hi < lo.
          * non-exceedance (v4.11.0 N1): drop rows whose upper bound is
            non-finite or non-positive (same predicate encode_sample applies).

        v4.9: perception_thresholds_q is no longer accepted; perception-
        period censoring has been removed from the analysis. v4.11.0 N1
        reinstates the left-censored record class at RECORD level via
        `nonexceed_upper_q` (None / empty => bit-identical to v4.10.5).

        Returns
        -------
        sys_q_f, int_lo_f, int_hi_f, nonexc_f : ndarray
            Filtered systematic peaks, matched interval lower/upper bounds,
            and non-exceedance upper bounds.
        n_sys, n_int, n_nonexc : int
            Counts of the corresponding filtered arrays.
        """
        sys_arr = np.asarray(systematic_q, dtype=float)
        # v4.9.1 C1: centralised predicate. See `_c1_keep_mask` and its
        # comment block. Bare `sys_arr > 0` previously let +inf through.
        sys_q_f = sys_arr[_c1_keep_mask(sys_arr)]
        n_sys = int(sys_q_f.size)

        lo_arr = np.asarray(interval_low_q, dtype=float)
        hi_arr = np.asarray(interval_high_q, dtype=float)
        n_common = int(min(lo_arr.size, hi_arr.size))
        if n_common > 0:
            lo_a = lo_arr[:n_common]
            hi_a = hi_arr[:n_common]
            int_keep = (np.isfinite(lo_a) & np.isfinite(hi_a)
                        & (lo_a > 0) & (hi_a > 0) & (hi_a >= lo_a))
            int_lo_f = lo_a[int_keep]
            int_hi_f = hi_a[int_keep]
        else:
            int_lo_f = _EMPTY_ARR
            int_hi_f = _EMPTY_ARR
        n_int = int(int_lo_f.size)

        if nonexceed_upper_q is not None:
            u_arr = np.asarray(nonexceed_upper_q, dtype=float)
            nonexc_f = u_arr[np.isfinite(u_arr) & (u_arr > 0)]
        else:
            nonexc_f = _EMPTY_ARR
        n_nonexc = int(nonexc_f.size)

        return sys_q_f, int_lo_f, int_hi_f, nonexc_f, n_sys, n_int, n_nonexc


    def parametric_bootstrap_quantiles(systematic_q: np.ndarray,
                                       interval_low_q: np.ndarray,
                                       interval_high_q: np.ndarray,
                                       T_array: np.ndarray = RETURN_PERIODS,
                                       B: int = DEFAULT_B_BOOT,
                                       alpha_mgb: float = MGB_ALPHA,
                                       seed=20260522,
                                       n_workers: int = 1,
                                       ema_max_iter: int = EMA_MAX_INNER_ITER,
                                       nonexceed_upper_q: np.ndarray | None = None,
                                       fix_gamma: float | None = None,
                                       verbose: bool = True,
                                       ) -> tuple[np.ndarray, np.ndarray, dict]:
        """Parametric bootstrap for 95 % design-quantile CIs.

        v4.15.0 D10: this interval is the script's own. Bulletin 17C computes
        its confidence intervals by the method of its appendix 7 (after Cohn et
        al., 2001), and the pages read for this release (pp. 23-31, appendices
        5 to 7) describe no bootstrap; until v4.14.3 this docstring called the
        routine the "Full Bulletin 17C / PeakFQ parametric bootstrap".

        v4: parallelised across `n_workers` processes via multiprocessing.Pool.
        v4.10.0 P2: per-replicate RNG state is now derived from
        np.random.SeedSequence(seed).spawn(B) -- ONE child per replicate -- so
        replicate i consumes the same entropy regardless of how replicates are
        partitioned across workers. Numerical and statistical semantics are
        otherwise unchanged from v3 modulo the v4.9 simplifications (no
        perception censoring, no regional skew weighting).

        v4.6 m5: `seed` may be an integer (legacy) OR an np.random.SeedSequence
        instance. main() passes the spawned child SeedSequence directly to
        avoid the 32-bit uint round-trip used in v4.5.

        REPRODUCIBILITY NOTE (v4.10.0 P2): output is now deterministic given
        the PAIR (seed, B) and is INDEPENDENT of n_workers and of the serial-
        vs-parallel path. This closes the v4.6-v4.9 behaviour in which
        SeedSequence(seed).spawn(n_workers) made the per-replicate streams a
        function of the worker count, so finite-B CIs shifted with
        os.cpu_count(). Numbers therefore differ from v4.9.x runs even at the
        same seed -- this is the intended fix, not a regression. Archiving
        n_workers is no longer required for reproduction (it is still recorded
        in the diagnostics CSV for provenance).

        Draws complete bootstrap replicates from the fitted LP-III, preserving
        the systematic + interval censoring structure of the original sample.
        This propagates both sampling variability of the LP-III parameters
        AND measurement uncertainty in the historical-interval reconstructions;
        sampling variability is the dominant source for design return periods
        well beyond the record length (Cohn et al., 2001; England et al., 2019).

        INTERVAL UNCERTAINTY MODEL (v4.6 m3 disclosure): the per-row
        log-space measurement sigma is computed ONCE from the original
        observed intervals as sigma_y_int_i = (log(hi_i) - log(lo_i)) / (2 * 1.96),
        i.e. assuming each observed interval represents a 95 % log-Gaussian
        prediction interval centred on the historian's reported peak. This
        sigma is then held FIXED across all B bootstrap replicates: each
        replicate draws a fresh "true" Y_i from LP-III and a fresh noise
        epsilon_i ~ N(0, sigma_y_int_i), producing log-observed
        ln_obs_i = ln Y_i + epsilon_i and reported bounds
        [exp(ln_obs_i +/- 1.96 * sigma_y_int_i)]. The width of each
        replicate's interval (in log space) therefore equals the original
        observed width per row; only the centre moves. Alternative models
        (resampling the width itself, uniform-on-interval, etc.) are not
        implemented; the current choice is one defensible specification
        among several.

        Returns (quantile_matrix, summary, info) where
          quantile_matrix has shape (B_eff, len(T_array)) of bootstrap quantiles
          (B_eff <= B excludes any failed/non-converged replicates), summary
          has shape (len(T_array), 3) with columns Q0.025, Q0.50, Q0.975
          (i.e. the 95 % bootstrap CI bounds and the median), and info is a
          dict with keys
            B_requested:        the value of B passed in
            B_effective:        len(quantile_matrix), i.e. the count of
                                converged replicates used in the percentiles
            n_exceptions:       replicates that raised inside mgb_ema_joint
            n_nonconverged:     replicates whose EMA inner loop did not converge
                                even after the retry at EMA_MAX_INNER_ITER_RETRY
            n_recovered:        replicates that failed at ema_max_iter but
                                converged on the retry (v4.10.0 C1); these ARE
                                included in B_effective
            gamma_clip_events:  aggregated _clip_gamma trigger count across
                                workers
            n_workers_used:     resolved worker count (may differ from n_workers
                                if B < n_workers requested)

        v4.7 R1: the 3-tuple return replaces the v3-v4.6 2-tuple. External
        callers unpacking (Q, summary) must add ", info" to the unpacking.
        No numerical change; the percentiles in `summary` are computed
        identically to v4.6 from the same B_eff converged replicates.
        """
        # Step 1: fit base parameters on the actual sample.
        if verbose:
            print("  Bootstrap: fitting base LP-III on actual sample ...")
        base = mgb_ema_joint(systematic_q, interval_low_q, interval_high_q,
                            alpha_mgb=alpha_mgb,
                            nonexceed_upper_q=nonexceed_upper_q,
                            fix_gamma=fix_gamma,
                            verbose=False)
        mu_hat, sigma_hat, gamma_hat = base.mu, base.sigma, base.gamma
        if verbose:
            print(f"  Bootstrap base: mu = {mu_hat:.4f}, sigma = {sigma_hat:.4f}, "
                  f"gamma = {gamma_hat:+.4f}")

        # v4.8 R1: derive n_sys / n_int -- and the per-row sigma_y_int
        # vector -- from the SAME filtered counts that mgb_ema_joint /
        # encode_sample apply to their inputs (the v4.2 F1 / v4.4 F4 pattern).
        # Previously these came from raw len() of the input arrays, which on
        # malformed input would size each replicate's draw with the unfiltered
        # count while mgb_ema_joint internally filtered. On valid input (Toro:
        # load_ffa_input already rejects bad rows) this is a no-op.
        # v4.11.0 N3: the filter also returns the non-exceedance bounds.
        (_sys_q_f, _int_lo_f, _int_hi_f, _nonexc_f,
         n_sys, n_int, n_nonexc) = _filter_replication_inputs(
            systematic_q, interval_low_q, interval_high_q, nonexceed_upper_q,
        )

        # v4.6 m3 / v4.11.0 N3 disclosure: the log-Gaussian measurement-sigma
        # model applies to TWO-SIDED interval records only (it is undefined at
        # a zero lower bound). Non-exceedance records carry a KNOWN threshold,
        # not a measured quantity, so their bound is held fixed and the
        # observation process is re-applied per replicate instead (see
        # _bootstrap_worker docstring).
        if n_int > 0:
            sigma_y_int = (np.log(_int_hi_f) - np.log(_int_lo_f)) / (2.0 * 1.96)
        else:
            sigma_y_int = _EMPTY_ARR

        reset_gamma_clip_counter()
        t0 = time.time()

        # v4.9: with perception censoring removed, the only N value reachable
        # by mgb_threshold inside the replicate loop is n_sys. (mgb_threshold
        # short-circuits for N < 5 by returning 0, so values below 5 need no
        # eta vector.)
        # v4.11.0 N3: with non-exceedance records present, above-bound
        # reclassified points enter via extra_point_q and stay OUT of the MGB
        # pool, so mgb_threshold still only ever sees N = n_sys. The single
        # pre-warm therefore remains sufficient.
        if n_sys >= 5:
            _ = _mgb_eta_vector(n_sys, alpha=alpha_mgb)
        eta_items = list(_MGB_ETA_CACHE.items())

        # v4.10.0 P2: spawn one SeedSequence per replicate up front, so the
        # result is independent of how they are chunked across workers.
        rep_seeds = _spawn_per_replicate(seed, B)

        if n_workers is None or n_workers <= 1:
            # Serial path (for small B or when explicitly requested). The
            # worker receives the full per-replicate seed list.
            args = (rep_seeds, mu_hat, sigma_hat, gamma_hat,
                    n_sys, n_int, n_nonexc, sigma_y_int, _nonexc_f,
                    T_array, alpha_mgb, fix_gamma, ema_max_iter,
                    EMA_MAX_INNER_ITER_RETRY)
            Q_mat, n_exc, n_nonconv, n_recovered, clip_total = _bootstrap_worker(args)
            n_workers_used = 1
        else:
            # Parallel: partition the per-replicate seed list into n_workers
            # contiguous chunks. Which chunk a replicate lands in does NOT
            # change its seed, so results are worker-count-invariant.
            sizes = _chunk_sizes(B, n_workers)
            bounds = np.cumsum([0] + sizes)
            worker_args = [
                (rep_seeds[bounds[i]:bounds[i + 1]], mu_hat, sigma_hat, gamma_hat,
                 n_sys, n_int, n_nonexc, sigma_y_int, _nonexc_f,
                 T_array, alpha_mgb, fix_gamma, ema_max_iter,
                 EMA_MAX_INNER_ITER_RETRY)
                for i in range(n_workers) if sizes[i] > 0
            ]
            n_workers_used = len(worker_args)
            if verbose:
                print(f"  Bootstrap: dispatching {B} replicates across "
                      f"{n_workers_used} workers ...")
            with mp.Pool(processes=n_workers_used,
                         initializer=_mp_worker_init,
                         initargs=(eta_items,)) as pool:
                results = pool.map(_bootstrap_worker, worker_args)
            Q_mat = np.vstack([r[0] for r in results])
            n_exc = sum(r[1] for r in results)
            n_nonconv = sum(r[2] for r in results)
            n_recovered = sum(r[3] for r in results)
            clip_total = sum(r[4] for r in results)
            # Propagate the aggregated clip count back into the parent module
            # state so the caller's gamma_clip_count() reflects the full run.
            global _gamma_clip_count
            _gamma_clip_count += clip_total

        ok = np.all(np.isfinite(Q_mat), axis=1)
        Q_clean = Q_mat[ok]
        if len(Q_clean) == 0:
            raise RuntimeError("All bootstrap replicates failed or did not converge.")
        if verbose:
            elapsed = time.time() - t0
            print(f"  Bootstrap: {len(Q_clean)}/{B} replicates used in "
                  f"{elapsed:.1f}s  (exceptions: {n_exc}, non-converged: "
                  f"{n_nonconv}, recovered-by-retry: {n_recovered}).")
        # v4.6 L1: explicit 95 % CI bounds. v4.1-v4.5 also used 2.5 / 97.5
        # percentiles but were labeled "90 %" / "Q_0.05" / "Q_0.95" in every
        # caller, docstring, and CSV column header outside this block (the
        # figure legend on Figure 1 alone said "95%"). The percentiles are
        # unchanged; the labels are now consistent.
        summary = np.column_stack([
            np.percentile(Q_clean,  2.5, axis=0),  # Q_0.025 (lower 95 % CI bound)
            np.percentile(Q_clean, 50.0, axis=0),  # Q_0.50  (median)
            np.percentile(Q_clean, 97.5, axis=0),  # Q_0.975 (upper 95 % CI bound)
        ])
        # v4.7 R1: surface failure counts and the resolved worker count so
        # main() can write them to the diagnostics CSV. Symmetric with the
        # gof_monte_carlo return dict.
        info = {
            "B_requested":       int(B),
            "B_effective":       int(len(Q_clean)),
            "n_exceptions":      int(n_exc),
            "n_nonconverged":    int(n_nonconv),
            "n_recovered":       int(n_recovered),
            "gamma_clip_events": int(clip_total),
            "n_workers_used":    int(n_workers_used),
        }
        return Q_clean, summary, info


    # -----------------------------------------------------------------------------
    # 9. Goodness-of-fit tests (Anderson-Darling, Kolmogorov-Smirnov) by MC
    # -----------------------------------------------------------------------------
    #
    # v2 fixes (Critical):
    #  (a) The EDF for the AD/KS statistics now uses ONLY the systematic
    #      point peaks. v1 included interval records at their EMA-conditional
    #      mean E[Y | a <= Y <= b, theta_hat], which is computed under the
    #      same theta_hat being tested -- a partially circular construction
    #      that biased the statistics toward acceptance.
    #  (b) Each Monte Carlo replicate now regenerates the FULL augmented
    #      sample (n_sys point peaks, n_int interval records with their
    #      original lognormal measurement uncertainty, n_perc perception
    #      years with above-threshold reclassification) and is refitted by
    #      the same joint MGB-EMA procedure used on the actual data. The
    #      AD/KS statistic in the null is computed on the SAME EDF
    #      construction (systematic points only) as the observed statistic.
    #      v1 drew n_obs point values from the fitted LP-III and refitted by
    #      method-of-moments, which is a different DGP from the actual fit
    #      and made the p-values anti-conservative.

    def _gof_edf_systematic_only(systematic_q: np.ndarray) -> np.ndarray:
        """EDF y-values for AD/KS: log of the systematic POINT peaks, sorted
        ascending. Interval records and left-censored records are excluded
        by construction (they cannot contribute a model-independent EDF
        point). v1 included interval conditional means here -- removed.
        """
        q = np.asarray(systematic_q, dtype=float)
        # v4.9.1 C1: centralised predicate. See `_c1_keep_mask` and its
        # comment block. Bare `q > 0` previously let +inf through, producing
        # log(inf) in the EDF and contaminating the AD / KS statistic.
        q = q[_c1_keep_mask(q)]
        y = np.log(np.sort(q))
        return y


    def anderson_darling_stat(y_sorted: np.ndarray,
                              mu: float, sigma: float, gamma: float) -> float:
        """AD statistic for goodness of fit to LP-III (log space)."""
        n = len(y_sorted)
        if n < 2:
            return float("nan")
        F = p3_cdf(y_sorted, mu, sigma, gamma)
        # Clip away from {0, 1} for numerical safety.
        eps = 1e-12
        F = np.clip(F, eps, 1.0 - eps)
        i = np.arange(1, n + 1)
        A2 = -n - np.sum((2 * i - 1) / n * (np.log(F) + np.log(1.0 - F[::-1])))
        return float(A2)


    def ks_stat(y_sorted: np.ndarray,
                mu: float, sigma: float, gamma: float) -> float:
        """One-sample KS statistic for goodness of fit to LP-III (log space)."""
        n = len(y_sorted)
        if n < 2:
            return float("nan")
        F_emp_low  = np.arange(0, n) / n
        F_emp_high = np.arange(1, n + 1) / n
        F = p3_cdf(y_sorted, mu, sigma, gamma)
        D = max(np.max(np.abs(F - F_emp_high)),
                np.max(np.abs(F - F_emp_low)))
        return float(D)


    def gof_monte_carlo(result: FFAResult,
                        systematic_q: np.ndarray,
                        interval_low_q: np.ndarray,
                        interval_high_q: np.ndarray,
                        alpha_mgb: float = MGB_ALPHA,
                        M: int = DEFAULT_M_GOF,
                        seed=20260522,
                        n_workers: int = 1,
                        ema_max_iter: int = EMA_MAX_INNER_ITER,
                        nonexceed_upper_q: np.ndarray | None = None,
                        fix_gamma: float | None = None,
                        verbose: bool = True
                        ) -> dict:
        """Monte Carlo p-values for AD and KS under the fitted LP-III.

        v4: parallelised across `n_workers` processes via multiprocessing.Pool
        (same DGP and statistics as v3; only the loop scheduling changes).

        v4.6 m5: `seed` may be an integer (legacy) OR an np.random.SeedSequence
        instance.

        v4.9: perception-period censoring and regional skew weighting are no
        longer supported (see header docstring). Each MC replicate draws
        n_sys + n_int values from the fitted LP-III, preserves the
        systematic / interval structure, refits by mgb_ema_joint, and
        computes AD / KS on the systematic-only EDF.

        The AD / KS statistics are computed on the EDF of the SYSTEMATIC
        point peaks only. Interval records are excluded from the EDF (they
        contribute to the refit but not to the test statistic). v4.7 d3:
        note that MGB-flagged systematic peaks (PILFs) ARE retained in the
        EDF as point values, NOT excluded -- _gof_edf_systematic_only() does
        not filter by the MGB threshold. The MC null is constructed the same
        way (sys_b is the full n_sys-element systematic draw, without MGB
        filtering, on every replicate), so observed and null statistics are
        computed by the SAME recipe and the p-values are an apples-to-apples
        comparison. The implication is that the AD weight 1 / (F(1-F)) is
        large at any PILF-flagged peaks (where the fit gives F ~ 0), and
        both the observed AD and the null AD inherit that behavior; this is
        on the record but does not bias the p-value.

        The MC null draws full bootstrap-like replicates from the fitted
        LP-III, preserving the systematic / interval structure of the
        original data, and refits each replicate by the same mgb_ema_joint
        procedure that produced `result`. AD and KS are then computed on the
        replicate's systematic-only EDF against the refitted LP-III. p_AD
        and p_KS are the fraction of null replicates with statistic >=
        observed.
        """
        mu, sigma, gamma = result.mu, result.sigma, result.gamma

        # Observed statistics on the systematic-only EDF.
        y_obs = _gof_edf_systematic_only(systematic_q)
        n_obs = len(y_obs)
        if n_obs < 2:
            raise RuntimeError("GOF needs at least 2 systematic point peaks.")
        AD_obs = anderson_darling_stat(y_obs, mu, sigma, gamma)
        KS_obs = ks_stat(y_obs, mu, sigma, gamma)

        # v4.8 R1: derive n_sys / n_int -- and the per-row sigma_y_int
        # vector -- from the SAME filtered counts that mgb_ema_joint /
        # encode_sample apply to their inputs (the v4.2 F1 / v4.4 F4 pattern).
        # Symmetric with parametric_bootstrap_quantiles. On valid input
        # (Toro: load_ffa_input already rejects bad rows) this is a no-op;
        # y_obs above is computed on the raw systematic_q via
        # _gof_edf_systematic_only, which applies the same q > 0 filter
        # internally, so len(y_obs) == n_sys here by construction even under
        # malformed input.
        # v4.11.0 N3: the filter also returns the non-exceedance bounds.
        (_sys_q_f, _int_lo_f, _int_hi_f, _nonexc_f,
         n_sys, n_int, n_nonexc) = _filter_replication_inputs(
            systematic_q, interval_low_q, interval_high_q, nonexceed_upper_q,
        )

        if n_int > 0:
            sigma_y_int = (np.log(_int_hi_f) - np.log(_int_lo_f)) / (2.0 * 1.96)
        else:
            sigma_y_int = _EMPTY_ARR

        reset_gamma_clip_counter()
        t0 = time.time()

        # v4.9: with perception censoring removed, the only N value reachable
        # by mgb_threshold inside the replicate loop is n_sys (mgb_threshold
        # short-circuits for N < 5 by returning 0). v4.11.0 N3: above-bound
        # reclassified points stay out of the MGB pool (extra_point_q), so
        # this remains the only reachable N.
        if n_sys >= 5:
            _ = _mgb_eta_vector(n_sys, alpha=alpha_mgb)
        eta_items = list(_MGB_ETA_CACHE.items())

        # v4.10.0 P2: one SeedSequence per replicate, worker-count-invariant.
        rep_seeds = _spawn_per_replicate(seed, M)

        if n_workers is None or n_workers <= 1:
            args = (rep_seeds, mu, sigma, gamma,
                    n_sys, n_int, n_nonexc, sigma_y_int, _nonexc_f,
                    alpha_mgb, fix_gamma, ema_max_iter,
                    EMA_MAX_INNER_ITER_RETRY)
            (AD_null, KS_null, n_exc, n_nonconv,
             n_recovered, clip_total) = _gof_worker(args)
        else:
            sizes = _chunk_sizes(M, n_workers)
            bounds = np.cumsum([0] + sizes)
            worker_args = [
                (rep_seeds[bounds[i]:bounds[i + 1]], mu, sigma, gamma,
                 n_sys, n_int, n_nonexc, sigma_y_int, _nonexc_f,
                 alpha_mgb, fix_gamma, ema_max_iter,
                 EMA_MAX_INNER_ITER_RETRY)
                for i in range(n_workers) if sizes[i] > 0
            ]
            if verbose:
                print(f"  GOF MC: dispatching {M} replicates across "
                      f"{len(worker_args)} workers ...")
            with mp.Pool(processes=len(worker_args),
                         initializer=_mp_worker_init,
                         initargs=(eta_items,)) as pool:
                results = pool.map(_gof_worker, worker_args)
            AD_null = np.concatenate([r[0] for r in results])
            KS_null = np.concatenate([r[1] for r in results])
            n_exc = sum(r[2] for r in results)
            n_nonconv = sum(r[3] for r in results)
            n_recovered = sum(r[4] for r in results)
            clip_total = sum(r[5] for r in results)
            global _gamma_clip_count
            _gamma_clip_count += clip_total

        AD_null = AD_null[np.isfinite(AD_null)]
        KS_null = KS_null[np.isfinite(KS_null)]
        p_AD = float(np.mean(AD_null >= AD_obs)) if len(AD_null) else float("nan")
        p_KS = float(np.mean(KS_null >= KS_obs)) if len(KS_null) else float("nan")
        if verbose:
            elapsed = time.time() - t0
            print(f"  GOF MC: {len(AD_null)}/{M} replicates used in "
                  f"{elapsed:.1f}s  (exceptions: {n_exc}, non-converged: "
                  f"{n_nonconv}, recovered-by-retry: {n_recovered}).")
        # v4.5 M2: surface the aggregated gamma-clip count so main() can
        # write it to the diagnostics CSV alongside the main-fit and
        # bootstrap clip counts. Both branches (serial / parallel) define
        # clip_total above; the int() cast is defensive in case a future
        # branch returns it as an ndarray scalar or numpy integer.
        return {"AD_obs": AD_obs, "KS_obs": KS_obs,
                "p_AD": p_AD,   "p_KS": p_KS,
                "M_eff": len(AD_null), "n_obs_for_gof": n_obs,
                "gof_n_exc": n_exc, "gof_n_nonconv": n_nonconv,
                "gof_n_recovered": int(n_recovered),
                "gof_clip_events": int(clip_total)}


    # -----------------------------------------------------------------------------
    # 10. Data loader (Excel sheet FFA_input)
    # -----------------------------------------------------------------------------

    # v4.12.1 G1: data_type label sets shared by the loader and the
    # figure-layer provenance helper below (single source of truth; v4.11.0
    # N1 defined these inline in load_ffa_input).
    _DT_INTERVAL_LABELS = ("historical interval",
                           "reconstructed interval",
                           "palaeoflood interval")
    _DT_NONEXC_LABELS = ("censored non-exceedance",
                         "perception non-exceedance")
    _DT_PALAEO_LABEL = "palaeoflood interval"
    # v4.12.3 G3b: non-exceedance class labels (figure-layer split).
    _DT_PERCEPTION_LABEL = "perception non-exceedance"


    def interval_palaeoflood_mask(df: pd.DataFrame) -> np.ndarray:
        """v4.12.1 G1 / v4.12.2 G2: PRESENTATION helper for the figure layer.

        Returns a boolean array aligned with the interval rows returned by
        load_ffa_input (same df, same row order) marking rows labelled
        'Palaeoflood interval'. The likelihood treatment of the three
        interval labels is identical (v4.11.0 N1: provenance metadata, one
        interval path); this helper only lets the figures render the
        palaeoflood family with its own marker and legend entry.

        v4.12.2 G2a: the v4.12.1 water-year return value (and the figure
        annotation it fed) was removed at author request; the helper now
        returns the mask alone.
        """
        dt_norm = df["data_type"].astype(str).str.strip().str.lower()
        sub = df.loc[dt_norm.isin(_DT_INTERVAL_LABELS)].reset_index(drop=True)
        return (sub["data_type"].astype(str).str.strip().str.lower()
                == _DT_PALAEO_LABEL).to_numpy()


    def nonexceedance_perception_mask(df: pd.DataFrame) -> np.ndarray:
        """v4.12.3 G3b: PRESENTATION helper for the figure layer.

        Returns a boolean array aligned with the non-exceedance rows returned
        by load_ffa_input (same df, same row order): True for rows labelled
        'Perception non-exceedance' (years within the documentary /
        palaeoflood perception window), False for 'Censored non-exceedance'
        rows (gauged years bounded by the systematic record's reconstruction
        limit). Both classes share one left-censored [0, U] encoding
        (v4.11.0 N1/N3); the mask only drives the class-split figure
        rendering introduced in v4.12.3 G3b.
        """
        dt_norm = df["data_type"].astype(str).str.strip().str.lower()
        sub = df.loc[dt_norm.isin(_DT_NONEXC_LABELS)].reset_index(drop=True)
        return (sub["data_type"].astype(str).str.strip().str.lower()
                == _DT_PERCEPTION_LABEL).to_numpy()


    class InputError(ValueError):
        """v4.15.0 C3/C5: a fault in the input file or table, worded for the
        person who prepared it. main() prints the message and ends with exit
        status 2 before anything is written."""


    def _is_blank(v) -> bool:
        """True for an empty cell (None, NaN, or text of spaces only)."""
        if v is None:
            return True
        if isinstance(v, str):
            return v.strip() == ""
        try:
            return bool(pd.isna(v))
        except (TypeError, ValueError):
            return False


    def _as_number(v):
        """float(v) for a finite real number; None for anything else (an empty
        cell, text, a boolean, a date, an infinity)."""
        if isinstance(v, bool) or _is_blank(v):
            return None
        if isinstance(v, (int, float, np.integer, np.floating)):
            f = float(v)
            return f if math.isfinite(f) else None
        return None


    def _show(v) -> str:
        """A cell value for a message: text in quotes, a number as it reads."""
        return repr(v) if isinstance(v, str) else str(v)


    def _year_runs(years) -> str:
        """'1981-1982, 1985' for [1981, 1982, 1985]."""
        ys = sorted(int(v) for v in years)
        runs: list = []
        for v in ys:
            if runs and v == runs[-1][1] + 1:
                runs[-1][1] = v
            else:
                runs.append([v, v])
        return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)


    _RECORD_TYPES_TEXT = ("'Systematic', 'Reconstructed interval', 'Palaeoflood "
                          "interval', 'Historical interval', 'Censored "
                          "non-exceedance' and 'Perception non-exceedance'")


    def _read_input_sheet(xlsx_path: str, sheet: str) -> pd.DataFrame:
        """v4.15.0 C5: pandas.read_excel, with the ways in which it can fail
        reported in plain words (InputError)."""
        if not os.path.isfile(xlsx_path):
            raise InputError(f"the input file was not found: {xlsx_path}")
        try:
            return pd.read_excel(xlsx_path, sheet_name=sheet)
        except ImportError as exc:
            raise InputError(
                "reading an .xlsx workbook needs the openpyxl package "
                f"(pip install openpyxl). [{exc}]") from exc
        except Exception as exc:
            names = None
            try:
                with pd.ExcelFile(xlsx_path) as _xf:
                    names = [str(n) for n in _xf.sheet_names]
            except Exception:
                names = None
            if names is not None and sheet not in names:
                raise InputError(
                    f"the workbook {os.path.basename(xlsx_path)} has no sheet "
                    f"named '{sheet}'. Its sheets are: {', '.join(names)}. Use "
                    f"--sheet to name the one that holds the table.") from exc
            raise InputError(
                f"{os.path.basename(xlsx_path)} could not be read as an Excel "
                f"workbook (.xlsx). The input is the workbook written by stage "
                f"2, or one with the same columns. [{type(exc).__name__}: "
                f"{exc}]") from exc


    def _validate_ffa_table(df: pd.DataFrame, sheet: str,
                            allow_zero_flow_drop: bool = False,
                            ) -> tuple[pd.DataFrame, list]:
        """v4.15.0 C3/C5: check the input table row by row before anything is
        computed.

        Returns (df, notes). A table without fault is returned as it came (the
        same object when no row is empty), so the arrays that load_ffa_input
        builds from it are those of v4.14.3. A fault raises InputError with a
        message that names the Excel row and, where the table has the column
        water_year_start, the year. `notes` are remarks that do not stop the
        run; main() prints them.

        Checked: rows without data (ignored, and reported); a record type in
        every row, among the types that the script reads; numbers in the three
        discharge columns; whole years, none listed twice (years with no row
        are reported: they enter the analysis as years without information);
        what each record type needs (a positive peak; 0 < lower < upper; a
        positive upper bound with a lower bound of 0 or empty); and at least
        two different systematic peaks, from which the fit starts.
        """
        notes: list = []
        num_cols = ("peak_cms", "peak_lower_cms", "peak_upper_cms")
        has_year = "water_year_start" in df.columns

        def xrow(i) -> int:
            return int(i) + 2          # header in Excel row 1

        def where(i) -> str:
            s = f"Excel row {xrow(i)}"
            if has_year:
                yv = _as_number(df.at[i, "water_year_start"])
                if yv is not None:
                    s += f" (year {int(yv) if yv == int(yv) else yv})"
            return s

        # 1. rows that hold no record
        empty = [i for i in df.index
                 if _is_blank(df.at[i, "data_type"])
                 and all(_is_blank(df.at[i, c]) for c in num_cols)]
        if empty:
            notes.append(
                f"{len(empty)} row(s) of sheet '{sheet}' hold no record and "
                f"were ignored (Excel row(s) "
                f"{', '.join(str(xrow(i)) for i in empty)}).")
            df = df.drop(index=empty)
        if len(df) == 0:
            raise InputError(f"sheet '{sheet}' holds no record.")

        # 2. record types
        known = ("systematic",) + _DT_INTERVAL_LABELS + _DT_NONEXC_LABELS
        dt = {i: ("" if _is_blank(df.at[i, "data_type"])
                  else str(df.at[i, "data_type"]).strip().lower())
              for i in df.index}
        untyped = [i for i in df.index if dt[i] == ""]
        if untyped:
            raise InputError(
                "no record type (column data_type) in "
                + "; ".join(where(i) for i in untyped[:10])
                + f". The types read are {_RECORD_TYPES_TEXT}.")
        unknown = [i for i in df.index if dt[i] not in known]
        if unknown:
            labels = sorted({str(df.at[i, "data_type"]).strip() for i in unknown})
            raise InputError(
                f"record type not recognised: {', '.join(repr(s) for s in labels)}"
                f" in {'; '.join(where(i) for i in unknown[:10])}. The types "
                f"read are {_RECORD_TYPES_TEXT}.")

        # 3. numbers in the discharge columns
        val: dict = {}
        for c in num_cols:
            for i in df.index:
                raw = df.at[i, c]
                if _is_blank(raw):
                    val[i, c] = None
                    continue
                x = _as_number(raw)
                if x is None:
                    raise InputError(
                        f"{where(i)}: column {c} holds {_show(raw)}, which is not a "
                        f"number. Type numbers with a decimal point and no "
                        f"thousands separator.")
                val[i, c] = x

        # 4. years
        if has_year:
            seen: dict = {}
            for i in df.index:
                raw = df.at[i, "water_year_start"]
                x = _as_number(raw)
                if x is None or x != int(x):
                    raise InputError(
                        f"Excel row {xrow(i)}: column water_year_start holds "
                        f"{_show(raw)}. A whole year is expected (1978 for the "
                        f"hydrological year 1978/79).")
                seen.setdefault(int(x), []).append(i)
            dup = {yv: rows for yv, rows in seen.items() if len(rows) > 1}
            if dup:
                parts = [f"{yv} (Excel rows "
                         f"{', '.join(str(xrow(i)) for i in rows)})"
                         for yv, rows in sorted(dup.items())]
                raise InputError(
                    "a hydrological year is listed more than once: "
                    + "; ".join(parts)
                    + ". Each year enters the analysis once: keep one row "
                      "for it.")
            gaps = sorted(set(range(min(seen), max(seen) + 1)) - set(seen))
            if gaps:
                notes.append(
                    f"{len(gaps)} year(s) between {min(seen)} and {max(seen)} "
                    f"have no row in the table and enter the analysis as years "
                    f"without information: {_year_runs(gaps)}.")
        else:
            notes.append("the table has no column water_year_start, so a year "
                         "listed twice cannot be detected.")

        # 5. what each record type needs
        sys_vals: list = []
        n_int_rows = 0
        for i in df.index:
            p = val[i, "peak_cms"]
            lo = val[i, "peak_lower_cms"]
            hi = val[i, "peak_upper_cms"]
            t = dt[i]
            if t == "systematic":
                if p is None:
                    raise InputError(
                        f"{where(i)}: a systematic record needs its peak in "
                        f"column peak_cms.")
                if p <= 0:
                    if not allow_zero_flow_drop:
                        raise InputError(
                            f"{where(i)}: the systematic peak is {p:g}. A peak "
                            f"must be above zero. Bulletin 17C treats zero "
                            f"flows as low floods censored within EMA (p. 27), "
                            f"which this script does not do; "
                            f"--allow-zero-flow-drop leaves such years out and "
                            f"counts them in the diagnostics.")
                    continue
                sys_vals.append(p)
                tol = 1e-6 * max(1.0, abs(p))
                if ((lo is not None and abs(lo - p) > tol)
                        or (hi is not None and abs(hi - p) > tol)):
                    notes.append(
                        f"{where(i)} is labelled 'Systematic' with peak {p:g}, "
                        f"but its bounds are "
                        f"[{'' if lo is None else format(lo, 'g')}, "
                        f"{'' if hi is None else format(hi, 'g')}]. It is used "
                        f"as an exact peak; if the year is an interval, give "
                        f"it an interval type.")
            elif t in _DT_INTERVAL_LABELS:
                n_int_rows += 1
                if lo is None or hi is None or not (0 < lo < hi):
                    raise InputError(
                        f"{where(i)}: an interval record needs 0 < "
                        f"peak_lower_cms < peak_upper_cms. It holds lower = "
                        f"{'(empty)' if lo is None else format(lo, 'g')}, "
                        f"upper = "
                        f"{'(empty)' if hi is None else format(hi, 'g')}.")
            else:
                if hi is None or hi <= 0:
                    raise InputError(
                        f"{where(i)}: a non-exceedance record needs its bound, "
                        f"above zero, in column peak_upper_cms. It holds "
                        f"{'(empty)' if hi is None else format(hi, 'g')}.")
                if lo is not None and lo > 0:
                    raise InputError(
                        f"{where(i)}: a non-exceedance record covers "
                        f"[0, upper], but its lower bound is {lo:g}. If a "
                        f"positive lower bound is known, the year is an "
                        f"interval: give it an interval type (for example "
                        f"'Reconstructed interval').")
                if lo is not None and lo < 0:
                    raise InputError(
                        f"{where(i)}: the lower bound of a non-exceedance "
                        f"record must be 0 or empty. It is {lo:g}.")
                if p is not None:
                    notes.append(
                        f"{where(i)} is a non-exceedance record but also holds "
                        f"a peak ({p:g}), which is not used.")

        # 6. enough to start the fit
        if len(sys_vals) < 2:
            raise InputError(
                f"the table holds {len(sys_vals)} systematic peak(s) above "
                f"zero. The fit starts from the systematic peaks and needs at "
                f"least two; Bulletin 17C recommends at least 10 years of "
                f"record (p. 29).")
        if max(sys_vals) == min(sys_vals):
            raise InputError(
                f"every systematic peak equals {sys_vals[0]:g}. A distribution "
                f"cannot be fitted to a record without spread.")
        if len(sys_vals) + n_int_rows < 10:
            notes.append(
                f"the record holds {len(sys_vals) + n_int_rows} year(s) with a "
                f"value (exact or interval). Bulletin 17C recommends at least "
                f"10 years of record (p. 29); read the results with that in "
                f"mind.")
        return df, notes


    def _check_filtered_table(df: pd.DataFrame, by: str) -> list:
        """v4.15.1 C1: what --leave-out-type and --regime leave of the table.

        _validate_ffa_table() checks the table as it was read; the two options
        then take rows away, and through v4.15.0 nothing looked at what was
        left. A run that was left with fewer than two systematic peaks went
        into the fit and ended there (in a general message, or in a traceback
        when no record was left). This repeats step 6 of _validate_ffa_table
        on the rows that are left and raises InputError before anything is
        computed. `by` names the option(s) for the message. Returns remarks
        that do not stop the run.
        """
        notes: list = []
        if len(df) == 0:
            raise InputError(f"after {by}, no record is left in the table.")
        dtn = df["data_type"].astype(str).str.strip().str.lower()
        sys_vals: list = []
        for raw in df.loc[dtn == "systematic", "peak_cms"].tolist():
            x = _as_number(raw)
            if x is not None and x > 0:
                sys_vals.append(x)
        n_int_rows = int(dtn.isin(_DT_INTERVAL_LABELS).sum())
        if len(sys_vals) < 2:
            raise InputError(
                f"after {by}, the table holds {len(sys_vals)} systematic "
                f"peak(s) above zero. The fit starts from the systematic peaks "
                f"and needs at least two; Bulletin 17C recommends at least 10 "
                f"years of record (p. 29).")
        if max(sys_vals) == min(sys_vals):
            raise InputError(
                f"after {by}, every systematic peak that is left equals "
                f"{sys_vals[0]:g}. A distribution cannot be fitted to a record "
                f"without spread.")
        if len(sys_vals) + n_int_rows < 10:
            notes.append(
                f"after {by}, the record holds {len(sys_vals) + n_int_rows} "
                f"year(s) with a value (exact or interval). Bulletin 17C "
                f"recommends at least 10 years of record (p. 29); read the "
                f"results with that in mind.")
        return notes


    def load_ffa_input(xlsx_path: str, sheet: str = "FFA_input",
                       allow_zero_flow_drop: bool = False,
                       regime_filter: str | None = None,
                       leave_out_types: tuple = (),
                       ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray,
                                  int, pd.DataFrame]:
        """Load the FFA_input sheet and return:
            (systematic_q, interval_low_q, interval_high_q,
             nonexceed_upper_q, n_zero_flow, df_used)

        v3 changes:
          * Added input validation. Bad rows now RAISE rather than being
            silently skipped: zero/negative/NaN systematic peaks, intervals
            with low >= high, intervals with non-finite or non-positive
            bounds. allow_zero_flow_drop=True restores the v2 behavior of
            silently dropping zero/negative systematic peaks while still
            counting them in n_zero_flow.
          * Returns n_zero_flow_systematic so the main runner can surface
            it in the diagnostics CSV. Non-zero values indicate a record with
            zero-flow years. Bulletin 17C treats zero flows as low floods
            censored within EMA (p. 27); this script does not (the conditional
            probability adjustment named here until v4.14.3 is appendix 5 of
            Bulletin 17B, which Bulletin 17C replaced).

        v4.10.0 P3 (regime metadata): the input may carry a
        `regulation_regime` column (the Toro workbook does: values such as
        "1940-1964 (transition)" and "1965+ (stabilised)"). Through v4.9.2
        this column was read into df but never used -- records from different
        regulation regimes were silently pooled into one "stationary" series,
        and the script could not even detect the pooling because it ignored
        the label. Two changes:
          (1) the returned df is the (optionally filtered) frame actually used,
              and it RETAINS the regulation_regime column when present, so the
              caller can report the regime breakdown and run a homogeneity
              screen (main() does both);
          (2) `regime_filter` (substring, case-insensitive) restricts the
              analysis to rows whose regulation_regime contains it -- e.g.
              regime_filter="stabilised" analyses only the post-1965
              stabilised-regime record. Requesting a filter when the column is
              absent, or one that matches no rows, raises.
        The filter is applied BEFORE the systematic / interval split and
        before validation, so all downstream counts, the fit, the bootstrap,
        and the GOF reflect only the retained regime.

        v4.11.0 N1 (record-class generalisation): five `data_type` labels are
        accepted (matched case- and whitespace-insensitively):
          * "Systematic"               -> exact point peak (peak_cms);
          * "Historical interval"      |
            "Reconstructed interval"   |  -> two-sided interval record
            "Palaeoflood interval"     |     [peak_lower_cms, peak_upper_cms]
            (all three share the existing interval path and the lognormal
            95 % measurement model downstream; the labels are provenance
            metadata, not separate likelihood treatments);
          * "Censored non-exceedance"  |
            "Perception non-exceedance"|  -> left-censored NON-EXCEEDANCE
            record [0, peak_upper_cms]. 'Perception' rows are years of a
            documentary or palaeoflood perception window in which the
            perception threshold is KNOWN not to have been exceeded.
            'Censored' rows are gauged years without a record, ASSUMED to
            lie below the censoring threshold that the analyst set in stage
            1: an assumption, not a measurement (v4.15.0 D5; the two classes
            share one encoding, and --leave-out-type leaves a class out).
            peak_lower_cms must be 0 or blank (a positive lower
            bound is a two-sided interval and must be labelled as one);
            peak_upper_cms must be finite and positive. Returned in
            `nonexceed_upper_q`.
        Unknown labels still raise, listing the offending originals. Legacy
        two-class files (Systematic + Historical interval) load identically
        to v4.10.5 and return an empty `nonexceed_upper_q`.
        """
        df = _read_input_sheet(xlsx_path, sheet)
        needed = ["data_type", "peak_cms", "peak_lower_cms", "peak_upper_cms"]
        _absent = [c for c in needed if c not in df.columns]
        if _absent:
            raise InputError(
                f"sheet '{sheet}' lacks the column(s) {', '.join(_absent)}. "
                f"The table needs the columns {', '.join(needed)} (names in "
                f"lower case, as written here). The sheet has: "
                f"{', '.join(str(c) for c in df.columns)}.")

        # v4.15.0 C3/C5: the table is checked row by row before anything is
        # computed (see _validate_ffa_table). A table without fault passes
        # through unchanged.
        df, _notes = _validate_ffa_table(df, sheet, allow_zero_flow_drop)
        _n_rows_checked = len(df)                        # v4.15.1 C1

        # v4.15.0 N8 (opt-in, --leave-out-type): leave out every row of the
        # named record types. The years concerned then enter the analysis as
        # years without information, which is how Bulletin 17C represents a
        # year about which nothing is known (p. 16).
        _n_left_out = 0
        if leave_out_types:
            _known = ("systematic",) + _DT_INTERVAL_LABELS + _DT_NONEXC_LABELS
            _wanted = [str(t).strip().lower() for t in leave_out_types]
            _bad = [t for t, tn in zip(leave_out_types, _wanted)
                    if tn not in _known]
            if _bad:
                raise InputError(
                    f"--leave-out-type: record type not recognised: "
                    f"{', '.join(repr(str(t)) for t in _bad)}. The types read "
                    f"are {_RECORD_TYPES_TEXT}.")
            _dtn = df["data_type"].astype(str).str.strip().str.lower()
            _out = _dtn.isin(_wanted)
            _n_left_out = int(_out.sum())
            _what = ", ".join(repr(str(t).strip()) for t in leave_out_types)
            if _n_left_out:
                _yrs = ""
                if "water_year_start" in df.columns:
                    _yrs = (" (years " + _year_runs(
                        df.loc[_out, "water_year_start"].tolist()) + ")")
                _notes.append(
                    f"{_n_left_out} row(s) of type {_what} left out at your "
                    f"request (--leave-out-type){_yrs}; they enter the analysis "
                    f"as years without information.")
                df = df.loc[~_out].copy()
            else:
                _notes.append(f"--leave-out-type {_what}: the table has no row "
                              f"of that type.")

        # v4.10.0 P3: optional regulation-regime filter.
        has_regime = "regulation_regime" in df.columns
        if regime_filter is not None:
            if not has_regime:
                raise ValueError(
                    f"--regime {regime_filter!r} was requested but sheet "
                    f"'{sheet}' has no 'regulation_regime' column.")
            keep = df["regulation_regime"].astype(str).str.contains(
                regime_filter, case=False, na=False)
            if not keep.any():
                avail = df["regulation_regime"].astype(str).unique().tolist()
                raise ValueError(
                    f"--regime {regime_filter!r} matched no rows. Available "
                    f"regulation_regime values: {avail}.")
            df = df.loc[keep].copy()

        # v4.15.1 C1: the table was checked before the two options above took
        # rows away. What is left must still be enough to start the fit.
        if len(df) < _n_rows_checked:
            _by = []
            if _n_left_out:
                _by.append("--leave-out-type " + ", ".join(
                    repr(str(t).strip()) for t in leave_out_types))
            if regime_filter is not None:
                _by.append(f"--regime {regime_filter!r}")
            _notes += _check_filtered_table(df, " and ".join(_by))

        # v4.11.0 N1: normalised label -> class mapping. v4.12.1 G1: the label
        # sets are now the module-level _DT_* constants shared with
        # interval_palaeoflood_mask (no behaviour change).
        dt_norm = df["data_type"].astype(str).str.strip().str.lower()
        sys_mask = dt_norm == "systematic"
        int_mask = dt_norm.isin(_DT_INTERVAL_LABELS)
        nonexc_mask = dt_norm.isin(_DT_NONEXC_LABELS)
        known = sys_mask | int_mask | nonexc_mask
        if (~known).any():
            bad = df.loc[~known, "data_type"].unique().tolist()
            raise ValueError(f"Unrecognised data_type values: {bad}")

        sys_q_raw = df.loc[sys_mask, "peak_cms"].astype(float).to_numpy()
        int_lo    = df.loc[int_mask, "peak_lower_cms"].astype(float).to_numpy()
        int_hi    = df.loc[int_mask, "peak_upper_cms"].astype(float).to_numpy()
        nonexc_lo = df.loc[nonexc_mask, "peak_lower_cms"].astype(float).to_numpy()
        nonexc_up = df.loc[nonexc_mask, "peak_upper_cms"].astype(float).to_numpy()

        # v3 validation: systematic peaks must be positive and finite.
        nan_mask  = ~np.isfinite(sys_q_raw)
        zero_mask = (sys_q_raw <= 0) & np.isfinite(sys_q_raw)
        n_zero = int(zero_mask.sum())
        if nan_mask.any():
            idx = np.where(nan_mask)[0].tolist()
            raise ValueError(f"Systematic peaks contain non-finite values at "
                             f"row offsets {idx} (NaN/Inf). Fix the input file.")
        if n_zero > 0 and not allow_zero_flow_drop:
            idx = np.where(zero_mask)[0].tolist()
            raise ValueError(
                f"Systematic peaks contain {n_zero} zero/negative value(s) at "
                f"row offsets {idx}. Bulletin 17C treats zero flows as low "
                f"floods censored within EMA (p. 27), which this script does "
                f"not do. Pass --allow-zero-flow-drop to drop them and "
                f"continue (the count is reported in the diagnostics CSV).")
        sys_q = sys_q_raw[sys_q_raw > 0]

        # v3 validation: intervals must have 0 < lo < hi and be finite.
        if len(int_lo) != len(int_hi):
            raise ValueError(f"interval_low and interval_high length mismatch: "
                             f"{len(int_lo)} vs {len(int_hi)}.")
        bad_int = ~(np.isfinite(int_lo) & np.isfinite(int_hi)
                    & (int_lo > 0) & (int_hi > 0) & (int_lo < int_hi))
        if bad_int.any():
            idx = np.where(bad_int)[0].tolist()
            details = [(float(int_lo[i]), float(int_hi[i])) for i in idx]
            raise ValueError(
                f"Historical interval rows have invalid bounds (must satisfy "
                f"0 < lower < upper, both finite). Offending row offsets and "
                f"(lower, upper): {list(zip(idx, details))}.")

        # v4.11.0 N1 validation: non-exceedance rows must have a finite,
        # positive upper bound and a lower bound of 0 / blank. A POSITIVE
        # lower bound means the record is a two-sided interval and must be
        # labelled as one (the left-censored encoding would silently discard
        # the lower-bound information).
        bad_up = ~(np.isfinite(nonexc_up) & (nonexc_up > 0))
        if bad_up.any():
            idx = np.where(bad_up)[0].tolist()
            details = [float(nonexc_up[i]) if np.isfinite(nonexc_up[i])
                       else float("nan") for i in idx]
            raise ValueError(
                f"Non-exceedance rows have invalid peak_upper_cms (must be "
                f"finite and > 0). Offending row offsets and upper bounds: "
                f"{list(zip(idx, details))}.")
        bad_lo = np.isfinite(nonexc_lo) & (nonexc_lo > 0)
        if bad_lo.any():
            idx = np.where(bad_lo)[0].tolist()
            details = [(float(nonexc_lo[i]), float(nonexc_up[i])) for i in idx]
            raise ValueError(
                f"Non-exceedance rows have a POSITIVE peak_lower_cms at row "
                f"offsets {idx} (lower, upper): {details}. A non-exceedance "
                f"record is left-censored [0, upper]; if a positive lower "
                f"bound is known, relabel the row as a two-sided interval "
                f"class (e.g. 'Reconstructed interval' or 'Palaeoflood "
                f"interval').")
        nonexc_upper = nonexc_up.astype(float)

        # v4.15.0 C3/N8: remarks of the table check, for main() to print.
        df.attrs["ffa_notes"] = list(_notes)
        df.attrs["n_left_out"] = _n_left_out
        return sys_q, int_lo, int_hi, nonexc_upper, n_zero, df


    def regime_homogeneity_report(df: pd.DataFrame) -> dict | None:
        """v4.10.0 P3: lightweight homogeneity screen across regulation regimes.

        Returns None when the frame has no `regulation_regime` column. Otherwise
        returns a dict with, per regime, the count and mean log-peak of the
        SYSTEMATIC point peaks, plus (when at least two regimes have >= 3
        systematic peaks) a two-sided Mann-Whitney U p-value comparing the
        log-peaks of the two largest regime groups.

        This is a SCREENING diagnostic only, NOT a formal test of
        nonstationarity: it ignores serial structure and the interval records,
        and a non-significant p-value does not establish homogeneity. Its
        purpose is to make a regime difference visible so the analyst can decide
        whether pooling the regimes (or using --regime to analyse one) is
        defensible under the Bulletin 17C stationarity assumption.
        """
        if "regulation_regime" not in df.columns:
            return None
        sysmask = (df["data_type"].astype(str).str.strip().str.lower()
                   == "systematic")
        sub = df.loc[sysmask, ["regulation_regime", "peak_cms"]].copy()
        q = sub["peak_cms"].astype(float).to_numpy()
        keep = np.isfinite(q) & (q > 0)
        sub = sub.loc[keep]
        groups = {str(reg): g["peak_cms"].astype(float).to_numpy()
                  for reg, g in sub.groupby("regulation_regime")}
        report: dict = {
            "regimes": {k: {"n": int(len(v)),
                            "mean_log": float(np.mean(np.log(v))) if len(v) else float("nan")}
                        for k, v in groups.items()}
        }
        sizable = sorted([(k, v) for k, v in groups.items() if len(v) >= 3],
                         key=lambda kv: -len(kv[1]))
        if len(sizable) >= 2:
            (k1, v1), (k2, v2) = sizable[0], sizable[1]
            try:
                _, p = stats.mannwhitneyu(np.log(v1), np.log(v2),
                                          alternative="two-sided")
                report["mannwhitney"] = {"groups": (k1, k2), "p": float(p)}
            except Exception:
                pass
        return report


    # -----------------------------------------------------------------------------
    # 11. Figure-quality matplotlib configuration (PNAS / Nature / Science)
    # -----------------------------------------------------------------------------

    # v4.12.4 G4f: run-time figure dimensions (module state; main() sets these
    # from --fig-width-mm / --fig-height-mm via _set_figure_dims_mm). Defaults:
    # 89 mm single-column width; 113 mm height accommodating the bottom
    # two-column legend introduced by G4b (122 mm after the G5c wrapped
    # legend entries). 183 mm width gives the
    # Nature/Science/PNAS double column. Figure layer only -- no numerical
    # output depends on these.
    _MM_PER_IN = 25.4
    FIG_W_IN = 89.0 / _MM_PER_IN     # 3.504 in (unchanged from v4.12.3)
    FIG_H_IN = 115.0 / _MM_PER_IN    # 4.528 in (was 3.55 in; G4b legend block,
                                     # raised 113 -> 122 mm for the G5c wrapped
                                     # entries, compacted 122 -> 115 mm by G7b)


    # v4.13.2 G7c: cropping policy for every saved figure. "tight" (default)
    # is the historical bbox_inches="tight" crop; "full" keeps the fixed
    # canvas so all panels of a run share identical dimensions and grid.
    _FIGURE_BBOX_MODE = "tight"


    def _set_figure_bbox_mode(mode: str) -> None:
        """v4.13.2 G7c: set the savefig cropping policy ('tight'|'full')."""
        global _FIGURE_BBOX_MODE
        _FIGURE_BBOX_MODE = mode


    def _set_figure_dims_mm(width_mm: float, height_mm: float) -> None:
        """v4.12.4 G4f: set the run-time figure dimensions from millimetres.
        Called by main() with the --fig-width-mm / --fig-height-mm values;
        direct-API users may call it before invoking the figure builders."""
        global FIG_W_IN, FIG_H_IN
        FIG_W_IN = float(width_mm) / _MM_PER_IN
        FIG_H_IN = float(height_mm) / _MM_PER_IN

    COLOR_CURVE   = "#0d3b66"        # deep navy: fitted LP-III
    # v4.13.4 G9c: cyan confidence-interval palette (author request).
    COLOR_BAND    = "#d2f0f5"        # light cyan: CI band fill
    COLOR_BAND_ED = "#4fb3cf"        # cyan: CI band edge
    COLOR_SYS     = "#1a1a1a"        # near-black: systematic peaks
    # v4.12.4 G4e: colour-vision-safe class palette (Okabe-Ito hues). The
    # v4.12.3 deep-red squares vs violet diamonds were weakly separable at
    # 3-4 pt print size and risky under deuteranopia; vermilion vs reddish
    # purple vs sky blue are pairwise distinct under the common CVD types,
    # and shape + size differences are retained as redundant encodings.
    COLOR_INT     = "#D55E00"        # vermilion: reconstructed/historical intervals
    COLOR_INT_E   = "#9a4400"        # darker vermilion: edges
    # Non-exceedance bounds tied to the SYSTEMATIC record's perception /
    # reconstruction limit (downward triangles).
    # v4.13.1 G6a: author-specified hues -- dark blue for the
    # systematic-limit bounds, dark green for the palaeoflood-limit bounds.
    COLOR_NONEXC   = "#1a4f9c"       # dark blue: non-exceedance (systematic limit)
    COLOR_NONEXC_E = "#0d2f63"       # darker blue: edges
    COLOR_NONEXC_PERC   = "#006d2c"  # dark green: non-exceedance (palaeoflood limit)
    COLOR_NONEXC_PERC_E = "#003f19"  # darker green: edges
    # Palaeoflood family (interval diamond AND perception-window
    # non-exceedance triangles share the hue; v4.12.3 G3b linkage preserved).
    COLOR_PALEO   = "#CC79A7"        # reddish purple: palaeoflood family
    COLOR_PALEO_E = "#8f5176"        # darker reddish purple: edges
    COLOR_PALEO_FACE = "#ffffff"     # G4e: white face for the enlarged diamond
    COLOR_STED    = "#0e7c99"        # dark cyan: Stedinger (1983) closed-form CI (G9c)
    COLOR_REF     = "#7a7a7a"        # grey: y = x reference line
    COLOR_GRID    = "#d8d8d8"        # very pale grey: gridlines


    def _configure_matplotlib() -> None:
        """Apply the journal-quality rcParams (typography, ticks, output)."""
        mpl.rcParams.update({
            "font.family":           "sans-serif",
            "font.sans-serif":       ["Helvetica", "Arial", "DejaVu Sans"],
            "mathtext.fontset":      "dejavusans",
            "mathtext.default":      "it",
            "font.size":             7.5,
            "axes.titlesize":        8.5,
            "axes.labelsize":        7.8,
            "xtick.labelsize":       7.2,
            "ytick.labelsize":       7.2,
            "legend.fontsize":       6.5,
            "axes.linewidth":        0.55,
            "axes.edgecolor":        "#222222",
            "axes.labelcolor":       "#1a1a1a",
            "xtick.color":           "#222222",
            "ytick.color":           "#222222",
            "lines.linewidth":       1.0,
            "patch.linewidth":       0.5,
            "xtick.direction":       "in",
            "ytick.direction":       "in",
            "xtick.major.size":      3.2,
            "ytick.major.size":      3.2,
            "xtick.minor.size":      1.9,
            "ytick.minor.size":      1.9,
            "xtick.major.width":     0.55,
            "ytick.major.width":     0.55,
            "xtick.minor.width":     0.4,
            "ytick.minor.width":     0.4,
            "xtick.top":             False,
            "ytick.right":           True,
            "savefig.dpi":           600,
            # v4.13.2 G7c: cropping policy is run-time state (see
            # _FIGURE_BBOX_MODE / --figure-bbox). "tight" reproduces the
            # historical behaviour; None saves the fixed uncropped canvas.
            "savefig.bbox":          (_FIGURE_BBOX_MODE
                                      if _FIGURE_BBOX_MODE == "tight" else None),
            "savefig.pad_inches":    0.05,
            "pdf.fonttype":          42,        # TrueType for editable PDF
            "ps.fonttype":           42,
            "svg.fonttype":          "none",    # editable text in SVG
        })


    def _save_triple(fig: plt.Figure, basename: str, outdir: str) -> dict:
        """Save the figure as PNG (600 dpi), PDF (TrueType), and SVG (editable text)."""
        os.makedirs(outdir, exist_ok=True)
        paths = {}
        for ext in ("png", "pdf", "svg"):
            p = os.path.join(outdir, f"{basename}.{ext}")
            fig.savefig(p)
            _note_written(p)                             # v4.15.1 C2
            paths[ext] = p
        return paths


    def _finalise_bottom_legend(fig: plt.Figure, ax: plt.Axes,
                                ncol: int = 2) -> None:
        """v4.12.4 G4b: shared legend finaliser for the publication figures.

        Pulls the handles/labels accumulated on `ax` and renders them as a
        frameless two-column block BENEATH the axes (figure coordinates),
        freeing the data region that the v4.12.3 in-axes legend covered
        (on the Q-Q panel it overlapped low-Q markers and the y = x line).
        6.5 pt, single-line entries (G4b label shortening); rendered inside
        the figure canvas so `savefig(bbox='tight')` includes it.
        """
        handles, labels = ax.get_legend_handles_labels()
        if not handles:
            return
        # v4.13.3 G8b: TOP-anchored at a common canvas height so the upper
        # edge of every figure's legend sits at the same level (legends of
        # different heights still align across mosaic panels).
        fig.legend(handles, labels, loc="upper center",
                   bbox_to_anchor=(0.5, 0.195), ncol=ncol,
                   fontsize=6.5, frameon=False,
                   handlelength=1.4, borderpad=0.2, labelspacing=0.5,
                   handletextpad=0.45, columnspacing=0.8, borderaxespad=0.0)


    def _weibull_plotting_positions(systematic_q: np.ndarray,
                                    int_cond_means: np.ndarray,
                                    nonexc_cond_means: np.ndarray = _EMPTY_ARR,
                                    ) -> tuple[np.ndarray, np.ndarray,
                                               np.ndarray, np.ndarray,
                                               np.ndarray]:
        """Weibull plotting positions on the augmented sample of length
        s_obs = n_sys + n_int + n_nonexc (systematic point peaks +
        historical-interval conditional means + non-exceedance conditional
        means).

        Formula (Weibull, ranks in descending order of magnitude):

            P_excd = rank / (s_obs + 1)

        v4.9: this replaces the v4.x Hirsch-style historically-weighted
        formulation, which only differed from Weibull when documentary
        perception-period years contributed to the augmented sample
        (n_augmented > s_obs and k_above > 0 governed the rank weighting).
        With perception censoring removed (P1), n_augmented == s_obs,
        k_above is undefined, and the historically-weighted form collapses
        identically to standard Weibull plotting on the observed sample.

        v4.11.0 N4: non-exceedance records are ranked by their EMA
        conditional mean E[ln Q | 0 <= Q <= U_j] under the fitted LP-III --
        the same pseudo-observation convention the interval records already
        use -- so each censored year occupies one rank in the augmented
        sample. The FIGURES then draw the marker at the record's UPPER BOUND
        U_j (a downward triangle: the peak lies somewhere below the marker),
        not at the conditional mean; only the rank/position comes from the
        conditional mean. With nonexc_cond_means empty (legacy two-class
        input) the positions are bit-identical to v4.10.5.

        The choice affects figure display only -- the AD / KS GOF
        statistics use the systematic-only EDF and do not depend on these
        positions.

        Returns
        -------
        T_plot : ndarray of return periods for each of the s_obs observed
            records (n_sys systematic + n_int interval + n_nonexc
            non-exceedance, in the order [sys, int, nonexc]).
        F_emp : ndarray of empirical non-exceedance probabilities for the
            same observed records.
        is_sys, is_int, is_nonexc : boolean masks for the observed array.
        """
        n_sys = len(systematic_q); n_int = len(int_cond_means)
        n_nonexc = len(nonexc_cond_means)
        s_obs = n_sys + n_int + n_nonexc
        all_q   = np.concatenate([systematic_q, int_cond_means,
                                  nonexc_cond_means])
        all_typ = np.array(["sys"] * n_sys + ["int"] * n_int
                           + ["nonexc"] * n_nonexc)

        order_desc = np.argsort(-all_q)

        P_excd_desc = np.arange(1, s_obs + 1, dtype=float) / (s_obs + 1.0)
        T_desc = 1.0 / P_excd_desc

        T_plot = np.empty(s_obs); F_emp = np.empty(s_obs)
        T_plot[order_desc] = T_desc
        F_emp[order_desc]  = 1.0 - P_excd_desc

        is_sys = (all_typ == "sys")
        is_int = (all_typ == "int")
        is_nonexc = (all_typ == "nonexc")
        return T_plot, F_emp, is_sys, is_int, is_nonexc


    # -----------------------------------------------------------------------------
    # 12. Figure 1 -- Frequency curve (LP-III fit, CI band from CSV)
    # -----------------------------------------------------------------------------

    def _dynamic_log_ylim_ticks(data_values: np.ndarray,
                                band_top: float,
                                ) -> tuple[float, float, list]:
        """v4.11.0 N4: data-driven y-axis window and 1-2-5 tick ladder for the
        frequency-curve figures. Used when non-exceedance records are present
        and, since v4.15.0 (C4), whenever a plotted record lies outside the
        fixed window (80, 7000) m^3/s of the first application. Through
        v4.14.3 every input without non-exceedance records was drawn in that
        fixed window, whatever its flows: a small stream gave an empty frame.
        The fixed window and its ticks are kept, unchanged, where they hold
        every plotted record (_fixed_window_fits), so that figures drawn in it
        without loss re-render identically.

        The window spans the plotted DATA markers (systematic peaks, interval
        bounds, non-exceedance bounds) with multiplicative padding, and is
        raised to cover the CI-band top so the band is never clipped above;
        the extreme low-T tail of the curve/band may be clipped below, as in
        the legacy fixed window.
        """
        v = np.asarray(data_values, dtype=float)
        v = v[np.isfinite(v) & (v > 0)]
        lo = float(v.min()) * 0.55
        hi = max(float(v.max()), float(band_top)) * 1.30
        ladder = [m * (10.0 ** e) for e in range(-3, 9) for m in (1, 2, 5)]
        ticks = [t for t in ladder if lo <= t <= hi]
        return lo, hi, ticks


    def _fixed_window_fits(data_values: np.ndarray) -> bool:
        """v4.15.0 C4: True when every plotted record (systematic peaks,
        interval bounds, non-exceedance bounds) lies inside the fixed y-window
        (80, 7000) m^3/s. Only then is that window used for an input without
        non-exceedance records."""
        v = np.asarray(data_values, dtype=float)
        v = v[np.isfinite(v) & (v > 0)]
        return bool(v.size == 0 or (float(v.min()) >= 80.0
                                    and float(v.max()) <= 7000.0))


    def _draw_interval_records(ax, T_int: np.ndarray,
                               int_cond_means: np.ndarray,
                               int_lo: np.ndarray, int_hi: np.ndarray,
                               int_is_palaeo: np.ndarray | None = None) -> None:
        """v4.12.1 G1: draw the two-sided interval records on a frequency-curve
        axis -- markers at the EMA-conditional mean, bars spanning [lo, hi].

        When `int_is_palaeo` marks any rows, the palaeoflood family is drawn
        as a SEPARATE series (violet diamonds, own legend entry) so it is
        visually distinguishable from the reconstructed/historical
        intervals; the likelihood treatment is unchanged (v4.11.0 N1: one
        interval path, labels are provenance). With no palaeoflood rows (or
        mask None) the legacy single 'Historical intervals' series is drawn
        verbatim, so pre-v4.12.1 figures re-render identically.

        v4.12.2 G2a: the water-year annotation introduced in v4.12.1 was
        removed at author request (the palaeo_year_labels parameter is gone).
        """
        n_int = len(int_cond_means)
        yerr_lo = int_cond_means - int_lo
        yerr_hi = int_hi - int_cond_means
        pal = (np.asarray(int_is_palaeo, dtype=bool)
               if (int_is_palaeo is not None and n_int > 0) else None)
        if pal is None or not pal.any():
            ax.errorbar(T_int, int_cond_means, yerr=[yerr_lo, yerr_hi],
                        fmt="s", color=COLOR_INT, ecolor=COLOR_INT_E,
                        markersize=3.0, markerfacecolor=COLOR_INT,
                        markeredgecolor=COLOR_INT_E, markeredgewidth=0.4,
                        elinewidth=0.55, capsize=1.6, capthick=0.5,
                        # v4.14.0 G10a: the raw-string prefix made "\n" a
                        # literal backslash-n in the rendered legend; use the
                        # same concatenation pattern as the class-split labels.
                        label=rf"Historical intervals" "\n" rf"($n = {n_int}$)",
                        zorder=6)
            return
        rec = ~pal
        if rec.any():
            ax.errorbar(T_int[rec], int_cond_means[rec],
                        yerr=[yerr_lo[rec], yerr_hi[rec]],
                        fmt="s", color=COLOR_INT, ecolor=COLOR_INT_E,
                        markersize=3.0, markerfacecolor=COLOR_INT,
                        markeredgecolor=COLOR_INT_E, markeredgewidth=0.4,
                        elinewidth=0.55, capsize=1.6, capthick=0.5,
                        label=rf"Reconstructed/historical"
                              "\n" rf"intervals ($n = {int(rec.sum())}$)", zorder=6)
        ax.errorbar(T_int[pal], int_cond_means[pal],
                    yerr=[yerr_lo[pal], yerr_hi[pal]],
                    # v4.12.4 G4e: enlarged WHITE-faced diamond with a heavier
                    # reddish-purple edge -- shape, size, fill and hue now all
                    # separate it from the vermilion interval squares at print
                    # size (the v4.12.3 filled violet diamond at 4 pt was
                    # weakly separable from the filled red squares).
                    fmt="D", color=COLOR_PALEO, ecolor=COLOR_PALEO,
                    markersize=5.0, markerfacecolor=COLOR_PALEO_FACE,
                    markeredgecolor=COLOR_PALEO_E, markeredgewidth=0.8,
                    elinewidth=0.8, capsize=1.8, capthick=0.6,
                    label=rf"Palaeoflood interval ($n = {int(pal.sum())}$)",
                    zorder=6.6)


    def _draw_nonexceedance_records(ax, T_pos: np.ndarray,
                                    nonexc_upper: np.ndarray,
                                    nonexc_is_perception: np.ndarray | None = None
                                    ) -> None:
        """v4.12.3 G3b: draw the left-censored non-exceedance records on a
        frequency-curve axis -- downward triangles at the upper bound U_j
        (the peak lies somewhere below the marker), positioned by their
        conditional-mean rank (see _weibull_plotting_positions).

        When `nonexc_is_perception` is supplied, the family is SPLIT by
        record class so the legend states which perception threshold each
        subset documents: 'Perception non-exceedance' rows (violet, sharing
        the palaeoflood palette -- years within the documentary /
        palaeoflood perception window, bounded by its perception threshold)
        versus 'Censored non-exceedance' rows (steel blue -- gauged years
        bounded by the systematic record's perception / reconstruction
        threshold). The encoding and likelihood treatment of the two classes
        are identical (v4.11.0 N1/N3); the split is presentation only. With
        mask None the single legacy series and label are drawn verbatim.

        v4.12.3 G3a: the v4.12.2 G2b dashed threshold lines and their
        right-edge value labels were removed at author request; the class
        split (markers sitting AT their threshold level) now carries the
        threshold information instead. The 'peak below marker' legend note
        moved to caption responsibility.

        v4.12.4 G4a/G4b: each bound marker now carries a short downward
        upper-limit arrow (fixed log-space length) making the 'peak below
        marker' semantics visible on the figure; the labels are single-line
        ('Non-exceedance (systematic/palaeoflood limit, n = ...)'). No
        threshold rule or annotation is reinstated (G3a/G2a respected).
        """
        n_nonexc = len(nonexc_upper)
        if n_nonexc == 0:
            return

        def _class_markers(T_a, U_a):
            # v4.13.4 G9a: the member years of a bound class sit on
            # adjacent ranks at identical thresholds, so their per-year
            # markers overlap almost completely at print size. Draw ONE
            # marker per DISTINCT bound value, at the median Weibull
            # position of that bound's member years (display-level
            # de-overlap; the per-year convention is unchanged).
            T_a = np.asarray(T_a, dtype=float)
            U_a = np.asarray(U_a, dtype=float)
            Ts, Us = [], []
            for u in np.unique(U_a):
                m = (U_a == u)
                Ts.append(float(np.median(T_a[m])))
                Us.append(float(u))
            return np.asarray(Ts), np.asarray(Us)

        if nonexc_is_perception is None:
            # v4.13.3 G8d: plain inverted triangle (single-line G4b label;
            # the bound semantics are caption responsibility, G3a/G8d).
            _Tm, _Um = _class_markers(T_pos, nonexc_upper)   # G9a
            ax.scatter(_Tm, _Um,
                       s=14, marker="v", facecolor=COLOR_NONEXC,
                       edgecolor=COLOR_NONEXC_E, linewidths=0.45,
                       label=rf"Non-exceedance bounds ($n = {n_nonexc}$)",
                       zorder=6.5)
            return
        per = np.asarray(nonexc_is_perception, dtype=bool)
        sysm = ~per
        if sysm.any():
            _Tm, _Um = _class_markers(T_pos[sysm], nonexc_upper[sysm])  # G9a
            ax.scatter(_Tm, _Um,
                       s=14, marker="v", facecolor=COLOR_NONEXC,
                       edgecolor=COLOR_NONEXC_E, linewidths=0.45,
                       label=rf"Non-exceedance"
                             "\n" rf"(systematic limit, $n = {int(sysm.sum())}$)",
                       zorder=6.5)
        if per.any():
            # v4.13.1 G6a: dark-green palaeoflood-limit triangles (the
            # reddish-purple family linkage now applies to the interval
            # diamond only).
            _Tm, _Um = _class_markers(T_pos[per], nonexc_upper[per])    # G9a
            ax.scatter(_Tm, _Um,
                       s=14, marker="v", facecolor=COLOR_NONEXC_PERC,
                       edgecolor=COLOR_NONEXC_PERC_E, linewidths=0.45,
                       label=rf"Non-exceedance"
                             "\n" rf"(palaeoflood limit, $n = {int(per.sum())}$)",
                       zorder=6.55)


    def build_figure1(result: FFAResult,
                      sys_q: np.ndarray,
                      int_lo: np.ndarray,
                      int_hi: np.ndarray,
                      int_cond_means: np.ndarray,
                      T_csv: np.ndarray,
                      Q_lo_csv: np.ndarray,
                      Q_hi_csv: np.ndarray,
                      T_plot: np.ndarray,
                      is_sys: np.ndarray,
                      is_int: np.ndarray,
                      outdir: str,
                      Q_lo_sted: np.ndarray | None = None,
                      Q_hi_sted: np.ndarray | None = None,
                      nonexc_upper: np.ndarray = _EMPTY_ARR,
                      is_nonexc: np.ndarray | None = None,
                      basename: str = "figure1_flood_frequency_curve_toro",
                      curve_label: str = "LP-III (EMA fit)",
                      int_is_palaeo: np.ndarray | None = None,
                      nonexc_is_perception: np.ndarray | None = None,
                      ) -> dict:
        """Construct Figure 1 (frequency curve) and save PNG/PDF/SVG.

        The 95 % CI band is interpolated LINEARLY in log-log space from the
        (T_csv, Q_lo_csv, Q_hi_csv) values in the quantiles CSV, so
        the figure is guaranteed to match the published quantile table EXACTLY
        at every published T but is INTERPOLATED between them. For smooth
        LP-III with monotone CIs (the typical Toro regime) this is benign;
        on inputs where the bootstrap CI shape is highly nonlinear between
        published T values, the interpolated band can understate the true
        Monte Carlo width between knots. v4.7 d4: disclosure note.

        v4.9: the perception-threshold artifacts (dashed P_T line, pale
        below-threshold shaded zone, P_T legend entry) have been removed
        in line with the systematic-only pipeline.

        v4.10.1: when Q_lo_sted / Q_hi_sted are supplied (the Stedinger 1983
        closed-form 95 % CI bounds, evaluated at the same T_csv knots), they
        are overlaid as dashed dark-cyan lines (G9c; amber through v4.13.3)
        so the figure shows BOTH uncertainty
        estimates -- the parametric-bootstrap band and the closed-form
        cross-check. The Stedinger bounds are interpolated in log-log space the
        same way as the bootstrap band. They are omitted (bootstrap band only)
        when the bounds are None, e.g. under --no-stedinger-ci.

        v4.11.0 N4: non-exceedance records are drawn as downward triangles at
        their UPPER BOUND U_j (the peak lies somewhere below the marker), at
        the plotting position assigned by _weibull_plotting_positions
        (conditional-mean rank). When any are present, the y-axis window and
        tick set become data-driven (_dynamic_log_ylim_ticks); for legacy
        two-class inputs the Toro window (80, 7000) and fixed ticks are
        retained verbatim. `basename` (v4.11.0 N2) parameterises the output
        file stem (default keeps the legacy Toro name).
        """
        mu, sg, gm = result.mu, result.sigma, result.gamma
        n_sys = len(sys_q)

        # Truncate plot to the CSV's T range so the band is never extrapolated.
        # v4.12.4 G4d: the left edge is data-driven so the smallest-ranked
        # record is never clipped (the fixed 1.05 cut markers whenever the
        # minimum Weibull position (s+1)/s fell below it, e.g. 1.0196 at
        # s = 51). The rendering grid starts just below T_xmin.
        T_xmax = float(T_csv.max())
        _tp = np.asarray(T_plot, dtype=float)
        T_xmin = (min(1.05, 0.985 * float(np.min(_tp)))
                  if _tp.size > 0 else 1.05)
        T_fine = np.geomspace(min(1.01, T_xmin * 0.995), T_xmax, 500)
        # v4: vectorised call (was list-comprehension over 500 p3_quantile invocations).
        Q_fine = np.exp(p3_quantile_array(mu, sg, gm, 1.0 / T_fine))

        # v4.9.1 audit note: kept interp1d here (rather than switching to
        # np.interp) because `fill_value="extrapolate"` produces linear
        # extrapolation in log-log space below T_csv.min() = 2.0, which the
        # plot range [1.05, T_xmax] DOES enter (T_fine = geomspace from 1.01).
        # np.interp would hold the T_csv.min() endpoint flat there, visibly
        # altering the left edge of the CI band. interp1d is legacy in scipy
        # >= 1.14 but not deprecated.
        f_lo = interp1d(np.log(T_csv), np.log(Q_lo_csv),
                        kind="linear", bounds_error=False, fill_value="extrapolate")
        f_hi = interp1d(np.log(T_csv), np.log(Q_hi_csv),
                        kind="linear", bounds_error=False, fill_value="extrapolate")
        Q_lo_fine = np.exp(f_lo(np.log(T_fine)))
        Q_hi_fine = np.exp(f_hi(np.log(T_fine)))

        fig = plt.figure(figsize=(FIG_W_IN, FIG_H_IN))
        # v4.12.4 G4b/G4f: the axes occupy the upper part of the taller
        # default canvas; the band below them hosts the x-label and the
        # two-column bottom legend. At the 89 x 122 mm default the plotted
        # area is slightly TALLER than the v4.12.3 89 x 90 mm layout
        # (2.76 in vs 2.65 in) -- the height freed by moving the legend
        # out of the axes is returned to the data region.
        ax  = fig.add_axes([0.183, 0.292, 0.777, 0.613])

        # 95 % bootstrap CI band (from CSV). v4.6 L1: the inline comment and
        # the legend label now agree.
        ax.fill_between(T_fine, Q_lo_fine, Q_hi_fine,
                        color=COLOR_BAND, alpha=0.95, linewidth=0,
                        label="95% bootstrap\nconfidence interval", zorder=1)
        ax.plot(T_fine, Q_lo_fine, color=COLOR_BAND_ED, linewidth=0.5,
                alpha=0.85, zorder=1.5)
        ax.plot(T_fine, Q_hi_fine, color=COLOR_BAND_ED, linewidth=0.5,
                alpha=0.85, zorder=1.5)

        # v4.10.1: overlay the Stedinger (1983) closed-form 95 % CI as dashed
        # dark-cyan lines (G9c; interpolated in log-log space at the same knots as the
        # bootstrap band) so the figure carries BOTH uncertainty estimates.
        if Q_lo_sted is not None and Q_hi_sted is not None:
            Q_lo_sted = np.asarray(Q_lo_sted, dtype=float)
            Q_hi_sted = np.asarray(Q_hi_sted, dtype=float)
            f_lo_s = interp1d(np.log(T_csv), np.log(Q_lo_sted), kind="linear",
                              bounds_error=False, fill_value="extrapolate")
            f_hi_s = interp1d(np.log(T_csv), np.log(Q_hi_sted), kind="linear",
                              bounds_error=False, fill_value="extrapolate")
            Q_lo_sted_fine = np.exp(f_lo_s(np.log(T_fine)))
            Q_hi_sted_fine = np.exp(f_hi_s(np.log(T_fine)))
            ax.plot(T_fine, Q_lo_sted_fine, color=COLOR_STED, linewidth=1.0,
                    linestyle=(0, (5, 2)), alpha=0.95, zorder=3,
                    # v4.12.4 G4g: auxiliary status explicit on the figure.
                    label="95% Stedinger\nconfidence interval\n(closed-form cross-check)")
            ax.plot(T_fine, Q_hi_sted_fine, color=COLOR_STED, linewidth=1.0,
                    linestyle=(0, (5, 2)), alpha=0.95, zorder=3)

        # Fitted LP-III curve.
        # v4.12.0 S2: family label parameterised (e.g. "Lognormal (EMA fit,
        # gamma = 0 fixed)" under --fix-skew 0); default keeps the legacy text.
        ax.plot(T_fine, Q_fine, color=COLOR_CURVE, linewidth=1.5,
                label=curve_label, zorder=4)

        # Systematic peaks. v4.11.0 N4: the observed-value vector now spans the
        # three families [sys, int, nonexc] so its length matches the masks from
        # _weibull_plotting_positions; only the systematic slots are selected
        # here (legacy inputs: nonexc_upper is empty, identical construction).
        y_all_obs = np.concatenate([np.asarray(sys_q, float),
                                    np.asarray(int_cond_means, float),
                                    np.asarray(nonexc_upper, float)])
        ax.scatter(T_plot[is_sys], y_all_obs[is_sys],
                   s=11.5, marker="o", facecolor="white", edgecolor=COLOR_SYS,
                   linewidths=0.55,
                   label=rf"Systematic ($n = {n_sys}$)", zorder=5)

        # Historical intervals: marker at conditional mean, bars at [lo, hi].
        # v4.12.1 G1: rendered by the shared helper, which splits out the
        # palaeoflood family when present (legacy rendering otherwise).
        _draw_interval_records(ax, T_plot[is_int], int_cond_means,
                               int_lo, int_hi,
                               int_is_palaeo=int_is_palaeo)

        # v4.11.0 N4: non-exceedance bounds -- downward triangles at U_j (the
        # peak lies somewhere below the marker), positioned by the
        # conditional-mean rank (see _weibull_plotting_positions).
        # v4.12.3 G3: rendered by the shared helper, which splits the family
        # by perception-threshold class when the mask is supplied (the
        # v4.12.2 G2b threshold lines were removed).
        n_nonexc = len(nonexc_upper)
        if n_nonexc > 0 and is_nonexc is not None:
            _draw_nonexceedance_records(ax, T_plot[is_nonexc], nonexc_upper,
                                        nonexc_is_perception=nonexc_is_perception)

        # Axes.
        ax.set_xscale("log"); ax.set_yscale("log")
        # v4.11.0 N4: the y-window is data-driven only when non-exceedance
        # records are plotted; legacy two-class inputs keep the fixed Toro
        # window and tick set verbatim.
        # v4.15.0 C4: without non-exceedance records the fixed window is kept
        # only where it holds every plotted record.
        _data_v = np.concatenate([np.asarray(sys_q, float),
                                  np.asarray(int_lo, float),
                                  np.asarray(int_hi, float),
                                  np.asarray(nonexc_upper, float)])
        if n_nonexc > 0 or not _fixed_window_fits(_data_v):
            _band_top = float(np.nanmax(Q_hi_fine))
            if Q_lo_sted is not None and Q_hi_sted is not None:
                _band_top = max(_band_top, float(np.nanmax(Q_hi_sted_fine)))
            y_lo, y_hi, yticks_main = _dynamic_log_ylim_ticks(_data_v, _band_top)
        else:
            y_lo, y_hi = 80, 7000
            yticks_main = [100, 200, 500, 1000, 2000, 5000]
        ax.set_xlim(T_xmin, T_xmax); ax.set_ylim(y_lo, y_hi)
        xticks_T = [1.4, 2, 3, 5, 10, 50, 100, 200, 500]  # G8a: 200, not 300
        ax.set_xticks(xticks_T)
        ax.set_xticklabels([f"{T:g}" for T in xticks_T])
        ax.set_xlabel(r"Return period  $T$  (years)")
        ax.set_yticks(yticks_main)
        ax.set_yticklabels([f"{y:,g}" for y in yticks_main])
        ax.set_ylabel(r"Annual peak discharge  $Q$  (m$^{3}\,$s$^{-1}$)")
        ax.yaxis.set_minor_locator(LogLocator(base=10, subs=(2,3,4,5,6,7,8,9), numticks=20))
        ax.tick_params(axis="y", which="minor", length=1.5, width=0.4)
        ax.xaxis.set_minor_locator(NullLocator())
        ax.grid(True, axis="y", which="major", linestyle=":", linewidth=0.4,
                color=COLOR_GRID, alpha=0.85)
        ax.set_axisbelow(True)

        # Secondary top axis: Annual Exceedance Probability in %.
        ax_top = ax.twiny()
        ax_top.set_xscale("log"); ax_top.set_xlim(ax.get_xlim())
        aep_pcts  = np.array([50, 33, 20, 10, 2, 1, 0.5, 0.2])  # G8a: 0.5 = 1/200
        aep_Tvals = 100.0 / aep_pcts
        mask = (aep_Tvals >= T_xmin * 1.001) & (aep_Tvals <= T_xmax)
        ax_top.set_xticks(aep_Tvals[mask])
        ax_top.set_xticklabels([f"{p:g}" for p in aep_pcts[mask]])
        ax_top.tick_params(axis="x", which="major", direction="in", length=3.0,
                           width=0.55, pad=2.0, labelsize=6.8,
                           color="#222222", labelcolor="#222222")
        ax_top.xaxis.set_minor_locator(NullLocator())
        ax_top.set_xlabel("Annual exceedance probability", fontsize=7.5,  # G9b
                          labelpad=4)

        # v4.12.4 G4b: two-column legend beneath the axes (shared helper);
        # the in-axes legend covered data, on the Q-Q panel in particular.
        _finalise_bottom_legend(fig, ax, ncol=2)

        paths = _save_triple(fig, basename, outdir)
        plt.close(fig)
        return paths


    # -----------------------------------------------------------------------------
    # 12b. Dedicated single-CI frequency curves (v4.10.2)
    # -----------------------------------------------------------------------------

    def build_single_ci_figure(result: FFAResult,
                               sys_q: np.ndarray,
                               int_lo: np.ndarray,
                               int_hi: np.ndarray,
                               int_cond_means: np.ndarray,
                               T_csv: np.ndarray,
                               Q_lo_csv: np.ndarray,
                               Q_hi_csv: np.ndarray,
                               T_plot: np.ndarray,
                               is_sys: np.ndarray,
                               is_int: np.ndarray,
                               outdir: str,
                               *,
                               method_label: str,
                               basename: str,
                               band_color: str,
                               edge_color: str,
                               nonexc_upper: np.ndarray = _EMPTY_ARR,
                               is_nonexc: np.ndarray | None = None,
                               curve_label: str = "LP-III (EMA fit)",
                               int_is_palaeo: np.ndarray | None = None,
                               nonexc_is_perception: np.ndarray | None = None,
                               ) -> dict:
        """Construct a frequency-curve figure showing the LP-III (EMA) fit with
        a SINGLE confidence interval (filled band) and save PNG/PDF/SVG.

        v4.10.2: this is the shared renderer behind the two dedicated figures
        requested for the manuscript -- one for the parametric-bootstrap CI and
        one for the Stedinger (1983) closed-form CI -- so each uncertainty
        estimate can be presented on its own axes with identical layout. The
        band is interpolated LINEARLY in log-log space from the (T_csv,
        Q_lo_csv, Q_hi_csv) knots, exactly as in build_figure1, so it matches
        the published quantile table at every published T.

        v4.11.0 N4: non-exceedance records are drawn as downward triangles at
        their upper bound, and the y-window becomes data-driven when any are
        present -- same conventions as build_figure1.

        Parameters
        ----------
        method_label : str
            Legend text for the band, e.g. "95% bootstrap confidence interval".
        basename : str
            Output file stem (no extension), e.g. "figure_bootstrap_confidence_interval_toro".
        band_color, edge_color : str
            Fill and edge colours for the CI band.
        """
        mu, sg, gm = result.mu, result.sigma, result.gamma
        n_sys = len(sys_q)

        # v4.12.4 G4d: data-driven left edge (see build_figure1).
        T_xmax = float(T_csv.max())
        _tp = np.asarray(T_plot, dtype=float)
        T_xmin = (min(1.05, 0.985 * float(np.min(_tp)))
                  if _tp.size > 0 else 1.05)
        T_fine = np.geomspace(min(1.01, T_xmin * 0.995), T_xmax, 500)
        Q_fine = np.exp(p3_quantile_array(mu, sg, gm, 1.0 / T_fine))

        f_lo = interp1d(np.log(T_csv), np.log(Q_lo_csv),
                        kind="linear", bounds_error=False, fill_value="extrapolate")
        f_hi = interp1d(np.log(T_csv), np.log(Q_hi_csv),
                        kind="linear", bounds_error=False, fill_value="extrapolate")
        Q_lo_fine = np.exp(f_lo(np.log(T_fine)))
        Q_hi_fine = np.exp(f_hi(np.log(T_fine)))

        fig = plt.figure(figsize=(FIG_W_IN, FIG_H_IN))
        # v4.12.4 G4b/G4f: the axes occupy the upper part of the taller
        # default canvas; the band below them hosts the x-label and the
        # two-column bottom legend. At the 89 x 122 mm default the plotted
        # area is slightly TALLER than the v4.12.3 89 x 90 mm layout
        # (2.76 in vs 2.65 in) -- the height freed by moving the legend
        # out of the axes is returned to the data region.
        ax  = fig.add_axes([0.183, 0.292, 0.777, 0.613])

        ax.fill_between(T_fine, Q_lo_fine, Q_hi_fine,
                        color=band_color, alpha=0.95, linewidth=0,
                        label=method_label, zorder=1)
        ax.plot(T_fine, Q_lo_fine, color=edge_color, linewidth=0.6,
                alpha=0.9, zorder=1.5)
        ax.plot(T_fine, Q_hi_fine, color=edge_color, linewidth=0.6,
                alpha=0.9, zorder=1.5)

        # v4.12.0 S2: family label parameterised (e.g. "Lognormal (EMA fit,
        # gamma = 0 fixed)" under --fix-skew 0); default keeps the legacy text.
        ax.plot(T_fine, Q_fine, color=COLOR_CURVE, linewidth=1.5,
                label=curve_label, zorder=4)

        # v4.11.0 N4: same three-family observed-value construction as
        # build_figure1 (masks span [sys, int, nonexc]).
        y_all_obs = np.concatenate([np.asarray(sys_q, float),
                                    np.asarray(int_cond_means, float),
                                    np.asarray(nonexc_upper, float)])
        ax.scatter(T_plot[is_sys], y_all_obs[is_sys],
                   s=11.5, marker="o", facecolor="white", edgecolor=COLOR_SYS,
                   linewidths=0.55, label=rf"Systematic ($n = {n_sys}$)", zorder=5)

        # v4.12.1 G1: shared interval renderer (palaeoflood split; see
        # build_figure1).
        _draw_interval_records(ax, T_plot[is_int], int_cond_means,
                               int_lo, int_hi,
                               int_is_palaeo=int_is_palaeo)

        # v4.11.0 N4: non-exceedance bounds (see build_figure1).
        # v4.12.3 G3: shared class-split renderer (threshold lines removed).
        n_nonexc = len(nonexc_upper)
        if n_nonexc > 0 and is_nonexc is not None:
            _draw_nonexceedance_records(ax, T_plot[is_nonexc], nonexc_upper,
                                        nonexc_is_perception=nonexc_is_perception)

        ax.set_xscale("log"); ax.set_yscale("log")
        # v4.11.0 N4: data-driven y-window only when non-exceedance records
        # are plotted (see build_figure1).
        # v4.15.0 C4: as in build_figure1.
        _data_v = np.concatenate([np.asarray(sys_q, float),
                                  np.asarray(int_lo, float),
                                  np.asarray(int_hi, float),
                                  np.asarray(nonexc_upper, float)])
        if n_nonexc > 0 or not _fixed_window_fits(_data_v):
            _band_top = float(np.nanmax(Q_hi_fine))
            y_lo, y_hi, yticks_main = _dynamic_log_ylim_ticks(_data_v, _band_top)
        else:
            y_lo, y_hi = 80, 7000
            yticks_main = [100, 200, 500, 1000, 2000, 5000]
        ax.set_xlim(T_xmin, T_xmax); ax.set_ylim(y_lo, y_hi)
        xticks_T = [1.4, 2, 3, 5, 10, 50, 100, 200, 500]  # G8a: 200, not 300
        ax.set_xticks(xticks_T)
        ax.set_xticklabels([f"{T:g}" for T in xticks_T])
        ax.set_xlabel(r"Return period  $T$  (years)")
        ax.set_yticks(yticks_main)
        ax.set_yticklabels([f"{y:,g}" for y in yticks_main])
        ax.set_ylabel(r"Annual peak discharge  $Q$  (m$^{3}\,$s$^{-1}$)")
        ax.yaxis.set_minor_locator(LogLocator(base=10, subs=(2,3,4,5,6,7,8,9), numticks=20))
        ax.tick_params(axis="y", which="minor", length=1.5, width=0.4)
        ax.xaxis.set_minor_locator(NullLocator())
        ax.grid(True, axis="y", which="major", linestyle=":", linewidth=0.4,
                color=COLOR_GRID, alpha=0.85)
        ax.set_axisbelow(True)

        ax_top = ax.twiny()
        ax_top.set_xscale("log"); ax_top.set_xlim(ax.get_xlim())
        aep_pcts  = np.array([50, 33, 20, 10, 2, 1, 0.5, 0.2])  # G8a: 0.5 = 1/200
        aep_Tvals = 100.0 / aep_pcts
        mask = (aep_Tvals >= T_xmin * 1.001) & (aep_Tvals <= T_xmax)
        ax_top.set_xticks(aep_Tvals[mask])
        ax_top.set_xticklabels([f"{p:g}" for p in aep_pcts[mask]])
        ax_top.tick_params(axis="x", which="major", direction="in", length=3.0,
                           width=0.55, pad=2.0, labelsize=6.8,
                           color="#222222", labelcolor="#222222")
        ax_top.xaxis.set_minor_locator(NullLocator())
        ax_top.set_xlabel("Annual exceedance probability", fontsize=7.5,  # G9b
                          labelpad=4)

        # v4.12.4 G4b: two-column legend beneath the axes (shared helper);
        # the in-axes legend covered data, on the Q-Q panel in particular.
        _finalise_bottom_legend(fig, ax, ncol=2)

        paths = _save_triple(fig, basename, outdir)
        plt.close(fig)
        return paths


    # -----------------------------------------------------------------------------
    # 13. Figure 2 -- Q-Q diagnostic with 95 % beta sampling envelope
    # -----------------------------------------------------------------------------

    def build_figure2(result: FFAResult,
                      sys_q: np.ndarray,
                      int_cond_means: np.ndarray,
                      F_emp: np.ndarray,
                      is_sys: np.ndarray,
                      is_int: np.ndarray,
                      gof: Optional[dict],
                      M_GOF: int,
                      outdir: str,
                      nonexc_cond_means: np.ndarray = _EMPTY_ARR,
                      basename: str = "figure2_quantile_quantile_diagnostic_toro",
                      int_is_palaeo: np.ndarray | None = None,
                      nonexc_is_perception: np.ndarray | None = None,
                      stedinger_band: Optional[dict] = None,
                      ) -> dict:
        """Construct Figure 2 (Q-Q diagnostic) and save PNG/PDF/SVG.

        The 95 % envelope is the order-statistic sampling distribution under
        the fitted-LP-III null: beta(i, n - i + 1) for i = 1..n in F-space,
        mapped through the LP-III inverse CDF.

        v4.7 d5 disclosure: interval records use the EMA-conditional mean
        E[ln Q | a <= Y <= b] under the FITTED LP-III as the "observed"
        Y-coordinate (a display convention of this script; v4.15.0 D10: it was
        called the standard B17C / PeakFQ convention until v4.14.3, but Bulletin
        17C, appendix 5, gives threshold-exceedance plotting positions and no
        rule for plotting an interval at its conditional mean). Interval markers
        are therefore pseudo-observations under the fit and lie close to
        y = x by construction; they are NOT independent diagnostics of fit
        quality. The AD/KS statistics in the inline text box (and the MC
        null behind the reported p-values) are computed from the SYSTEMATIC
        point peaks only and are the independent GOF evidence.

        v4.11.0 N4: non-exceedance records enter the same way, as
        pseudo-observations at E[ln Q | 0 <= Q <= U_j] (downward-triangle
        markers), with the SAME d5 caveat -- they hug y = x by construction
        and carry no independent GOF information. The beta envelope size
        grows to s_obs = n_sys + n_int + n_nonexc. With nonexc_cond_means
        empty the figure is identical to v4.10.5. `basename` (N2)
        parameterises the output stem (default keeps the legacy Toro name).
        """
        mu, sg, gm = result.mu, result.sigma, result.gamma
        n_sys = len(sys_q); n_int = len(int_cond_means)
        n_nonexc = len(nonexc_cond_means)
        s_obs = n_sys + n_int + n_nonexc

        # Observed values: systematic point peaks; conditional means for
        # intervals and (v4.11.0 N4) non-exceedance records.
        y_obs = np.empty(s_obs)
        y_obs[:n_sys] = np.log(sys_q)
        y_obs[n_sys:n_sys + n_int] = np.log(int_cond_means)
        if n_nonexc > 0:
            y_obs[n_sys + n_int:] = np.log(nonexc_cond_means)

        order_sort = np.argsort(y_obs)
        y_sorted   = y_obs[order_sort]
        # v4.12.1 G1: interval slots carry their provenance ("pal" vs "int")
        # so the palaeoflood pseudo-observation can be drawn distinctly; with
        # int_is_palaeo None (legacy) all interval slots remain "int" and the
        # figure is unchanged.
        if int_is_palaeo is not None and n_int > 0:
            int_types = np.where(np.asarray(int_is_palaeo, dtype=bool),
                                 "pal", "int")
        else:
            int_types = np.repeat("int", n_int)
        # v4.12.3 G3b: non-exceedance slots likewise carry their perception-
        # threshold class ("nxp" = palaeoflood perception window, "nxs" =
        # systematic record); with mask None (legacy) all slots remain
        # "nonexc" and the figure is unchanged.
        if nonexc_is_perception is not None and n_nonexc > 0:
            nonexc_types = np.where(np.asarray(nonexc_is_perception, dtype=bool),
                                    "nxp", "nxs")
        else:
            nonexc_types = np.repeat("nonexc", n_nonexc)
        type_sorted = np.concatenate([np.repeat("sys", n_sys),
                                       int_types,
                                       nonexc_types])[order_sort]
        F_emp_sorted = F_emp[order_sort]
        # v4: vectorised quantile evaluations (replace per-element list comps).
        y_theo = p3_quantile_array(mu, sg, gm, 1.0 - F_emp_sorted)
        Q_obs_sorted = np.exp(y_sorted)
        Q_theo       = np.exp(y_theo)
        is_sys_s = (type_sorted == "sys")
        is_int_s = (type_sorted == "int")
        is_pal_s = (type_sorted == "pal")
        is_nonexc_s = (type_sorted == "nonexc")
        is_nxs_s = (type_sorted == "nxs")
        is_nxp_s = (type_sorted == "nxp")

        # 95 % uncertainty band. Default (stedinger_band None): the
        # order-statistic SAMPLING envelope under the fitted null --
        # beta(i, n - i + 1) for i = 1..n in F-space, mapped through the
        # fitted inverse CDF. This is the proper acceptance region for the
        # plotted order statistics and the resampling-philosophy companion to
        # the parametric-bootstrap frequency curve.
        #
        # v4.14.2 G12: when stedinger_band = {"n_eff", "alpha"} is supplied,
        # the envelope is instead the Stedinger (1983) CLOSED-FORM confidence
        # band evaluated at the plotted positions and rendered on the Q-Q
        # axes -- the SAME bounds drawn in the Stedinger frequency-curve
        # figure, re-expressed against the theoretical quantile -- so the Q-Q
        # panel is consistent with that figure. This CHANGES what the band
        # means: parameter-estimation uncertainty in the fitted quantile (a
        # confidence band on the model), NOT order-statistic scatter. The
        # AD/KS box stays the independent goodness-of-fit evidence either way.
        if stedinger_band is None:
            ranks_arr = np.arange(1, s_obs + 1)
            F_env_lo = betadist.ppf(0.025, ranks_arr, s_obs - ranks_arr + 1)
            F_env_hi = betadist.ppf(0.975, ranks_arr, s_obs - ranks_arr + 1)
            Q_env_lo = np.exp(p3_quantile_array(mu, sg, gm, 1.0 - F_env_lo))
            Q_env_hi = np.exp(p3_quantile_array(mu, sg, gm, 1.0 - F_env_hi))
            F_env_med = (ranks_arr - 0.5) / s_obs
            Q_env_med = np.exp(p3_quantile_array(mu, sg, gm, 1.0 - F_env_med))
            band_x, band_lo, band_hi = Q_env_med, Q_env_lo, Q_env_hi
            band_label = "95 % sampling envelope"
        else:
            # Sweep the empirical plotting-position probabilities densely so
            # the band is the Stedinger CI AT the observed positions, on the
            # same footing as the points. Its central column is
            # exp(mu + K_p sigma) = the theoretical quantile, so the band is
            # centred on y = x by construction.
            _p_obs = 1.0 - F_emp_sorted
            _p_lo = max(float(_p_obs.min()) * 0.9, 1e-6)
            _p_hi = min(float(_p_obs.max()) * 1.1, 0.999)
            _p_grid = np.exp(np.linspace(np.log(_p_lo), np.log(_p_hi), 240))
            _sted = stedinger_ci_quantiles(mu, sg, gm, 1.0 / _p_grid,
                                           n_eff=int(stedinger_band["n_eff"]),
                                           alpha=float(stedinger_band["alpha"]))
            _ord = np.argsort(_sted[:, 1])
            band_x = _sted[_ord, 1]
            band_lo = _sted[_ord, 0]
            band_hi = _sted[_ord, 2]
            band_label = "95% Stedinger\nconfidence interval"

        fig = plt.figure(figsize=(FIG_W_IN, FIG_H_IN))
        # v4.12.4 G4b/G4f: the axes occupy the upper part of the taller
        # default canvas; the band below them hosts the x-label and the
        # two-column bottom legend. At the 89 x 122 mm default the plotted
        # area is slightly TALLER than the v4.12.3 89 x 90 mm layout
        # (2.76 in vs 2.65 in) -- the height freed by moving the legend
        # out of the axes is returned to the data region.
        ax  = fig.add_axes([0.183, 0.292, 0.777, 0.613])

        lo = min(Q_obs_sorted.min(), Q_theo.min(), band_lo.min()) * 0.6
        hi = max(Q_obs_sorted.max(), Q_theo.max(), band_hi.max()) * 1.5

        ax.fill_between(band_x, band_lo, band_hi,
                        color=COLOR_BAND, alpha=0.85, linewidth=0,
                        zorder=1, label=band_label)
        ax.plot(band_x, band_lo, color=COLOR_BAND_ED, linewidth=0.5,
                alpha=0.7, zorder=1.5)
        ax.plot(band_x, band_hi, color=COLOR_BAND_ED, linewidth=0.5,
                alpha=0.7, zorder=1.5)
        ax.plot([lo, hi], [lo, hi], color=COLOR_REF, linestyle="--",
                linewidth=0.65, zorder=2, label=r"$y = x$")
        ax.scatter(Q_theo[is_sys_s], Q_obs_sorted[is_sys_s],
                   s=14, marker="o", facecolor="white", edgecolor=COLOR_SYS,
                   linewidths=0.65, zorder=4, label="Systematic")
        ax.scatter(Q_theo[is_int_s], Q_obs_sorted[is_int_s],
                   s=15, marker="s", facecolor=COLOR_INT, edgecolor=COLOR_INT_E,
                   linewidths=0.4, zorder=5, label="Interval (conditional mean)")
        # v4.12.1 G1: palaeoflood pseudo-observation (same d5 caveat).
        if is_pal_s.any():
            # v4.12.4 G4e: same white-faced enlarged styling as the
            # frequency-curve diamond.
            ax.scatter(Q_theo[is_pal_s], Q_obs_sorted[is_pal_s],
                       s=22, marker="D", facecolor=COLOR_PALEO_FACE,
                       edgecolor=COLOR_PALEO_E, linewidths=0.8, zorder=5.5,
                       label="Palaeoflood (conditional mean)")
        # v4.11.0 N4: non-exceedance pseudo-observations (conditional means;
        # see docstring d5 caveat). v4.12.3 G3b: split by perception-threshold
        # class when the mask is supplied; legacy single series otherwise.
        if n_nonexc > 0:
            if is_nonexc_s.any():
                ax.scatter(Q_theo[is_nonexc_s], Q_obs_sorted[is_nonexc_s],
                           s=16, marker="v", facecolor=COLOR_NONEXC,
                           edgecolor=COLOR_NONEXC_E, linewidths=0.4, zorder=5,
                           label="Non-exceedance (conditional mean)")
            if is_nxs_s.any():
                ax.scatter(Q_theo[is_nxs_s], Q_obs_sorted[is_nxs_s],
                           s=16, marker="v", facecolor=COLOR_NONEXC,
                           edgecolor=COLOR_NONEXC_E, linewidths=0.4, zorder=5,
                           label="Non-exceedance, systematic\n(conditional mean)")
            if is_nxp_s.any():
                # v4.13.1 G6a: dark-green palaeoflood-limit triangles.
                ax.scatter(Q_theo[is_nxp_s], Q_obs_sorted[is_nxp_s],
                           s=16, marker="v", facecolor=COLOR_NONEXC_PERC,
                           edgecolor=COLOR_NONEXC_PERC_E, linewidths=0.4, zorder=5.2,
                           label="Non-exceedance, palaeoflood\n(conditional mean)")

        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
        # v4.12.4 G4c: data-driven 1-2-5 tick ladders spanning the FULL
        # plotted range on both axes (the fixed v4.10.3 sets left everything
        # below 100 m^3/s unlabelled on records with small peaks). The
        # x-axis keeps the v4.10.3 collision-avoidance idea by using the
        # sparser alternating 1-3 subset (labels >= ~0.48 decades apart);
        # the minor-tick locator below still marks every intermediate value.
        _ladder_y = [m * (10.0 ** e) for e in range(-3, 9) for m in (1, 2, 5)]
        ticks_qq = [t for t in _ladder_y if lo <= t <= hi]
        _ladder_x = [m * (10.0 ** e) for e in range(-3, 9) for m in (1, 3)]
        xticks_qq = [t for t in _ladder_x if lo <= t <= hi]
        # v4.12.5 G5a: thousands separator on the x-axis labels, consistent
        # with the y-axis (the v4.10.3 comma-free x set existed to shorten
        # horizontal labels; the G4c 1-3 ladder keeps >= ~0.48 decade
        # spacing, so the wider comma'd labels still cannot collide).
        ax.set_xticks(xticks_qq); ax.set_xticklabels([f"{t:,g}" for t in xticks_qq])
        ax.set_yticks(ticks_qq); ax.set_yticklabels([f"{t:,g}" for t in ticks_qq])
        ax.set_xlabel(r"Theoretical  $Q$  (m$^{3}\,$s$^{-1}$)")
        ax.set_ylabel(r"Observed  $Q$  (m$^{3}\,$s$^{-1}$)")
        ax.yaxis.set_minor_locator(LogLocator(base=10, subs=(2,3,4,5,6,7,8,9), numticks=20))
        ax.xaxis.set_minor_locator(LogLocator(base=10, subs=(2,3,4,5,6,7,8,9), numticks=20))
        ax.tick_params(axis="both", which="minor", length=1.5, width=0.4)
        ax.grid(True, which="major", linestyle=":", linewidth=0.4,
                color=COLOR_GRID, alpha=0.85)
        ax.set_axisbelow(True)
        ax.set_aspect("equal", adjustable="box")
        # v4.13.2 G7b: anchor the square axes to the TOP of the rect so the
        # Q-Q axes top edge coincides with the frequency-curve axes top edge
        # on a shared canvas (grid-aligned mosaics).
        ax.set_anchor("N")

        if gof is not None:
            gof_txt = ("Anderson\u2013Darling\n"
                       rf"   $A^{{2}}$ = {gof['AD_obs']:.3f},  $p$ = {gof['p_AD']:.2f}" + "\n"
                       "Kolmogorov\u2013Smirnov\n"
                       rf"   $D$ = {gof['KS_obs']:.3f},  $p$ = {gof['p_KS']:.2f}" + "\n"
                       rf"$n_{{\mathrm{{obs}}}}$ = {gof['n_obs_for_gof']},  "
                       rf"$M$ = {M_GOF}")
            ax.text(0.035, 0.965, gof_txt, transform=ax.transAxes,
                    fontsize=6.0, va="top", ha="left", linespacing=1.4,
                    bbox=dict(boxstyle="round,pad=0.40",
                              facecolor="white", edgecolor="#bbbbbb", linewidth=0.4))

        # v4.12.4 G4b: two-column legend beneath the axes (shared helper);
        # the in-axes legend covered data, on the Q-Q panel in particular.
        _finalise_bottom_legend(fig, ax, ncol=2)

        paths = _save_triple(fig, basename, outdir)
        plt.close(fig)
        return paths



    # -----------------------------------------------------------------------------
    # 13b. Two-panel publication mosaics (v4.14.1 G11)
    # -----------------------------------------------------------------------------
    #
    # Composes the manuscript mosaics on the Nature / Science / PNAS double
    # column directly from the panels written by THIS run (which is why
    # --mosaics requires --figure-bbox full: the G7c fixed canvas, whose axes
    # tops and legend tops G7b/G8b align across panels, is what makes the
    # composition register). Panels are placed at native scale -- never
    # resampled -- separated by a 5 mm gutter (89 + 5 + 89 = 183 mm at the
    # default panel width). Three formats per mosaic mirror the panel formats:
    # a 600 dpi PNG raster composite, a vector PDF (the panel PDFs are placed
    # by translation and the labels added as embedded TrueType text), and an
    # editable SVG (nested-svg composition with per-panel namespaced ids).
    #
    # Panel labels (author-requested convention): bold LOWER-CASE a / b, each
    # anchored with its typographic origin ON the panel's y-axis spine --
    # directly above the corner where the x- and y-axes converge -- and its
    # baseline on the SAME text line as the top-axis title 'Annual exceedance
    # probability'. Both anchors are MEASURED from the rendered frequency-
    # curve panel at run time (_mosaic_measure_anchors): the spine as the
    # darkest tall column in the left strip between the axes edges, and the
    # title baseline as the bottom of the topmost dark text run in the
    # central top strip minus the descent of the resolved font at the title's
    # 7.5 pt size. The measurement therefore tracks the actual rendering font
    # (the pipeline's Helvetica -> Arial -> DejaVu Sans chain), with the
    # DejaVu-measured constants below as a defensive fallback.
    #
    # Dependencies: Pillow (a matplotlib dependency) for the raster
    # composition and the anchor measurement; pypdf (OPTIONAL) for the
    # vector-PDF composition -- if it is not importable the PDF mosaics are
    # skipped with a RuntimeWarning and the PNG / SVG mosaics are still
    # written. No numerical output depends on anything in this section.

    _MM2PT = 72.0 / _MM_PER_IN
    MOSAIC_GAP_MM = 5.0           # gutter between the two panels
    MOSAIC_LABEL_PT = 9.5         # bold panel-letter size
    _MOSAIC_AEP_TITLE_PT = 7.5    # the top-axis title size set by the builders
    # Fallback anchors measured on the 600 dpi DejaVu render of the 89 x 115 mm
    # default canvas (y-axis spine column 383 px; AEP-title baseline 150 px).
    _MOSAIC_SPINE_X_MM_DEFAULT = 383 / 600 * _MM_PER_IN
    _MOSAIC_BASELINE_MM_DEFAULT = 150 / 600 * _MM_PER_IN
    # Same preference chain as _configure_matplotlib's font.sans-serif.
    _MOSAIC_FONT_PREF = ["Helvetica", "Arial", "DejaVu Sans"]


    def _mosaic_font_path(weight: str) -> str:
        """Resolve the label font through the pipeline's preference chain."""
        from matplotlib import font_manager as _fm
        return _fm.findfont(_fm.FontProperties(family=_MOSAIC_FONT_PREF,
                                               weight=weight))


    def _mosaic_measure_anchors(panel_png: str, dpi: int) -> tuple[float, float]:
        """Measure (spine_x_mm, baseline_mm) from a frequency-curve panel render.

        See the section comment block for the definitions. Falls back to the
        DejaVu-measured defaults when detection looks implausible (the sanity
        windows assume a canvas near the 89 x 115 mm default)."""
        from PIL import Image, ImageFont
        try:
            g = np.asarray(Image.open(panel_png).convert("L"))
            Hp, Wp = g.shape
            # (a) topmost dark-row run in the central top strip = the AEP title.
            strip = g[: int(0.12 * Hp), int(0.28 * Wp): int(0.76 * Wp)]
            idx = np.where((strip < 100).any(axis=1))[0]
            t1 = idx[0]
            for i in idx:
                if i <= t1 + 1:
                    t1 = i
                else:
                    break
            reg = ImageFont.truetype(_mosaic_font_path("normal"),
                                     int(round(_MOSAIC_AEP_TITLE_PT / 72 * dpi)))
            descent = reg.getmetrics()[1]
            baseline_mm = (t1 - descent) / dpi * _MM_PER_IN
            # (b) y-axis spine: darkest tall column between the axes top and
            # bottom edges (rect [0.183, 0.292, 0.777, 0.613], as in the
            # builders).
            y0 = int((1 - 0.905) * Hp) + 20
            y1 = int((1 - 0.292) * Hp) - 20
            cols = (g[y0:y1, : int(0.35 * Wp)] < 100).mean(axis=0)
            spine_x_mm = int(np.argmax(cols)) / dpi * _MM_PER_IN
            if not (10.0 < spine_x_mm < 25.0 and 3.0 < baseline_mm < 10.0):
                raise ValueError("implausible anchor measurement")
            return spine_x_mm, baseline_mm
        except Exception:
            return _MOSAIC_SPINE_X_MM_DEFAULT, _MOSAIC_BASELINE_MM_DEFAULT


    def _mosaic_build_png(stem: str, a_base: str, b_base: str,
                          spine_mm: float, base_mm: float,
                          panel_w_mm: float, dpi: int) -> str:
        from PIL import Image, ImageDraw, ImageFont
        pa = Image.open(a_base + ".png").convert("RGB")
        pb = Image.open(b_base + ".png").convert("RGB")
        if pa.size != pb.size:
            raise ValueError(f"panel sizes differ: {pa.size} vs {pb.size}")
        w_pan, h_pan = pa.size

        def mm_px(mm: float) -> int:
            return int(round(mm / _MM_PER_IN * dpi))

        gap = mm_px(panel_w_mm + MOSAIC_GAP_MM) - w_pan
        canvas = Image.new("RGB", (2 * w_pan + gap, h_pan), "white")
        canvas.paste(pa, (0, 0))
        canvas.paste(pb, (w_pan + gap, 0))
        draw = ImageDraw.Draw(canvas)
        fnt = ImageFont.truetype(_mosaic_font_path("bold"),
                                 int(round(MOSAIC_LABEL_PT / 72 * dpi)))
        x_in, y_base = mm_px(spine_mm), mm_px(base_mm)
        draw.text((x_in, y_base), "a", font=fnt, fill="black", anchor="ls")
        draw.text((w_pan + gap + x_in, y_base), "b", font=fnt, fill="black",
                  anchor="ls")
        out = stem + ".png"
        canvas.save(out, dpi=(dpi, dpi))
        return out


    def _mosaic_label_overlay_pdf(spine_mm: float, base_mm: float,
                                  w_mm: float, h_mm: float, panel_w_mm: float):
        """A transparent matplotlib page of the mosaic size carrying only the
        bold a/b labels as vector TrueType text (fonttype 42, pipeline font
        chain). Returns a pypdf page object."""
        import io as _io
        from pypdf import PdfReader
        mpl.rcParams.update({"pdf.fonttype": 42, "font.family": "sans-serif",
                             "font.sans-serif": _MOSAIC_FONT_PREF})
        fig = plt.figure(figsize=(w_mm / _MM_PER_IN, h_mm / _MM_PER_IN))
        fig.patch.set_alpha(0.0)
        for lab, x_mm in (("a", spine_mm),
                          ("b", panel_w_mm + MOSAIC_GAP_MM + spine_mm)):
            fig.text(x_mm / w_mm, 1.0 - base_mm / h_mm, lab,
                     fontsize=MOSAIC_LABEL_PT, fontweight="bold",
                     va="baseline", ha="left", color="black")
        buf = _io.BytesIO()
        fig.savefig(buf, format="pdf")
        plt.close(fig)
        buf.seek(0)
        return PdfReader(buf).pages[0]


    def _mosaic_build_pdf(stem: str, a_base: str, b_base: str,
                          spine_mm: float, base_mm: float,
                          panel_w_mm: float, panel_h_mm: float) -> str:
        from pypdf import PdfReader, PdfWriter, Transformation
        from pypdf.generic import RectangleObject
        w_mm = 2.0 * panel_w_mm + MOSAIC_GAP_MM
        writer = PdfWriter()
        page = writer.add_blank_page(width=w_mm * _MM2PT,
                                     height=panel_h_mm * _MM2PT)
        pa = PdfReader(a_base + ".pdf").pages[0]
        pb = PdfReader(b_base + ".pdf").pages[0]
        page.merge_transformed_page(pa, Transformation().translate(tx=0, ty=0))
        page.merge_transformed_page(
            pb, Transformation().translate(
                tx=(panel_w_mm + MOSAIC_GAP_MM) * _MM2PT, ty=0))
        page.merge_page(_mosaic_label_overlay_pdf(spine_mm, base_mm,
                                                  w_mm, panel_h_mm, panel_w_mm))
        page.mediabox = RectangleObject((0, 0, w_mm * _MM2PT,
                                         panel_h_mm * _MM2PT))
        out = stem + ".pdf"
        with open(out, "wb") as fh:
            writer.write(fh)
        return out


    def _mosaic_panel_svg_fragment(path: str, prefix: str, x_pt: float,
                                   panel_w_mm: float, panel_h_mm: float) -> str:
        """Return the panel SVG as a nested <svg> fragment at x_pt, with every
        id (and its url()/href references) prefixed to avoid collisions."""
        import re as _re
        # v4.15.0 C16: the two files of the SVG mosaic were opened and left for
        # the interpreter to close (a ResourceWarning with warnings as errors).
        with open(path, "r", encoding="utf-8") as _fh:
            t = _fh.read()
        t = _re.sub(r"<\?xml[^>]*\?>\s*", "", t)
        t = _re.sub(r"<!DOCTYPE[^>]*>\s*", "", t)
        t = _re.sub(r'id="([^"]+)"', lambda m: f'id="{prefix}{m.group(1)}"', t)
        t = _re.sub(r'href="#([^"]+)"',
                    lambda m: f'href="#{prefix}{m.group(1)}"', t)
        t = _re.sub(r'url\(#([^)]+)\)',
                    lambda m: f'url(#{prefix}{m.group(1)})', t)
        m = _re.search(r"<svg\b[^>]*>", t, _re.S)
        vb = _re.search(r'viewBox="([^"]+)"', m.group(0)).group(1)
        new_root = (f'<svg x="{x_pt:.3f}" y="0" '
                    f'width="{panel_w_mm * _MM2PT:.3f}" '
                    f'height="{panel_h_mm * _MM2PT:.3f}" viewBox="{vb}" '
                    f'xmlns="http://www.w3.org/2000/svg" '
                    f'xmlns:xlink="http://www.w3.org/1999/xlink">')
        return t[:m.start()] + new_root + t[m.end():]


    def _mosaic_build_svg(stem: str, a_base: str, b_base: str,
                          spine_mm: float, base_mm: float,
                          panel_w_mm: float, panel_h_mm: float) -> str:
        frag_a = _mosaic_panel_svg_fragment(a_base + ".svg", "pa-", 0.0,
                                            panel_w_mm, panel_h_mm)
        frag_b = _mosaic_panel_svg_fragment(
            b_base + ".svg", "pb-", (panel_w_mm + MOSAIC_GAP_MM) * _MM2PT,
            panel_w_mm, panel_h_mm)
        w_mm = 2.0 * panel_w_mm + MOSAIC_GAP_MM
        W_PT, H_PT = w_mm * _MM2PT, panel_h_mm * _MM2PT
        base_y = base_mm * _MM2PT              # SVG text y is the baseline
        labels = "".join(
            f'<text x="{x_mm * _MM2PT:.3f}" y="{base_y:.3f}" '
            f'font-family="Helvetica, Arial, DejaVu Sans, sans-serif" '
            f'font-weight="bold" font-size="{MOSAIC_LABEL_PT}" '
            f'fill="#000000">{lab}</text>'
            for lab, x_mm in (("a", spine_mm),
                              ("b", panel_w_mm + MOSAIC_GAP_MM + spine_mm)))
        doc = (f'<?xml version="1.0" encoding="utf-8" standalone="no"?>\n'
               f'<svg xmlns="http://www.w3.org/2000/svg" '
               f'xmlns:xlink="http://www.w3.org/1999/xlink" '
               f'width="{w_mm:g}mm" height="{panel_h_mm:g}mm" '
               f'viewBox="0 0 {W_PT:.3f} {H_PT:.3f}">\n'
               f'<rect x="0" y="0" width="{W_PT:.3f}" height="{H_PT:.3f}" '
               f'fill="#ffffff"/>\n{frag_a}\n{frag_b}\n{labels}\n</svg>\n')
        out = stem + ".svg"
        with open(out, "w", encoding="utf-8") as _fh:
            _fh.write(doc)
        return out


    def build_mosaics(outdir: str, file_tag: str, include_stedinger: bool,
                      panel_w_mm: float, panel_h_mm: float) -> dict:
        """v4.14.1 G11: compose the two-panel mosaics from this run's panels.

        Returns {mosaic_stem: {ext: path}} for everything written. The PDF
        format is skipped (with a RuntimeWarning, once) when pypdf is not
        importable; missing panel files skip the affected mosaic with a
        warning. See the section comment block for conventions."""
        dpi = int(round(float(mpl.rcParams.get("savefig.dpi", 600))))
        qq_boot = os.path.join(outdir,
                               f"figure2_quantile_quantile_diagnostic_{file_tag}")
        # v4.14.2 G12: pair the Stedinger mosaic with the Stedinger-consistent
        # Q-Q (closed-form band, matching the Stedinger frequency curve) when
        # that panel exists; fall back to the sampling-envelope Q-Q otherwise.
        qq_sted = os.path.join(
            outdir, f"figure2_quantile_quantile_diagnostic_stedinger_{file_tag}")
        if not os.path.isfile(qq_sted + ".png"):
            qq_sted = qq_boot
        combos = {
            f"mosaic_bootstrap_ci_qq_{file_tag}": (
                os.path.join(outdir,
                             f"figure_bootstrap_confidence_interval_{file_tag}"),
                qq_boot),
        }
        if include_stedinger:
            combos[f"mosaic_stedinger_ci_qq_{file_tag}"] = (
                os.path.join(outdir,
                             f"figure_stedinger_confidence_interval_{file_tag}"),
                qq_sted)

        try:
            import pypdf  # noqa: F401 -- availability probe only
            have_pypdf = True
        except ImportError:
            have_pypdf = False
            warnings.warn(
                "pypdf is not installed; the vector-PDF mosaics are skipped "
                "(the PNG and SVG mosaics are still written). Install pypdf "
                "to enable them.", RuntimeWarning)

        written: dict = {}
        anchors = None
        for stem, (a_base, b_base) in combos.items():
            missing = [f"{b}.{e}" for b in (a_base, b_base)
                       for e in ("png", "pdf", "svg")
                       if not os.path.isfile(f"{b}.{e}")]
            if missing:
                warnings.warn(f"Mosaic {stem} skipped; missing panel "
                              f"file(s): {missing}", RuntimeWarning)
                continue
            if anchors is None:
                anchors = _mosaic_measure_anchors(a_base + ".png", dpi)
            spine_mm, base_mm = anchors
            out_stem = os.path.join(outdir, stem)
            paths = {"png": _mosaic_build_png(out_stem, a_base, b_base,
                                              spine_mm, base_mm,
                                              panel_w_mm, dpi)}
            if have_pypdf:
                paths["pdf"] = _mosaic_build_pdf(out_stem, a_base, b_base,
                                                 spine_mm, base_mm,
                                                 panel_w_mm, panel_h_mm)
            paths["svg"] = _mosaic_build_svg(out_stem, a_base, b_base,
                                             spine_mm, base_mm,
                                             panel_w_mm, panel_h_mm)
            written[stem] = paths
            for _p in paths.values():                    # v4.15.1 C2
                _note_written(_p)
        return written


    # -----------------------------------------------------------------------------
    # 13c. Excel (.xlsx) workbook export (v4.10.4)
    # -----------------------------------------------------------------------------

    def write_xlsx_outputs(outdir: str,
                           quant_csv: str = "flood_frequency_quantiles_toro.csv",
                           diag_csv: str = "flood_frequency_diagnostics_toro.csv",
                           xlsx_name: str = "flood_frequency_results_toro.xlsx",
                           station_label: str = "Toro (N.2062)",
                           station_longname: str = ("Toro gauging station "
                                                    "(N.2062), Duero River"),
                           show_manuscript_line: bool = True,
                           provenance: dict | None = None,
                           method: list | None = None) -> str:
        """v4.10.4: assemble a formatted multi-sheet .xlsx workbook from the two
        result CSVs the pipeline already wrote, so every tabular output is also
        available in spreadsheet form.

        Sheets:
          * 'Design quantiles'  -- T, AEP, central Q, bootstrap 95 % CI (lo /
            median / hi), Stedinger 95 % CI (lo / hi), and CI widths;
          * 'MGBT sensitivity'  -- screened vs unscreened design quantiles and
            their % change (present only if the sensitivity run was done);
          * 'Diagnostics'       -- the full scalar diagnostics key/value table;
          * 'Read me'           -- provenance, units, sheet guide, key caveat.

        Derived quantities (annual exceedance probability = 100 / T, the CI
        widths, and the MGBT % change) are written as Excel FORMULAS so they
        recalculate if a result cell is edited. The fitted quantiles and CI
        bounds are EMA / parametric-bootstrap / Stedinger outputs and are written
        as values; their provenance is recorded on the 'Read me' sheet. Returns
        the workbook path. The formula cells are written without cached values:
        Excel and LibreOffice compute them when the workbook is opened, and a
        program that does not calculate (pandas, a file viewer) shows them
        empty.

        v4.15.0: `provenance` (C10), when given, is written to a last sheet
        'Provenance' and to the document properties; no other cell depends on
        it. The discharge columns take a number format with more decimals when
        the flows are small (C8); a table written with --skip-bootstrap gets a
        workbook without the bootstrap columns (C6); and a text that begins
        with '=' is stored as text (C11).

        v4.15.1 D1: `method`, when given, is the run in words
        (_method_statements). It is written to the sheet 'Read me' below
        the rows of v4.15.0, which keep their places and their texts.

        v4.11.0 N2: station identity is parameterised (station_label /
        station_longname feed the sheet titles; show_manuscript_line gates the
        Toro-manuscript provenance row, which is only meaningful under the
        default Toro identity). The CSV names referenced on the Read-me sheet
        follow quant_csv / diag_csv. The negative-skew "key caveat" paragraph
        is now emitted only when the archived gamma_skew is in fact negative
        (it is a property of the fitted record, not of the workbook format);
        a neutral upper-tail note is written otherwise. Defaults reproduce the
        legacy Toro workbook apart from the version string.
        """
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        qpath = os.path.join(outdir, quant_csv)
        dpath = os.path.join(outdir, diag_csv)
        qdf = pd.read_csv(qpath)
        ddf = pd.read_csv(dpath)
        dser = ddf.set_index("key")["value"]
        has_sted = "Q_0p025_stedinger_cms" in qdf.columns

        # ---- styling helpers --------------------------------------------------
        FONT = "Arial"
        HDR_FILL = PatternFill("solid", fgColor="1F4E79")
        TITLE_FILL = PatternFill("solid", fgColor="D9E2EF")
        ALT_FILL = PatternFill("solid", fgColor="EDF2F8")
        thin = Side(style="thin", color="CCCCCC")
        BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

        def hdr(cell, text):
            cell.value = text
            cell.font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
            cell.fill = HDR_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center",
                                       wrap_text=True)
            cell.border = BORDER

        def val(cell, value, *, numfmt=None, bold=False, fill=None,
                align="center"):
            cell.value = value
            cell.font = Font(name=FONT, bold=bold, size=10)
            cell.alignment = Alignment(horizontal=align, vertical="center")
            cell.border = BORDER
            if numfmt:
                cell.number_format = numfmt
            if fill:
                cell.fill = fill

        def title(ws, text, ncols):
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
            c = ws.cell(row=1, column=1, value=text)
            _force_text(c)                           # v4.15.0 C11
            c.font = Font(name=FONT, bold=True, size=12, color="1F4E79")
            c.alignment = Alignment(horizontal="left", vertical="center")
            c.fill = TITLE_FILL
            ws.row_dimensions[1].height = 20

        wb = Workbook()

        # ---- Sheet 1: Design quantiles ---------------------------------------
        ws = wb.active
        ws.title = "Design quantiles"
        # v4.15.0 C6: the bootstrap columns are absent under --skip-bootstrap
        # (through v4.14.3 the export then failed). C8: number format of the
        # discharge cells ('#,##0' whenever every quantile is at least 100).
        has_boot = "Q_0p025_bootstrap_cms" in qdf.columns
        QF = _flow_number_format(
            qdf[[c for c in qdf.columns if c.startswith("Q_")]].to_numpy())
        headers = ["Return period T (yr)", "Annual exceedance prob. (%)",
                   "Central Q (m\u00b3/s)"]
        if has_boot:
            headers += [
                   "Bootstrap 2.5% (m\u00b3/s)", "Bootstrap median (m\u00b3/s)",
                   "Bootstrap 97.5% (m\u00b3/s)", "Bootstrap 95% CI width (m\u00b3/s)"]
        if has_sted:
            headers += ["Stedinger 2.5% (m\u00b3/s)", "Stedinger 97.5% (m\u00b3/s)",
                        "Stedinger 95% CI width (m\u00b3/s)"]
        ncol = len(headers)
        title(ws, f"{station_label} \u2014 LP-III / EMA design quantiles with 95% confidence intervals", ncol)
        for j, h in enumerate(headers, start=1):
            hdr(ws.cell(row=2, column=j), h)
        r0 = 3
        for i in range(len(qdf)):
            r = r0 + i
            T = float(qdf["return_period_yr"].iloc[i])
            fill = ALT_FILL if i % 2 else None
            val(ws.cell(row=r, column=1), T, numfmt="0.#", fill=fill)
            val(ws.cell(row=r, column=2), f"=100/A{r}", numfmt='0.0"%"', fill=fill)
            val(ws.cell(row=r, column=3), float(qdf["Q_central_cms"].iloc[i]), numfmt=QF, fill=fill)
            _c = 4
            if has_boot:
                val(ws.cell(row=r, column=4), float(qdf["Q_0p025_bootstrap_cms"].iloc[i]), numfmt=QF, fill=fill)
                val(ws.cell(row=r, column=5), float(qdf["Q_0p50_bootstrap_cms"].iloc[i]), numfmt=QF, fill=fill)
                val(ws.cell(row=r, column=6), float(qdf["Q_0p975_bootstrap_cms"].iloc[i]), numfmt=QF, fill=fill)
                val(ws.cell(row=r, column=7), f"=F{r}-D{r}", numfmt=QF, fill=fill)
                _c = 8
            if has_sted:
                _lo, _hi = get_column_letter(_c), get_column_letter(_c + 1)
                val(ws.cell(row=r, column=_c), float(qdf["Q_0p025_stedinger_cms"].iloc[i]), numfmt=QF, fill=fill)
                val(ws.cell(row=r, column=_c + 1), float(qdf["Q_0p975_stedinger_cms"].iloc[i]), numfmt=QF, fill=fill)
                val(ws.cell(row=r, column=_c + 2), f"={_hi}{r}-{_lo}{r}", numfmt=QF, fill=fill)
        ws.freeze_panes = "A3"
        widths = [16, 16, 14, 15, 16, 15, 18, 15, 16, 18]
        for j in range(1, ncol + 1):
            ws.column_dimensions[get_column_letter(j)].width = widths[j - 1]
        ws.row_dimensions[2].height = 42

        # ---- Sheet 2: MGBT sensitivity ---------------------------------------
        sens_keys = [k for k in dser.index if str(k).startswith("Q_T")
                     and str(k).endswith("_screened_vs_unscreened_cms")]
        if str(dser.get("mgbt_sensitivity_computed", "0")) in ("1", "1.0") and sens_keys:
            ws2 = wb.create_sheet("MGBT sensitivity")
            h2 = ["Return period T (yr)", "Q with MGBT screen (m\u00b3/s)",
                  "Q without MGBT screen (m\u00b3/s)", "Change vs screened (%)"]
            title(ws2, "MGBT low-outlier sensitivity \u2014 design quantiles with vs without the PILF screen", len(h2))
            for j, h in enumerate(h2, start=1):
                hdr(ws2.cell(row=2, column=j), h)
            def _Tval(k):
                s = str(k)[3:].split("_")[0]
                try:
                    return float(s)
                except ValueError:
                    return float("inf")
            rr = 3
            for k in sorted(sens_keys, key=_Tval):
                T = _Tval(k)
                scr, unscr = (float(x) for x in str(dser[k]).split(";"))
                fill = ALT_FILL if (rr - 3) % 2 else None
                val(ws2.cell(row=rr, column=1), T, numfmt="0.#", fill=fill)
                val(ws2.cell(row=rr, column=2), scr, numfmt=QF, fill=fill)
                val(ws2.cell(row=rr, column=3), unscr, numfmt=QF, fill=fill)
                val(ws2.cell(row=rr, column=4), f"=(C{rr}/B{rr}-1)*100",
                    numfmt='+0.0"%";\\-0.0"%"', fill=fill)
                rr += 1
            # Summary lines below the table.
            rr += 1
            def _g(key):
                try:
                    return float(dser[key])
                except (KeyError, ValueError):
                    return None
            gscr = _g("gamma_skew"); guns = _g("gamma_unscreened")
            bscr = dser.get("lp3_upper_bound_cms", "")
            buns = dser.get("lp3_upper_bound_unscreened_cms", "")
            for label, value, fmt in [
                ("Skew (screened)", gscr, "0.000"),
                ("Skew (unscreened)", guns, "0.000"),
                ("LP-III upper bound, screened (m\u00b3/s)", bscr, "#,##0"),
                ("LP-III upper bound, unscreened (m\u00b3/s)", buns, "#,##0"),
                ("PILFs flagged by MGBT", _g("n_pilfs_flagged"), "0"),
            ]:
                val(ws2.cell(row=rr, column=1), label, bold=True, align="left")
                ctgt = ws2.cell(row=rr, column=2)
                try:
                    val(ctgt, float(value), numfmt=fmt, align="center")
                except (TypeError, ValueError):
                    val(ctgt, str(value), align="center")
                rr += 1
            ws2.freeze_panes = "A3"
            for j, w in enumerate([16, 22, 24, 20], start=1):
                ws2.column_dimensions[get_column_letter(j)].width = w
            ws2.row_dimensions[2].height = 42

        # ---- Sheet 2b: Skew-treatment sensitivity (v4.12.0 S2) ----------------
        # Present only when the run was made under --fix-skew (the diagnostics
        # then carry the adopted-vs-LP3 comparison rows). Legacy workbooks are
        # unchanged.
        skew_keys = [k for k in dser.index if str(k).startswith("Q_T")
                     and str(k).endswith(
                         "_adopted_vs_lp3screened_vs_lp3unscreened_cms")]
        if skew_keys:
            wsS = wb.create_sheet("Skew sensitivity")
            hS = ["Return period T (yr)",
                  "Q adopted, fixed skew (m\u00b3/s)",
                  "Q LP-III screened (m\u00b3/s)", "Change vs adopted (%)",
                  "Q LP-III unscreened (m\u00b3/s)", "Change vs adopted (%)"]
            title(wsS, "Skew-treatment sensitivity \u2014 adopted fixed-skew fit vs LP-III station-skew fits", len(hS))
            for j, h in enumerate(hS, start=1):
                hdr(wsS.cell(row=2, column=j), h)
            def _TvalS(k):
                s = str(k)[3:].split("_")[0]
                try:
                    return float(s)
                except ValueError:
                    return float("inf")
            rr = 3
            for k in sorted(skew_keys, key=_TvalS):
                T = _TvalS(k)
                qa, qs, qu = (float(x) for x in str(dser[k]).split(";"))
                fill = ALT_FILL if (rr - 3) % 2 else None
                val(wsS.cell(row=rr, column=1), T, numfmt="0.#", fill=fill)
                val(wsS.cell(row=rr, column=2), qa, numfmt=QF, fill=fill)
                val(wsS.cell(row=rr, column=3), qs, numfmt=QF, fill=fill)
                val(wsS.cell(row=rr, column=4), f"=(C{rr}/B{rr}-1)*100",
                    numfmt='+0.0"%";\\-0.0"%"', fill=fill)
                val(wsS.cell(row=rr, column=5), qu, numfmt=QF, fill=fill)
                val(wsS.cell(row=rr, column=6), f"=(E{rr}/B{rr}-1)*100",
                    numfmt='+0.0"%";\\-0.0"%"', fill=fill)
                rr += 1
            rr += 1
            for label, key, fmt in [
                ("Adopted fixed skew", "gamma_fixed_value", "0.000"),
                ("LP-III station skew (screened)",
                    "gamma_lp3_station_screened", "0.000"),
                ("LP-III upper bound, screened (m\u00b3/s)",
                    "lp3_station_screened_upper_bound_cms", "#,##0"),
                ("LP-III station skew (unscreened)",
                    "gamma_lp3_station_unscreened", "0.000"),
                ("LP-III upper bound, unscreened (m\u00b3/s)",
                    "lp3_station_unscreened_upper_bound_cms", "#,##0"),
            ]:
                val(wsS.cell(row=rr, column=1), label, bold=True, align="left")
                ctgt = wsS.cell(row=rr, column=2)
                raw = dser.get(key, "")
                try:
                    val(ctgt, float(raw), numfmt=fmt, align="center")
                except (TypeError, ValueError):
                    val(ctgt, str(raw), align="center")
                rr += 1
            wsS.freeze_panes = "A3"
            for j, w in enumerate([16, 24, 22, 20, 24, 20], start=1):
                wsS.column_dimensions[get_column_letter(j)].width = w
            wsS.row_dimensions[2].height = 42

        # ---- Sheet 3: Diagnostics --------------------------------------------
        ws3 = wb.create_sheet("Diagnostics")
        title(ws3, "Run diagnostics and provenance", 2)
        hdr(ws3.cell(row=2, column=1), "Parameter")
        hdr(ws3.cell(row=2, column=2), "Value")
        rr = 3
        for k, v in dser.items():
            if str(k).startswith("Q_T") and str(k).endswith("_screened_vs_unscreened_cms"):
                continue  # shown on the MGBT sensitivity sheet
            if str(k).startswith("Q_T") and str(k).endswith(
                    "_adopted_vs_lp3screened_vs_lp3unscreened_cms"):
                continue  # shown on the Skew sensitivity sheet (v4.12.0 S2)
            fill = ALT_FILL if (rr - 3) % 2 else None
            val(ws3.cell(row=rr, column=1), str(k), align="left", fill=fill)
            val(ws3.cell(row=rr, column=2), str(v), align="left", fill=fill)
            _force_text(ws3.cell(row=rr, column=1))      # v4.15.0 C11
            _force_text(ws3.cell(row=rr, column=2))
            rr += 1
        ws3.freeze_panes = "A3"
        ws3.column_dimensions["A"].width = 34
        ws3.column_dimensions["B"].width = 46

        # ---- Sheet 4: Read me -------------------------------------------------
        ws4 = wb.create_sheet("Read me")
        ws4.column_dimensions["A"].width = 110
        # v4.11.0 N2: the negative-skew caveat is a property of the FITTED
        # RECORD; emit it only when the archived skew is in fact negative.
        try:
            _gamma_val = float(dser.get("gamma_skew"))
        except (TypeError, ValueError):
            _gamma_val = float("nan")
        if math.isfinite(_gamma_val) and _gamma_val < 0:
            _caveat = ("Key caveat: the fitted skew is negative, so the LP-III is bounded above "
                       "(see 'LP-III upper bound' on the Diagnostics / MGBT sheets); if the bound sits "
                       "only a few percent above the largest observed peak, the upper-tail design "
                       "quantiles are compressed and conditional on that bound. See the technical "
                       "review for details.")
        else:
            _caveat = ("Note: the fitted skew is non-negative, so the LP-III upper tail is unbounded; "
                       "upper-tail design quantiles are extrapolations of the fitted distribution and "
                       "carry the usual tail-extrapolation uncertainty (see the CI columns).")
        notes = [
            (f"{station_longname} \u2014 flood-frequency results", True, 12),
        ]
        if show_manuscript_line:
            notes.append(("Manuscript_Toro_Zamora_v27, Section 3.2.3", False, 10))
        notes += [
            ("", False, 10),
            (f"Generated from the analysis result CSVs ({quant_csv}, "
             f"{diag_csv}) produced by ema_ffa (v{SCRIPT_VERSION}).", False, 10),
            ("", False, 10),
            ("Sheets:", True, 11),
            ("  \u2022 Design quantiles \u2014 LP-III/EMA design discharge Q(T) with the 95% "
             "parametric-bootstrap CI (2.5 / 50 / 97.5 percentiles) and the 95% Stedinger (1983) "
             "closed-form CI. Annual exceedance probability and CI widths are Excel formulas.", False, 10),
            ("  \u2022 MGBT sensitivity \u2014 design quantiles refit with the Grubbs\u2013Beck low-outlier "
             "(PILF) screen disabled, and the % change versus the screened fit.", False, 10),
            ("  \u2022 Diagnostics \u2014 fitted parameters, counts, convergence, RNG/seed provenance, "
             "goodness-of-fit statistics, and regime metadata.", False, 10),
            ("", False, 10),
            ("Units: discharge Q in m\u00b3/s; log-space parameters reported in both log10 (B17C/PeakFQ "
             "convention) and natural-log internals on the Diagnostics sheet.", False, 10),
            ("", False, 10),
            ("Provenance of values: the fitted quantiles and the bootstrap / Stedinger CI bounds are "
             "outputs of the EMA log-Pearson III fit, the parametric bootstrap, and the Stedinger "
             "closed form respectively; they cannot be recomputed inside the workbook and are stored "
             "as values. Only the derived columns (AEP = 100/T, CI widths, MGBT % change) are formulas.", False, 10),
            ("", False, 10),
            (_caveat, False, 10),
        ]
        # v4.12.0 S2: list the Skew-sensitivity sheet only when it exists.
        if skew_keys:
            _i_mgbt = next((i for i, nt in enumerate(notes)
                            if "MGBT sensitivity \u2014" in nt[0]), None)
            if _i_mgbt is not None:
                notes.insert(_i_mgbt + 1, (
                    "  \u2022 Skew sensitivity \u2014 adopted fixed-skew design "
                    "quantiles versus the LP-III station-skew fits (screened "
                    "and unscreened), with % change.", False, 10))
        # v4.15.1 D1: the run in words, below the rows of v4.15.0.
        if method:
            notes += [("", False, 10),
                      ("This run \u2014 method and limits:", True, 11)]
            notes += [(f"  \u2022 {item} \u2014 {statement}", False, 10)
                      for item, statement in method]
        for i, (text, bold, size) in enumerate(notes, start=1):
            c = ws4.cell(row=i, column=1, value=text)
            _force_text(c)                               # v4.15.0 C11
            c.font = Font(name=FONT, bold=bold, size=size,
                          color="1F4E79" if (bold and size >= 12) else "000000")
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

        # ---- Sheet 5: Provenance (v4.15.0 C10) --------------------------------
        # The last sheet, so that the sheets of v4.14.3 keep their positions.
        if provenance:
            ws5 = wb.create_sheet("Provenance")
            title(ws5, "Provenance of this run", 2)
            hdr(ws5.cell(row=2, column=1), "Item")
            hdr(ws5.cell(row=2, column=2), "Value")
            rr = 3
            for k, v in _provenance_rows(provenance):
                fill = ALT_FILL if (rr - 3) % 2 else None
                val(ws5.cell(row=rr, column=1), str(k), align="left", fill=fill)
                val(ws5.cell(row=rr, column=2), str(v), align="left", fill=fill)
                _force_text(ws5.cell(row=rr, column=1))
                _force_text(ws5.cell(row=rr, column=2))
                rr += 1
            ws5.freeze_panes = "A3"
            ws5.column_dimensions["A"].width = 34
            ws5.column_dimensions["B"].width = 90
            wb.properties.creator = (f"{provenance.get('script', SCRIPT_NAME)} "
                                     f"{provenance.get('script_version', SCRIPT_VERSION)}")
            wb.properties.title = f"{station_longname} - flood-frequency results"
            wb.properties.description = (
                f"Written by {provenance.get('script', SCRIPT_NAME)} "
                f"{provenance.get('script_version', SCRIPT_VERSION)}. Input: "
                f"{provenance.get('input_file')}, sheet "
                f"{provenance.get('input_sheet')}, SHA-256 "
                f"{provenance.get('input_sha256')}. Seed "
                f"{provenance.get('seed')}; bootstrap replicates "
                f"{provenance.get('bootstrap_replicates')}; goodness-of-fit "
                f"replicates {provenance.get('gof_replicates')}. Options and "
                f"library versions: sheet Provenance.")
            wb.properties.keywords = "Bulletin 17C; EMA; flood frequency"

        xpath = os.path.join(outdir, xlsx_name)
        wb.save(xpath)
        return xpath


    # -----------------------------------------------------------------------------
    # 13d. Run record, console and stop helpers (v4.15.0)
    # -----------------------------------------------------------------------------

    def _force_text(cell) -> None:
        """v4.15.0 C11: a text that begins with '=' (a station name, a regime
        label, an option) is stored as text, never as a formula. The formulas
        that the script itself writes do not pass through here."""
        if isinstance(cell.value, str) and cell.value.startswith("="):
            cell.data_type = "s"


    def _flow_number_format(values) -> str:
        """v4.15.0 C8: workbook number format for discharges. '#,##0' when every
        value is at least 100 m^3/s, as through v4.14.3; one more decimal for
        each power of ten below that, so that a small stream keeps three
        significant digits on the sheet. The cells hold the full values in
        either case."""
        v = np.asarray(values, dtype=float).ravel()
        v = v[np.isfinite(v) & (v > 0)]
        m = float(v.min()) if v.size else 100.0
        if m >= 100.0:
            return "#,##0"
        if m >= 10.0:
            return "#,##0.0"
        if m >= 1.0:
            return "#,##0.00"
        return "#,##0.000"


    # v4.15.0 C8: decimals of the discharges in the console tables. One decimal
    # when the smallest central quantile is at least 10 m^3/s, as through
    # v4.14.3; more for a small stream.
    _Q_DEC = 1


    def _set_console_decimals(values) -> None:
        global _Q_DEC
        v = np.asarray(values, dtype=float).ravel()
        v = v[np.isfinite(v) & (v > 0)]
        m = float(v.min()) if v.size else 10.0
        _Q_DEC = 1 if m >= 10.0 else (2 if m >= 1.0 else (3 if m >= 0.1 else 4))


    def _fq(x: float, width: int) -> str:
        """A discharge for a console table, right-aligned in `width`."""
        return f"{x:{width}.{_Q_DEC}f}"


    def _keep_console_printable() -> None:
        """v4.15.0 C7: a character that the console cannot encode (a station
        name with an accent on an ASCII or cp1252 stream, as when the output of
        a Windows run is redirected to a file) is written as a backslash
        escape. Through v4.14.3 it stopped the run at the banner, before
        anything was written. A stream that can encode the text is untouched."""
        for stream in (sys.stdout, sys.stderr):
            try:
                if getattr(stream, "errors", None) == "strict":
                    stream.reconfigure(errors="backslashreplace")
            except Exception:
                pass


    def _stop(message: str, code: int = 2) -> None:
        """v4.15.0 C5: end the run in plain words, with exit status 2."""
        print(f"\nERROR: {message}\nNothing was written.", file=sys.stderr)
        raise SystemExit(code)


    def _figure_font_note() -> str:
        """v4.15.0 C13: name the font that the figures use when neither
        Helvetica nor Arial is installed (the substitution was silent)."""
        try:
            from matplotlib import font_manager as _fm
            path = _fm.findfont(_fm.FontProperties(
                family=["Helvetica", "Arial", "DejaVu Sans"]))
            name = _fm.get_font(path).family_name
        except Exception:
            return ""
        if name in ("Helvetica", "Arial"):
            return ""
        return (f"neither Helvetica nor Arial is installed here; the figures "
                f"use {name}. Render the final artwork on a machine that has "
                f"one of the two.")


    def _file_sha256(path: str) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()


    def _library_versions() -> dict:
        import scipy as _scipy
        out = {"python": platform.python_version(), "numpy": np.__version__,
               "scipy": _scipy.__version__, "pandas": pd.__version__,
               "matplotlib": mpl.__version__}
        for name, mod in (("openpyxl", "openpyxl"), ("pypdf", "pypdf"),
                          ("Pillow", "PIL")):
            try:
                out[name] = str(__import__(mod).__version__)
            except Exception:
                out[name] = "not installed"
        return out


    def _run_provenance(args, input_sha256: str, input_bytes: int,
                        seed_boot_digest: str, seed_gof_digest: str,
                        return_periods) -> dict:
        """v4.15.0 C10: what is needed to repeat the run. File and folder paths
        are left out (they describe the machine, not the run); the input is
        identified by its name and SHA-256."""
        opts = {k: v for k, v in sorted(vars(args).items())
                if k not in ("xlsx", "outdir")}
        try:
            script_sha = _file_sha256(os.path.abspath(__file__))
        except Exception:
            script_sha = "unavailable"
        return {
            "script": SCRIPT_NAME,
            "script_version": SCRIPT_VERSION,
            "script_sha256": script_sha,
            "input_file": os.path.basename(args.xlsx),
            "input_sheet": args.sheet,
            "input_sha256": input_sha256,
            "input_bytes": int(input_bytes),
            "seed": int(args.seed),
            "seed_bootstrap_digest": seed_boot_digest,
            "seed_gof_digest": seed_gof_digest,
            "bootstrap_replicates": 0 if args.skip_bootstrap else int(args.B),
            "gof_replicates": 0 if args.skip_gof else int(args.M),
            "return_periods": [float(t) for t in return_periods],
            "options": opts,
            "libraries": _library_versions(),
            "platform": platform.platform(),
            "run_started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }


    def _provenance_rows(prov: dict) -> list:
        """Key/value rows of the Provenance sheet and of the console block."""
        rows = [
            ("Script", f"{prov['script']} {prov['script_version']}"),
            ("Script SHA-256", prov["script_sha256"]),
            ("Input file", prov["input_file"]),
            ("Input sheet", prov["input_sheet"]),
            ("Input SHA-256", prov["input_sha256"]),
            ("Input size (bytes)", prov["input_bytes"]),
            ("Seed", prov["seed"]),
            ("Seed digest, bootstrap", prov["seed_bootstrap_digest"]),
            ("Seed digest, goodness of fit", prov["seed_gof_digest"]),
            ("Bootstrap replicates", prov["bootstrap_replicates"]),
            ("Goodness-of-fit replicates", prov["gof_replicates"]),
            ("Return periods (years)",
             ", ".join(f"{t:g}" for t in prov["return_periods"])),
        ]
        rows += [(f"Option {k}", "" if v is None else v)
                 for k, v in prov["options"].items()]
        rows += [(f"Library {k}", v) for k, v in prov["libraries"].items()]
        rows += [("Platform", prov["platform"]),
                 ("Run started (UTC)", prov["run_started_utc"])]
        return rows


    def _print_provenance(prov: dict) -> None:
        print("\n[8] Provenance of this run")
        print(f"    Script    : {prov['script']} {prov['script_version']}  "
              f"(SHA-256 {prov['script_sha256']})")
        print(f"    Input     : {prov['input_file']}, sheet "
              f"'{prov['input_sheet']}', {prov['input_bytes']} bytes")
        print(f"    SHA-256   : {prov['input_sha256']}")
        print(f"    Seed      : {prov['seed']}  (bootstrap replicates "
              f"{prov['bootstrap_replicates']}, goodness-of-fit replicates "
              f"{prov['gof_replicates']})")
        print("    Options   : " + "; ".join(
            f"{k}={v}" for k, v in prov["options"].items()))
        print("    Libraries : " + ", ".join(
            f"{k} {v}" for k, v in prov["libraries"].items()))


    def _dir_state(folder: str) -> dict:
        """{file name: (size, modification time)} of a folder."""
        out = {}
        try:
            for name in os.listdir(folder):
                p = os.path.join(folder, name)
                if os.path.isfile(p):
                    st = os.stat(p)
                    out[name] = (st.st_size, st.st_mtime_ns)
        except OSError:
            pass
        return out


    def _write_run_record(path: str, prov: dict, outdir: str,
                          before: dict, extra: dict | None = None) -> None:
        """v4.15.0 C10 (--run-record): the provenance and the files that this
        run wrote, with their SHA-256, as JSON."""
        after = _dir_state(outdir)
        own = os.path.basename(path)
        files = []
        for name in sorted(after):
            if name == own or before.get(name) == after[name]:
                continue
            files.append({"file": name, "bytes": after[name][0],
                          "sha256": _file_sha256(os.path.join(outdir, name))})
        rec = dict(prov)
        rec["outputs"] = files
        if extra:        # v4.15.1 C2/D1: files expected, and the method
            rec.update(extra)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=2, ensure_ascii=False, default=str)
            fh.write("\n")


    # -----------------------------------------------------------------------------
    # 13e. The files of a run, and the run in words (v4.15.1)
    # -----------------------------------------------------------------------------
    # v4.15.1 C2. Every file of a run is required once its option asks for it,
    # except the PDF of a mosaic, which needs the pypdf package. Through v4.15.0
    # a file that could not be written ended the run in three different ways: a
    # workbook that could not be saved left a warning and exit status 0; a
    # mosaic whose panels were missing left a warning and exit status 0; a CSV
    # file, a figure or the run record left a traceback. Now every file written
    # is noted (_note_written), the files that the options ask for are listed
    # (_outputs_of_run), and a run that lacks a required file ends by naming
    # it, with exit status 3 (_close_run, called by main()).
    _FILES_WRITTEN: list = []     # names of the files that this run has written
    _RUN: dict = {}               # what _close_run() needs from the analysis
    EXIT_FILE_NOT_WRITTEN = 3


    def _note_written(path) -> None:
        _FILES_WRITTEN.append(os.path.basename(str(path)))


    def _outputs_of_run(args) -> list:
        """[(file name, required, note)]: the files that a run with these
        options writes, in the order in which it writes them."""
        tag = args.file_tag
        out = [(f"flood_frequency_quantiles_{tag}.csv", True, ""),
               (f"flood_frequency_diagnostics_{tag}.csv", True, "")]
        if not args.no_xlsx:
            out.append((f"flood_frequency_results_{tag}.xlsx", True, ""))
        if not args.no_figures and not args.skip_bootstrap:
            stems = []
            if not args.no_figure1:
                stems.append(f"figure1_flood_frequency_curve_{tag}")
            stems.append(f"figure_bootstrap_confidence_interval_{tag}")
            if not args.no_stedinger_ci:
                stems.append(f"figure_stedinger_confidence_interval_{tag}")
            stems.append(f"figure2_quantile_quantile_diagnostic_{tag}")
            if args.mosaics and not args.no_stedinger_ci:
                stems.append(
                    f"figure2_quantile_quantile_diagnostic_stedinger_{tag}")
            for stem in stems:
                out += [(f"{stem}.{ext}", True, "")
                        for ext in ("png", "pdf", "svg")]
            if args.mosaics:
                stems = [f"mosaic_bootstrap_ci_qq_{tag}"]
                if not args.no_stedinger_ci:
                    stems.append(f"mosaic_stedinger_ci_qq_{tag}")
                for stem in stems:
                    out += [(f"{stem}.png", True, ""),
                            (f"{stem}.pdf", False, "needs the pypdf package"),
                            (f"{stem}.svg", True, "")]
        if args.run_record:
            out.append((f"flood_frequency_run_{tag}.json", True, ""))
        return out


    # v4.15.1 D1: the paragraph of the module docstring, for the files that a
    # reader of the results opens.
    _B17C_DEPARTURES = (
        "this script does not carry out Bulletin 17C (England et al., 2019) in "
        "full. It runs the Multiple Grubbs-Beck test in one sweep at the 5 % "
        "level and censors the flagged peaks at the largest of them, where the "
        "Bulletin runs two sweeps (appendix 6) and enters the low floods as "
        "intervals from zero to the smallest retained peak; it applies the "
        "factor n/(n-1) to the variance, where the Bulletin defines its own "
        "bias-correction factors for the EMA moments (appendix 7); it uses no "
        "regional skew; it refuses zero flows, or leaves them out with "
        "--allow-zero-flow-drop, where the Bulletin censors them within EMA; "
        "its confidence intervals are a parametric bootstrap and the closed "
        "form of Bulletin 17B, appendix 9 (Stedinger, 1983), not those of "
        "Bulletin 17C, appendix 7; and its plotting positions are Weibull "
        "positions on the whole record, not the threshold-exceedance positions "
        "of appendix 5.")


    def _method_statements(args, result, df, n_zero_flow, n_sys_peaks, q_max,
                           q_req, skew_default_applied, boot_info, gof,
                           mgbt_sens, skew_sens) -> list:
        """v4.15.1 D1: the run in words, as [(item, statement)]: the
        distribution fitted, the records and how those that are not exact
        peaks entered, the low-outlier screen, the support check, the
        replicates lost, the sensitivity runs and where the method departs
        from Bulletin 17C. Written to the sheet 'Read me' of the workbook and,
        with --run-record, to the run record. It computes nothing: every
        number in it is on the console or in the diagnostics CSV."""
        out: list = []

        # 1. what was fitted
        if args.fix_skew is None:
            fitted = (f"log-Pearson Type III with the station skew estimated "
                      f"(--estimate-skew): skew {result.gamma:+.4f} in log "
                      f"space; no regional skew is used")
        elif args.fix_skew == 0.0:
            fitted = ("two-parameter lognormal: the log-space skew is fixed at "
                      "0 (" + ("the default" if skew_default_applied
                               else "--fix-skew 0") + ")")
        else:
            fitted = (f"log-Pearson Type III with the log-space skew fixed at "
                      f"{args.fix_skew:+g} (--fix-skew); no skew is estimated")
        out.append(("Distribution fitted",
                    fitted + "; fitted by the Expected Moments Algorithm."))

        # 2. the records
        dtn = df["data_type"].astype(str).str.strip().str.lower()

        def _split(labels) -> str:
            parts = [(int((dtn == lab).sum()), lab.split()[0]) for lab in labels]
            return ", ".join(f"{n} {word}" for n, word in parts if n)

        n_all = result.n_systematic + result.n_intervals + result.n_nonexceedance
        records = (f"{result.n_systematic} exact (systematic) peak(s), "
                   f"{result.n_intervals} interval record(s)")
        if result.n_intervals:
            records += f" ({_split(_DT_INTERVAL_LABELS)})"
        records += f" and {result.n_nonexceedance} non-exceedance record(s)"
        if result.n_nonexceedance:
            records += f" ({_split(_DT_NONEXC_LABELS)})"
        records += f": {n_all} records in all."
        if n_zero_flow > 0:
            records += (f" {n_zero_flow} year(s) with a zero or negative "
                        f"systematic peak were left out "
                        f"(--allow-zero-flow-drop), not censored as in Bulletin "
                        f"17C (p. 27).")
        if args.leave_out_type:
            records += (" Left out at request (--leave-out-type): "
                        + ", ".join(repr(str(t).strip())
                                    for t in args.leave_out_type)
                        + f", {int(df.attrs.get('n_left_out', 0))} row(s); "
                          "those years enter as years without information.")
        if args.regime is not None:
            records += (f" Only the rows whose regulation_regime contains "
                        f"{args.regime!r} were used (--regime).")
        out.append(("Records", records))

        # 3. how the records that are not exact peaks entered
        n_cens = int((dtn == "censored non-exceedance").sum())
        n_perc = int((dtn == _DT_PERCEPTION_LABEL).sum())
        how = []
        if result.n_intervals:
            how.append("an interval record enters as [lower, upper] and is read "
                       "as a 95 % lognormal interval when the record is "
                       "resampled")
        if n_perc:
            how.append("a 'Perception non-exceedance' year is KNOWN to lie in "
                       "[0, upper]")
        if n_cens:
            how.append("a 'Censored non-exceedance' year is ASSUMED to lie in "
                       "[0, upper], being a gauged year without a record, "
                       "bounded by the censoring threshold that the analyst set "
                       "in stage 1 (an assumption, not a measurement: "
                       "--leave-out-type \"Censored non-exceedance\" gives the "
                       "analysis without it)")
        if result.n_censored:
            how.append("a systematic peak flagged by the low-outlier screen is "
                       "censored at the largest flagged peak")
        out.append(("Censoring assumptions",
                    "; ".join(how) + "." if how
                    else "none: every record is an exact peak."))

        # 4. the low-outlier screen
        if n_sys_peaks < 5:
            screen = ("not applied: the Multiple Grubbs-Beck test needs at "
                      "least 5 systematic peaks.")
        else:
            screen = (f"Multiple Grubbs-Beck test in one sweep from the median "
                      f"downwards at the {100.0 * MGB_ALPHA:g} % level: "
                      + (f"{result.n_censored} peak(s) flagged and censored at "
                         f"{result.threshold_q:.2f} m3/s." if result.n_censored
                         else "no peak flagged."))
        out.append(("Low-outlier screen", screen))

        # 5. the support check (v4.13.0 S3)
        if not math.isfinite(q_max):
            support = "passed: the fitted distribution has no upper bound."
        elif q_req > 0 and q_max < q_req:
            support = (f"FAILED: the fitted upper bound, {q_max:.1f} m3/s, lies "
                       f"below the largest encoded observation, {q_req:.1f} "
                       f"m3/s. The stop was overridden "
                       f"(--override-support-stop): a diagnostic run, not for "
                       f"use.")
        else:
            support = (f"passed: the fitted distribution is bounded above at "
                       f"{q_max:.1f} m3/s; the largest encoded observation is "
                       f"{q_req:.1f} m3/s.")
        out.append(("Support check", support))

        # 6. convergence, and the replicates lost
        conv = ("main fit converged." if result.converged else
                "MAIN FIT DID NOT CONVERGE: the results are those of the last "
                "iteration and are not for use.")
        if boot_info is not None:
            lost = boot_info["B_requested"] - boot_info["B_effective"]
            conv += (f" Bootstrap: {boot_info['B_effective']} of "
                     f"{boot_info['B_requested']} replicates used ({lost} lost: "
                     f"{boot_info['n_exceptions']} failed, "
                     f"{boot_info['n_nonconverged']} did not converge); "
                     f"{boot_info['n_recovered']} converged only on the retry.")
        else:
            conv += " Bootstrap: not run (--skip-bootstrap)."
        if gof is not None:
            conv += (f" Goodness-of-fit Monte Carlo: {gof['M_eff']} of {args.M} "
                     f"replicates used.")
        else:
            conv += " Goodness-of-fit Monte Carlo: not run (--skip-gof)."
        out.append(("Convergence", conv))

        # 7. the sensitivity runs
        sens = []
        if mgbt_sens is not None:
            sens.append("fit without the low-outlier screen: computed"
                        + ("" if mgbt_sens["converged"]
                           else " (it DID NOT CONVERGE)")
                        + " (sheet 'MGBT sensitivity', and the rows "
                          "Q_T<T>_screened_vs_unscreened_cms of the "
                          "diagnostics)")
        else:
            sens.append("fit without the low-outlier screen: not computed "
                        "(--no-mgbt-sensitivity)")
        if skew_sens is not None:
            _flag = [name for name, ok in (("screened", skew_sens["conv_scr"]),
                                           ("unscreened", skew_sens["conv_uns"]))
                     if not ok]
            sens.append("log-Pearson Type III fits with the station skew, with "
                        "and without the screen: computed"
                        + (f" (the {' and the '.join(_flag)} fit DID NOT "
                           f"CONVERGE)" if _flag else "")
                        + " (sheet 'Skew sensitivity', and the rows Q_T<T>_"
                          "adopted_vs_lp3screened_vs_lp3unscreened_cms of the "
                          "diagnostics)")
        out.append(("Sensitivity runs", "; ".join(sens) + "."))

        # 8. where the method departs from Bulletin 17C
        out.append(("Departures from Bulletin 17C", _B17C_DEPARTURES))
        return out


    def _close_run() -> None:
        """v4.15.1 C2: after the analysis, write the run record and say
        whether every file of the run was written. A run that lacks a required
        file ends by naming it, with exit status 3."""
        args = _RUN["args"]
        stopped_by = _RUN.get("stopped_by")
        why = dict(_RUN["failed"])
        expected = _outputs_of_run(args)
        record_name = f"flood_frequency_run_{args.file_tag}.json"

        def _state(written) -> tuple:
            rows, missing = [], []
            for name, required, note in expected:
                row = {"file": name, "required": required,
                       "written": name in written}
                if note:
                    row["note"] = note
                rows.append(row)
                if required and name not in written:
                    missing.append(name)
            return rows, missing

        if args.run_record:
            rec_path = os.path.join(args.outdir, record_name)
            prov = _RUN.get("prov")
            if prov is None:        # the run stopped before step [8]
                prov = _run_provenance(args, _RUN["input_sha256"],
                                       _RUN["input_bytes"], _RUN["seed_boot"],
                                       _RUN["seed_gof"], _RUN["return_periods"])
            rows, missing = _state(set(_FILES_WRITTEN) | {record_name})
            extra = {"outputs_expected": rows, "complete": not missing}
            if _RUN.get("method"):
                extra["method"] = [{"item": item, "statement": statement}
                                   for item, statement in _RUN["method"]]
            try:
                _write_run_record(rec_path, prov, args.outdir, _RUN["before"],
                                  extra)
                _note_written(rec_path)
                print(f"    Run record: {rec_path}")
            except OSError as exc:
                why[record_name] = f"{type(exc).__name__}: {exc}"

        rows, missing = _state(set(_FILES_WRITTEN))
        if not missing and stopped_by is None:
            print("\nDone.")
            return
        print(f"\nNOT COMPLETE: {len(missing)} of the {len(expected)} file(s) "
              f"of this run {'was' if len(missing) == 1 else 'were'} not "
              f"written{':' if missing else '.'}", file=sys.stderr)
        for name in missing:
            reason = why.get(name) or (
                "the run stopped before it was written"
                if stopped_by is not None else "see the messages above")
            print(f"    {name}  [{reason}]", file=sys.stderr)
        if stopped_by is not None:
            print(f"The run stopped at a file that could not be read or "
                  f"written: {type(stopped_by).__name__}: {stopped_by}",
                  file=sys.stderr)
        _n_done = sum(1 for row in rows if row["written"])
        print(f"{_n_done} file(s) of the run {'was' if _n_done == 1 else 'were'} "
              f"written. A file that is open in another program cannot be "
              f"replaced: close it, and run again.", file=sys.stderr)
        raise SystemExit(EXIT_FILE_NOT_WRITTEN)


    # -----------------------------------------------------------------------------
    # 14. Main runner
    # -----------------------------------------------------------------------------

    def _analysis():
        """The analysis and its outputs: main() of v4.15.0. Since v4.15.1
        (C2) main() calls it and then _close_run()."""
        _keep_console_printable()                        # v4.15.0 C7
        parser = argparse.ArgumentParser(
            description=_CLI_DESCRIPTION, epilog=_CLI_EPILOG,
            formatter_class=argparse.RawDescriptionHelpFormatter)
        parser.add_argument("--version", action="version",
                            version=f"{SCRIPT_NAME} {SCRIPT_VERSION}")
        parser.add_argument("--xlsx", default=None, required=True,
                            help="Path to the FFA input workbook (REQUIRED; "
                                 "the v1 default path was removed in v2).")
        parser.add_argument("--sheet", default="FFA_input",
                            help="Worksheet name (default: FFA_input).")
        parser.add_argument("--B", type=int, default=DEFAULT_B_BOOT,
                            help=f"Bootstrap replicates (default {DEFAULT_B_BOOT}).")
        parser.add_argument("--M", type=int, default=DEFAULT_M_GOF,
                            help=f"GOF MC replicates (default {DEFAULT_M_GOF}).")
        parser.add_argument("--seed", type=int, default=20260522,
                            help="Random seed.")
        parser.add_argument("--outdir", default=".",
                            help="Output folder for every file of the run "
                                 "(created if it does not exist).")
        parser.add_argument("--skip-gof", action="store_true",
                            help="Skip the AD/KS Monte Carlo p-value computation.")
        parser.add_argument("--skip-bootstrap", action="store_true",
                            help="Skip the parametric bootstrap (CI computation).")
        parser.add_argument("--no-figure1", action="store_true",
                            help="Suppress the combined dual-CI frequency "
                                 "curve (figure1_flood_frequency_curve_<tag>) "
                                 "in all formats (PNG, PDF, SVG). Every other "
                                 "output -- the CSVs, the workbook, the two "
                                 "single-CI frequency curves, both Q-Q "
                                 "diagnostics, and both mosaics -- is produced "
                                 "as usual (Figure 1 feeds no mosaic). Use this "
                                 "for workflows built around the single-CI "
                                 "panels and their mosaics. v4.14.3 G13.")
        parser.add_argument("--no-figures", action="store_true",
                            help="Skip every figure and mosaic (PNG/PDF/SVG).")
        parser.add_argument("--no-xlsx", action="store_true",
                            help="Skip the Excel (.xlsx) workbook export "
                                 "(flood_frequency_results_<tag>.xlsx). The CSV outputs are "
                                 "written regardless. v4.10.4.")
        parser.add_argument("--verbose", action="store_true",
                            help="Verbose EMA iteration trace.")
        # v3 new CLI arguments ---------------------------------------------------
        parser.add_argument("--return-periods", type=str, default=None,
                            help="Comma-separated return periods in years "
                                 "(e.g. '2,5,10,25,50,100,200,500'). Default: the "
                                 "canonical Bulletin 17C set "
                                 "(2,5,10,25,50,100,200,500). Use "
                                 "--return-periods-paper to recover the v2 "
                                 "paper-specific set.")
        parser.add_argument("--return-periods-paper", action="store_true",
                            help="Use the v2 paper-specific return-period set "
                                 "(1.4,2,3,5,10,50,100,300,500) instead of the "
                                 "canonical B17C default. Ignored when "
                                 "--return-periods is supplied.")
        parser.add_argument("--allow-zero-flow-drop", action="store_true",
                            help="Allow load_ffa_input to silently drop "
                                 "zero/negative systematic peaks (counted in the "
                                 "diagnostics CSV). Without this flag, zero-flow "
                                 "rows stop the run, because the censoring of "
                                 "zero flows within EMA (Bulletin 17C, p. 27) is "
                                 "not implemented in this script.")
        parser.add_argument("--no-stedinger-ci", action="store_true",
                            help="Skip the Stedinger (1983) closed-form CI "
                                 "cross-check (computed by default in v3).")
        # v4 new CLI argument --------------------------------------------------
        parser.add_argument("--workers", type=int, default=None,
                            help="Number of worker processes for the parametric "
                                 "bootstrap and GOF Monte Carlo. Default: "
                                 "os.cpu_count() (use all available cores). "
                                 "Set to 1 to disable multiprocessing (useful "
                                 "for debugging or constrained environments). "
                                 "v4.10.0: numerical results are now INDEPENDENT "
                                 "of --workers (per-replicate streams via "
                                 "SeedSequence(seed).spawn(B)); --workers affects "
                                 "only speed.")
        # v4.10.0 new CLI arguments --------------------------------------------
        parser.add_argument("--ema-max-iter", type=int, default=EMA_MAX_INNER_ITER,
                            help=f"Max iterations of the INNER EMA moment-matching "
                                 f"loop (default {EMA_MAX_INNER_ITER}). v4.10.0 C1: "
                                 f"this was the hard-coded constant EMA_MAX_OUTER_ITER "
                                 f"(=100) through v4.9.2, reachable only by editing "
                                 f"source; at 100 most bootstrap/GOF replicates failed "
                                 f"to converge and were dropped, biasing the CI / "
                                 f"p-values. Non-converged replicates are retried once "
                                 f"at {EMA_MAX_INNER_ITER_RETRY} before being dropped.")
        parser.add_argument("--regime", type=str, default=None,
                            help="Restrict the analysis to rows whose "
                                 "regulation_regime column contains this "
                                 "(case-insensitive) substring, e.g. "
                                 "--regime stabilised. Default: use all rows "
                                 "(all regimes pooled). v4.10.0 P3.")
        parser.add_argument("--no-mgbt-sensitivity", action="store_true",
                            help="Skip the MGBT low-outlier sensitivity report "
                                 "(quantiles refit with the PILF screen disabled). "
                                 "The report is computed by default in v4.10.0 (P4) "
                                 "because the screen can shift the design "
                                 "quantiles materially.")
        # v4.13.0 N7: the station identity is MANDATORY (the silent Toro
        # defaults stamped false provenance on non-Toro inputs; v4.11.0 N2
        # de-hardcoded it, N7 removes the defaults). Passing the original
        # Toro values reproduces the legacy banner and file names exactly.
        parser.add_argument("--station-label", type=str, required=True,
                            help="REQUIRED. Short station label used in the "
                                 "console banner and workbook titles, e.g. "
                                 "'Navaluenga (CEDEX 3231)'. v4.13.0 N7.")
        parser.add_argument("--station-longname", type=str, required=True,
                            help="REQUIRED. Long station name for the workbook "
                                 "Read-me sheet, e.g. 'Navaluenga (CEDEX "
                                 "3231), rio Alberche'. v4.13.0 N7.")
        parser.add_argument("--file-tag", type=str, required=True,
                            help="REQUIRED. Tag inserted into every output file "
                                 "name (flood_frequency_quantiles_<tag>.csv, "
                                 "flood_frequency_diagnostics_<tag>.csv, "
                                 "flood_frequency_results_<tag>.xlsx, figure "
                                 "stems). Validated: non-empty, no whitespace "
                                 "or path separators. v4.13.0 N7.")
        # v4.12.0 S1: optional fixed log-space skew. 0 = two-parameter
        # lognormal (LN2). When set, the EMA matches mu and sigma only and the
        # fixed-skew fit becomes the PRIMARY result (quantiles, CIs, GOF,
        # figures); the LP-III station-skew fits (screened and unscreened) are
        # reported as sensitivities in one comparison table ([3d]).
        parser.add_argument("--fix-skew", type=float, default=None,
                            metavar="GAMMA",
                            help="Hold the log-space skew FIXED at this value "
                                 "throughout the EMA fit (0 = two-parameter "
                                 "lognormal). The fixed-skew fit is the primary "
                                 "result; LP-III station-skew fits are reported "
                                 "as sensitivities in [3d]. DEFAULT (v4.13.0 "
                                 "S2): gamma fixed at 0 -- an unqualified "
                                 "invocation runs the two-parameter lognormal "
                                 "primary. Pass --estimate-skew to restore the "
                                 "legacy LP-III station-skew estimation. "
                                 "v4.12.0 S1 / v4.13.0 S2.")
        parser.add_argument("--estimate-skew", action="store_true",
                            help="Estimate the log-space station skew (legacy "
                                 "LP-III primary, the pre-v4.13.0 default). "
                                 "Mutually exclusive with an explicit "
                                 "--fix-skew. Subject to the v4.13.0 S3 "
                                 "support-consistency hard stop; combine with "
                                 "--override-support-stop for diagnostic runs "
                                 "on records where the free-skew fit is "
                                 "support-inconsistent.")
        parser.add_argument("--override-support-stop", action="store_true",
                            help="DIAGNOSTIC ONLY. Downgrade the v4.13.0 S3 "
                                 "support-consistency hard stop on the primary "
                                 "fit to the former RuntimeWarning, allowing "
                                 "the run to complete (e.g. to reproduce the "
                                 "documented free-skew LP-III failure). Do NOT "
                                 "use for production results.")
        # v4.12.4 G4f: figure physical size (figure layer ONLY; no numerical
        # output depends on these). 89 mm = Nature/Science/PNAS single
        # column, 183 mm = double column; the height default accommodates
        # the bottom two-column legend (G4b).
        parser.add_argument("--fig-width-mm", type=float, default=89.0,
                            help="Figure width in millimetres (default 89 = "
                                 "single column; 183 = double column). "
                                 "Figure layer only. v4.12.4 G4f.")
        parser.add_argument("--figure-bbox", choices=("tight", "full"),
                            default="tight",
                            help="Figure cropping policy. 'tight' (default) is "
                                 "the historical bbox crop; 'full' saves the "
                                 "fixed uncropped canvas so every panel of the "
                                 "run has identical dimensions and axes-grid "
                                 "placement (for mosaics). v4.13.2 G7c.")
        parser.add_argument("--fig-height-mm", type=float, default=115.0,
                            help="Figure height in millimetres (default 115, "
                                 "sized for the bottom two-column legend). "
                                 "Figure layer only. v4.12.4 G4f.")
        # v4.14.1 G11: two-panel publication mosaics (opt-in).
        parser.add_argument("--mosaics", action="store_true",
                            help="Compose the two-panel publication mosaics "
                                 "(2 x panel width + 5 mm gutter = the 183 mm "
                                 "Nature/Science/PNAS double column at the "
                                 "89 mm default): "
                                 "mosaic_bootstrap_ci_qq_<tag> (a = bootstrap-"
                                 "CI frequency curve, b = Q-Q diagnostic) and "
                                 "mosaic_stedinger_ci_qq_<tag> (a = Stedinger-"
                                 "CI curve, b = Q-Q diagnostic; skipped under "
                                 "--no-stedinger-ci), each as 600 dpi PNG + "
                                 "vector PDF + editable SVG. Panel labels: "
                                 "bold lower-case a/b on the y-axis spine, "
                                 "baseline-aligned with the 'Annual "
                                 "exceedance probability' title (anchors "
                                 "measured from the rendered panel). REQUIRES "
                                 "--figure-bbox full and the figure + "
                                 "bootstrap stages. The vector-PDF mosaic "
                                 "needs the optional pypdf package (skipped "
                                 "with a warning if absent). v4.14.1 G11.")
        # v4.15.0 new options (both opt-in; without them the outputs are those
        # of v4.14.3 apart from provenance).
        parser.add_argument("--leave-out-type", action="append", default=None,
                            metavar="TYPE",
                            help="Leave out every row of this record type, e.g. "
                                 "--leave-out-type \"Censored non-exceedance\" "
                                 "for the analysis without the years that have "
                                 "no record. The years enter as years without "
                                 "information. May be given more than once. "
                                 "Recorded in the diagnostics CSV. v4.15.0 N8.")
        parser.add_argument("--run-record", action="store_true",
                            help="Also write flood_frequency_run_<tag>.json: "
                                 "script version, input file with its SHA-256, "
                                 "options, seed, library versions and the "
                                 "SHA-256 of every file written. The same "
                                 "record, without the file list, is always "
                                 "printed and written to the workbook. v4.15.0 "
                                 "C10.")
        args = parser.parse_args()

        # v4.12.4 G4f: validate the figure dimensions.
        if args.fig_width_mm <= 0 or args.fig_height_mm <= 0:
            parser.error("--fig-width-mm and --fig-height-mm must be > 0 "
                         f"(got {args.fig_width_mm:g}, {args.fig_height_mm:g}).")

        # v4.14.0 R2: degenerate replicate counts previously failed deep in
        # the pipeline (--B 0 crashed with the misleading "All bootstrap
        # replicates failed or did not converge"; --seed -1 raised an
        # uncaught ValueError inside np.random.SeedSequence). Fail fast with
        # an actionable message instead.
        if not args.skip_bootstrap and args.B < 1:
            parser.error(f"--B must be >= 1 (got {args.B}); use "
                         f"--skip-bootstrap to disable the bootstrap stage.")
        if not args.skip_gof and args.M < 1:
            parser.error(f"--M must be >= 1 (got {args.M}); use "
                         f"--skip-gof to disable the GOF Monte Carlo stage.")
        if args.seed < 0:
            parser.error(f"--seed must be a non-negative integer "
                         f"(got {args.seed}).")

        # v4.14.1 G11: the mosaics are composed from the panels of THIS run,
        # so they need the fixed shared canvas (G7c 'full'; the tight crop
        # gives each panel a different size and breaks registration) and the
        # figure + bootstrap stages that produce those panels.
        if args.mosaics:
            if args.figure_bbox != "full":
                parser.error("--mosaics requires --figure-bbox full (the "
                             "shared fixed canvas; 'tight' crops each panel "
                             "differently and breaks mosaic alignment).")
            if args.no_figures:
                parser.error("--mosaics requires the figure stage; drop "
                             "--no-figures.")
            if args.skip_bootstrap:
                parser.error("--mosaics requires the bootstrap stage (the "
                             "frequency-curve panels carry the bootstrap "
                             "CI); drop --skip-bootstrap.")

        # v4.13.0 S2: resolve the skew treatment. An explicit --fix-skew and
        # --estimate-skew contradict each other; otherwise an unspecified
        # --fix-skew defaults to 0 (two-parameter lognormal primary), and
        # --estimate-skew restores the legacy free-skew LP-III primary.
        if args.estimate_skew and args.fix_skew is not None:
            parser.error("--estimate-skew and --fix-skew are mutually "
                         "exclusive: the first estimates the station skew, "
                         "the second holds it fixed.")
        _skew_default_applied = (not args.estimate_skew
                                 and args.fix_skew is None)
        if _skew_default_applied:
            args.fix_skew = 0.0
        # (with --estimate-skew, args.fix_skew remains None: free skew.)

        # v4.13.0 N7: validate the file tag (it is spliced into every output
        # file name).
        _tag = args.file_tag.strip()
        if not _tag or any(ch.isspace() for ch in _tag) or any(
                sep in _tag for sep in ("/", "\\")):
            parser.error("--file-tag must be a non-empty token without "
                         f"whitespace or path separators (got {args.file_tag!r}).")
        args.file_tag = _tag
        # v4.15.0 C12: an empty label defeated the mandatory identity (N7).
        if not args.station_label.strip() or not args.station_longname.strip():
            parser.error("--station-label and --station-longname must not be "
                         "empty.")

        # v4.12.0 S1: validate the fixed skew against the same bound the free
        # estimator is clipped to.
        if args.fix_skew is not None and abs(args.fix_skew) > GAMMA_CLIP:
            parser.error(f"--fix-skew must satisfy |gamma| <= {GAMMA_CLIP:g} "
                         f"(got {args.fix_skew:g}).")

        # v4.11.0 N2: resolve the station identity. `legacy_toro_identity`
        # gates the Toro-manuscript provenance lines (console banner +
        # workbook Read-me), which are only meaningful for the original
        # record.
        legacy_toro_identity = (args.station_label == _STATION_LABEL_DEFAULT
                                and args.file_tag == "toro")
        # v4.14.0 D1: --station-longname is REQUIRED (v4.13.0 N7), so the
        # v4.11.0 N2 None-fallback branches were unreachable dead code.
        station_longname = args.station_longname

        # v4: resolve --workers default. None / not-supplied -> os.cpu_count();
        # explicit 0 or 1 -> serial. Cap at the number of replicates we'll run
        # so we don't spawn idle workers for tiny B/M.
        if args.workers is None:
            cpu = os.cpu_count() or 1
            n_workers_req = cpu
        else:
            n_workers_req = max(int(args.workers), 1)

        # v3: resolve the active return-period array. Explicit --return-periods
        # wins; then --return-periods-paper for back-compat; otherwise the
        # canonical Bulletin 17C set.
        if args.return_periods is not None:
            try:
                return_periods = np.array(
                    [float(t) for t in args.return_periods.split(",")],
                    dtype=float)
            except Exception:
                parser.error(f"Bad --return-periods: {args.return_periods!r}")
            if (return_periods <= 1.0).any():
                parser.error("All return periods must be > 1 year.")
            # v4.15.0 C6: a period given twice gave two diagnostics rows of one
            # name and the workbook export failed.
            if len(set(return_periods.tolist())) != len(return_periods):
                parser.error("--return-periods holds a return period more than "
                             "once.")
        elif args.return_periods_paper:
            return_periods = RETURN_PERIODS_PAPER.copy()
        else:
            return_periods = RETURN_PERIODS_CANONICAL.copy()

        # v3: reset the gamma-clip counter for the main analysis stage.
        reset_gamma_clip_counter()

        # Censoring is carried per row of the input table (v4.11.0 N1): the fit
        # runs on the systematic, interval and non-exceedance records that the
        # loader returns. v4.15.0: the output folder is created after the input
        # has been read and checked, so that a refused table leaves nothing
        # behind.

        # v4.5 M1: derive two INDEPENDENT child seeds from args.seed for
        # the parametric bootstrap and the GOF Monte Carlo. Previously both
        # routines were called with seed=args.seed and each one internally
        # called SeedSequence(seed).spawn(n_workers); when n_workers matched
        # between the two procedures (the default, since both default to
        # os.cpu_count()), they consumed bit-identical per-replicate streams
        # and refits, leaving only the per-replicate summary statistic to
        # differ. Splitting the seed up-front gives the two procedures
        # independent streams while keeping reproducibility a deterministic
        # function of args.seed.
        #
        # v4.6 m5: the spawned SeedSequence objects are passed DIRECTLY to
        # parametric_bootstrap_quantiles / gof_monte_carlo (no uint32
        # round-trip). The v4.5 round-trip collapsed each 128-bit SeedSequence
        # state to a 32-bit integer, losing ~96 bits of entropy; statistically
        # irrelevant at default B/M but inelegant. For the diagnostics CSV
        # we record a hex digest of each SeedSequence's full state so the
        # exact stream can be reconstructed for archival re-runs.
        _ss_boot, _ss_gof = np.random.SeedSequence(args.seed).spawn(2)
        seed_boot = _ss_boot          # SeedSequence, passed straight through
        seed_gof  = _ss_gof
        # Stable, full-entropy textual archival identifiers.
        seed_boot_digest = "0x" + _ss_boot.generate_state(4, dtype=np.uint32).tobytes().hex()
        seed_gof_digest  = "0x" + _ss_gof .generate_state(4, dtype=np.uint32).tobytes().hex()

        print("=" * 78)
        if legacy_toro_identity:
            # v4.11.0 N2: verbatim legacy banner (the historical wording "Toro
            # station (N.2062)" differs from the workbook-title label).
            print("Bulletin 17C / EMA flood frequency analysis - Toro station (N.2062)")
            print("Section 3.2.3, Manuscript_Toro_Zamora_v27")
        else:
            print(f"Bulletin 17C / EMA flood frequency analysis - "
                  f"{args.station_label}")
        print("=" * 78)

        # ---- 1. Load data ------------------------------------------------------
        try:
            sys_q, int_lo, int_hi, nonexc_upper, n_zero_flow, df = load_ffa_input(
                args.xlsx, sheet=args.sheet,
                allow_zero_flow_drop=args.allow_zero_flow_drop,
                regime_filter=args.regime,
                leave_out_types=tuple(args.leave_out_type or ()),
            )
        except ValueError as _exc:
            # v4.15.0 C5: InputError (a ValueError) and the loader's older
            # checks end the run in plain words, with exit status 2.
            _stop(f"the input cannot be used.\n  {_exc}")
        try:
            os.makedirs(args.outdir, exist_ok=True)
        except OSError as _exc:
            _stop(f"the output folder cannot be created: {args.outdir} "
                  f"[{_exc}]")
        # v4.15.0 C10: identify the input and note what the folder held.
        _input_sha256 = _file_sha256(args.xlsx)
        _input_bytes = os.path.getsize(args.xlsx)
        _outdir_before = _dir_state(args.outdir)
        _RUN.update(args=args, before=_outdir_before,     # v4.15.1 C2
                    input_sha256=_input_sha256, input_bytes=_input_bytes,
                    seed_boot=seed_boot_digest, seed_gof=seed_gof_digest,
                    return_periods=return_periods)
        n_nonexc = len(nonexc_upper)
        n_obs = len(sys_q) + len(int_lo) + n_nonexc
        n_tot = n_obs
        print(f"\n[1] Data loaded from {args.xlsx} (sheet '{args.sheet}')")
        if args.regime is not None:
            print(f"    Regime filter active:             "
                  f"regulation_regime contains {args.regime!r}")
        print(f"    Systematic point peaks:           n = {len(sys_q)}")
        if n_zero_flow > 0:
            print(f"    Zero-flow systematic years (dropped): n = {n_zero_flow}  "
                  f"WARNING: left out, not censored as in Bulletin 17C (p. 27).")
        print(f"    Interval records:                 n = {len(int_lo)}")
        # v4.11.0 N1: per-class reporting for the reinstated left-censored
        # record class. Gated on n_nonexc > 0 so legacy two-class runs print
        # exactly the v4.10.5 lines.
        if n_nonexc > 0:
            print(f"    Non-exceedance records:           n = {n_nonexc}  "
                  f"(left-censored [0, U]; U in "
                  f"[{float(np.min(nonexc_upper)):.1f}, "
                  f"{float(np.max(nonexc_upper)):.1f}] m^3/s)")
        print(f"    Total encoded records:            n = {n_tot}")
        print(f"    Return periods analysed: "
              f"{', '.join(f'{t:g}' for t in return_periods)} years")
        for _note in df.attrs.get("ffa_notes", []):          # v4.15.0 C3
            print(f"    NOTE: {_note}")
        if n_nonexc > 0:
            # v4.11.0 N5: scope notes for the generalised input. v4.15.0
            # C9/D6/D7: (1) through v4.14.3 the first line said that the
            # fitted gamma was the station skew even when the skew was fixed;
            # (2) the pointers "B17C Sec. 6.2" and "B17C Sec. 5" named
            # sections that Bulletin 17C does not have.
            if args.fix_skew is not None:
                print(f"    NOTE: the skew is fixed at {args.fix_skew:+g}; no "
                      f"station skew is estimated and no regional skew is used.")
            else:
                print("    WARNING: no regional skew is used; the fitted skew "
                      "is the at-site EMA station skew. Bulletin 17C weights "
                      "the station skew with a regional one (Weighted Skew "
                      "Coefficient Estimator, p. 25).")
            print("    NOTE: zero flows are not handled (Bulletin 17C censors "
                  "them within EMA, p. 27); non-exceedance records must have "
                  "strictly positive upper bounds.")

        # v4.10.0 P3: regulation-regime breakdown and homogeneity screen. When
        # more than one regime is pooled (and no --regime filter was applied),
        # warn that the Bulletin 17C stationarity assumption spans a regulation
        # change in the record.
        regime_report = regime_homogeneity_report(df)
        if regime_report is not None and len(regime_report["regimes"]) > 0:
            print("\n[1b] Regulation-regime breakdown (systematic peaks):")
            for reg, st in regime_report["regimes"].items():
                print(f"      {reg:<28s} n = {st['n']:>3d}  "
                      f"mean log-peak = {st['mean_log']:.4f}")
            if "mannwhitney" in regime_report:
                g1, g2 = regime_report["mannwhitney"]["groups"]
                pmw = regime_report["mannwhitney"]["p"]
                print(f"      Mann-Whitney U (log-peaks, {g1} vs {g2}): "
                      f"p = {pmw:.3f}  [screening only, not a stationarity test]")
            n_regimes = len(regime_report["regimes"])
            if n_regimes > 1 and args.regime is None:
                warnings.warn(
                    f"Input pools {n_regimes} regulation regimes into one "
                    f"'stationary' series (regimes: "
                    f"{list(regime_report['regimes'].keys())}). Bulletin 17C "
                    f"assumes a homogeneous, stationary record; on a regulated "
                    f"river a regime change can violate that. Justify the "
                    f"pooling, or restrict the analysis with --regime. This is "
                    f"a screening note, not a formal nonstationarity test.",
                    RuntimeWarning,
                )

        # ---- 2. MGB-EMA joint fit ---------------------------------------------
        print("\n[2] Running MGB-EMA joint iteration ...")
        if args.fix_skew is not None:
            _fix_note = ("two-parameter lognormal" if args.fix_skew == 0.0
                         else "fixed-skew LP-III")
            _fix_src = ("v4.13.0 S2 default" if _skew_default_applied
                        else "--fix-skew")
            print(f"    Skew treatment: gamma FIXED at {args.fix_skew:+g} "
                  f"({_fix_note}; {_fix_src}). v4.12.0 S1 / v4.13.0 S2.")
        else:
            print("    Skew treatment: station skew ESTIMATED "
                  "(--estimate-skew; legacy LP-III primary).")
        result = mgb_ema_joint(sys_q, int_lo, int_hi,
                               alpha_mgb=MGB_ALPHA,
                               ema_max_iter=args.ema_max_iter,
                               nonexceed_upper_q=nonexc_upper,
                               fix_gamma=args.fix_skew,
                               verbose=args.verbose)
        # v4.15.0 C9: through v4.14.3 a fit without a finite mean and a
        # positive spread went on to the bootstrap, which then failed with
        # "All bootstrap replicates failed or did not converge".
        if not (math.isfinite(result.mu) and math.isfinite(result.sigma)
                and result.sigma > 0):
            _stop("the fit did not give a finite mean and a positive spread of "
                  f"the log-peaks (mean {result.mu}, spread {result.sigma}). "
                  "The record is too short or has no spread; see the input "
                  "table.")
        # v3: report mu/sigma in BOTH natural log (internal) and log10
        # (Bulletin 17C / PeakFQ convention). Skew is invariant.
        print(f"    LP-III log10 mean   mu_log10   = {result.mu/LN10:.5f}  "
              f"(natural-log internal: {result.mu:.5f})")
        print(f"    LP-III log10 stddev sigma_log10 = {result.sigma/LN10:.5f}  "
              f"(natural-log internal: {result.sigma:.5f})")
        if args.fix_skew is not None:
            print(f"    LP-III skew         gamma      = {result.gamma:+.4f}  "
                  f"(FIXED by --fix-skew"
                  f"{'; two-parameter lognormal' if args.fix_skew == 0.0 else ''})")
        else:
            print(f"    LP-III skew         gamma      = {result.gamma:+.4f}  "
                  f"(station skew, scale-invariant)")
        # v4.10.0 P4: when the fitted skew is negative the LP-III has a FINITE
        # upper bound in log space at tau = mu - 2*sigma/gamma; in real space
        # Q is bounded above by exp(tau). Report it explicitly with its margin
        # over the largest observation, because a tight upper bound (here only
        # a few % above the largest peak) compresses the design tail and is a
        # strong, easily-overlooked modelling implication.
        _g_eff = float(np.clip(result.gamma, -GAMMA_CLIP, GAMMA_CLIP))
        # v4.13.0 S3: the support reference is the largest ENCODED
        # observation -- the larger of the largest positive systematic peak
        # and the largest interval LOWER bound (a palaeoflood interval that
        # lies entirely above exp(tau) is as fatal as a point observation
        # above it; non-exceedance records [0, U] never bind because any
        # positive support intersects them).
        _sys_pos = np.asarray(sys_q, dtype=float)
        _sys_pos = _sys_pos[_sys_pos > 0]
        _q_sys_max = float(np.max(_sys_pos)) if _sys_pos.size else 0.0
        _int_lo_arr = np.asarray(int_lo, dtype=float)
        _q_intlo_max = (float(np.max(_int_lo_arr))
                        if _int_lo_arr.size else 0.0)
        _q_req = max(_q_sys_max, _q_intlo_max)
        _req_src = ("an interval lower bound" if _q_intlo_max > _q_sys_max
                    else "a systematic peak")
        if result.sigma > 0 and _g_eff < -1e-8:
            _q_max = math.exp(result.mu - 2.0 * result.sigma / _g_eff)
            _margin = (100.0 * (_q_max / _q_req - 1.0)
                       if _q_req > 0 else float("nan"))
            print(f"    LP-III upper bound exp(tau)    = {_q_max:.1f} m^3/s  "
                  f"(skew < 0 => bounded above; {_margin:+.1f}% over the "
                  f"largest encoded observation {_q_req:.1f}, "
                  f"{_req_src})")
        else:
            _q_max = float("inf")
        print(f"    MGB low-outlier threshold      = {result.threshold_q:.2f} m^3/s "
              f"(alpha = {MGB_ALPHA:.2f}, Cohn et al. 2013 eta_k)")
        print(f"    Records flagged by MGB         = {result.n_censored}")
        if len(sys_q) < 5:
            # v4.15.0 C9: "threshold 0.00, 0 flagged" read as a test passed.
            print("    (the low-outlier test needs at least 5 systematic peaks "
                  "and was NOT applied)")
        if result.n_nonexceedance > 0:
            # v4.11.0 N1: distinct from the MGB/PILF count above.
            print(f"    Non-exceedance records encoded = {result.n_nonexceedance}")
        print(f"    Outer MGB-EMA iterations       = {result.n_outer_iter}")
        print(f"    Inner EMA iterations (final)   = {result.n_inner_iter}")
        print(f"    Converged                      = {result.converged}")
        if not result.converged:
            # v4.1: previously non-convergence was only reported as a value in the
            # diagnostics CSV. Surface it loudly so the user does not unknowingly
            # proceed to publish CIs / GOF on an unconverged fit.
            msg = (
                f"Main EMA fit did NOT converge after {result.n_inner_iter} "
                f"inner iterations (mu={result.mu:.5f}, sigma={result.sigma:.5f}, "
                f"gamma={result.gamma:+.4f}). Downstream quantiles, bootstrap CIs, "
                f"and GOF p-values are based on the last-iteration parameters and "
                f"should NOT be treated as a Bulletin 17C fit. Consider relaxing "
                f"EMA_TOL_* or increasing --ema-max-iter (currently "
                f"{args.ema_max_iter}), or inspecting the "
                f"input for pathological PILFs."
            )
            warnings.warn(msg, RuntimeWarning)
            print(f"    *** WARNING: {msg}")
        main_clip_events = gamma_clip_count()
        if main_clip_events > 0:
            print(f"    Gamma-clip events (main fit)   = {main_clip_events}  "
                  f"(|gamma| > {GAMMA_CLIP}; result saturated, see warning)")

        # v4.13.0 S3: support-consistency HARD STOP for the PRIMARY fit. A
        # finite upper bound below the largest encoded observation means the
        # adopted model assigns ZERO density to observed data; quantiles,
        # CIs and GOF from such a fit are not publishable. Abort BEFORE any
        # CSV, workbook or figure is written. The [3d] sensitivity refits
        # are exempt: they are labelled comparisons, not adopted results.
        if math.isfinite(_q_max) and _q_req > 0 and _q_max < _q_req:
            _stop_msg = (
                f"SUPPORT-CONSISTENCY FAILURE of the PRIMARY fit: the fitted "
                f"upper bound exp(tau) = {_q_max:.1f} m^3/s lies "
                f"{100.0 * (1.0 - _q_max / _q_req):.1f}% BELOW the largest "
                f"encoded observation ({_q_req:.1f} m^3/s, {_req_src}). "
                f"The adopted model assigns zero probability density to "
                f"observed data, so its design quantiles, confidence "
                f"intervals and goodness-of-fit statistics are not "
                f"statistically defensible. Remedies: use the default "
                f"fixed-skew lognormal primary (v4.13.0 S2; unbounded "
                f"support), or another --fix-skew value whose support "
                f"covers the record. To reproduce this failing fit for "
                f"diagnostic purposes only, re-run with "
                f"--override-support-stop."
            )
            if args.override_support_stop:
                warnings.warn(_stop_msg + " [OVERRIDDEN by "
                              "--override-support-stop: continuing as a "
                              "DIAGNOSTIC run; do not publish these "
                              "results.]", RuntimeWarning)
                print("    *** S3 SUPPORT STOP OVERRIDDEN "
                      "(--override-support-stop): diagnostic run only.")
            else:
                print(f"\n    *** FATAL (v4.13.0 S3): {_stop_msg}")
                # SystemExit gives the non-zero exit status (2).
                raise SystemExit(2)

        # ---- 3. Central design quantiles --------------------------------------
        Q_central = design_quantiles(result.mu, result.sigma, result.gamma,
                                     return_periods)
        _set_console_decimals(Q_central)                 # v4.15.0 C8
        print("\n[3] Central design quantiles Q(T) [m^3/s]:")
        print("    T (yr) |       Q(T)")
        print("    -------+-----------")
        for T, Q in zip(return_periods, Q_central):
            print(f"    {T:6.1f} | {_fq(Q, 9)}")

        # v3: Stedinger (1983) closed-form CI cross-check (B17B App. 9 style).
        # Independent of the parametric bootstrap; n_eff includes historical
        # intervals and excludes MGB-censored years.
        # v4.6 L1: alpha=0.025 -> two-sided 95 % CI, matching the bootstrap.
        # v4.9: n_eff no longer includes a +n_perception term (perception
        # censoring removed); the regional-weighting caveat is gone with
        # the regional-weighting feature.
        if not args.no_stedinger_ci:
            # v4.11.0 N6: the n_eff formula is UNCHANGED -- non-exceedance
            # records are NOT counted. This is internally consistent with the
            # existing convention (MGB left-censored years are subtracted),
            # since both classes are left-censored records: they inform the
            # EMA fit but contribute far less than one full observation each,
            # and the Stedinger (1983) closed form has no principled partial
            # weight for them. The resulting closed-form CI is conservative
            # (slightly wide) when non-exceedance records are present; the
            # parametric bootstrap remains the primary uncertainty estimate.
            n_eff_sted = (result.n_systematic - result.n_censored
                          + result.n_intervals)
            Q_sted = stedinger_ci_quantiles(result.mu, result.sigma, result.gamma,
                                            return_periods, n_eff=n_eff_sted,
                                            alpha=0.025)
            print(f"\n[3b] Stedinger (1983) closed-form 95 % CI cross-check "
                  f"(n_eff = {n_eff_sted}):")
            if result.n_nonexceedance > 0:
                print(f"     Note: {result.n_nonexceedance} non-exceedance "
                      f"record(s) excluded from n_eff (left-censored records "
                      f"carry no full-observation weight in the closed form; "
                      f"CI is conservative).")
            print("    T (yr) |    Q_lo        Q_C        Q_hi")
            print("    -------+-------------------------------")
            for T, row in zip(return_periods, Q_sted):
                print(f"    {T:6.1f} | {_fq(row[0], 9)}  {_fq(row[1], 9)}  {_fq(row[2], 9)}")
        else:
            Q_sted = None

        # ---- 3c. MGBT low-outlier sensitivity (v4.10.0 P4) --------------------
        # Refit with the PILF screen DISABLED and report how much the design
        # quantiles move. For this record the screen flags a large fraction of
        # peaks and the direction is counter-intuitive (more low-outlier
        # censoring -> lower, more sharply bounded design floods), so the
        # sensitivity belongs next to the headline numbers, not buried.
        mgbt_sens = None
        if not args.no_mgbt_sensitivity:
            mu_u, sigma_u, gamma_u, it_u, conv_u = fit_lp3_unscreened(
                sys_q, int_lo, int_hi, ema_max_iter=args.ema_max_iter,
                nonexceed_upper_q=nonexc_upper, fix_gamma=args.fix_skew)
            Q_unscr = design_quantiles(mu_u, sigma_u, gamma_u, return_periods)
            _g_u = float(np.clip(gamma_u, -GAMMA_CLIP, GAMMA_CLIP))
            q_max_u = (math.exp(mu_u - 2.0 * sigma_u / _g_u)
                       if (sigma_u > 0 and _g_u < -1e-8) else float("inf"))
            mgbt_sens = {
                "mu": mu_u, "sigma": sigma_u, "gamma": gamma_u,
                "converged": bool(conv_u), "Q": Q_unscr, "q_max": q_max_u,
            }
            print(f"\n[3c] MGBT low-outlier sensitivity "
                  f"(PILF screen DISABLED; {result.n_censored} peaks were "
                  f"flagged in the screened fit):")
            print(f"     skew gamma: screened = {result.gamma:+.4f}  "
                  f"-> unscreened = {gamma_u:+.4f}  (converged = {conv_u})")
            if math.isfinite(q_max_u):
                print(f"     LP-III upper bound exp(tau): unscreened = "
                      f"{q_max_u:.1f} m^3/s")
            else:
                print("     LP-III upper bound exp(tau): unscreened = "
                      "unbounded (skew >= 0)")
            print("     T (yr) |  Q screened   Q unscreened     delta %")
            print("     -------+------------------------------------------")
            for T, q_s, q_u in zip(return_periods, Q_central, Q_unscr):
                d = 100.0 * (q_u / q_s - 1.0) if q_s != 0 else float("nan")
                print(f"     {T:6.1f} | {_fq(q_s, 10)}   {_fq(q_u, 10)}   {d:+8.1f}")

        # ---- 3d. Skew-treatment sensitivity (v4.12.0 S2) -----------------------
        # When the adopted fit holds the skew FIXED (--fix-skew), refit the
        # LP-III with the FREE station-skew estimator -- screened (MGBT on,
        # i.e. exactly the legacy free-skew primary) and unscreened -- on the
        # same record set, and report all three quantile sets in ONE comparison
        # table. The adopted fixed-skew quantiles remain the primary result
        # everywhere downstream (CSVs, CIs, GOF, figures); the LP-III fits are
        # documented sensitivities. Gated on --fix-skew: legacy runs are
        # unchanged.
        skew_sens = None
        if args.fix_skew is not None:
            def _lp3_upper_bound(mu_v: float, sigma_v: float,
                                 gamma_v: float) -> float:
                g_eff = float(np.clip(gamma_v, -GAMMA_CLIP, GAMMA_CLIP))
                if sigma_v > 0 and g_eff < -1e-8:
                    return math.exp(mu_v - 2.0 * sigma_v / g_eff)
                return float("inf")

            lp3_scr = mgb_ema_joint(sys_q, int_lo, int_hi,
                                    alpha_mgb=MGB_ALPHA,
                                    ema_max_iter=args.ema_max_iter,
                                    nonexceed_upper_q=nonexc_upper,
                                    verbose=False)
            Q_lp3_scr = design_quantiles(lp3_scr.mu, lp3_scr.sigma,
                                         lp3_scr.gamma, return_periods)
            mu_fs, sigma_fs, gamma_fs, it_fs, conv_fs = fit_lp3_unscreened(
                sys_q, int_lo, int_hi, ema_max_iter=args.ema_max_iter,
                nonexceed_upper_q=nonexc_upper)
            Q_lp3_uns = design_quantiles(mu_fs, sigma_fs, gamma_fs,
                                         return_periods)
            skew_sens = {
                "gamma_scr": lp3_scr.gamma, "conv_scr": bool(lp3_scr.converged),
                "qmax_scr": _lp3_upper_bound(lp3_scr.mu, lp3_scr.sigma,
                                             lp3_scr.gamma),
                "Q_scr": Q_lp3_scr,
                "gamma_uns": gamma_fs, "conv_uns": bool(conv_fs),
                "qmax_uns": _lp3_upper_bound(mu_fs, sigma_fs, gamma_fs),
                "Q_uns": Q_lp3_uns,
            }
            print(f"\n[3d] Skew-treatment sensitivity (adopted: gamma FIXED at "
                  f"{args.fix_skew:+g}; LP-III station-skew fits for "
                  f"comparison):")
            print(f"     gamma: adopted = {result.gamma:+.4f} (fixed)   "
                  f"LP-III screened = {lp3_scr.gamma:+.4f} "
                  f"(converged = {bool(lp3_scr.converged)})   "
                  f"LP-III unscreened = {gamma_fs:+.4f} "
                  f"(converged = {bool(conv_fs)})")
            _b_s = (f"{skew_sens['qmax_scr']:.1f} m^3/s"
                    if math.isfinite(skew_sens["qmax_scr"]) else "unbounded")
            _b_u = (f"{skew_sens['qmax_uns']:.1f} m^3/s"
                    if math.isfinite(skew_sens["qmax_uns"]) else "unbounded")
            _b_a = (f"{_q_max:.1f} m^3/s" if math.isfinite(_q_max)
                    else "unbounded")
            print(f"     LP-III upper bound exp(tau): adopted = {_b_a}; "
                  f"screened = {_b_s}; unscreened = {_b_u}")
            print("     T (yr) |  Q adopted   Q LP3 screened   delta %   "
                  "Q LP3 unscreened   delta %")
            print("     -------+-------------------------------------------"
                  "------------------------")
            for T, qa, qs, qu in zip(return_periods, Q_central,
                                     Q_lp3_scr, Q_lp3_uns):
                ds = 100.0 * (qs / qa - 1.0) if qa != 0 else float("nan")
                du = 100.0 * (qu / qa - 1.0) if qa != 0 else float("nan")
                print(f"     {T:6.1f} | {_fq(qa, 10)}   {_fq(qs, 12)}   {ds:+7.1f}   "
                      f"{_fq(qu, 14)}   {du:+7.1f}")

        # ---- 4. Parametric bootstrap for 95 % CIs ------------------------------
        if not args.skip_bootstrap:
            n_workers_boot = min(n_workers_req, max(args.B, 1))
            print(f"\n[4] Parametric bootstrap (B = {args.B}, workers = "
                  f"{n_workers_boot}) for 95 % quantile CIs ...")
            _Qboot, Qsummary, boot_info = parametric_bootstrap_quantiles(
                sys_q, int_lo, int_hi,
                T_array=return_periods, B=args.B,
                alpha_mgb=MGB_ALPHA,
                seed=seed_boot, n_workers=n_workers_boot,
                ema_max_iter=args.ema_max_iter,
                nonexceed_upper_q=nonexc_upper,
                fix_gamma=args.fix_skew, verbose=True,
            )
            # v4.7 R1: failure counts now come from boot_info (the return dict)
            # rather than being lost after the verbose print. The bootstrap
            # gamma-clip events are still readable via gamma_clip_count() for
            # back-compat, but boot_info["gamma_clip_events"] is the authoritative
            # value and equals it after the function call.
            boot_clip_events = boot_info["gamma_clip_events"]
            print("\n    T (yr) |    Q_0.025      Q_0.50      Q_0.975")
            print("    -------+---------------------------------------")
            for T, row in zip(return_periods, Qsummary):
                print(f"    {T:6.1f} | {_fq(row[0], 9)}    {_fq(row[1], 9)}    {_fq(row[2], 9)}")
            print(f"    Bootstrap: B_eff = {boot_info['B_effective']} / "
                  f"B = {boot_info['B_requested']}  "
                  f"(exceptions: {boot_info['n_exceptions']}, "
                  f"non-converged: {boot_info['n_nonconverged']})")
            if boot_clip_events > 0:
                # v4.9.1: phrasing clarified. `boot_clip_events` counts
                # per-iteration `_clip_gamma` triggers aggregated across all
                # replicates -- a single replicate can contribute multiple
                # events (one per inner EMA iteration where |gamma| > GAMMA_CLIP),
                # so this is NOT a per-replicate count. Use B_effective for
                # the converged-replicate count.
                print(f"    Gamma-clip events during bootstrap: {boot_clip_events} "
                      f"(aggregated across {args.B} replicates; per-iteration count)")
                # v4.9.2 R1: consolidate the per-worker `_clip_gamma` warnings
                # into a single parent-emitted warning per stage. The workers
                # suppress their own warnings (see `_in_worker` flag set in
                # `_mp_worker_init`); the aggregated count is what the user
                # needs to act on.
                warnings.warn(
                    f"Bootstrap stage hit GAMMA_CLIP = {GAMMA_CLIP} on "
                    f"{boot_clip_events} per-iteration events "
                    f"(B = {args.B}; B_effective = {boot_info['B_effective']}). "
                    f"If the clip rate is "
                    f"high relative to B_effective, the LP-III tail at the fitted "
                    f"sample is unstable and the bootstrap CI may be saturating "
                    f"against the clip boundary.",
                    RuntimeWarning,
                )
            # v4.9.2 R2: surface a high bootstrap failure rate. Dropped
            # replicates are EXCLUDED from the percentile estimation; if
            # failures are correlated with the parameter excursion they bias
            # the surviving CI distribution, not just widen it.
            _boot_fail = boot_info["B_requested"] - boot_info["B_effective"]
            if (boot_info["B_requested"] > 0 and
                    _boot_fail / boot_info["B_requested"] > NONCONVERGENCE_WARN_FRAC):
                warnings.warn(
                    f"Bootstrap lost {_boot_fail} / {boot_info['B_requested']} "
                    f"({100.0 * _boot_fail / boot_info['B_requested']:.1f}%) "
                    f"replicates to non-convergence or exceptions, exceeding the "
                    f"{100.0 * NONCONVERGENCE_WARN_FRAC:.0f}% threshold. Surviving "
                    f"replicates are a conditional sample and the percentile "
                    f"estimates may be biased, not just noisier. Inspect the "
                    f"input record and consider raising --ema-max-iter (currently "
                    f"{args.ema_max_iter}; replicates are already retried once at "
                    f"{EMA_MAX_INNER_ITER_RETRY}), loosening EMA_TOL_*, or "
                    f"rejecting the fit.",
                    RuntimeWarning,
                )
        else:
            Qsummary = None
            boot_clip_events = 0
            boot_info = None
            n_workers_boot = 0

        # ---- 5. Goodness of fit ------------------------------------------------
        if not args.skip_gof:
            n_workers_gof = min(n_workers_req, max(args.M, 1))
            print(f"\n[5] Goodness-of-fit Monte Carlo (M = {args.M}, workers = "
                  f"{n_workers_gof}) ...")
            gof = gof_monte_carlo(result,
                                  systematic_q=sys_q,
                                  interval_low_q=int_lo,
                                  interval_high_q=int_hi,
                                  alpha_mgb=MGB_ALPHA,
                                  M=args.M, seed=seed_gof,
                                  n_workers=n_workers_gof,
                                  ema_max_iter=args.ema_max_iter,
                                  nonexceed_upper_q=nonexc_upper,
                                  fix_gamma=args.fix_skew, verbose=True)
            print(f"    Anderson-Darling A^2 (obs) = {gof['AD_obs']:.4f},  "
                  f"p = {gof['p_AD']:.3f}")
            print(f"    Kolmogorov-Smirnov D (obs) = {gof['KS_obs']:.4f},  "
                  f"p = {gof['p_KS']:.3f}")
            print(f"    GOF EDF size n_obs         = {gof['n_obs_for_gof']}  "
                  f"(systematic point peaks only; intervals/censored excluded)")
            # v4.9.2 R1: consolidate the per-worker GOF gamma-clip warnings into
            # a single parent-emitted warning.
            _gof_clip = int(gof.get("gof_clip_events", 0))
            if _gof_clip > 0:
                print(f"    Gamma-clip events during GOF MC: {_gof_clip} "
                      f"(aggregated across {args.M} replicates; per-iteration count)")
                warnings.warn(
                    f"GOF MC stage hit GAMMA_CLIP = {GAMMA_CLIP} on "
                    f"{_gof_clip} per-iteration events "
                    f"(M = {args.M}; M_effective = {gof['M_eff']}). Same caveat "
                    f"as the bootstrap warning: high clip rates indicate an "
                    f"unstable LP-III tail and the null statistic distribution "
                    f"may saturate against the clip boundary.",
                    RuntimeWarning,
                )
            # v4.9.2 R2: same failure-rate threshold as the bootstrap.
            _gof_fail = args.M - gof["M_eff"]
            if args.M > 0 and _gof_fail / args.M > NONCONVERGENCE_WARN_FRAC:
                warnings.warn(
                    f"GOF MC lost {_gof_fail} / {args.M} "
                    f"({100.0 * _gof_fail / args.M:.1f}%) replicates to "
                    f"non-convergence or exceptions, exceeding the "
                    f"{100.0 * NONCONVERGENCE_WARN_FRAC:.0f}% threshold. The null "
                    f"AD / KS distributions are conditional on convergence; if "
                    f"the dropped replicates are correlated with the parameter "
                    f"excursion, the p-values may be biased.",
                    RuntimeWarning,
                )
        else:
            gof = None
            n_workers_gof = 0

        # ---- 6. Write CSV outputs ----------------------------------------------
        # v4.11.0 N2: output names carry --file-tag (default 'toro' keeps the
        # legacy names byte-identical).
        out_quant = os.path.join(args.outdir,
                                 f"flood_frequency_quantiles_{args.file_tag}.csv")
        df_q_cols = {
            "return_period_yr": return_periods,
            "annual_exceedance_prob": 1.0 / return_periods,
            "Q_central_cms":  Q_central,
        }
        # v4.6 L1: CSV column names now reflect the actual percentiles
        # (Q_0.025 / Q_0.50 / Q_0.975 = 95 % CI bounds + median). The v4.5
        # column names Q_0p05_bootstrap_cms / Q_0p95_bootstrap_cms carried
        # the same numerical values but the labels suggested a 90 % CI.
        if Qsummary is not None:
            df_q_cols["Q_0p025_bootstrap_cms"] = Qsummary[:, 0]
            df_q_cols["Q_0p50_bootstrap_cms"]  = Qsummary[:, 1]
            df_q_cols["Q_0p975_bootstrap_cms"] = Qsummary[:, 2]
        if Q_sted is not None:
            # Stedinger now computed at alpha=0.025 (95 % CI), matching the
            # bootstrap; column names updated accordingly.
            df_q_cols["Q_0p025_stedinger_cms"] = Q_sted[:, 0]
            df_q_cols["Q_0p975_stedinger_cms"] = Q_sted[:, 2]
        df_q = pd.DataFrame(df_q_cols)
        _RUN["writing"] = True                            # v4.15.1 C2
        df_q.to_csv(out_quant, index=False)
        _note_written(out_quant)
        print(f"\n[6] Quantile table written to: {out_quant}")

        out_diag = os.path.join(args.outdir,
                                f"flood_frequency_diagnostics_{args.file_tag}.csv")
        # v3: report mu/sigma in log10 (B17C / PeakFQ convention) as the
        # headline values, with natural-log internals preserved for traceability.
        # v4.9: the n_perception, perception_periods, skew_weighting, and
        # skew_mse_method rows are gone (no perception censoring, no regional
        # weighting); the conditional rows under regional weighting are gone.
        diag_rows = [
            ("mu_log10",           result.mu / LN10),
            ("sigma_log10",        result.sigma / LN10),
            ("gamma_skew",         result.gamma),
            ("mu_ln_internal",     result.mu),
            ("sigma_ln_internal",  result.sigma),
            ("log_base_internal",  "natural"),
            ("mgb_threshold_cms",  result.threshold_q),
            ("n_systematic",       result.n_systematic),
            ("n_intervals",        result.n_intervals),
        ]
        # v4.11.0 N1: non-exceedance provenance rows, written ONLY when such
        # records are present so legacy two-class diagnostics CSVs remain
        # byte-identical to v4.10.5.
        if result.n_nonexceedance > 0:
            diag_rows += [
                ("n_nonexceedance",  result.n_nonexceedance),
                ("nonexceedance_upper_bounds_cms",
                    ";".join(f"{u:g}" for u in np.sort(nonexc_upper))),
            ]
        diag_rows += [
            ("n_zero_flow_systematic_dropped", n_zero_flow),
            ("n_total",            result.n_total),
            ("n_censored_by_mgb",  result.n_censored),
            ("n_pilfs_flagged",    result.n_censored),
            ("mgb_alpha",          MGB_ALPHA),
            ("mgb_critical_values","cohn_2013_eta_k"),
            ("outer_iters_mgb_ema", result.n_outer_iter),
            ("inner_iters_final",  result.n_inner_iter),
            ("converged",          int(result.converged)),
            # v4.10.0 C1: archive the inner-EMA iteration caps actually used.
            ("ema_max_inner_iter",       int(args.ema_max_iter)),
            ("ema_max_inner_iter_retry", int(EMA_MAX_INNER_ITER_RETRY)),
            # v4.10.0 P4: LP-III upper support bound exp(tau). Finite only when
            # the fitted skew is negative (bounded-above tail); "inf" otherwise.
            ("lp3_upper_bound_cms",
                f"{_q_max:.4f}" if math.isfinite(_q_max) else "inf"),
            ("return_periods",
                ",".join(f"{t:g}" for t in return_periods)),
            ("bootstrap_ci_coverage",        "0.95"),  # v4.6 L1: explicit
            ("gamma_clip_events_main_fit",   main_clip_events),
            ("gamma_clip_events_bootstrap",  boot_clip_events),
            # v4.7 R1: bootstrap failure counts now archived (symmetric with
            # the GOF MC rows below). B_effective is the count of replicates
            # actually used in the percentile computation; n_exceptions and
            # n_nonconverged together account for B - B_effective. These
            # values were printed to stdout in v4.6 verbose mode but never
            # written to the CSV.
            ("bootstrap_B_requested",
                boot_info["B_requested"] if boot_info is not None else 0),
            ("bootstrap_B_effective",
                boot_info["B_effective"] if boot_info is not None else 0),
            ("bootstrap_n_exceptions",
                boot_info["n_exceptions"] if boot_info is not None else 0),
            ("bootstrap_n_nonconverged",
                boot_info["n_nonconverged"] if boot_info is not None else 0),
            # v4.10.0 C1: replicates that failed at ema_max_inner_iter but
            # converged on the retry at ema_max_inner_iter_retry (included in
            # B_effective). A large value means the base cap is marginal.
            ("bootstrap_n_recovered_by_retry",
                boot_info["n_recovered"] if boot_info is not None else 0),
            # v4.7 d7 / v4.10.0 P2: archive args.workers (user request) and the
            # resolved worker counts. As of v4.10.0 the per-replicate streams are
            # spawned per replicate (SeedSequence(seed).spawn(B)), so n_workers is
            # NO LONGER part of the reproduction key -- results depend only on
            # (seed, B/M). These rows are retained for provenance / speed audits.
            ("rng_worker_independent", 1),
            ("args_workers_user",
                "default(os.cpu_count())" if args.workers is None
                else str(int(args.workers))),
            ("os_cpu_count_at_runtime",      int(os.cpu_count() or 1)),
            ("n_workers_bootstrap",          int(n_workers_boot)),
            ("n_workers_gof",                int(n_workers_gof)),
            # v4.5 M1: archive the derived bootstrap and GOF seeds. Both
            # are deterministic functions of args.seed.
            # v4.6 m5: archived as 128-bit hex digests of the SeedSequence
            # state (16 bytes), not the v4.5 uint32 reduction. This preserves
            # the full entropy of the spawned SeedSequence for archival
            # re-runs without changing what gets reported as args.seed.
            ("seed_user",                    args.seed),
            ("seed_bootstrap_digest",        seed_boot_digest),
            ("seed_gof_digest",              seed_gof_digest),
        ]
        if gof is not None:
            diag_rows += [
                ("AD_stat_obs", gof["AD_obs"]),
                ("p_AD",        gof["p_AD"]),
                ("KS_stat_obs", gof["KS_obs"]),
                ("p_KS",        gof["p_KS"]),
                ("M_GOF_effective", gof["M_eff"]),
                ("gof_n_exceptions", gof.get("gof_n_exc", 0)),
                ("gof_n_nonconverged", gof.get("gof_n_nonconv", 0)),
                ("gof_n_recovered_by_retry", gof.get("gof_n_recovered", 0)),
                # v4.5 M2: surface the GOF MC gamma-clip count alongside
                # the main-fit and bootstrap clip counts. Symmetric with
                # gamma_clip_events_main_fit and gamma_clip_events_bootstrap.
                ("gamma_clip_events_gof", gof.get("gof_clip_events", 0)),
            ]
        # v4.8 d5: record the Stedinger CI coverage symmetrically with
        # bootstrap_ci_coverage. Written only when the Stedinger CI was
        # computed (i.e. when --no-stedinger-ci was NOT set), matching how
        # Q_0p025_/Q_0p975_stedinger_cms are gated in the quantile CSV.
        # The value matches the alpha=0.025 default fixed in v4.6 L1.
        if Q_sted is not None:
            diag_rows += [
                ("stedinger_ci_coverage", "0.95"),
            ]
        # v4.10.0 P3: regulation-regime provenance and homogeneity screen.
        diag_rows += [
            ("regime_filter", args.regime if args.regime is not None else "none(all_pooled)"),
        ]
        # v4.15.0 N8: written only when --leave-out-type is used, so that the
        # diagnostics CSV of a run without it is that of v4.14.3.
        if args.leave_out_type:
            diag_rows += [
                ("record_types_left_out",
                    "; ".join(str(t).strip() for t in args.leave_out_type)),
                ("n_records_left_out", int(df.attrs.get("n_left_out", 0))),
            ]
        if regime_report is not None:
            _regs = list(regime_report["regimes"].keys())
            diag_rows += [
                ("n_regulation_regimes", len(_regs)),
                ("regulation_regimes", "; ".join(_regs)),
            ]
            if "mannwhitney" in regime_report:
                diag_rows += [
                    ("regime_homogeneity_mannwhitney_p",
                        f"{regime_report['mannwhitney']['p']:.6g}"),
                ]
        # v4.10.0 P4: MGBT low-outlier sensitivity (unscreened refit).
        if mgbt_sens is not None:
            diag_rows += [
                ("mgbt_sensitivity_computed", 1),
                ("gamma_unscreened", f"{mgbt_sens['gamma']:.6f}"),
                ("lp3_upper_bound_unscreened_cms",
                    f"{mgbt_sens['q_max']:.4f}" if math.isfinite(mgbt_sens["q_max"]) else "inf"),
            ]
            # Per-T screened vs unscreened quantiles for the record.
            for T, q_s, q_u in zip(return_periods, Q_central, mgbt_sens["Q"]):
                diag_rows.append(
                    (f"Q_T{T:g}_screened_vs_unscreened_cms",
                     f"{q_s:.4f};{q_u:.4f}"))
        else:
            diag_rows += [("mgbt_sensitivity_computed", 0)]
        # v4.12.0 S2: skew-treatment provenance and LP-III station-skew
        # sensitivity quantiles, written ONLY under --fix-skew so legacy
        # diagnostics CSVs remain byte-identical.
        if args.fix_skew is not None:
            diag_rows += [
                ("skew_treatment", f"fixed_gamma={args.fix_skew:g}"),
                ("gamma_fixed_value", f"{args.fix_skew:g}"),
            ]
            if skew_sens is not None:
                diag_rows += [
                    ("gamma_lp3_station_screened",
                        f"{skew_sens['gamma_scr']:.6f}"),
                    ("lp3_station_screened_converged",
                        int(skew_sens["conv_scr"])),
                    ("lp3_station_screened_upper_bound_cms",
                        f"{skew_sens['qmax_scr']:.4f}"
                        if math.isfinite(skew_sens["qmax_scr"]) else "inf"),
                    ("gamma_lp3_station_unscreened",
                        f"{skew_sens['gamma_uns']:.6f}"),
                    ("lp3_station_unscreened_converged",
                        int(skew_sens["conv_uns"])),
                    ("lp3_station_unscreened_upper_bound_cms",
                        f"{skew_sens['qmax_uns']:.4f}"
                        if math.isfinite(skew_sens["qmax_uns"]) else "inf"),
                ]
                for T, qa, qs, qu in zip(return_periods, Q_central,
                                         skew_sens["Q_scr"],
                                         skew_sens["Q_uns"]):
                    diag_rows.append(
                        (f"Q_T{T:g}_adopted_vs_lp3screened_vs_lp3unscreened_cms",
                         f"{qa:.4f};{qs:.4f};{qu:.4f}"))
        pd.DataFrame(diag_rows, columns=["key", "value"]).to_csv(out_diag, index=False)
        _note_written(out_diag)                          # v4.15.1 C2
        print(f"    Diagnostics written to:    {out_diag}")

        # v4.15.0 C10: what is needed to repeat the run. It goes to the
        # console, to the workbook and, with --run-record, to a JSON file; the
        # two CSVs just written do not carry it and are unchanged.
        _prov = _run_provenance(args, _input_sha256, _input_bytes,
                                seed_boot_digest, seed_gof_digest,
                                return_periods)
        # v4.15.1 D1: the run in words, for the workbook and the run record.
        _method = _method_statements(
            args, result, df, n_zero_flow, len(sys_q), _q_max, _q_req,
            _skew_default_applied, boot_info, gof, mgbt_sens, skew_sens)
        _RUN.update(prov=_prov, method=_method)

        # v4.10.4: also assemble a formatted multi-sheet .xlsx workbook from the
        # two CSVs just written (design quantiles + CIs, MGBT sensitivity,
        # diagnostics, read-me). Derived columns are Excel formulas, written
        # without cached values (see write_xlsx_outputs).
        if not args.no_xlsx:
            try:
                out_xlsx = write_xlsx_outputs(
                    args.outdir,
                    quant_csv=f"flood_frequency_quantiles_{args.file_tag}.csv",
                    diag_csv=f"flood_frequency_diagnostics_{args.file_tag}.csv",
                    xlsx_name=f"flood_frequency_results_{args.file_tag}.xlsx",
                    station_label=args.station_label,
                    station_longname=station_longname,
                    show_manuscript_line=legacy_toro_identity,
                    provenance=_prov,
                    method=_method,                      # v4.15.1 D1
                )
                _note_written(out_xlsx)                  # v4.15.1 C2
                print(f"    Excel workbook written to: {out_xlsx}")
            except Exception as exc:  # never let an xlsx hiccup kill the run
                warnings.warn(f"XLSX export failed ({exc}); CSV outputs are "
                              f"unaffected.", RuntimeWarning)
                # v4.15.1 C2: the run goes on, but it is not complete
                # without its workbook: _close_run() says so.
                _RUN["failed"].append(
                    (f"flood_frequency_results_{args.file_tag}.xlsx",
                     f"{type(exc).__name__}: {exc}"))

        # ---- 7. Figures --------------------------------------------------------
        if not args.no_figures and Qsummary is not None:
            print("\n[7] Building Figure 1 and Figure 2 ...")
            # v4.12.4 G4f: apply the CLI figure dimensions (module state read
            # by every figure builder) before any figure is constructed.
            _set_figure_dims_mm(args.fig_width_mm, args.fig_height_mm)
            _set_figure_bbox_mode(args.figure_bbox)   # v4.13.2 G7c
            _configure_matplotlib()
            _font_note = _figure_font_note()             # v4.15.0 C13
            if _font_note:
                print(f"    NOTE: {_font_note}")

            # v4.12.0 S2: family label for the fitted-curve legend entries.
            if args.fix_skew is None:
                _curve_label = "LP-III (EMA fit)"
            elif args.fix_skew == 0.0:
                _curve_label = "Lognormal (EMA fit,\n" + r"$\gamma = 0$ fixed)"
            else:
                _curve_label = ("LP-III (EMA fit,\n"
                                rf"$\gamma = {args.fix_skew:+g}$ fixed)")

            # Conditional means E[Y | a <= Y <= b] under the fitted LP-III
            # (used both as plotting Y-coordinate and as Q-Q "observed" for
            # historical intervals; a display convention of this script, see
            # the docstring of build_figure2).
            # v4: single batched call replaces the per-interval loop.
            if len(int_lo) > 0:
                int_cm_moms = conditional_moments_batch(
                    np.log(int_lo), np.log(int_hi),
                    result.mu, result.sigma, result.gamma, kmax=1,
                )
                int_cm = np.exp(int_cm_moms[:, 0])
                # v4.11.0 N4: clamp the DISPLAY conditional means into their
                # own intervals. With a negative fitted skew the LP-III support
                # ends at exp(tau); an interval lying entirely ABOVE that bound
                # receives a support-clipped conditional mean BELOW its own
                # lower bound (the quadrature clips the integration range to
                # the support edge -- a property of the fit, not of the
                # record). For plotting positions, marker placement, and the
                # Q-Q pseudo-observations the marker must stay inside the
                # reported interval (matplotlib also rejects negative yerr), so
                # clip to [lo, hi]. A marker pinned at its lower bound while
                # the theoretical quantile saturates at exp(tau) is the honest
                # rendering of that support failure. No-op when the
                # conditional means already lie inside their intervals (legacy
                # Toro: figures bit-identical).
                int_cm = np.clip(int_cm, int_lo, int_hi)
            else:
                int_cm = np.empty(0)

            # v4.11.0 N4: conditional means for the non-exceedance records,
            # E[ln Q | 0 <= Q <= U_j] under the fitted LP-III -- the same
            # pseudo-observation convention as the intervals, with the
            # left-censor floor as the lower integration bound (identical to
            # the EMA's own encoding of these records).
            if n_nonexc > 0:
                nonexc_cm_moms = conditional_moments_batch(
                    np.full(n_nonexc, LN_LEFT_CENSOR_FLOOR),
                    np.log(nonexc_upper),
                    result.mu, result.sigma, result.gamma, kmax=1,
                )
                nonexc_cm = np.exp(nonexc_cm_moms[:, 0])
                # Same display clamp as the intervals (upper side only; the
                # lower support of these records is 0).
                nonexc_cm = np.minimum(nonexc_cm, nonexc_upper)
            else:
                nonexc_cm = np.empty(0)

            # v4.12.1 G1: presentation-only provenance split of the interval
            # family -- palaeoflood rows get their own marker and legend
            # entry (and water-year annotation, when the workbook carries the
            # column). The fit, plotting positions, and CSVs are untouched;
            # with no 'Palaeoflood interval' rows the figures render exactly
            # as before.
            if len(int_lo) > 0:
                int_is_palaeo = interval_palaeoflood_mask(df)
                if (int_is_palaeo.size != len(int_lo)
                        or not int_is_palaeo.any()):
                    int_is_palaeo = None
            else:
                int_is_palaeo = None

            # v4.12.3 G3b: class split of the non-exceedance family --
            # 'Perception non-exceedance' rows (palaeoflood perception
            # window, violet) vs 'Censored non-exceedance' rows (systematic
            # record, steel blue). Figure layer only; the left-censored
            # encoding is identical for both classes (v4.11.0 N1/N3).
            if len(nonexc_upper) > 0:
                nonexc_is_perception = nonexceedance_perception_mask(df)
                if nonexc_is_perception.size != len(nonexc_upper):
                    nonexc_is_perception = None
            else:
                nonexc_is_perception = None

            # v4.9: standard Weibull plotting positions on the augmented
            # observed sample (n_sys + n_int). The v4.x Hirsch-style
            # historically-weighted form collapsed identically to this
            # once perception-period censoring was removed; see
            # _weibull_plotting_positions. v4.11.0 N4: non-exceedance records
            # are ranked by conditional mean (drawn at their bound).
            T_plot, F_emp, is_sys, is_int, is_nonexc = _weibull_plotting_positions(
                sys_q, int_cm, nonexc_cm,
            )

            # v4.14.3 G13: the combined dual-CI frequency curve is opt-out.
            if not args.no_figure1:
                paths1 = build_figure1(
                    result=result,
                    sys_q=sys_q, int_lo=int_lo, int_hi=int_hi,
                    int_cond_means=int_cm,
                    T_csv=np.asarray(return_periods, dtype=float),
                    Q_lo_csv=Qsummary[:, 0],
                    Q_hi_csv=Qsummary[:, 2],
                    T_plot=T_plot, is_sys=is_sys, is_int=is_int,
                    outdir=args.outdir,
                    # v4.10.1: overlay the Stedinger closed-form CI when available.
                    Q_lo_sted=(Q_sted[:, 0] if Q_sted is not None else None),
                    Q_hi_sted=(Q_sted[:, 2] if Q_sted is not None else None),
                    nonexc_upper=nonexc_upper, is_nonexc=is_nonexc,
                    basename=f"figure1_flood_frequency_curve_{args.file_tag}",
                    curve_label=_curve_label,
                    int_is_palaeo=int_is_palaeo,
                    nonexc_is_perception=nonexc_is_perception,
                )
                for ext, p in paths1.items():
                    print(f"    Figure 1 ({ext}): {p}")
            else:
                print("    Figure 1 (combined dual-CI curve): skipped "
                      "(--no-figure1).")

            # v4.10.2: dedicated single-CI frequency curves -- one for the
            # parametric-bootstrap CI, one for the Stedinger (1983) closed-form
            # CI -- with identical layout so each uncertainty estimate can be
            # presented on its own axes.
            paths_boot = build_single_ci_figure(
                result=result,
                sys_q=sys_q, int_lo=int_lo, int_hi=int_hi, int_cond_means=int_cm,
                T_csv=np.asarray(return_periods, dtype=float),
                Q_lo_csv=Qsummary[:, 0], Q_hi_csv=Qsummary[:, 2],
                T_plot=T_plot, is_sys=is_sys, is_int=is_int, outdir=args.outdir,
                method_label="95% bootstrap\nconfidence interval",
                basename=f"figure_bootstrap_confidence_interval_{args.file_tag}",
                band_color=COLOR_BAND, edge_color=COLOR_BAND_ED,
                nonexc_upper=nonexc_upper, is_nonexc=is_nonexc,
                curve_label=_curve_label,
                int_is_palaeo=int_is_palaeo,
                nonexc_is_perception=nonexc_is_perception,
            )
            for ext, p in paths_boot.items():
                print(f"    Figure (bootstrap CI) ({ext}): {p}")

            if Q_sted is not None:
                paths_sted = build_single_ci_figure(
                    result=result,
                    sys_q=sys_q, int_lo=int_lo, int_hi=int_hi, int_cond_means=int_cm,
                    T_csv=np.asarray(return_periods, dtype=float),
                    Q_lo_csv=Q_sted[:, 0], Q_hi_csv=Q_sted[:, 2],
                    T_plot=T_plot, is_sys=is_sys, is_int=is_int, outdir=args.outdir,
                    method_label="95% Stedinger\nconfidence interval",
                    basename=f"figure_stedinger_confidence_interval_{args.file_tag}",
                    band_color=COLOR_BAND, edge_color=COLOR_BAND_ED,  # G9c: cyan
                    nonexc_upper=nonexc_upper, is_nonexc=is_nonexc,
                    curve_label=_curve_label,
                    int_is_palaeo=int_is_palaeo,
                    nonexc_is_perception=nonexc_is_perception,
                )
                for ext, p in paths_sted.items():
                    print(f"    Figure (Stedinger CI) ({ext}): {p}")
            else:
                print("    Figure (Stedinger CI): skipped (--no-stedinger-ci).")

            paths2 = build_figure2(
                result=result,
                sys_q=sys_q, int_cond_means=int_cm,
                F_emp=F_emp, is_sys=is_sys, is_int=is_int,
                gof=gof, M_GOF=args.M, outdir=args.outdir,
                nonexc_cond_means=nonexc_cm,
                basename=f"figure2_quantile_quantile_diagnostic_{args.file_tag}",
                int_is_palaeo=int_is_palaeo,
                nonexc_is_perception=nonexc_is_perception,
            )
            for ext, p in paths2.items():
                print(f"    Figure 2 ({ext}): {p}")

            # v4.14.2 G12: Stedinger-consistent Q-Q (closed-form band on the
            # Q-Q axes) for the matched Stedinger mosaic pairing. Additive and
            # opt-in: only when --mosaics is set and the Stedinger CI is
            # active; the default sampling-envelope Q-Q above is untouched.
            if args.mosaics and Q_sted is not None:
                paths2s = build_figure2(
                    result=result,
                    sys_q=sys_q, int_cond_means=int_cm,
                    F_emp=F_emp, is_sys=is_sys, is_int=is_int,
                    gof=gof, M_GOF=args.M, outdir=args.outdir,
                    nonexc_cond_means=nonexc_cm,
                    basename=(f"figure2_quantile_quantile_diagnostic_"
                              f"stedinger_{args.file_tag}"),
                    int_is_palaeo=int_is_palaeo,
                    nonexc_is_perception=nonexc_is_perception,
                    stedinger_band={"n_eff": n_eff_sted, "alpha": 0.025},
                )
                for ext, _pp in paths2s.items():
                    print(f"    Figure 2 (Stedinger-consistent) ({ext}): {_pp}")

            # v4.14.1 G11: two-panel publication mosaics (opt-in; the parse-
            # time guards guarantee --figure-bbox full and that the source
            # panels above were written on the shared fixed canvas).
            if args.mosaics:
                _w_tot = 2.0 * args.fig_width_mm + MOSAIC_GAP_MM
                print(f"\n[7b] Composing two-panel mosaics "
                      f"({_w_tot:g} x {args.fig_height_mm:g} mm) ...")
                mosaic_paths = build_mosaics(
                    outdir=args.outdir, file_tag=args.file_tag,
                    include_stedinger=(Q_sted is not None),
                    panel_w_mm=args.fig_width_mm,
                    panel_h_mm=args.fig_height_mm)
                for _stem, _fmts in mosaic_paths.items():
                    for _ext, _p in _fmts.items():
                        print(f"    Mosaic ({_stem}) ({_ext}): {_p}")
        elif args.no_figures:
            print("\n[7] Figure generation skipped (--no-figures).")
        else:
            print("\n[7] Figure generation skipped (no bootstrap CI available).")

        _print_provenance(_prov)                         # v4.15.0 C10
        # v4.15.1 C2: the run record and the closing line are written by
        # _close_run(), which main() calls next.


    def main():
        """v4.15.1 C2: the analysis and its outputs (_analysis(), which is
        main() of v4.15.0), then the check that every file of the run was
        written (_close_run())."""
        _RUN.clear()
        _RUN["failed"] = []
        del _FILES_WRITTEN[:]
        try:
            _analysis()
        except OSError as _exc:
            # A file that cannot be read or written while the outputs are being
            # written ends the run in plain words (_close_run). Any other
            # error, and a console that was closed, is left to Python.
            if not _RUN.get("writing") or isinstance(_exc, BrokenPipeError):
                raise
            _RUN["stopped_by"] = _exc
        _close_run()


    if __name__ == "__main__":
        main()
# <<<<< STAGE SECTION END: fit <<<<<
