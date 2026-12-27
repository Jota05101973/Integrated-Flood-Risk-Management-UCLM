"""Tests of flood_frequency_pipeline.py: the pipeline part (PART 0).

The three stage scripts have test suites of their own; these tests cover
what the single file adds: that the stage code in it is intact and can be
given back, how the command line is read and checked, what is passed to each
stage, when the chain stops, which files each stage must write, and what a
run leaves behind. The last section runs the whole chain on small synthetic
records for the cases that most easily go wrong unseen: a filter that
leaves too few records, a zero flow, a fixed skew other than zero, and a
workbook that cannot be written.

Run:  pytest -q test_flood_frequency_pipeline.py
The pipeline is looked for beside this file (or at the path in the
environment variable FLOOD_FREQUENCY_PIPELINE), and so is
check_flood_frequency_pipeline.py, which provides the synthetic station of
the runs. The runs use small Monte Carlo sizes and no real data. The last
five tests are of that tool itself: the folder that it empties before a
check must be new, empty or its own.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PIPELINE = Path(os.environ.get("FLOOD_FREQUENCY_PIPELINE",
                               HERE / "flood_frequency_pipeline.py")).resolve()
VARIABLE = "FLOOD_FREQUENCY_PIPELINE_STAGE"
QUICK = ["--screen-opts", "--n-boot", "100", "--n-mi", "100", "--n-perm",
         "200", "--fit-opts", "--B", "200", "--M", "100", "--no-figures"]


def load(path: Path = PIPELINE, name: str = "pipeline_part0"):
    os.environ.pop(VARIABLE, None)
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(args, cwd=None, env=None, pipeline: Path = PIPELINE, flags=()):
    environment = dict(os.environ)
    environment.pop(VARIABLE, None)
    environment.update(env or {})
    return subprocess.run([sys.executable, *flags, str(pipeline), *args],
                          cwd=cwd, env=environment, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


@pytest.fixture(scope="session")
def pipe():
    return load()


@pytest.fixture(scope="session")
def station(tmp_path_factory):
    checker = HERE / "check_flood_frequency_pipeline.py"
    if not checker.is_file():
        pytest.skip("check_flood_frequency_pipeline.py is not beside the tests")
    spec = importlib.util.spec_from_file_location("checker", str(checker))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    folder = tmp_path_factory.mktemp("station")
    info = module.make_station_a(folder)
    info["folder"] = folder
    info["identity"] = ["--station-label", info["station_label"],
                        "--station-longname", info["station_longname"],
                        "--file-tag", info["file_tag"]]
    return info


@pytest.fixture(scope="session")
def quick_run(station, tmp_path_factory):
    """One complete run of the pipeline with small Monte Carlo sizes."""
    out = tmp_path_factory.mktemp("quick") / "out"
    done = run(["--config", str(station["config"]), "--outdir", str(out),
                *station["identity"], *QUICK], cwd=station["folder"])
    return {"out": out, "process": done}


# ---------------------------------------------------------------------------
# The stage code held in the file
# ---------------------------------------------------------------------------
def test_inventory_lists_three_stages_in_order(pipe):
    assert [e["key"] for e in pipe.STAGES] == ["reconstruct", "screen", "fit"]
    assert [e["number"] for e in pipe.STAGES] == [1, 2, 3]
    assert [e["script"] for e in pipe.STAGES] == [
        "reconstruct_peaks.py", "statistical_screening_prior_to_ffa.py",
        "ema_ffa.py"]
    firsts = [e["first_line"] for e in pipe.STAGES]
    assert firsts == sorted(firsts) and firsts[0] > 1
    for entry in pipe.STAGES:
        assert len(entry["source_sha256"]) == 64
        assert entry["version"].count(".") == 2
        assert "--version" in entry["options"]


def test_the_file_states_its_licence_once_at_its_head():
    """Release 1.1.1: the licence of the whole file stands in its first
    lines, before the docstring, where licence scanners look for it."""
    head = PIPELINE.read_text(encoding="utf-8").split('"""', 1)[0].splitlines()
    spdx = [line for line in head if "SPDX-License-Identifier" in line]
    assert spdx == ["# SPDX-License-Identifier: MIT"]
    assert any(line.startswith("# Copyright (c) ") for line in head)


def test_stage_code_is_intact(pipe):
    results = pipe.verify_stage_code()
    assert [r["key"] for r in results] == ["reconstruct", "screen", "fit"]
    assert all(r["ok"] for r in results), results


def test_scripts_are_given_back_with_the_recorded_checksum(pipe):
    text = pipe.own_text()
    for entry in pipe.STAGES:
        source = pipe.recover_stage_source(text, entry["key"])
        digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
        assert digest == entry["source_sha256"]
        assert source.count("\n") == entry["source_lines"]
        assert source.count("from __future__ import annotations\n") == 1
        compile(source, entry["script"], "exec")


def test_recorded_first_line_is_line_one_of_the_script(pipe):
    text = pipe.own_text()
    lines = text.split("\n")
    for entry in pipe.STAGES:
        source = pipe.recover_stage_source(text, entry["key"]).split("\n")
        for offset in (0, 1, 200, entry["source_lines"] - 1):
            in_file = lines[entry["first_line"] - 1 + offset]
            assert in_file.strip() in (source[offset].strip(),
                                       pipe.FUTURE_MOVED.strip())


def test_an_altered_section_is_detected(pipe):
    text = pipe.own_text()
    body, first = pipe.section_lines(text, "screen")
    target = next(i for i, line in enumerate(body)
                  if line.strip() == "B_BOOT = 1000")
    lines = text.split("\n")
    lines[first - 1 + target] = lines[first - 1 + target].replace("1000",
                                                                  "1001")
    results = {r["key"]: r for r in pipe.verify_stage_code("\n".join(lines))}
    assert not results["screen"]["ok"]
    assert "differs" in results["screen"]["message"]
    assert results["reconstruct"]["ok"] and results["fit"]["ok"]


def test_a_section_that_is_no_longer_python_is_detected(pipe):
    text = pipe.own_text()
    body, first = pipe.section_lines(text, "fit")
    target = next(i for i, line in enumerate(body)
                  if line.strip() == "def main():")
    lines = text.split("\n")
    lines[first - 1 + target] = "    def main(:"
    results = {r["key"]: r for r in pipe.verify_stage_code("\n".join(lines))}
    assert not results["fit"]["ok"] and results["fit"]["sha256"] is None


def test_a_copy_with_windows_line_ends_is_intact(tmp_path):
    copy = tmp_path / "flood_frequency_pipeline.py"
    copy.write_bytes(PIPELINE.read_bytes().replace(b"\n", b"\r\n"))
    module = load(copy, "pipeline_crlf")
    assert all(r["ok"] for r in module.verify_stage_code())
    done = run(["stages"], pipeline=copy)
    assert done.returncode == 0 and "ALTERED" not in done.stdout


def test_stages_command_lists_and_extracts(pipe, tmp_path):
    done = run(["stages", "--extract", str(tmp_path / "scripts")])
    assert done.returncode == 0, done.stderr
    assert done.stdout.count("identical to that release") == 3
    for entry in pipe.STAGES:
        written = tmp_path / "scripts" / entry["script"]
        assert (hashlib.sha256(written.read_bytes()).hexdigest()
                == entry["source_sha256"])


# ---------------------------------------------------------------------------
# Reading and checking the command line
# ---------------------------------------------------------------------------
def test_split_command_line(pipe):
    own, stages = pipe.split_command_line(
        ["--config", "a.yaml", "--fit-opts", "--B", "200", "--screen-opts",
         "--summary", "--reconstruct-opts", "--journal", "pnas"])
    assert own == ["--config", "a.yaml"]
    assert stages == {"reconstruct": ["--journal", "pnas"],
                      "screen": ["--summary"], "fit": ["--B", "200"]}
    with pytest.raises(pipe.PipelineError):
        pipe.split_command_line(["--fit-opts", "--B", "1", "--fit-opts"])


def test_resolve_option(pipe):
    options = pipe.stage("fit")["options"]
    assert pipe.resolve_option("--B", options) == "--B"
    assert pipe.resolve_option("--fix-skew=0.1", options) == "--fix-skew"
    assert pipe.resolve_option("--est", options) == "--estimate-skew"
    assert pipe.resolve_option("--nonsense", options) is None
    assert isinstance(pipe.resolve_option("--no", options), list)


