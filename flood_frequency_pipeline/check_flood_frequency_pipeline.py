#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_flood_frequency_pipeline.py -- show that flood_frequency_pipeline.py
writes what the three stage scripts write.

Purpose
-------
Runs a station three ways and compares every file:

  P  the pipeline:  python flood_frequency_pipeline.py --config ...
  R  the three scripts, one after another, each reading what the script
     before it wrote (an independent chain);
  S  script 2 and script 3 again, each on the file that the PIPELINE handed
     on, so that pipeline and script read the very same bytes.

The scripts are run with the arguments that the pipeline itself used (taken
from its run record), only the folders differing.

What is compared, and how
-------------------------
  .csv .txt   byte for byte
  .png        byte for byte; failing that, pixel by pixel
  .pdf        byte for byte; failing that, page content and every embedded
              stream (a PDF carries its creation time)
  .svg        byte for byte; failing that, after the date and the element
              identifiers that Matplotlib generates are set aside
  .xlsx       byte for byte; failing that, every cell and number format of
              every sheet. Cells that must differ are listed as such: in the
              stage-3 workbook the SHA-256 of the script that ran and the
              time of the run and, in comparison R, the identity of the
              input file (a workbook carries the time at which it was saved,
              so two runs never give the same bytes)
  console     what each stage printed, once folders, times of day, durations
              and those same identities are set aside, and with them the
              size that stage 1 prints for a workbook (it follows the time
              of saving by a few bytes). Where Python names
              a file and a line (a warning, a traceback), the pipeline names
              its own file; the check converts that line to the line of the
              stage script with the offset recorded in the pipeline, so the
              comparison also tests that offset.

Usage
-----
  python check_flood_frequency_pipeline.py \\
      --pipeline flood_frequency_pipeline.py \\
      --reconstruct reconstruct_peaks.py \\
      --screen statistical_screening_prior_to_ffa.py --fit ema_ffa.py \\
      --config navaluenga.yaml --station-label "Navaluenga (CEDEX 3231)" \\
      --station-longname "Navaluenga (CEDEX 3231), río Alberche" \\
      --file-tag navaluenga --workdir check_navaluenga \\
      [--reconstruct-opts ...] [--screen-opts ...] [--fit-opts ...]

  --workdir FOLDER     folder of the check: the three runs, what they printed
                       and the summary of the comparison. It is emptied
                       when the check starts, so it must be a new folder,
                       an empty one, or the folder of an earlier check; any
                       other folder is refused and left as it is.
  --synthetic A|B      use a synthetic station instead of --config (A: the
                       shape of the worked example; B: CSV input, a small
                       stream, no palaeoflood, regulated). Not real data.
  --start-method NAME  start the worker processes of stage 3 by fork, spawn
                       or forkserver in every run (spawn is what Windows
                       and macOS do)
  --cwd FOLDER         folder from which every run is started (default: the
                       folder of the configuration; stage 1 looks for its
                       input files in ./data)

Exit status: 0 every comparison passed; 1 a difference that was not
expected; 2 the check could not be made.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MARKERS = {"--reconstruct-opts": "reconstruct", "--screen-opts": "screen",
           "--fit-opts": "fit"}
STAGE_KEYS = ("reconstruct", "screen", "fit")
PIPELINE_FOLDERS = {"reconstruct": "1_reconstruction", "screen": "2_screening",
                    "fit": "3_frequency_analysis"}
# Rows of the sheet 'Provenance' of the stage-3 workbook that cannot be equal.
ALWAYS_DIFFERENT = {"Script SHA-256", "Run started (UTC)"}
DIFFERENT_INPUT = {"Input SHA-256", "Input size (bytes)"}


# ---------------------------------------------------------------------------
# Synthetic stations (not real data)
# ---------------------------------------------------------------------------
def _es(value: float, flag: str = "") -> str:
    s = f"{value:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return f"{s} {flag}".strip()


def _xml_row(cells) -> str:
    return ("   <Row>" + "".join(
        f'<Cell><Data ss:Type="String">{c}</Data></Cell>' for c in cells)
        + "</Row>\n")


