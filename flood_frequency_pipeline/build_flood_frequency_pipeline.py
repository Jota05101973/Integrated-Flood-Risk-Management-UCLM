#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_flood_frequency_pipeline.py -- assemble flood_frequency_pipeline.py
from the three stage scripts.

Purpose
-------
flood_frequency_pipeline.py holds the three scripts of the pipeline
(reconstruct_peaks.py, statistical_screening_prior_to_ffa.py, ema_ffa.py),
each in a section of its own. The sections are never edited by hand. When a
stage script changes, this tool writes the file again:

    python build_flood_frequency_pipeline.py \\
        --template flood_frequency_pipeline.py \\
        --reconstruct reconstruct_peaks.py \\
        --screen statistical_screening_prior_to_ffa.py \\
        --fit ema_ffa.py \\
        --output flood_frequency_pipeline.py

--template is an existing flood_frequency_pipeline.py: its PART 0 (the
pipeline) is kept as it is, and its stage inventory and its three stage
sections are replaced. --output may be the same file. Raise PIPELINE_VERSION
in PART 0 by hand when the content of the file changes.

What the tool does with a stage script
--------------------------------------
Nothing is rewritten. Every line of the script is moved four columns to the
right, so that it lies inside the "if" of its section, with two exceptions:
  - the lines of a text (string literal) that spans several lines stay where
    they are, because moving them would change the text; docstrings, which no
    stage reads, are moved with the code;
  - the line "from __future__ import annotations", which must open a file,
    is marked in the section and stands once at the top of the assembled
    file.
The tool also reads from the script its version and the names of its
command-line options, and writes them, with the SHA-256 of the script, to
the inventory of the assembled file.

What the tool checks before it reports success
----------------------------------------------
  1. each script compiles, ends with a line end, has no carriage return,
     holds the "from __future__" line exactly once and never reads a
     docstring (__doc__);
  2. the statements of each section are those of the script (syntax trees
     compared; docstrings, which the stages do not read, compared without
     regard to white space);
  3. the assembled file compiles;
  4. the assembled file itself gives each script back byte for byte
     (its own function recover_stage_source), with the SHA-256 recorded;
  5. each script is the release for which the pipeline part was written.
     PART 0 lists the files that each stage writes, and carries notes on
     the method of stage 3; its KNOWN_STAGE_RELEASES names the releases
     for which these were written. With another release of a script,
     check them against it, enter the release there, and build again.
If a check fails, nothing is written.

Exit status: 0 written and checked; 2 refused.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import os
import sys
import tempfile
import textwrap
from pathlib import Path

__version__ = "1.1.0"

# The stages, in order. "script" is the name under which the stage is known
# to the pipeline, whatever the file passed to this tool is called.
STAGE_SPECS = (
    {"key": "reconstruct", "number": 1, "script": "reconstruct_peaks.py",
     "version_names": ("__version__",)},
    {"key": "screen", "number": 2,
     "script": "statistical_screening_prior_to_ffa.py",
     "version_names": ("__version__",)},
    {"key": "fit", "number": 3, "script": "ema_ffa.py",
     "version_names": ("SCRIPT_VERSION", "__version__")},
)
INVENTORY_BEGIN = "    # >>>>> STAGE INVENTORY BEGIN >>>>>"
INVENTORY_END = "    # <<<<< STAGE INVENTORY END <<<<<"
STAGE_VARIABLE = "FLOOD_FREQUENCY_PIPELINE_STAGE"


class BuildError(Exception):
    """A fault that stops the build; nothing is written."""