@pytest.mark.parametrize("key, args, fragment", [
    ("fit", ["--bootstrap", "5"], "has no option --bootstrap"),
    ("fit", ["--dry-run"], "option of the pipeline"),
    ("fit", ["--outdir", "x"], "is set by the pipeline"),
    ("fit", ["--out", "x"], "is set by the pipeline"),
    ("fit", ["--station-label=x"], "is set by the pipeline"),
    ("fit", ["--file-tag", "x"], "is set by the pipeline"),
    ("fit", ["--xlsx", "x"], "is set by the pipeline"),
    ("screen", ["--station", "x"], "is set by the pipeline"),
    ("screen", ["--sheet", "x"], "is set by the pipeline"),
    ("reconstruct", ["--config", "x"], "is set by the pipeline"),
    ("reconstruct", ["--outdir", "x"], "is set by the pipeline"),
    ("fit", ["--help"], "cannot be passed to a stage"),
    ("screen", ["-h"], "cannot be passed to a stage"),
    ("reconstruct", ["--version"], "cannot be passed to a stage"),
    ("fit", ["--no"], "ambiguous"),
])
def test_stage_options_that_are_refused(pipe, key, args, fragment):
    with pytest.raises(pipe.PipelineError) as caught:
        pipe.check_stage_options(key, args)
    assert fragment in str(caught.value)


def test_a_misspelt_option_gets_a_suggestion(pipe):
    with pytest.raises(pipe.PipelineError) as caught:
        pipe.check_stage_options("fit", ["--mosaic-s"])
    assert "--mosaics" in str(caught.value)


def test_stage_options_that_are_accepted(pipe):
    args = ["--B", "200", "--fix-skew", "-0.2", "--leave-out-type",
            "Censored non-exceedance", "--return-periods=2,10"]
    found = pipe.check_stage_options("fit", args)
    assert [name for _, name in found] == [
        "--B", "--fix-skew", "--leave-out-type", "--return-periods"]


@pytest.mark.parametrize("args, expected", [
    ([], "ln2"),
    (["--B", "500"], "ln2"),
    (["--fix-skew", "0"], "ln2"),
    (["--fix-skew=0.0"], "ln2"),
    (["--fix-skew", "-0.2"], "lp3"),
    (["--fix-skew=0.3"], "lp3"),
    (["--estimate-skew"], "lp3"),
    (["--est"], "lp3"),
    (["--fix-skew", "0.2", "--fix-skew", "0"], "ln2"),
])
def test_distribution_that_stage_3_fits(pipe, args, expected):
    found = pipe.check_stage_options("fit", args)
    assert pipe.fitted_distribution(args, found) == expected


def write_config(folder: Path, extra: str = "") -> Path:
    path = folder / "site.yaml"
    path.write_text("station:\n  name: X\ninputs:\n  format: csv\n"
                    "  qd_file: a.csv\n  qi_file: b.csv\n" + extra,
                    encoding="utf-8")
    return path


IDENTITY = ["--station-label", "X (1)", "--station-longname", "X (1), river",
            "--file-tag", "x"]
NO_OPTIONS = {"reconstruct": [], "screen": [], "fit": []}


def test_plan_passes_to_each_stage_only_what_the_chain_needs(pipe, tmp_path):
    config = write_config(tmp_path)
    plan = pipe.plan_run(["--config", str(config), "--outdir",
                          str(tmp_path / "o")] + IDENTITY, NO_OPTIONS)
    out = tmp_path / "o"
    table = out / "1_reconstruction" / "figure3_panel_a_data.xlsx"
    workbook = out / "2_screening" / "ffa_input_bulletin17c.xlsx"
    assert plan["commands"]["reconstruct"] == [
        "--config", str(config), "--outdir", str(out / "1_reconstruction")]
    assert plan["commands"]["screen"] == [
        "--xlsx", str(table), "--outdir", str(out / "2_screening"),
        "--station", "X (1), river", "--distribution", "ln2"]
    assert plan["commands"]["fit"] == [
        "--xlsx", str(workbook), "--outdir",
        str(out / "3_frequency_analysis"), "--station-label", "X (1)",
        "--station-longname", "X (1), river", "--file-tag", "x"]
    assert plan["distribution"]["consistent"]


def test_plan_follows_the_prefix_of_the_configuration(pipe, tmp_path):
    config = write_config(tmp_path, "output:\n  prefix: duero_toro\n")
    plan = pipe.plan_run(["--config", str(config)] + IDENTITY, NO_OPTIONS)
    assert plan["table"].name == "duero_toro_panel_a_data.xlsx"
    assert plan["outdir"] == Path("pipeline_outputs")


def test_plan_reads_the_pipeline_block_and_the_command_line_wins(pipe, tmp_path):
    config = write_config(
        tmp_path, "pipeline:\n  outdir: from_block\n  station_label: \"B (2)\"\n"
                  "  station_longname: \"B (2), stream\"\n  file_tag: b\n"
                  "  fit_options: [\"--B\", 300]\n"
                  "  screen_options: \"--summary --seed 5\"\n")
    plan = pipe.plan_run(["--config", str(config)], NO_OPTIONS)
    assert plan["station"] == {"label": "B (2)", "longname": "B (2), stream",
                               "file_tag": "b"}
    assert plan["outdir"] == Path("from_block")
    assert plan["commands"]["fit"][-2:] == ["--B", "300"]
    assert plan["commands"]["screen"][-3:] == ["--summary", "--seed", "5"]
    plan = pipe.plan_run(
        ["--config", str(config), "--outdir", "cli", "--file-tag", "c"],
        {"reconstruct": [], "screen": [], "fit": ["--B", "900"]})
    assert plan["outdir"] == Path("cli")
    assert plan["station"]["file_tag"] == "c"
    assert plan["commands"]["fit"][-4:] == ["--B", "300", "--B", "900"]


def test_plan_names_the_distribution_that_stage_3_fits(pipe, tmp_path):
    config = write_config(tmp_path)
    base = ["--config", str(config)] + IDENTITY
    plan = pipe.plan_run(base, {"reconstruct": [], "screen": [],
                                "fit": ["--estimate-skew"]})
    assert plan["commands"]["screen"][-2:] == ["--distribution", "lp3"]
    plan = pipe.plan_run(base, {"reconstruct": [],
                                "screen": ["--distribution", "lp3"],
                                "fit": []})
    assert plan["commands"]["screen"].count("--distribution") == 1
    assert plan["distribution"] == {
        "fitted_by_stage_3": "ln2", "named_in_stage_2": "lp3",
        "set_by": "--screen-opts", "consistent": False}


@pytest.mark.parametrize("own, extra, fragment", [
    (["--station-label", "X"], "", "station identity is incomplete"),
    (IDENTITY[:2] + ["--station-longname", "r\udcc3\udcado", "--file-tag",
                     "x"], "", "cannot carry"),
    (IDENTITY[:4] + ["--file-tag", "two words"], "", "--file-tag must be"),
    (IDENTITY[:4] + ["--file-tag", "a/b"], "", "--file-tag must be"),
    (IDENTITY, "pipeline:\n  station-label: X\n", "not known in the 'pipeline'"),
    (IDENTITY, "output:\n  prefix: ../elsewhere/run\n", "output.prefix must be"),
    (IDENTITY, "output:\n  prefix: two words\n", "output.prefix must be"),
    (IDENTITY, "output:\n  prefix:\n", "output.prefix must be"),
    (IDENTITY, "output:\n  prefix: [a, b]\n", "output.prefix must be"),
    (IDENTITY, "output:\n  prefix: true\n", "output.prefix must be"),
    (IDENTITY, "pipeline:\n  screen_options: [\"--basename\", \"../x\"]\n",
     "--basename (after --screen-opts) must be"),
    (IDENTITY, "pipeline:\n  screen_options: [\"--basename\", \"a b\"]\n",
     "--basename (after --screen-opts) must be"),
    (IDENTITY, "pipeline: [1, 2]\n", "'pipeline' must be a mapping"),
    (IDENTITY, "pipeline:\n  fit_options: {a: 1}\n", "must be a list"),
])
def test_plans_that_are_refused(pipe, tmp_path, own, extra, fragment):
    config = write_config(tmp_path, extra)
    with pytest.raises(pipe.PipelineError) as caught:
        pipe.plan_run(["--config", str(config)] + own, NO_OPTIONS)
    assert fragment in str(caught.value)


def test_a_missing_or_unreadable_configuration_is_refused(pipe, tmp_path):
    with pytest.raises(pipe.PipelineError):
        pipe.load_configuration(tmp_path / "absent.yaml")
    bad = tmp_path / "bad.yaml"
    bad.write_text("station: [unclosed\n", encoding="utf-8")
    with pytest.raises(pipe.PipelineError):
        pipe.load_configuration(bad)