def _write_cedex(path: Path, title: str, code: str, rows) -> None:
    text = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<?mso-application progid="Excel.Sheet"?>\n'
            '<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"\n'
            ' xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">\n'
            ' <Worksheet ss:Name="Hoja1">\n  <Table>\n')
    text += _xml_row([title])
    text += _xml_row(["Estaci\u00f3n", "A\u00f1o", "Fecha", "Caudal m3/s"])
    for year, value, flag in rows:
        token = "- -" if value is None else _es(value, flag)
        date = "-" if value is None else f"15/01/{year + 1}"
        text += _xml_row([code, f"{year}-{year + 1}", date, token])
    text += '  </Table>\n </Worksheet>\n</Workbook>\n'
    path.write_text(text, encoding="utf-8")


def make_station_a(folder: Path) -> dict:
    """The shape of the worked example: CEDEX input, 1973-2020, 33 observed
    years, 9 with a daily peak only (one above the calibration range), 5
    without a record, a palaeoflood in a perception window 1970-1973."""
    import numpy as np
    data = folder / "data"
    data.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261226)
    years = list(range(1973, 2021))
    observed = {1974, 1975, 1988} | set(range(1991, 2021))
    daily_only = {1976, 1977, 1978, 1979, 1980, 1983, 1984, 1987, 1989}
    qi = np.exp(rng.normal(5.0, 1.0, size=len(years)))
    ratio = np.maximum(np.exp(rng.normal(0.35, 0.12, size=len(years))), 1.02)
    qd_of = dict(zip(years, qi / ratio))
    qi_of = dict(zip(years, qi))
    qd_of[1989] = 1.35 * max(qd_of[y] for y in observed)
    rows_qd = [(y, round(float(qd_of[y]), 2)
                if (y in observed or y in daily_only) else None, "")
               for y in years]
    rows_qi = [(y, round(float(qi_of[y]), 2) if y in observed else None,
                "*" if y == 1988 else "") for y in years]
    _write_cedex(data / "synthA_caudal_maximo_medio_diario.xml",
                 "Caudal m\u00e1ximo medio diario", "9001", rows_qd)
    _write_cedex(data / "synthA_caudal_maximo_instantaneo.xml",
                 "Caudal m\u00e1ximo instant\u00e1neo", "9001", rows_qi)
    config = folder / "synthetic_a.yaml"
    config.write_text(
        "# Synthetic station A (not real data).\n"
        "station:\n  code: \"9001\"\n  name: \"Synthetic A\"\n"
        "  river: \"r\u00edo Ejemplo\"\n"
        "inputs:\n  format: cedex_spreadsheetml\n"
        "  qd_file: synthA_caudal_maximo_medio_diario.xml\n"
        "  qi_file: synthA_caudal_maximo_instantaneo.xml\n"
        "qpc:\n  basis: all_observed_qi\n  percentile: 80\n"
        "regulation:\n  regulated: false\n"
        "palaeoflood:\n  events:\n"
        "    - {year: 1970, central: 1650.0, lower: 1090.0, upper: 2289.6}\n"
        "  uncertainty_basis: \"synthetic min-max envelope\"\n"
        "  provenance: \"synthetic\"\n"
        "  perception_window:\n    start: 1970\n    end_inclusive: 1973\n"
        "    threshold: 1090.0\n    threshold_basis: \"synthetic\"\n"
        "output:\n  prefix: figure3\n", encoding="utf-8")
    return {"config": config, "station_label": "Synthetic A (code 9001)",
            "station_longname": "Synthetic A (code 9001), r\u00edo Ejemplo",
            "file_tag": "synthetic_a"}