def load_pipeline_module(path: Path):
    """Import a flood_frequency_pipeline.py (its PART 0) as a module."""
    os.environ.pop(STAGE_VARIABLE, None)
    spec = importlib.util.spec_from_file_location(
        "flood_frequency_pipeline_part0", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in ("SECTION_BEGIN", "SECTION_END", "SECTION_GUARD", "INDENT",
                 "FUTURE_LINE", "FUTURE_MOVED", "rows_inside_strings",
                 "docstring_starts", "recover_stage_source", "section_lines",
                 "verify_stage_code"):
        if not hasattr(module, name):
            raise BuildError(f"{path.name} is not a flood_frequency_pipeline.py "
                             f"(it has no '{name}').")
    return module


def read_stage(path: Path, spec: dict, pipe) -> dict:
    """Read a stage script and what the inventory records about it."""
    raw = path.read_bytes()
    try:
        source = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BuildError(f"{path.name} is not UTF-8 text: {exc}") from None
    if "\r" in source:
        raise BuildError(f"{path.name} holds carriage returns (Windows line "
                         "ends); save it with Unix line ends (LF).")
    if not source.endswith("\n"):
        raise BuildError(f"{path.name} does not end with a line end.")
    if source.startswith("\ufeff"):
        raise BuildError(f"{path.name} begins with a byte-order mark.")
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        raise BuildError(f"{path.name} does not compile: {exc}") from None
    lines = source.split("\n")
    if lines.count(pipe.FUTURE_LINE) != 1:
        raise BuildError(f"{path.name} must hold the line "
                         f"'{pipe.FUTURE_LINE}' exactly once.")
    futures = [n for n in tree.body if isinstance(n, ast.ImportFrom)
               and n.module == "__future__"]
    if (len(futures) != 1 or [a.name for a in futures[0].names]
            != ["annotations"]
            or lines[futures[0].lineno - 1] != pipe.FUTURE_LINE):
        raise BuildError(f"{path.name}: the only '__future__' import "
                         f"supported is '{pipe.FUTURE_LINE}'.")
    for forbidden in ("_PIPELINE_STAGE", "STAGE SECTION BEGIN:",
                      "STAGE SECTION END:", pipe.FUTURE_MOVED):
        if forbidden in source:
            raise BuildError(f"{path.name} holds the text '{forbidden}', "
                             "which the assembled file reserves.")
    if "__doc__" in source:
        # Docstrings are moved to the right with the code, which changes
        # their white space; that is only safe while no stage reads them.
        raise BuildError(f"{path.name} reads a docstring (__doc__); the "
                         "assembled file moves docstrings with the code and "
                         "cannot hold this script unchanged.")

    version = None
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in spec["version_names"]
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)):
            version = node.value.value
            break
    if version is None:
        raise BuildError(
            f"{path.name}: no version found (a top-level assignment of a "
            f"text to {' or '.join(spec['version_names'])}).")

    options = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "add_argument"):
            for arg in node.args:
                if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        and arg.value.startswith("--")
                        and arg.value not in options):
                    options.append(arg.value)
    if not options:
        raise BuildError(f"{path.name}: no command-line option found.")

    return {"key": spec["key"], "number": spec["number"],
            "script": spec["script"], "version": version, "source": source,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "source_lines": len(lines) - 1, "options": tuple(options),
            "tree": tree, "path": path}


def embed(source: str, pipe) -> list:
    """The lines of a stage script as they stand in its section."""
    in_string = pipe.rows_inside_strings(source)
    docstrings = pipe.docstring_starts(source, inside_guard=False)
    lines = source.split("\n")[:-1]
    out = []
    for row, line in enumerate(lines, start=1):
        if line == pipe.FUTURE_LINE:
            out.append(pipe.INDENT + pipe.FUTURE_MOVED)
        elif not line.strip():
            out.append(line)
        elif row in in_string and in_string[row] not in docstrings:
            out.append(line)
        else:
            out.append(pipe.INDENT + line)
    return out