# ---------------------------------------------------------------------------
# When the chain goes on and when it stops (stages replaced by stand-ins)
# ---------------------------------------------------------------------------
def chain(pipe, monkeypatch, tmp_path, codes,
          write=("reconstruct", "screen", "fit"), omit=(), prepare=None,
          read_record=True, extra=()):
    """Run command_run with stand-in stages that end with the given exit
    statuses. A stage named in 'write' writes every file that the pipeline
    expects of it, except those named in 'omit'."""
    config = write_config(tmp_path)
    out = tmp_path / "out"
    command = (["--config", str(config), "--outdir", str(out)] + IDENTITY
               + list(extra))
    plan = pipe.plan_run(*pipe.split_command_line(command))
    started = []

    def stand_in(key, args, log_path):
        started.append(key)
        folder = Path(args[args.index("--outdir") + 1])
        folder.mkdir(parents=True, exist_ok=True)
        if key in write:
            for name in pipe.stage_outputs(key, plan)["required"]:
                if name not in omit:
                    (folder / name).write_text("stand-in", encoding="utf-8")
        Path(log_path).write_text("", encoding="utf-8")
        return codes.get(key, 0)

    monkeypatch.setattr(pipe, "run_stage_logged", stand_in)
    if prepare is not None:
        prepare(out)
    status = pipe.command_run(command)
    record = (json.loads((out / "pipeline_run_record.json").read_text("utf-8"))
              if read_record else None)
    return status, started, record


def test_chain_runs_three_stages(pipe, monkeypatch, tmp_path, capsys):
    status, started, record = chain(pipe, monkeypatch, tmp_path, {})
    assert status == 0 and started == ["reconstruct", "screen", "fit"]
    assert record["exit_status"] == 0 and len(record["stages"]) == 3
    assert record["files_not_written"] == []
    assert [len(s["files_required"]) for s in record["stages"]] == [12, 4, 15]
    assert all(s["files_missing"] == [] for s in record["stages"])
    assert "PIPELINE FINISHED: the three stages ran." in capsys.readouterr().out


@pytest.mark.parametrize("failing, code, expected_started", [
    ("reconstruct", 1, ["reconstruct"]),
    ("reconstruct", 2, ["reconstruct"]),
    ("screen", 2, ["reconstruct", "screen"]),
    ("fit", 2, ["reconstruct", "screen", "fit"]),
    ("fit", 1, ["reconstruct", "screen", "fit"]),
])
def test_chain_stops_at_the_stage_that_fails(pipe, monkeypatch, tmp_path,
                                             capsys, failing, code,
                                             expected_started):
    status, started, record = chain(pipe, monkeypatch, tmp_path,
                                    {failing: code})
    assert status == code and started == expected_started
    assert record["exit_status"] == code
    assert record["stages"][-1]["exit_status"] == code
    assert "PIPELINE STOPPED" in capsys.readouterr().out


def test_chain_goes_on_when_stage_2_only_withheld_its_figure(
        pipe, monkeypatch, tmp_path, capsys):
    figure = [f"statistical_screening_mosaic.{ext}"
              for ext in ("png", "pdf", "svg")]
    status, started, record = chain(pipe, monkeypatch, tmp_path, {"screen": 3},
                                    omit=figure)
    assert status == 3 and started == ["reconstruct", "screen", "fit"]
    assert [s["exit_status"] for s in record["stages"]] == [0, 3, 0]
    assert record["files_not_written"] == [{
        "stage": 2, "files": figure,
        "why": "withheld by stage 2: a layout check of the figure failed"}]
    printed = capsys.readouterr().out
    assert ("PIPELINE FINISHED: the three stages ran, but stage 2 did not "
            "save its figure.") in printed


def test_chain_stops_when_stage_2_ends_with_3_and_no_workbook(
        pipe, monkeypatch, tmp_path, capsys):
    status, started, record = chain(pipe, monkeypatch, tmp_path,
                                    {"screen": 3}, write=("reconstruct",))
    assert status == 1 and started == ["reconstruct", "screen"]
    assert record["stages"][-1]["exit_status"] == 3
    assert "PIPELINE STOPPED" in capsys.readouterr().out


def test_chain_stops_when_a_stage_did_not_write_what_the_next_reads(
        pipe, monkeypatch, tmp_path, capsys):
    status, started, _ = chain(pipe, monkeypatch, tmp_path, {}, write=())
    assert status == 1 and started == ["reconstruct"]
    assert "did not write figure3_panel_a_data.xlsx" in capsys.readouterr().out


@pytest.mark.parametrize("extra", [(), ("--keep-earlier-outputs",)])
def test_a_file_left_by_an_earlier_run_does_not_count(pipe, monkeypatch,
                                                      tmp_path, extra):
    stale = tmp_path / "out" / "1_reconstruction"
    stale.mkdir(parents=True)
    (stale / "figure3_panel_a_data.xlsx").write_text("old", encoding="utf-8")
    status, started, _ = chain(pipe, monkeypatch, tmp_path, {}, write=(),
                               extra=extra)
    assert status == 1 and started == ["reconstruct"]
    # removed before the run, or left in place when that was asked
    assert (stale / "figure3_panel_a_data.xlsx").exists() == bool(extra)


# ---------------------------------------------------------------------------
# The files that each stage must write, and the files of an earlier run
# ---------------------------------------------------------------------------
def outputs(pipe, tmp_path, stage_args, config_extra=""):
    config = write_config(tmp_path, config_extra)
    plan = pipe.plan_run(["--config", str(config)] + IDENTITY,
                         {**NO_OPTIONS, **stage_args})
    return {key: pipe.stage_outputs(key, plan)
            for key in ("reconstruct", "screen", "fit")}


def test_the_pipeline_part_was_written_for_the_releases_in_this_file(pipe):
    assert pipe.KNOWN_STAGE_RELEASES == {
        entry["key"]: entry["version"] for entry in pipe.STAGES}


def test_files_of_a_default_run(pipe, tmp_path):
    out = outputs(pipe, tmp_path, {})
    assert len(out["reconstruct"]["required"]) == 12
    assert "figure3_panel_a_data.xlsx" in out["reconstruct"]["required"]
    assert out["reconstruct"]["optional"] == {}
    assert out["screen"]["required"] == [
        "ffa_input_bulletin17c.xlsx", "statistical_screening_mosaic.png",
        "statistical_screening_mosaic.pdf", "statistical_screening_mosaic.svg"]
    assert out["screen"]["figure"] == out["screen"]["required"][1:]
    assert len(out["fit"]["required"]) == 15 and not out["fit"]["optional"]
    for key in out:
        assert set(out[key]["required"]) <= set(out[key]["possible"])
        assert len(set(out[key]["possible"])) == len(out[key]["possible"])
    assert [len(out[key]["possible"]) for key in out] == [13, 5, 25]


@pytest.mark.parametrize("stage_args, key, required, optional", [
    ({"reconstruct": ["--eps"]}, "reconstruct", 12, ["figure3_mosaic.eps"]),
    ({"screen": ["--summary"]}, "screen", 5, []),
    ({"screen": ["--basename", "fig", "--summary"]}, "screen", 5, []),
    ({"fit": ["--no-figures"]}, "fit", 3, []),
    ({"fit": ["--no-xlsx", "--no-figures"]}, "fit", 2, []),
    ({"fit": ["--skip-bootstrap"]}, "fit", 3, []),
    ({"fit": ["--no-figure1"]}, "fit", 12, []),
    ({"fit": ["--no-stedinger-ci"]}, "fit", 12, []),
    ({"fit": ["--run-record"]}, "fit", 16, []),
    ({"fit": ["--figure-bbox", "full", "--mosaics", "--run-record"]}, "fit",
     23, ["mosaic_bootstrap_ci_qq_x.pdf", "mosaic_stedinger_ci_qq_x.pdf"]),
    ({"fit": ["--figure-bbox", "full", "--mosaics", "--no-stedinger-ci"]},
     "fit", 14, ["mosaic_bootstrap_ci_qq_x.pdf"]),
])
def test_files_that_the_options_add_or_drop(pipe, tmp_path, stage_args, key,
                                            required, optional):
    out = outputs(pipe, tmp_path, stage_args)[key]
    assert len(out["required"]) == required, out["required"]
    assert sorted(out["optional"]) == sorted(optional)
    assert set(out["required"]) | set(out["optional"]) <= set(out["possible"])
    if "--basename" in stage_args.get("screen", []):
        assert out["figure"] == ["fig.png", "fig.pdf", "fig.svg"]
        assert "fig_summary.csv" in out["required"]


def test_the_prefix_names_the_files_of_stage_1(pipe, tmp_path):
    out = outputs(pipe, tmp_path, {}, "output:\n  prefix: 3231\n")
    assert all(name.startswith("3231_") for name in out["reconstruct"]["possible"])