def make_station_b(folder: Path) -> dict:
    """Another shape: semicolon CSV with decimal commas, a small stream,
    1950-2010, no palaeoflood, a regulated station."""
    import numpy as np
    data = folder / "data"
    data.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(19500101)
    years = list(range(1950, 2011))
    observed = (set(range(1950, 1970)) - {1955, 1962}) | set(range(1985, 2011))
    daily_only = set(range(1970, 1980)) | {1955}
    qi = np.exp(rng.normal(1.2, 0.8, size=len(years)))
    qd = qi / np.maximum(np.exp(rng.normal(0.30, 0.10, size=len(years))), 1.02)

    def dec(v: float) -> str:
        return f"{v:.3f}".replace(".", ",")

    lines_qd, lines_qi = ["year;qd_m3s"], ["hydrological year;qi_m3s"]
    for y, a, b in zip(years, qd, qi):
        has_qd = y in observed or y in daily_only
        lines_qd.append(f"{y};{dec(a) if has_qd else ''}")
        lines_qi.append(f"{y}-{(y + 1) % 100:02d};"
                        f"{dec(b) if y in observed else '-'}")
    (data / "synthB_qd.csv").write_text("\n".join(lines_qd) + "\n",
                                        encoding="utf-8")
    (data / "synthB_qi.csv").write_text("\n".join(lines_qi) + "\n",
                                        encoding="utf-8")
    config = folder / "synthetic_b.yaml"
    config.write_text(
        "# Synthetic station B (not real data).\n"
        "station:\n  name: \"Synthetic B\"\n  river: \"arroyo Ejemplo\"\n"
        "inputs:\n  format: csv\n  qd_file: synthB_qd.csv\n"
        "  qi_file: synthB_qi.csv\n"
        "qpc:\n  basis: calibration_qi\n  percentile: 75\n"
        "regulation:\n  regulated: true\n  transition_start: 1970\n"
        "  transition_end_exclusive: 1975\n"
        "output:\n  prefix: station_b\n", encoding="utf-8")
    return {"config": config, "station_label": "Synthetic B",
            "station_longname": "Synthetic B, arroyo Ejemplo",
            "file_tag": "synthetic_b"}


# ---------------------------------------------------------------------------
# Comparing files
# ---------------------------------------------------------------------------
def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_same_pixels(a: Path, b: Path):
    import numpy as np
    from PIL import Image
    with Image.open(a) as ia, Image.open(b) as ib:
        if ia.size != ib.size or ia.mode != ib.mode:
            return False, f"sizes {ia.size} and {ib.size}"
        xa, xb = np.asarray(ia), np.asarray(ib)
    different = int((xa != xb).any(axis=-1).sum()) if xa.ndim == 3 else int(
        (xa != xb).sum())
    return different == 0, f"{different} of {xa.shape[0] * xa.shape[1]} pixels differ"


def pdf_content(path: Path):
    """(pages, SHA-256 of each page's content, sorted SHA-256 of every
    stream reachable from the catalogue)."""
    from pypdf import PdfReader
    from pypdf.generic import (ArrayObject, DictionaryObject, IndirectObject,
                               StreamObject)
    reader = PdfReader(str(path))
    seen, streams = set(), []

    def walk(obj) -> None:
        if isinstance(obj, IndirectObject):
            if obj.idnum in seen:
                return
            seen.add(obj.idnum)
            obj = obj.get_object()
        if isinstance(obj, StreamObject):
            streams.append(hashlib.sha256(obj.get_data()).hexdigest())
        if isinstance(obj, DictionaryObject):
            for key, value in obj.items():
                if key != "/Parent":
                    walk(value)
        elif isinstance(obj, ArrayObject):
            for value in obj:
                walk(value)

    walk(reader.trailer["/Root"])
    pages = []
    for page in reader.pages:
        contents = page.get_contents()
        pages.append(hashlib.sha256(
            contents.get_data() if contents is not None else b"").hexdigest())
    return len(reader.pages), pages, sorted(streams)