def _clean_docstrings(body: list) -> None:
    """Replace every docstring below 'body' by its words alone (white space
    collapsed), so that two trees that differ only in the indentation of
    docstrings compare equal."""
    bodies = [body]
    for top in body:
        for node in ast.walk(top):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)):
                bodies.append(node.body)
    for statements in bodies:
        first = statements[0] if statements else None
        if (isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            first.value.value = " ".join(first.value.value.split())


def same_statements(stage: dict, embedded: list) -> bool:
    """True when the section holds the statements of the script: the syntax
    trees are equal once the '__future__' line is set aside and docstrings
    are compared without regard to white space."""
    original = [n for n in ast.parse(stage["source"]).body
                if not (isinstance(n, ast.ImportFrom)
                        and n.module == "__future__")]
    wrapped = ast.parse("if True:\n" + "\n".join(embedded) + "\n")
    if len(wrapped.body) != 1 or not isinstance(wrapped.body[0], ast.If):
        return False
    section = wrapped.body[0].body
    _clean_docstrings(original)
    _clean_docstrings(section)
    a = ast.dump(ast.Module(body=original, type_ignores=[]))
    b = ast.dump(ast.Module(body=section, type_ignores=[]))
    return a == b


def inventory_block(stages: list, first_lines: dict) -> list:
    """The lines of the stage inventory of PART 0."""
    out = [INVENTORY_BEGIN, "    STAGES = ("]
    for st in stages:
        wrapped = textwrap.wrap(
            ", ".join(f'"{o}"' for o in st["options"]) + ",", width=66,
            break_long_words=False, break_on_hyphens=False)
        out += [
            f'        {{"key": "{st["key"]}", "number": {st["number"]},',
            f'         "script": "{st["script"]}",',
            f'         "version": "{st["version"]}",',
            '         "source_sha256":',
            f'             "{st["source_sha256"]}",',
            f'         "source_lines": {st["source_lines"]}, '
            f'"first_line": {first_lines.get(st["key"], 0)},',
            '         "options": (',
        ]
        out += [f"             {piece}" for piece in wrapped]
        out += ["         )},"]
    out += ["    )", INVENTORY_END]
    return out


def section_block(st: dict, embedded: list, first_line: int, pipe) -> list:
    """The lines of the section of a stage, markers included."""
    rule = "# " + "=" * 77
    sha = st["source_sha256"]
    return [
        pipe.SECTION_BEGIN.format(key=st["key"]),
        rule,
        f"# STAGE {st['number']} OF 3 -- {st['script']} {st['version']}",
        "#",
        f"# The script as it stands in its own file ({st['source_lines']:,} "
        "lines, SHA-256",
        f"# {sha}),",
        "# every line moved four columns to the right. Do not edit this "
        "section:",
        "# change the script and assemble this file again (\"Rebuilding\" in "
        "the header).",
        f"# Line L of this file is line L - {first_line - 1} of "
        f"{st['script']}.",
        rule,
        pipe.SECTION_GUARD.format(key=st["key"]),
    ] + embedded + [pipe.SECTION_END.format(key=st["key"])]


def assemble(template_text: str, stages: list, embedded: dict,
             first_lines: dict, pipe) -> str:
    """The assembled file: the template with its inventory and its three
    sections replaced."""
    lines = template_text.split("\n")

    def replace(begin_line: str, end_line: str, new: list) -> None:
        try:
            i0 = lines.index(begin_line)
            i1 = lines.index(end_line, i0)
        except ValueError:
            raise BuildError(f"the template has no block '{begin_line.strip()}'"
                             ) from None
        lines[i0:i1 + 1] = new

    replace(INVENTORY_BEGIN, INVENTORY_END, inventory_block(stages, first_lines))
    for st in stages:
        replace(pipe.SECTION_BEGIN.format(key=st["key"]),
                pipe.SECTION_END.format(key=st["key"]),
                section_block(st, embedded[st["key"]],
                              first_lines.get(st["key"], 1), pipe))
    return "\n".join(lines)


def build(template: Path, sources: dict, output: Path) -> dict:
    """Assemble, check and write. Returns a summary for the report."""
    template_text = template.read_text(encoding="utf-8")
    if "\r" in template_text:
        raise BuildError(f"{template.name} holds carriage returns; save it "
                         "with Unix line ends (LF).")
    pipe = load_pipeline_module(template)
    stages = [read_stage(sources[spec["key"]], spec, pipe)
              for spec in STAGE_SPECS]
    embedded = {st["key"]: embed(st["source"], pipe) for st in stages}
    for st in stages:
        if not same_statements(st, embedded[st["key"]]):
            raise BuildError(f"{st['path'].name}: the section would not hold "
                             "the statements of the script (syntax trees "
                             "differ).")

    # Two passes: the first to learn on which line each section begins, the
    # second to write those lines into the inventory and the section heads
    # (a number never changes the count of lines).
    draft = assemble(template_text, stages, embedded, {}, pipe)
    first_lines = {st["key"]: pipe.section_lines(draft, st["key"])[1]
                   for st in stages}
    text = assemble(template_text, stages, embedded, first_lines, pipe)
    for st in stages:
        if pipe.section_lines(text, st["key"])[1] != first_lines[st["key"]]:
            raise BuildError("internal error: the sections moved between the "
                             "two passes.")
    try:
        compile(text, str(output), "exec")
    except SyntaxError as exc:
        raise BuildError(f"the assembled file does not compile: {exc}") from None

    # The assembled file must give the scripts back, by its own code.
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "flood_frequency_pipeline_candidate.py"
        candidate.write_text(text, encoding="utf-8", newline="\n")
        built = load_pipeline_module(candidate)
        built_text = built.own_text()
        for st in stages:
            back = built.recover_stage_source(built_text, st["key"])
            if back != st["source"]:
                raise BuildError(f"{st['path'].name}: the assembled file does "
                                 "not give the script back byte for byte.")
        results = built.verify_stage_code(built_text)
        if not all(r["ok"] for r in results) or len(results) != len(stages):
            raise BuildError("the assembled file does not pass its own check "
                             "of the stage code.")
        # The pipeline part lists the files that each stage writes and
        # carries notes on the method of stage 3. Both were written for
        # given releases of the scripts; another release must be checked
        # against them first.
        known = getattr(built, "KNOWN_STAGE_RELEASES", None)
        if known is not None:
            for st in stages:
                if known.get(st["key"]) != st["version"]:
                    raise BuildError(
                        f"{st['path'].name} is release {st['version']} of "
                        f"{st['script']}, but the pipeline part of "
                        f"{template.name} was written for release "
                        f"{known.get(st['key'])}: it lists the files that "
                        "the stage writes (stage_outputs) and notes on the "
                        "method of stage 3 (METHOD_LIMITS). Check them "
                        "against the new release, enter its number in "
                        "KNOWN_STAGE_RELEASES, and build again.")
        inventory = [dict(entry) for entry in built.STAGES]
        version = built.PIPELINE_VERSION

    output.parent.mkdir(parents=True, exist_ok=True)
    partial = output.with_name(output.name + ".partial")
    partial.write_text(text, encoding="utf-8", newline="\n")
    os.replace(partial, output)
    return {"stages": stages, "inventory": inventory, "version": version,
            "lines": text.count("\n"),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="build_flood_frequency_pipeline.py",
        description="Assemble flood_frequency_pipeline.py from the three "
                    "stage scripts and check that it holds them unchanged.")
    parser.add_argument("--template", required=True, type=Path,
                        help="an existing flood_frequency_pipeline.py; its "
                             "PART 0 is kept, its stage sections replaced")
    parser.add_argument("--reconstruct", required=True, type=Path,
                        help="stage 1: reconstruct_peaks.py")
    parser.add_argument("--screen", required=True, type=Path,
                        help="stage 2: statistical_screening_prior_to_ffa.py")
    parser.add_argument("--fit", required=True, type=Path,
                        help="stage 3: ema_ffa.py")
    parser.add_argument("--output", required=True, type=Path,
                        help="file to write (may be the template)")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    ns = parser.parse_args(argv)
    sources = {"reconstruct": ns.reconstruct, "screen": ns.screen,
               "fit": ns.fit}
    try:
        for path in [ns.template] + list(sources.values()):
            if not path.is_file():
                raise BuildError(f"file not found: {path}")
        summary = build(ns.template, sources, ns.output)
    except BuildError as exc:
        print(f"ERROR: {exc}\nNothing was written.", file=sys.stderr)
        return 2
    print(f"Wrote {ns.output}  (flood_frequency_pipeline.py "
          f"{summary['version']}; {summary['lines']:,} lines; SHA-256 "
          f"{summary['sha256']})")
    for st, entry in zip(summary["stages"], summary["inventory"]):
        print(f"  stage {st['number']}  {st['script']} {st['version']}: "
              f"{st['source_lines']:,} lines from line {entry['first_line']}; "
              f"{len(st['options'])} options; SHA-256 {st['source_sha256']}")
    print("Checked: the statements of each section are those of its script; "
          "the assembled\nfile compiles and gives each script back byte for "
          "byte.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