def test_a_stage_that_lacks_a_file_is_named_and_the_run_is_not_complete(
        pipe, monkeypatch, tmp_path, capsys):
    status, started, record = chain(pipe, monkeypatch, tmp_path, {},
                                    omit=["figure3_mosaic.png",
                                          "figure3_fit_summary.xlsx"])
    assert status == 3 and started == ["reconstruct", "screen", "fit"]
    assert record["exit_status"] == 3
    assert record["stages"][0]["files_missing"] == [
        "figure3_fit_summary.xlsx", "figure3_mosaic.png"]
    assert record["files_not_written"][0]["stage"] == 1
    printed = capsys.readouterr().out
    assert "stage 1 did not write 2 file(s)" in printed
    assert ("PIPELINE FINISHED: the three stages ran, but not every file of "
            "the run was written.") in printed


def test_stage_3_that_could_not_write_a_file_ends_the_run_with_3(
        pipe, monkeypatch, tmp_path, capsys):
    status, started, record = chain(
        pipe, monkeypatch, tmp_path, {"fit": pipe.FIT_FILE_NOT_WRITTEN},
        omit=["flood_frequency_results_x.xlsx"])
    assert status == 3 and started == ["reconstruct", "screen", "fit"]
    assert record["stages"][2]["exit_status"] == 3
    assert record["stages"][2]["files_missing"] == [
        "flood_frequency_results_x.xlsx"]
    assert "PIPELINE STOPPED" not in capsys.readouterr().out


def test_status_3_of_stage_1_is_a_failure(pipe, monkeypatch, tmp_path, capsys):
    status, started, _ = chain(pipe, monkeypatch, tmp_path, {"reconstruct": 3})
    assert status == 1 and started == ["reconstruct"]
    assert "PIPELINE STOPPED" in capsys.readouterr().out


def test_a_file_that_needs_a_missing_program_is_not_required(
        pipe, monkeypatch, tmp_path, capsys):
    status, _, record = chain(pipe, monkeypatch, tmp_path, {},
                              extra=("--reconstruct-opts", "--eps"))
    assert status == 0
    assert record["stages"][0]["files_optional_not_written"] == {
        "figure3_mosaic.eps": "needs pdftops (poppler)"}
    assert "the run is complete without it" in capsys.readouterr().out


def leave_earlier_files(out: Path) -> None:
    for folder, names in {
            "1_reconstruction": ["figure3_mosaic.eps", "figure3_mosaic.png",
                                 "other_panel_a_data.xlsx", "notes.txt"],
            "2_screening": ["statistical_screening_mosaic_summary.csv"],
            "3_frequency_analysis": ["mosaic_bootstrap_ci_qq_x.png",
                                     "flood_frequency_run_x.json",
                                     "flood_frequency_quantiles_y.csv"],
            "logs": ["3_ema_ffa.log", "mine.log"]}.items():
        (out / folder).mkdir(parents=True, exist_ok=True)
        for name in names:
            (out / folder / name).write_text("earlier", encoding="utf-8")
    (out / "pipeline_run_record.json").write_text("{}", encoding="utf-8")


def test_files_of_an_earlier_run_are_removed_before_the_first_stage(
        pipe, monkeypatch, tmp_path, capsys):
    status, _, record = chain(pipe, monkeypatch, tmp_path, {},
                              prepare=leave_earlier_files)
    out = tmp_path / "out"
    assert status == 0
    assert record["earlier_outputs"] == {"kept": False, "removed_before_run": [
        "logs/3_ema_ffa.log", "1_reconstruction/figure3_mosaic.png",
        "1_reconstruction/figure3_mosaic.eps",
        "2_screening/statistical_screening_mosaic_summary.csv",
        "3_frequency_analysis/mosaic_bootstrap_ci_qq_x.png",
        "3_frequency_analysis/flood_frequency_run_x.json",
        "pipeline_run_record.json"]}
    # files that no stage of this run can write are left, and are named
    assert record["files_not_of_this_run"] == {
        "1_reconstruction": ["notes.txt", "other_panel_a_data.xlsx"],
        "3_frequency_analysis": ["flood_frequency_quantiles_y.csv"],
        "logs": ["mine.log"]}
    assert not (out / "1_reconstruction" / "figure3_mosaic.eps").exists()
    assert not (out / "3_frequency_analysis"
                / "mosaic_bootstrap_ci_qq_x.png").exists()
    assert (out / "1_reconstruction" / "notes.txt").read_text("utf-8") == "earlier"
    printed = capsys.readouterr().out
    assert "7 file(s) of an earlier run removed" in printed
    assert "4 file(s) in the stage folders or logs are not of this run" in printed


def test_earlier_files_are_kept_on_request_and_named(pipe, monkeypatch,
                                                     tmp_path, capsys):
    status, _, record = chain(pipe, monkeypatch, tmp_path, {},
                              prepare=leave_earlier_files,
                              extra=("--keep-earlier-outputs",))
    assert status == 0
    assert record["earlier_outputs"] == {"kept": True,
                                         "removed_before_run": []}
    others = record["files_not_of_this_run"]
    assert "figure3_mosaic.eps" in others["1_reconstruction"]
    assert "mosaic_bootstrap_ci_qq_x.png" in others["3_frequency_analysis"]
    assert others["2_screening"] == ["statistical_screening_mosaic_summary.csv"]
    assert "left in the output folder" in capsys.readouterr().out


def test_a_stopped_run_leaves_no_result_of_an_earlier_run(pipe, monkeypatch,
                                                          tmp_path):
    def earlier_results(out):
        folder = out / "3_frequency_analysis"
        folder.mkdir(parents=True)
        (folder / "flood_frequency_quantiles_x.csv").write_text("earlier")

    status, started, record = chain(pipe, monkeypatch, tmp_path,
                                    {"screen": 2}, prepare=earlier_results)
    assert status == 2 and started == ["reconstruct", "screen"]
    assert list((tmp_path / "out" / "3_frequency_analysis").iterdir()) == []
    assert record["files_not_of_this_run"] == {}


def test_an_earlier_file_that_cannot_be_removed_stops_the_run_before_stage_1(
        pipe, monkeypatch, tmp_path):
    held = "flood_frequency_results_x.xlsx"
    real_unlink = Path.unlink

    def unlink(self, *args, **kwargs):
        if self.name == held:
            raise PermissionError(13, "used by another process", str(self))
        return real_unlink(self, *args, **kwargs)

    def earlier_results(out):
        folder = out / "3_frequency_analysis"
        folder.mkdir(parents=True)
        (folder / held).write_text("open in a spreadsheet program")

    monkeypatch.setattr(Path, "unlink", unlink)
    with pytest.raises(pipe.PipelineError) as caught:
        chain(pipe, monkeypatch, tmp_path, {}, prepare=earlier_results,
              read_record=False)
    assert "cannot be removed" in str(caught.value) and held in str(caught.value)
    assert not (tmp_path / "out" / "1_reconstruction").exists()


def test_a_dry_run_removes_nothing(pipe, monkeypatch, tmp_path, capsys):
    out = tmp_path / "out"
    leave_earlier_files(out)
    config = write_config(tmp_path)
    status = pipe.command_run(["--config", str(config), "--outdir", str(out),
                               "--dry-run"] + IDENTITY)
    assert status == 0
    assert "7 file(s) of an earlier run are in the output folder" in (
        capsys.readouterr().out)
    assert (out / "1_reconstruction" / "figure3_mosaic.eps").exists()
    assert (out / "pipeline_run_record.json").read_text("utf-8") == "{}"


def test_a_stage_ended_by_a_signal_stops_the_chain(pipe, monkeypatch,
                                                   tmp_path, capsys):
    status, started, record = chain(pipe, monkeypatch, tmp_path,
                                    {"screen": -9})
    assert status == 137 and started == ["reconstruct", "screen"]
    assert record["exit_status"] == 137
    assert record["stages"][-1]["exit_status"] == -9
    assert "was ended by signal 9" in capsys.readouterr().out


def test_a_stage_that_could_not_be_started_stops_the_chain(
        pipe, monkeypatch, tmp_path, capsys):
    status, started, record = chain(pipe, monkeypatch, tmp_path,
                                    {"reconstruct": pipe.STAGE_NOT_STARTED})
    assert status == 127 and started == ["reconstruct"]
    assert record["exit_status"] == 127
    assert "could not be started" in capsys.readouterr().out