def svg_normalised(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"<dc:date>.*?</dc:date>", "<dc:date/>", text, flags=re.S)
    names = {}
    for found in re.finditer(r'\bid="([^"]+)"', text):
        names.setdefault(found.group(1), f"id{len(names)}")

    def rename(match):
        return match.group(1) + names.get(match.group(2), match.group(2)) \
            + match.group(3)

    text = re.sub(r'(\bid=")([^"]+)(")', rename, text)
    text = re.sub(r'(href="#)([^"]+)(")', rename, text)
    text = re.sub(r'(url\(#)([^)]+)(\))', rename, text)
    return text


def xlsx_cells(path: Path) -> dict:
    """{(sheet, cell): (value, number format)}, with the label of column A
    of the row kept aside for the report."""
    from openpyxl import load_workbook
    book = load_workbook(str(path))
    cells, labels = {}, {}
    for sheet in book.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                if cell.value is not None:
                    cells[(sheet.title, cell.coordinate)] = (
                        cell.value, cell.number_format)
                    labels[(sheet.title, cell.coordinate)] = sheet.cell(
                        row=cell.row, column=1).value
    return {"cells": cells, "labels": labels,
            "sheets": [s.title for s in book.worksheets]}


def compare_xlsx(a: Path, b: Path, allowed: set):
    xa, xb = xlsx_cells(a), xlsx_cells(b)
    if xa["sheets"] != xb["sheets"]:
        return "DIFFERS", f"sheets {xa['sheets']} and {xb['sheets']}"
    keys = set(xa["cells"]) | set(xb["cells"])
    expected, unexpected = [], []
    for key in sorted(keys):
        if xa["cells"].get(key) == xb["cells"].get(key):
            continue
        label = xa["labels"].get(key) or xb["labels"].get(key)
        if key[0] == "Provenance" and label in allowed:
            expected.append(f"{key[0]}!{key[1]} ({label})")
        else:
            unexpected.append(f"{key[0]}!{key[1]}")
    n = len(keys)
    if unexpected:
        return "DIFFERS", (f"{len(unexpected)} of {n} cells differ: "
                           + ", ".join(unexpected[:8]))
    if expected:
        return "same cells", (f"{n} cells; {len(expected)} differ as they "
                              f"must: " + "; ".join(expected))
    return "same cells", f"{n} cells and number formats equal"


def compare_run_record(a: Path, b: Path, same_input: bool):
    ra = json.loads(a.read_text(encoding="utf-8"))
    rb = json.loads(b.read_text(encoding="utf-8"))
    skip = {"script_sha256", "run_started_utc", "outputs"}
    if not same_input:
        skip |= {"input_sha256", "input_bytes"}
    bad = [k for k in sorted(set(ra) | set(rb))
           if k not in skip and ra.get(k) != rb.get(k)]
    names_a = [o["file"] for o in ra.get("outputs", [])]
    names_b = [o["file"] for o in rb.get("outputs", [])]
    if names_a != names_b:
        bad.append("outputs (file names)")
    if bad:
        return "DIFFERS", "keys differ: " + ", ".join(bad)
    return "same content", (f"{len(set(ra) - skip)} keys and "
                            f"{len(names_a)} output names equal")


def compare_summary_csv(a: Path, b: Path):
    """Stage-2 summary: equal except the row that identifies the input."""
    la = a.read_text(encoding="utf-8").splitlines()
    lb = b.read_text(encoding="utf-8").splitlines()
    if len(la) != len(lb):
        return "DIFFERS", f"{len(la)} and {len(lb)} rows"
    bad = [x for x, y in zip(la, lb) if x != y and ",input_sha256," not in x]
    if bad:
        return "DIFFERS", f"{len(bad)} rows differ, e.g. {bad[0][:60]}"
    return "same content", f"{len(la)} rows equal but the input SHA-256"


def compare_file(a: Path, b: Path, same_input: bool):
    """(verdict, detail). Verdicts: identical, same pixels, same content,
    same cells, DIFFERS."""
    if a.read_bytes() == b.read_bytes():
        return "identical", ""
    suffix = a.suffix.lower()
    if suffix == ".png":
        ok, detail = png_same_pixels(a, b)
        return ("same pixels" if ok else "DIFFERS"), detail
    if suffix == ".pdf":
        ok = pdf_content(a) == pdf_content(b)
        return ("same content" if ok else "DIFFERS"), (
            "page content and embedded streams equal" if ok else
            "page content or an embedded stream differs")
    if suffix == ".svg":
        ok = svg_normalised(a) == svg_normalised(b)
        return ("same content" if ok else "DIFFERS"), (
            "equal but the date and the generated identifiers" if ok else
            "differs beyond the date and the generated identifiers")
    if suffix == ".xlsx":
        allowed = set(ALWAYS_DIFFERENT)
        if not same_input:
            allowed |= DIFFERENT_INPUT
        return compare_xlsx(a, b, allowed)
    if suffix == ".json":
        return compare_run_record(a, b, same_input)
    if suffix == ".csv" and a.name.endswith("_summary.csv") and not same_input:
        return compare_summary_csv(a, b)
    return "DIFFERS", "bytes differ"


def compare_folders(a: Path, b: Path, same_input: bool):
    """Rows (file, verdict, detail) for two folders; a file present in one
    of them only is a difference."""
    names_a = {p.name for p in a.iterdir() if p.is_file()}
    names_b = {p.name for p in b.iterdir() if p.is_file()}
    rows = [(name, "DIFFERS", "written by one of the two runs only")
            for name in sorted(names_a ^ names_b)]
    for name in sorted(names_a & names_b):
        verdict, detail = compare_file(a / name, b / name, same_input)
        rows.append((name, verdict, detail))
    return rows


# ---------------------------------------------------------------------------
# Comparing what the stages printed
# ---------------------------------------------------------------------------
def normalised_console(text: str, folders: list, same_input: bool) -> list:
    for folder in sorted({str(f) for f in folders}
                         | {str(Path(f).resolve()) for f in folders},
                         key=len, reverse=True):
        text = text.replace(folder, "<FOLDER>")
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\d\d:\d\d:\d\d \|", "<TIME> |", line)
        line = re.sub(r"in \d+\.\d+s", "in <SECONDS>s", line)
        # A workbook holds the time at which it was saved, and its compressed
        # size follows that time by a few bytes.
        line = re.sub(r"(\.xlsx) \(\d+(?:\.\d+)? kB\)", r"\1 (<SIZE> kB)",
                      line)
        if line.lstrip().startswith("Script    :"):
            line = re.sub(r"SHA-256 [0-9a-f]{64}", "SHA-256 <SCRIPT>", line)
        if not same_input:
            line = re.sub(r"SHA-256\s+:? ?[0-9a-f]{64}", "SHA-256 <INPUT>", line)
            line = re.sub(r"SHA-256 [0-9a-f]{64}", "SHA-256 <INPUT>", line)
            line = re.sub(r"\d+ bytes", "<N> bytes", line)
        lines.append(line.rstrip())
    return lines


def stage_first_lines(pipeline: Path) -> dict:
    """{stage: line of the pipeline file that holds line 1 of its script},
    as the pipeline records it."""
    os.environ.pop("FLOOD_FREQUENCY_PIPELINE_STAGE", None)
    spec = importlib.util.spec_from_file_location("_pipeline_part0",
                                                  str(pipeline))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {entry["key"]: entry["first_line"] for entry in module.STAGES}


def as_script_lines(text: str, pipeline: Path, script: Path,
                    first_line: int) -> str:
    """Rewrite 'pipeline file, line L' as 'stage script, line L - offset'."""
    def convert(match):
        return (match.group(1) + str(script) + match.group(2)
                + str(int(match.group(3)) - first_line + 1))

    name = re.escape(str(pipeline))
    text = re.sub(r'()' + name + r'(:)(\d+)', convert, text)
    return re.sub(r'(File ")' + name + r'(", line )(\d+)', convert, text)