def test_a_run_record_that_cannot_be_written_does_not_hide_the_outcome(
        pipe, monkeypatch, tmp_path, capsys):
    def occupy(out):
        (out / "pipeline_run_record.json").mkdir(parents=True)

    status, started, _ = chain(pipe, monkeypatch, tmp_path, {},
                               prepare=occupy, read_record=False)
    printed = capsys.readouterr().out
    assert status == 0 and started == ["reconstruct", "screen", "fit"]
    assert "PIPELINE FINISHED" in printed and "NOT WRITTEN" in printed


# ---------------------------------------------------------------------------
# Real runs (small Monte Carlo sizes; synthetic station)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("args, fragment", [
    (["--config", "absent.yaml", "--station-label", "a",
      "--station-longname", "b", "--file-tag", "c"], "was not found"),
    (["--config", "{config}"], "station identity is incomplete"),
    (["--config", "{config}", "--station-label", "a", "--station-longname",
      "b", "--file-tag", "c", "--fit-opts", "--bogus"], "has no option"),
    (["--config", "{config}", "--station-label", "a", "--station-longname",
      "b", "--file-tag", "c", "--screen-opts", "--outdir", "z"],
     "is set by the pipeline"),
])
def test_refusals_start_no_stage_and_write_nothing(station, tmp_path, args,
                                                   fragment):
    args = [a.replace("{config}", str(station["config"])) for a in args]
    out = tmp_path / "never"
    done = run(["--outdir", str(out)] + args, cwd=station["folder"])
    assert done.returncode == 2
    assert fragment in done.stderr and "No stage was started" in done.stderr
    assert not out.exists()


def test_the_stage_variable_cannot_be_set_by_hand():
    done = run(["--version"], env={VARIABLE: "everything"})
    assert done.returncode != 0 and "must not be set by hand" in done.stderr


def test_versions(pipe):
    assert run(["--version"]).stdout.strip() == (
        f"flood_frequency_pipeline.py {pipe.PIPELINE_VERSION}")
    for key in ("reconstruct", "screen", "fit"):
        entry = pipe.stage(key)
        done = run([key, "--version"])
        assert done.returncode == 0
        assert done.stdout.strip() == f"{entry['script']} {entry['version']}"


def test_a_stage_alone_speaks_as_its_own_script():
    done = run(["fit"])
    assert done.returncode == 2 and "usage: ema_ffa.py" in done.stderr
    done = run(["screen", "--help"])
    assert done.returncode == 0
    assert "statistical_screening_prior_to_ffa.py" in done.stdout


def test_dry_run_prints_three_commands_and_writes_nothing(station, tmp_path):
    out = tmp_path / "dry"
    done = run(["--config", str(station["config"]), "--outdir", str(out),
                *station["identity"], "--dry-run", "--fit-opts",
                "--estimate-skew"], cwd=station["folder"])
    assert done.returncode == 0, done.stderr
    assert "1. python reconstruct_peaks.py" in done.stdout
    assert "2. python statistical_screening_prior_to_ffa.py" in done.stdout
    assert "3. python ema_ffa.py" in done.stdout
    assert "--distribution lp3" in done.stdout
    assert not out.exists()


def test_console_that_cannot_show_an_accent_does_not_stop_the_run(station,
                                                                  tmp_path):
    done = run(["--config", str(station["config"]), "--outdir",
                str(tmp_path / "o"), *station["identity"], "--dry-run"],
               cwd=station["folder"], env={"PYTHONIOENCODING": "ascii"})
    assert done.returncode == 0 and "r\\xedo Ejemplo" in done.stdout


def test_complete_run_on_a_console_that_takes_ascii_only(station, tmp_path):
    """The handler of the C locale (surrogateescape) on an ASCII console:
    what the stages print reaches the console as escapes and the logs as
    written."""
    out = tmp_path / "out"
    done = run(["--config", str(station["config"]), "--outdir", str(out),
                *station["identity"], *QUICK], cwd=station["folder"],
               env={"PYTHONIOENCODING": "ascii:surrogateescape"})
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    assert "PIPELINE FINISHED: the three stages ran." in done.stdout
    assert done.stdout.isascii() and "\\u221an_k" in done.stdout
    second = (out / "logs" / "2_statistical_screening_prior_to_ffa.log"
              ).read_text("utf-8")
    assert "\u221an_k" in second


@pytest.mark.skipif(not sys.platform.startswith("linux"),
                    reason="needs a locale whose encoding is ASCII")
def test_a_station_name_that_the_locale_cannot_carry_is_refused(station,
                                                                tmp_path):
    """C locale with UTF-8 mode off: the accent of the station name reaches
    Python undecoded. The run is refused before a stage starts."""
    out = tmp_path / "out"
    done = run(["--config", str(station["config"]), "--outdir", str(out),
                *station["identity"], *QUICK], cwd=station["folder"],
               env={"LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "0",
                    "PYTHONCOERCECLOCALE": "0"})
    assert done.returncode == 2, done.stdout[-1500:] + done.stderr[-1500:]
    assert "cannot carry" in done.stderr and "-X utf8" in done.stderr
    assert "No stage was started" in done.stderr
    assert "Traceback" not in done.stdout + done.stderr
    assert not out.exists()


def test_a_log_that_cannot_be_written_stops_the_run_in_plain_words(station,
                                                                   tmp_path):
    out = tmp_path / "out"
    (out / "logs" / "1_reconstruct_peaks.log").mkdir(parents=True)
    done = run(["--config", str(station["config"]), "--outdir", str(out),
                *station["identity"], *QUICK], cwd=station["folder"])
    assert done.returncode == 127
    assert "the log of the stage cannot be written" in done.stdout
    assert ("PIPELINE STOPPED: stage 1 (reconstruct_peaks.py) could not be "
            "started") in done.stdout
    assert "Traceback" not in done.stdout + done.stderr
    assert not (out / "1_reconstruction").exists()


def test_stage_1_finds_its_inputs_beside_this_file(station, tmp_path):
    """Stage 1 looks for its inputs in data/ beside "the script": here, this
    file. The working folder holds the configuration only."""
    home = tmp_path / "home"
    (home / "data").mkdir(parents=True)
    for source in (station["folder"] / "data").iterdir():
        shutil.copy(source, home / "data" / source.name)
    copy = Path(shutil.copy(PIPELINE, home / "flood_frequency_pipeline.py"))
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    config = Path(shutil.copy(station["config"], elsewhere / "site.yaml"))
    out = tmp_path / "out"
    done = run(["reconstruct", "--config", str(config), "--outdir", str(out)],
               cwd=elsewhere, pipeline=copy)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    assert (out / "figure3_panel_a_data.xlsx").is_file()


def test_complete_run(pipe, station, quick_run):
    done, out = quick_run["process"], quick_run["out"]
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    assert "PIPELINE FINISHED: the three stages ran." in done.stdout
    record = json.loads((out / "pipeline_run_record.json").read_text("utf-8"))
    assert record["exit_status"] == 0
    assert record["pipeline"]["stage_code_intact"] is True
    assert record["pipeline"]["sha256"] == hashlib.sha256(
        PIPELINE.read_bytes()).hexdigest()
    assert record["distribution"]["named_in_stage_2"] == "ln2"
    assert [s["exit_status"] for s in record["stages"]] == [0, 0, 0]
    for item, entry in zip(record["stages"], pipe.STAGES):
        assert item["version"] == entry["version"]
        assert item["source_sha256"] == entry["source_sha256"]
        folder = out / item["folder"]
        assert item["files_written"], item["name"]
        for written in item["files_written"]:
            path = folder / written["file"]
            assert path.stat().st_size == written["bytes"]
            assert (hashlib.sha256(path.read_bytes()).hexdigest()
                    == written["sha256"])
        assert (out / item["log"]).stat().st_size > 0
    names = [w["file"] for w in record["stages"][0]["files_written"]]
    assert "figure3_panel_a_data.xlsx" in names
    names = [w["file"] for w in record["stages"][1]["files_written"]]
    assert "ffa_input_bulletin17c.xlsx" in names
    names = [w["file"] for w in record["stages"][2]["files_written"]]
    assert f"flood_frequency_quantiles_{station['file_tag']}.csv" in names


def test_logs_hold_what_the_stages_printed(quick_run):
    logs = quick_run["out"] / "logs"
    first = (logs / "1_reconstruct_peaks.log").read_text("utf-8")
    second = (logs / "2_statistical_screening_prior_to_ffa.log").read_text(
        "utf-8")
    third = (logs / "3_ema_ffa.log").read_text("utf-8")
    assert "Instantaneous-peak reconstruction" in first
    assert "STATISTICAL SCREENING" in second and "\u221an_k" in second
    assert "Bulletin 17C / EMA flood frequency analysis" in third
    assert third.rstrip().endswith("Done.")
    for text in (first, second, third):
        assert text in quick_run["process"].stdout.replace("\r\n", "\n")