def compare_console(a: Path, b: Path, folders: list, same_input: bool,
                    line_map=None):
    text_a = a.read_text(encoding="utf-8", errors="replace")
    if line_map is not None:
        text_a = as_script_lines(text_a, *line_map)
    la = normalised_console(text_a, folders, same_input)
    lb = normalised_console(b.read_text(encoding="utf-8", errors="replace"),
                            folders, same_input)
    if la == lb:
        return "same content", f"{len(la)} lines equal"
    bad = [(x, y) for x, y in zip(la, lb) if x != y]
    detail = f"{len(bad)} of {max(len(la), len(lb))} lines differ"
    if len(la) != len(lb):
        detail += f" ({len(la)} and {len(lb)} lines)"
    if bad:
        detail += f"; first: {bad[0][0][:70]!r} / {bad[0][1][:70]!r}"
    return "DIFFERS", detail


# ---------------------------------------------------------------------------
# Running
# ---------------------------------------------------------------------------
def run_logged(command: list, cwd: Path, log: Path, env: dict) -> int:
    with open(log, "wb") as handle:
        return subprocess.call(command, cwd=str(cwd), env=env, stdout=handle,
                               stderr=subprocess.STDOUT)


def with_folders(arguments: list, outdir: Path, xlsx: Path | None) -> list:
    """The arguments of a pipeline stage, sent to another folder (and,
    where given, another input file)."""
    out = list(arguments)
    out[out.index("--outdir") + 1] = str(outdir)
    if xlsx is not None:
        out[out.index("--xlsx") + 1] = str(xlsx)
    return out


WORKDIR_MARK = ".check_flood_frequency_pipeline"


def prepare_workdir(work: Path):
    """Make the folder of the check, empty. Return None, or the reason why
    the folder is refused.

    The check empties its folder before it starts. It therefore takes only a
    folder that does not exist yet, an empty one, or one that an earlier
    check marked as its own, so that a slip on the command line cannot
    remove anybody's files."""
    if work.exists():
        if not work.is_dir():
            return f"--workdir {work} is a file, not a folder."
        if any(work.iterdir()) and not (work / WORKDIR_MARK).is_file():
            return (f"--workdir {work} holds files and is not the folder of "
                    "an earlier check. The check empties its folder before "
                    "it starts: give a new folder. Nothing was removed.")
        shutil.rmtree(work)
    work.mkdir(parents=True)
    (work / WORKDIR_MARK).write_text(
        "Folder of check_flood_frequency_pipeline.py. It is emptied at the "
        "start of each check.\n", encoding="utf-8")
    return None


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    own, stage_opts, target = [], {k: [] for k in STAGE_KEYS}, None
    for token in argv:
        if token in MARKERS:
            target = MARKERS[token]
        elif target is None:
            own.append(token)
        else:
            stage_opts[target].append(token)

    parser = argparse.ArgumentParser(
        prog="check_flood_frequency_pipeline.py", allow_abbrev=False,
        description="Run a station with flood_frequency_pipeline.py and "
                    "with the three stage scripts, and compare every file.")
    parser.add_argument("--pipeline", required=True, type=Path)
    parser.add_argument("--reconstruct", required=True, type=Path)
    parser.add_argument("--screen", required=True, type=Path)
    parser.add_argument("--fit", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--synthetic", choices=("A", "B"), default=None)
    parser.add_argument("--station-label", default=None)
    parser.add_argument("--station-longname", default=None)
    parser.add_argument("--file-tag", default=None)
    parser.add_argument("--workdir", required=True, type=Path)
    parser.add_argument("--cwd", type=Path, default=None)
    parser.add_argument("--start-method", default=None,
                        choices=("fork", "spawn", "forkserver"))
    ns = parser.parse_args(own)

    work = ns.workdir.resolve()
    scripts = {"reconstruct": ns.reconstruct.resolve(),
               "screen": ns.screen.resolve(), "fit": ns.fit.resolve()}
    pipeline = ns.pipeline.resolve()
    for path in [pipeline] + list(scripts.values()):
        if not path.is_file():
            print(f"ERROR: file not found: {path}", file=sys.stderr)
            return 2
    refused = prepare_workdir(work)
    if refused:
        print(f"ERROR: {refused}", file=sys.stderr)
        return 2

    if ns.synthetic:
        maker = make_station_a if ns.synthetic == "A" else make_station_b
        station = maker(work / "station")
        config = station["config"].resolve()
        label, longname, tag = (station["station_label"],
                                station["station_longname"],
                                station["file_tag"])
    else:
        if not (ns.config and ns.station_label and ns.station_longname
                and ns.file_tag):
            print("ERROR: give --synthetic A|B, or --config with "
                  "--station-label, --station-longname and --file-tag.",
                  file=sys.stderr)
            return 2
        config = ns.config.resolve()
        label, longname, tag = ns.station_label, ns.station_longname, ns.file_tag
    cwd = (ns.cwd or config.parent).resolve()

    env = dict(os.environ)
    if ns.start_method:
        hook = work / "_start_method"
        hook.mkdir()
        # Runs at the start of every Python process of the check. It sets the
        # start method and then runs the sitecustomize that this one hides,
        # if the installation has one, so that nothing else changes.
        (hook / "sitecustomize.py").write_text(
            "import importlib.util\nimport multiprocessing\nimport os\n"
            "import sys\ntry:\n    multiprocessing."
            f"set_start_method({ns.start_method!r})\nexcept RuntimeError:\n"
            "    pass\n_here = os.path.dirname(os.path.abspath(__file__))\n"
            "for _folder in sys.path:\n"
            "    _file = os.path.join(_folder or '.', 'sitecustomize.py')\n"
            "    if (os.path.abspath(_folder or '.') != _here\n"
            "            and os.path.isfile(_file)):\n"
            "        _spec = importlib.util.spec_from_file_location(\n"
            "            '_hidden_sitecustomize', _file)\n"
            "        _module = importlib.util.module_from_spec(_spec)\n"
            "        _spec.loader.exec_module(_module)\n"
            "        break\n", encoding="utf-8")
        env["PYTHONPATH"] = str(hook) + (
            os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    python = sys.executable

    # P: the pipeline ------------------------------------------------------
    p_out = work / "P"
    command = [python, str(pipeline), "--config", str(config), "--outdir",
               str(p_out), "--station-label", label, "--station-longname",
               longname, "--file-tag", tag]
    for marker, key in MARKERS.items():
        if stage_opts[key]:
            command += [marker] + stage_opts[key]
    p_status = run_logged(command, cwd, work / "P_console.txt", env)
    record_path = p_out / "pipeline_run_record.json"
    if not record_path.is_file():
        print(f"ERROR: the pipeline wrote no run record (exit status "
              f"{p_status}); see {work / 'P_console.txt'}", file=sys.stderr)
        return 2
    record = json.loads(record_path.read_text(encoding="utf-8"))
    stages = {item["name"]: item for item in record["stages"]}
    p_dirs = {key: p_out / PIPELINE_FOLDERS[key] for key in STAGE_KEYS}
    handed = {}
    if "screen" in stages:
        handed["table"] = Path(stages["screen"]["arguments"][
            stages["screen"]["arguments"].index("--xlsx") + 1])
    if "fit" in stages:
        handed["workbook"] = Path(stages["fit"]["arguments"][
            stages["fit"]["arguments"].index("--xlsx") + 1])

    # R: the three scripts as an independent chain; S: scripts 2 and 3 on
    # the files that the pipeline handed on ---------------------------------
    statuses = {"P": {k: stages[k]["exit_status"] for k in stages}}
    r_dirs = {key: work / "R" / PIPELINE_FOLDERS[key] for key in STAGE_KEYS}
    s_dirs = {key: work / "S" / PIPELINE_FOLDERS[key] for key in STAGE_KEYS}
    statuses["R"], statuses["S"] = {}, {}
    r_table = r_workbook = None
    for key in STAGE_KEYS:
        if key not in stages:
            continue
        arguments = stages[key]["arguments"]
        xlsx = {"reconstruct": None, "screen": r_table,
                "fit": r_workbook}[key]
        if key != "reconstruct" and xlsx is None:
            continue
        statuses["R"][key] = run_logged(
            [python, "-u", str(scripts[key])]
            + with_folders(arguments, r_dirs[key], xlsx),
            cwd, work / f"R_{key}_console.txt", env)
        if key == "reconstruct":
            name = handed.get("table")
            r_table = r_dirs[key] / name.name if name else None
            if r_table is not None and not r_table.is_file():
                r_table = None
        elif key == "screen":
            name = handed.get("workbook")
            r_workbook = r_dirs[key] / name.name if name else None
            if r_workbook is not None and not r_workbook.is_file():
                r_workbook = None
    for key in ("screen", "fit"):
        if key not in stages:
            continue
        statuses["S"][key] = run_logged(
            [python, "-u", str(scripts[key])]
            + with_folders(stages[key]["arguments"], s_dirs[key], None),
            cwd, work / f"S_{key}_console.txt", env)

    # Comparisons ------------------------------------------------------------
    report, failed = [], False
    first_lines = stage_first_lines(pipeline)

    def add(comparison: str, rows: list) -> None:
        nonlocal failed
        for name, verdict, detail in rows:
            report.append({"comparison": comparison, "file": name,
                           "verdict": verdict, "detail": detail})
            failed = failed or verdict == "DIFFERS"

    for key in STAGE_KEYS:
        if key not in stages:
            continue
        number = STAGE_KEYS.index(key) + 1
        log = p_out / stages[key]["log"]
        if key in statuses["R"] and r_dirs[key].is_dir():
            add(f"stage {number}: pipeline against the chain of scripts (R)",
                compare_folders(p_dirs[key], r_dirs[key],
                                same_input=(key == "reconstruct")))
            if key == "reconstruct":
                add(f"stage {number}: pipeline against the chain of scripts (R)",
                    [("(what the stage printed)",) + compare_console(
                        log, work / f"R_{key}_console.txt",
                        [p_dirs[key], r_dirs[key]], True,
                        (pipeline, scripts[key], first_lines[key]))])
        if key in statuses["S"] and s_dirs[key].is_dir():
            add(f"stage {number}: pipeline against the script on the same "
                "input (S)",
                compare_folders(p_dirs[key], s_dirs[key], same_input=True))
            add(f"stage {number}: pipeline against the script on the same "
                "input (S)",
                [("(what the stage printed)",) + compare_console(
                    log, work / f"S_{key}_console.txt",
                    [p_dirs[key], s_dirs[key]], True,
                    (pipeline, scripts[key], first_lines[key]))])
    for which in ("R", "S"):
        for key, status in statuses[which].items():
            same = status == statuses["P"].get(key)
            add(f"exit status of stage {STAGE_KEYS.index(key) + 1} ({which})",
                [("(exit status)", "identical" if same else "DIFFERS",
                  f"pipeline {statuses['P'].get(key)}, script {status}")])

    counts = {}
    for row in report:
        counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
    summary = {
        "pipeline": {"file": pipeline.name, "sha256": sha256(pipeline),
                     "version": record["pipeline"]["version"],
                     "exit_status": p_status},
        "scripts": {k: {"file": v.name, "sha256": sha256(v)}
                    for k, v in scripts.items()},
        "configuration": config.name, "start_method": ns.start_method,
        "stage_options": stage_opts, "statuses": statuses,
        "libraries": record.get("libraries"), "counts": counts,
        "passed": not failed, "comparisons": report,
    }
    (work / "check_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")

    current = None
    for row in report:
        if row["comparison"] != current:
            current = row["comparison"]
            print(f"\n{current}")
        print(f"  {row['verdict']:<13s} {row['file']}"
              + (f"   [{row['detail']}]" if row["detail"] else ""))
    print("\n" + "; ".join(f"{n} {v}" for v, n in sorted(counts.items())))
    print(f"exit status of the pipeline: {p_status}")
    print("RESULT: " + ("every comparison passed" if not failed
                        else "DIFFERENCES FOUND"))
    print(f"details: {work / 'check_summary.json'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