def test_station_and_distribution_reach_the_stage_2_workbook(station,
                                                             quick_run):
    from openpyxl import load_workbook
    book = load_workbook(quick_run["out"] / "2_screening"
                         / "ffa_input_bulletin17c.xlsx")
    readme = book["README"]
    assert readme["A1"].value.startswith(station["station_longname"])
    assert "two-parameter lognormal" in readme["B10"].value
    assert "FFA_input" in book.sheetnames


def test_a_stage_that_fails_stops_the_chain(station, tmp_path):
    config = tmp_path / "broken.yaml"
    config.write_text(station["config"].read_text("utf-8").replace(
        "synthA_caudal_maximo_instantaneo.xml", "no_such_file.xml"),
        encoding="utf-8")
    out = tmp_path / "out"
    done = run(["--config", str(config), "--outdir", str(out),
                *station["identity"], *QUICK], cwd=station["folder"])
    assert done.returncode not in (0, 3)
    assert "PIPELINE STOPPED: stage 1 (reconstruct_peaks.py)" in done.stdout
    assert "no_such_file.xml" in done.stdout
    record = json.loads((out / "pipeline_run_record.json").read_text("utf-8"))
    assert len(record["stages"]) == 1
    assert record["exit_status"] == done.returncode
    assert not (out / "2_screening").exists()


def test_a_refusal_by_stage_3_is_reported_as_such(station, tmp_path):
    out = tmp_path / "out"
    done = run(["--config", str(station["config"]), "--outdir", str(out),
                *station["identity"], "--screen-opts", "--n-boot", "100",
                "--n-mi", "100", "--n-perm", "200", "--fit-opts",
                "--mosaics"], cwd=station["folder"])
    assert done.returncode == 2
    assert "PIPELINE STOPPED: stage 3 (ema_ffa.py)" in done.stdout
    assert "--mosaics requires --figure-bbox full" in done.stdout
    record = json.loads((out / "pipeline_run_record.json").read_text("utf-8"))
    assert [s["exit_status"] for s in record["stages"]] == [0, 0, 2]


def test_an_altered_copy_refuses_to_run_unless_allowed(station, tmp_path):
    copy = tmp_path / "flood_frequency_pipeline.py"
    text = PIPELINE.read_text(encoding="utf-8")
    assert text.count("    B_BOOT = 1000\n") == 1
    copy.write_text(text.replace("    B_BOOT = 1000\n", "    B_BOOT = 1001\n"),
                    encoding="utf-8", newline="\n")
    base = ["--config", str(station["config"]), "--outdir",
            str(tmp_path / "o"), *station["identity"], "--dry-run"]
    done = run(base, cwd=station["folder"], pipeline=copy)
    assert done.returncode == 2
    assert "is not the code of the releases recorded" in done.stderr
    done = run(base + ["--allow-modified-code"], cwd=station["folder"],
               pipeline=copy)
    assert done.returncode == 0 and "ALTERED" in done.stdout
    listed = run(["stages"], pipeline=copy)
    assert listed.returncode == 2 and "ALTERED" in listed.stdout
    extracted = run(["stages", "--extract", str(tmp_path / "x")],
                    pipeline=copy)
    assert extracted.returncode == 2
    assert "nothing was extracted" in extracted.stderr
    assert "No stage was started" not in extracted.stderr
    assert not (tmp_path / "x").exists()


def test_the_file_works_from_a_folder_with_spaces(station, tmp_path):
    folder = tmp_path / "a folder with spaces"
    folder.mkdir()
    copy = Path(shutil.copy(PIPELINE, folder / "flood_frequency_pipeline.py"))
    assert run(["stages"], pipeline=copy).returncode == 0
    out = tmp_path / "out put"
    done = run(["--config", str(station["config"]), "--outdir", str(out),
                *station["identity"], *QUICK], cwd=station["folder"],
               pipeline=copy)
    assert done.returncode == 0, done.stdout[-2000:]
    assert (out / "3_frequency_analysis").is_dir()


# ---------------------------------------------------------------------------
# The stage scripts through this file: what their latest releases added
# ---------------------------------------------------------------------------
def fit_alone(workbook, out, *options, tag="t"):
    return run(["fit", "--xlsx", str(workbook), "--outdir", str(out),
                "--station-label", "T", "--station-longname", "Test",
                "--file-tag", tag, "--B", "200", "--M", "100", "--no-figures",
                *options])


@pytest.fixture(scope="session")
def workbook(quick_run):
    return quick_run["out"] / "2_screening" / "ffa_input_bulletin17c.xlsx"


def with_regimes(workbook, target, regime_of, equal_peaks=()):
    """A copy of the stage-2 workbook with a regulation_regime column."""
    from openpyxl import load_workbook
    book = load_workbook(workbook)
    sheet = book["FFA_input"]
    head = [cell.value for cell in sheet[1]]
    kind, year, peak = (head.index(name) + 1 for name in
                        ("data_type", "water_year_start", "peak_cms"))
    sheet.cell(row=1, column=len(head) + 1, value="regulation_regime")
    systematic = [row for row in range(2, sheet.max_row + 1)
                  if sheet.cell(row=row, column=kind).value == "Systematic"]
    for row in range(2, sheet.max_row + 1):
        sheet.cell(row=row, column=len(head) + 1,
                   value=regime_of(row, systematic))
    for row in equal_peaks and systematic[:2]:
        sheet.cell(row=row, column=peak, value=123.0)
    book.save(target)
    return target


ALL_TYPES = ["Systematic", "Reconstructed interval", "Palaeoflood interval",
             "Historical interval", "Censored non-exceedance",
             "Perception non-exceedance"]


@pytest.mark.parametrize("left_out, fragment", [
    (["Systematic"], "after --leave-out-type 'Systematic', the table holds 0 "
                     "systematic peak(s) above zero"),
    (ALL_TYPES, "no record is left in the table"),
])
def test_stage_3_refuses_what_a_filter_leaves_too_small(workbook, tmp_path,
                                                        left_out, fragment):
    options = [word for name in left_out
               for word in ("--leave-out-type", name)]
    done = fit_alone(workbook, tmp_path / "o", *options)
    assert done.returncode == 2, done.stdout[-1500:] + done.stderr[-1500:]
    assert fragment in done.stderr and "Nothing was written." in done.stderr
    assert "Traceback" not in done.stderr and "RuntimeWarning" not in done.stderr
    assert not (tmp_path / "o").exists()


@pytest.mark.parametrize("regime, equal, fragment", [
    ("one", False, "after --regime 'one', the table holds 1 systematic peak(s)"),
    ("two", True, "after --regime 'two', every systematic peak that is left "
                  "equals 123"),
])
def test_stage_3_refuses_a_regime_that_leaves_too_little(workbook, tmp_path,
                                                         regime, equal,
                                                         fragment):
    count = {"one": 1, "two": 2}[regime]
    table = with_regimes(
        workbook, tmp_path / "regimes.xlsx",
        lambda row, systematic: regime if row in systematic[:count] else "rest",
        equal_peaks=("yes",) if equal else ())
    done = fit_alone(table, tmp_path / "o", "--regime", regime)
    assert done.returncode == 2, done.stdout[-1500:] + done.stderr[-1500:]
    assert fragment in done.stderr and "Traceback" not in done.stderr
    assert not (tmp_path / "o").exists()
    # the other regime still holds enough, and the run goes through
    done = fit_alone(table, tmp_path / "o", "--regime", "rest")
    assert done.returncode == 0, done.stdout[-1500:] + done.stderr[-1500:]


def test_stage_3_says_in_words_what_it_did(workbook, tmp_path):
    from openpyxl import load_workbook
    out = tmp_path / "o"
    done = fit_alone(workbook, out, "--run-record", "--leave-out-type",
                     "Censored non-exceedance")
    assert done.returncode == 0, done.stdout[-1500:] + done.stderr[-1500:]
    assert done.stdout.rstrip().endswith("Done.")
    record = json.loads((out / "flood_frequency_run_t.json").read_text("utf-8"))
    assert record["complete"] is True
    assert [(row["file"], row["required"], row["written"])
            for row in record["outputs_expected"]] == [
        ("flood_frequency_quantiles_t.csv", True, True),
        ("flood_frequency_diagnostics_t.csv", True, True),
        ("flood_frequency_results_t.xlsx", True, True),
        ("flood_frequency_run_t.json", True, True)]
    items = [entry["item"] for entry in record["method"]]
    assert items == ["Distribution fitted", "Records", "Censoring assumptions",
                     "Low-outlier screen", "Support check", "Convergence",
                     "Sensitivity runs", "Departures from Bulletin 17C"]
    said = {entry["item"]: entry["statement"] for entry in record["method"]}
    assert said["Distribution fitted"].startswith("two-parameter lognormal")
    assert "Left out at request (--leave-out-type): 'Censored non-exceedance'" \
        in said["Records"]
    assert "'Censored non-exceedance' year is ASSUMED" not in \
        said["Censoring assumptions"]
    assert "does not carry out Bulletin 17C" in said["Departures from Bulletin 17C"]
    assert "two sweeps" in said["Departures from Bulletin 17C"]
    assert "no regional skew" in said["Departures from Bulletin 17C"]
    sheet = load_workbook(out / "flood_frequency_results_t.xlsx")["Read me"]
    rows = [sheet.cell(row=r, column=1).value or ""
            for r in range(1, sheet.max_row + 1)]
    head = rows.index("This run \u2014 method and limits:")
    assert rows[head + 1:] == [f"  \u2022 {entry['item']} \u2014 "
                               f"{entry['statement']}"
                               for entry in record["method"]]


@pytest.mark.parametrize("occupied, options, missing, stopped", [
    ("flood_frequency_results_t.xlsx", [], 1, False),
    ("flood_frequency_run_t.json", ["--run-record"], 1, False),
    ("flood_frequency_quantiles_t.csv", [], 3, True),
])
def test_stage_3_names_a_file_that_it_could_not_write(workbook, tmp_path,
                                                      occupied, options,
                                                      missing, stopped):
    out = tmp_path / "o"
    (out / occupied).mkdir(parents=True)        # the name cannot take a file
    done = fit_alone(workbook, out, *options)
    assert done.returncode == 3, done.stdout[-1500:] + done.stderr[-1500:]
    assert f"NOT COMPLETE: {missing} of the" in done.stderr
    assert occupied in done.stderr.split("NOT COMPLETE")[1]
    assert ("The run stopped at a file" in done.stderr) is stopped
    assert "Traceback" not in done.stderr
    assert "Done." not in done.stdout


@pytest.mark.parametrize("options", [
    ["--no-figures"],
    ["--figure-bbox", "full", "--mosaics"],
    ["--no-figure1", "--no-stedinger-ci", "--no-xlsx"],
])
def test_stage_3_and_the_pipeline_list_the_same_files(pipe, workbook,
                                                      tmp_path, options):
    """The files that stage 3 says a run writes, the files that the
    pipeline expects of stage 3, and the files that the run wrote."""
    out = tmp_path / "o"
    done = run(["fit", "--xlsx", str(workbook), "--outdir", str(out),
                "--station-label", "T", "--station-longname", "Test",
                "--file-tag", "x", "--B", "200", "--M", "100",
                "--run-record", *options])
    assert done.returncode == 0, done.stdout[-1500:] + done.stderr[-1500:]
    said = json.loads((out / "flood_frequency_run_x.json").read_text("utf-8"))
    plan = pipe.plan_run(
        ["--config", str(write_config(tmp_path))] + IDENTITY,
        {**NO_OPTIONS, "fit": ["--run-record", *options]})
    expected = pipe.stage_outputs("fit", plan)
    assert sorted(row["file"] for row in said["outputs_expected"]
                  if row["required"]) == sorted(expected["required"])
    assert sorted(row["file"] for row in said["outputs_expected"]
                  if not row["required"]) == sorted(expected["optional"])
    assert all(row["written"] for row in said["outputs_expected"]
               if row["required"])
    on_disk = sorted(path.name for path in out.iterdir())
    assert set(expected["required"]) <= set(on_disk)
    assert set(on_disk) <= set(expected["required"]) | set(expected["optional"])


def test_stage_1_keeps_its_files_in_its_folder(station, tmp_path):
    config = tmp_path / "prefix.yaml"
    config.write_text(station["config"].read_text("utf-8").replace(
        "prefix: figure3", "prefix: \"../elsewhere/run\""), encoding="utf-8")
    (tmp_path / "elsewhere").mkdir()
    done = run(["reconstruct", "--config", str(config), "--outdir",
                str(tmp_path / "out")], cwd=station["folder"])
    assert done.returncode != 0
    assert "output.prefix must be one word" in done.stderr
    assert list((tmp_path / "elsewhere").iterdir()) == []


def test_stage_2_keeps_its_files_in_its_folder(quick_run, tmp_path):
    table = quick_run["out"] / "1_reconstruction" / "figure3_panel_a_data.xlsx"
    (tmp_path / "elsewhere").mkdir()
    done = run(["screen", "--xlsx", str(table), "--outdir",
                str(tmp_path / "out"), "--basename", "../elsewhere/figure"])
    assert done.returncode == 2
    assert "--basename must be one word" in done.stderr
    assert list((tmp_path / "elsewhere").iterdir()) == []
    assert not (tmp_path / "out").exists()


# ---------------------------------------------------------------------------
# The whole chain on small synthetic records: cases that go wrong unseen
# ---------------------------------------------------------------------------
def chain_run(station, out, *fit_options, config=None):
    return run(["--config", str(config or station["config"]), "--outdir",
                str(out), *station["identity"], *QUICK, *fit_options],
               cwd=station["folder"])


def record_of(out):
    return json.loads((out / "pipeline_run_record.json").read_text("utf-8"))


def test_smoke_a_filter_that_leaves_too_few_records(station, tmp_path):
    """A complete run, then a run into the same folder whose stage 3 is
    asked to leave out every exact peak: stage 3 says so before computing,
    and no result of the first run stays in the folder."""
    out = tmp_path / "out"
    first = chain_run(station, out, "--run-record")
    assert first.returncode == 0, first.stdout[-2000:] + first.stderr[-2000:]
    assert len(list((out / "3_frequency_analysis").iterdir())) == 4
    done = chain_run(station, out, "--leave-out-type", "Systematic")
    assert done.returncode == 2, done.stdout[-2000:] + done.stderr[-2000:]
    assert ("after --leave-out-type 'Systematic', the table holds 0 "
            "systematic peak(s) above zero") in done.stdout
    assert "PIPELINE STOPPED: stage 3 (ema_ffa.py) ended with exit status 2" \
        in done.stdout
    assert "Traceback" not in done.stdout and "RuntimeWarning" not in done.stdout
    assert list((out / "3_frequency_analysis").iterdir()) == []
    record = record_of(out)
    assert [s["exit_status"] for s in record["stages"]] == [0, 0, 2]
    removed = record["earlier_outputs"]["removed_before_run"]
    assert len(removed) == 12 + 4 + 4 + 3 + 1
    assert (f"3_frequency_analysis/flood_frequency_run_{station['file_tag']}"
            ".json") in removed
    assert record["files_not_of_this_run"] == {}


@pytest.fixture(scope="session")
def station_with_a_zero_flow(station, tmp_path_factory):
    """Station A with one hydrological year (2000-2001) whose peak is zero
    in both series."""
    import re
    folder = tmp_path_factory.mktemp("zero_flow")
    shutil.copytree(station["folder"] / "data", folder / "data")
    config = Path(shutil.copy(station["config"], folder / "site.yaml"))
    cell = '<Cell><Data ss:Type="String">{}</Data></Cell>'
    pattern = re.compile("(" + cell.format("2000-2001") + cell.format("[^<]*")
                         + '<Cell><Data ss:Type="String">)[^<]*(</Data>)')
    for path in (folder / "data").iterdir():
        text, count = pattern.subn(r"\g<1>0,00\g<2>", path.read_text("utf-8"))
        assert count == 1, path.name
        path.write_text(text, encoding="utf-8")
    return dict(station, folder=folder, config=config)


def test_smoke_a_year_with_a_zero_flow(station_with_a_zero_flow, tmp_path):
    """The zero reaches stage 3 as an exact peak. Stage 3 refuses it and
    names the year and the option; with the option the year is left out
    and counted."""
    zero, out = station_with_a_zero_flow, tmp_path / "out"
    done = chain_run(zero, out)
    assert done.returncode == 2, done.stdout[-2000:] + done.stderr[-2000:]
    assert "(year 2000): the systematic peak is 0." in done.stdout
    assert "--allow-zero-flow-drop" in done.stdout
    assert "Traceback" not in done.stdout
    assert [s["exit_status"] for s in record_of(out)["stages"]] == [0, 0, 2]
    done = chain_run(zero, out, "--allow-zero-flow-drop")
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    values = record_of(out)["fit_summary"]["values"]
    assert values["n_zero_flow_systematic_dropped"] == "1"
    assert values["n_systematic"] == "32"


def test_smoke_a_fixed_skew_other_than_zero(station, tmp_path):
    """The distribution that stage 3 fits is the one that the stage-2
    workbook names, and the run record and the results workbook say it."""
    from openpyxl import load_workbook
    out = tmp_path / "out"
    done = chain_run(station, out, "--fix-skew", "0.2")
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    record = record_of(out)
    assert record["distribution"] == {
        "fitted_by_stage_3": "lp3", "named_in_stage_2": "lp3",
        "set_by": "pipeline", "consistent": True}
    values = record["fit_summary"]["values"]
    assert values["skew_treatment"] == "fixed_gamma=0.2"
    assert values["gamma_skew"] == "0.2" and values["converged"] == "1"
    readme = load_workbook(out / "2_screening"
                           / "ffa_input_bulletin17c.xlsx")["README"]
    assert "log-Pearson Type III" in readme["B10"].value
    sheet = load_workbook(out / "3_frequency_analysis" / (
        f"flood_frequency_results_{station['file_tag']}.xlsx"))["Read me"]
    said = [sheet.cell(row=r, column=1).value or ""
            for r in range(1, sheet.max_row + 1)]
    assert any("Distribution fitted \u2014 log-Pearson Type III with the "
               "log-space skew fixed at +0.2 (--fix-skew)" in row
               for row in said)


def test_smoke_a_workbook_that_cannot_be_written(station, tmp_path):
    """Stage 3 cannot save its workbook. Through release 1.0.0 the run
    ended with exit status 0 and a warning in the middle of the log."""
    out = tmp_path / "out"
    name = f"flood_frequency_results_{station['file_tag']}.xlsx"
    (out / "3_frequency_analysis" / name).mkdir(parents=True)
    done = chain_run(station, out)
    assert done.returncode == 3, done.stdout[-2000:] + done.stderr[-2000:]
    assert "NOT COMPLETE: 1 of the 3 file(s) of this run was not written" \
        in done.stdout
    assert ("PIPELINE FINISHED: the three stages ran, but not every file of "
            "the run was written.") in done.stdout
    assert f"not written   : stage 3: {name}" in done.stdout
    assert "Traceback" not in done.stdout
    record = record_of(out)
    assert record["exit_status"] == 3
    assert [s["exit_status"] for s in record["stages"]] == [0, 0, 3]
    assert record["stages"][2]["files_missing"] == [name]
    assert record["files_not_written"][0]["files"] == [name]
    written = {w["file"] for w in record["stages"][2]["files_written"]}
    assert written == {
        f"flood_frequency_quantiles_{station['file_tag']}.csv",
        f"flood_frequency_diagnostics_{station['file_tag']}.csv"}


def test_smoke_what_a_run_records_about_the_fit(pipe, station, quick_run):
    record = record_of(quick_run["out"])
    assert record["files_not_written"] == []
    assert record["files_not_of_this_run"] == {}
    assert record["earlier_outputs"] == {"kept": False,
                                         "removed_before_run": []}
    for item in record["stages"]:
        assert item["files_missing"] == []
        assert sorted(w["file"] for w in item["files_written"]) == sorted(
            item["files_required"])
    values = record["fit_summary"]["values"]
    assert values["skew_treatment"] == "fixed_gamma=0"
    assert values["bootstrap_B_requested"] == values["bootstrap_B_effective"] \
        == "200"
    assert values["mgbt_sensitivity_computed"] == "1"
    assert "not Bulletin 17C" in record["method_limits"]
    assert record["method_limits"] == pipe.METHOD_LIMITS


# ---------------------------------------------------------------------------
# The build tool
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def builder():
    path = HERE / "build_flood_frequency_pipeline.py"
    if not path.is_file():
        pytest.skip("build_flood_frequency_pipeline.py is not beside the tests")
    return path


def build(builder, scripts, output, **replaced):
    sources = {"reconstruct": scripts / "reconstruct_peaks.py",
               "screen": scripts / "statistical_screening_prior_to_ffa.py",
               "fit": scripts / "ema_ffa.py"}
    sources.update(replaced)
    return subprocess.run(
        [sys.executable, str(builder), "--template", str(PIPELINE),
         "--reconstruct", str(sources["reconstruct"]), "--screen",
         str(sources["screen"]), "--fit", str(sources["fit"]), "--output",
         str(output)], capture_output=True, text=True, encoding="utf-8")


def test_the_file_can_be_assembled_again_from_its_own_scripts(builder,
                                                              tmp_path):
    assert run(["stages", "--extract", str(tmp_path / "scripts")]).returncode == 0
    done = build(builder, tmp_path / "scripts", tmp_path / "again.py")
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "again.py").read_bytes() == PIPELINE.read_bytes()


def test_another_release_of_a_stage_is_refused_until_it_is_entered(builder,
                                                                   tmp_path):
    assert run(["stages", "--extract", str(tmp_path / "scripts")]).returncode == 0
    script = tmp_path / "scripts" / "statistical_screening_prior_to_ffa.py"
    text = script.read_text("utf-8")
    assert text.count('__version__ = "6.1.3"') == 1
    newer = tmp_path / "newer.py"
    newer.write_text(text.replace('__version__ = "6.1.3"',
                                  '__version__ = "6.1.4"'), encoding="utf-8",
                     newline="\n")
    done = build(builder, tmp_path / "scripts", tmp_path / "x.py", screen=newer)
    assert done.returncode == 2
    assert "KNOWN_STAGE_RELEASES" in done.stderr
    assert "Nothing was written" in done.stderr
    assert not (tmp_path / "x.py").exists()


# ---------------------------------------------------------------------------
# The folder of check_flood_frequency_pipeline.py
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def checker():
    path = HERE / "check_flood_frequency_pipeline.py"
    if not path.is_file():
        pytest.skip("check_flood_frequency_pipeline.py is not beside the tests")
    spec = importlib.util.spec_from_file_location("checker_tool", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_check_makes_a_new_folder_and_marks_it(checker, tmp_path):
    work = tmp_path / "new" / "check"
    assert checker.prepare_workdir(work) is None
    assert [p.name for p in work.iterdir()] == [checker.WORKDIR_MARK]


def test_the_check_takes_an_empty_folder(checker, tmp_path):
    work = tmp_path / "empty"
    work.mkdir()
    assert checker.prepare_workdir(work) is None
    assert (work / checker.WORKDIR_MARK).is_file()


def test_the_check_refuses_a_folder_that_it_did_not_make(checker, tmp_path):
    work = tmp_path / "mine"
    (work / "sub").mkdir(parents=True)
    (work / "results.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (work / "sub" / "notes.txt").write_text("keep", encoding="utf-8")
    reason = checker.prepare_workdir(work)
    assert reason and "give a new folder" in reason
    assert (work / "results.csv").read_text("utf-8") == "a,b\n1,2\n"
    assert (work / "sub" / "notes.txt").read_text("utf-8") == "keep"
    assert not (work / checker.WORKDIR_MARK).exists()
    a_file = tmp_path / "a_file"
    a_file.write_text("x", encoding="utf-8")
    assert "not a folder" in checker.prepare_workdir(a_file)
    assert a_file.read_text("utf-8") == "x"


def test_the_check_empties_the_folder_of_an_earlier_check(checker, tmp_path):
    work = tmp_path / "check"
    assert checker.prepare_workdir(work) is None
    (work / "P").mkdir()
    (work / "P" / "old.txt").write_text("old", encoding="utf-8")
    assert checker.prepare_workdir(work) is None
    assert [p.name for p in work.iterdir()] == [checker.WORKDIR_MARK]


def test_the_check_removes_nothing_before_it_has_its_files(checker, tmp_path,
                                                           capsys):
    work = tmp_path / "mine"
    work.mkdir()
    (work / "results.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    status = checker.main([
        "--pipeline", str(PIPELINE), "--reconstruct", str(tmp_path / "no.py"),
        "--screen", str(tmp_path / "no.py"), "--fit", str(tmp_path / "no.py"),
        "--synthetic", "A", "--workdir", str(work)])
    assert status == 2
    assert "file not found" in capsys.readouterr().err
    assert (work / "results.csv").is_file()
    scripts = tmp_path / "scripts"
    assert run(["stages", "--extract", str(scripts)]).returncode == 0
    status = checker.main([
        "--pipeline", str(PIPELINE),
        "--reconstruct", str(scripts / "reconstruct_peaks.py"),
        "--screen", str(scripts / "statistical_screening_prior_to_ffa.py"),
        "--fit", str(scripts / "ema_ffa.py"),
        "--synthetic", "A", "--workdir", str(work)])
    assert status == 2
    assert "give a new folder" in capsys.readouterr().err
    assert (work / "results.csv").read_text("utf-8") == "a,b\n1,2\n"
