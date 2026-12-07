#!/usr/bin/env python3
"""Create a metadata-only member register before any archive outcomes are computed.

No work, curvature, error, compression, or certificate quantity is evaluated here.
The source ZIP and unchanged S20 code are bound by SHA-256 in PROTOCOL.json.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def load_source(path):
    raw = path.read_bytes()
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream)
        columns = next(reader)
        data = np.asarray([[float(x) for x in row] for row in reader], dtype="<f8")
    if data.ndim != 2 or data.shape[1] != len(columns) or not np.isfinite(data).all():
        raise ValueError(f"Invalid numeric source: {path}")
    return raw, columns, data


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--source-zip", type=Path, required=True)
    parser.add_argument("--tool-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--freeze-time-utc", required=True)
    args = parser.parse_args()
    expected_zip = "087fb4647344d07833f542475c71cb0c4d64b1f62b59cb44435cc1ad5cc99d46"
    if sha(args.source_zip.read_bytes()) != expected_zip:
        raise ValueError("Source archive SHA-256 mismatch")
    expected_tools = {
        "archive69.py": "3048f696c58d93f53fd7f82ee9b460e98e08599874ce26bda06f20aa45761112",
        "solver.py": "3eed9ce68198ed6e44749ed259a7ee6072f737956ff7bb80320e9ecb87c5c84a",
    }
    for name, digest in expected_tools.items():
        if sha((args.tool_dir / name).read_bytes()) != digest:
            raise ValueError(f"Unchanged tool SHA-256 mismatch: {name}")
    members, specimens, exclusions = [], [], []
    for path in sorted((args.source_dir / "experimental/data").glob("*/*/*.csv")):
        rel = path.relative_to(args.source_dir).as_posix()
        raw, columns, data = load_source(path)
        kind, size, name = path.parts[-3:]
        source_sha = sha(raw)
        r = data[:, columns.index("r")]
        if not np.equal(r, np.floor(r)).all() or np.min(r) < 0:
            raise ValueError(f"Invalid provider ramp labels: {rel}")
        starts = np.r_[0, np.flatnonzero(np.diff(r) != 0) + 1]
        labels = r[starts].astype(int)
        if not np.array_equal(labels, np.arange(labels[-1] + 1)):
            raise ValueError(f"Nonconsecutive provider ramp blocks: {rel}")
        if kind not in ("BB", "CNS", "GP"):
            exclusions.append(dict(file=rel, source_sha256=source_sha, scope="whole-file",
                row_begin_0=0, row_end_0=len(data)-1, rows=len(data),
                reason="stress-strain target; no force-displacement conversion"))
            continue
        if len(starts) == 1:
            exclusions.append(dict(file=rel, source_sha256=source_sha, scope="whole-file",
                row_begin_0=0, row_end_0=len(data)-1, rows=len(data),
                reason="single ramp r=0; no paired-ramp window"))
            continue
        xcol = "disp(inch)" if kind == "BB" else "disp(in)"
        fcol = "force(kips)" if kind == "BB" else "force(kip)"
        pairs = np.asarray(data[:, [columns.index(xcol), columns.index(fcol)]],
                           dtype="<f8", order="C")
        before = len(members)
        end = None
        for first in range(1, int(labels[-1])-1, 2):
            begin, end = int(starts[first]), int(starts[first+2])
            a = np.asarray(pairs[begin:end+1], dtype="<f8", order="C")
            record_id = f"UCSD-{kind}-{size}-{path.stem}-r{first:03d}-{first+1:03d}"
            members.append(dict(record_id=record_id, file=rel, specimen_type=kind,
                size=size, specimen_id=path.stem, source_sha256=source_sha,
                ramp_first=first, ramp_second=first+1, boundary_ramp=first+2,
                row_begin_0=begin, row_end_0=end, csv_line_begin_1=begin+2,
                csv_line_end_1=end+2, n=len(a), x_column=xcol, f_column=fcol,
                x_unit="inch", f_unit="kip", reference_sha256=sha(a.tobytes())))
        if end is None:
            raise ValueError(f"No complete metadata-defined paired-ramp traversal: {rel}")
        specimens.append(dict(file=rel, specimen_type=kind, size=size,
            specimen_id=path.stem, source_sha256=source_sha, native_rows=len(data),
            columns="|".join(columns), last_ramp=int(labels[-1]),
            windows=len(members)-before, time_column="t(s)" if "t(s)" in columns else "absent",
            selected_unique_rows=end-int(starts[1])+1))
        exclusions.append(dict(file=rel, source_sha256=source_sha, scope="startup-rows",
            row_begin_0=0, row_end_0=int(starts[1])-1, rows=int(starts[1]),
            reason="initial ramp r=0 precedes the fixed paired-ramp register"))
        if end+1 < len(data):
            exclusions.append(dict(file=rel, source_sha256=source_sha, scope="terminal-rows",
                row_begin_0=end+1, row_end_0=len(data)-1, rows=len(data)-end-1,
                reason="no following ramp boundary for a complete registered pair; boundary row retained"))
    assert len(specimens) == 18, len(specimens)
    assert len(members) == 178, len(members)
    assert sum(s["specimen_type"] == "BB" for s in specimens) == 4
    assert sum(s["specimen_type"] == "CNS" for s in specimens) == 10
    assert sum(s["specimen_type"] == "GP" for s in specimens) == 4
    assert sum(e["scope"] == "whole-file" for e in exclusions) == 37
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "WINDOW_REGISTER.csv", members)
    write_csv(args.output / "SPECIMEN_REGISTER.csv", specimens)
    write_csv(args.output / "EXCLUSIONS.csv", exclusions)
    protocol = dict(
        status="FROZEN_BEFORE_FIRST_SCIENTIFIC_OUTCOME_COMPUTATION",
        freeze_time_utc=args.freeze_time_utc,
        study="UCSD public external recorded-work archival validation",
        source=dict(doi="10.5281/zenodo.22087404", record_url="https://zenodo.org/records/22087404",
            download_url="https://zenodo.org/api/records/22087404/files/archive.zip/content",
            title="Cyclic Behavior and Constitutive Modeling of Cold-Formed Structural Steel Used in Hollow Structural Sections - Experimental Dataset",
            creators=["Morrison, Machel", "Wilson, Lucas"], year=2026, licence="CC BY 4.0",
            licence_url="https://creativecommons.org/licenses/by/4.0/",
            archive_bytes=args.source_zip.stat().st_size, archive_sha256=expected_zip,
            archive_md5="0208d14ad7266a0826ddda590a44352d"),
        selection=dict(included_specimens=18, paired_ramp_windows=178,
            included_types={"BB":4, "CNS":10, "GP":4}, excluded_stress_strain_files=32,
            excluded_single_ramp_force_displacement_files=5,
            rule="Drop startup r=0. Pair ramps (1,2),(3,4),... only if first row of next ramp exists. Include both boundary rows. Preserve source order and all rows in each window.",
            phase="native index; physical time is not inferred",
            unit_policy="Use source inches and kips unchanged; no conversion, smoothing, centering, resampling or force-zero adjustment.",
            closure="A numerical straight closing edge joins last recorded pair to first. Variable-amplitude windows are not claimed to be completed physical cycles.",
            endpoint_rule="No rejection by endpoint gap or closure contribution. Both are reported after the freeze.",
            dependence="Adjacent windows share one boundary row and windows within a specimen are dependent; 178 windows are not 178 independent experiments.",
            selected_rows_with_boundary_repetition=sum(m["n"] for m in members),
            selected_unique_rows=sum(s["selected_unique_rows"] for s in specimens)),
        method=dict(tool="Unchanged S20 archive69.py and solver.py", tool_sha256=expected_tools,
            original_repository="https://github.com/shaikhamalkawi-ux/friction-loop-work-phase-audit",
            original_path="ep11-demo/archive-tool", profile="extended", policy="reference",
            work_and_conservative_prefix_budget="1/100 of absolute original closed-polygon work",
            coordinate_error_budget="1/20 of each original coordinate range in native-index interpolation",
            extrema="Retain original earliest coordinate minima/maxima and index zero exactly",
            fallback="Exact admission and size test; otherwise retain the full input using the same envelope",
            proposal="Original dense-extended rule for n<=3000; original bounded-edge extended proposal for longer records",
            resource_limit="3 <= n <= 40000; unsupported and failed cases remain in outcome ledger",
            byte_accounting="Canonical gzip6 archive plus unsigned receipt, both reduced and full; no ancillary ZIP/CSV transport or common software cost",
            physical_radius="Not required or estimated; no sparse recovery/calibration inference"),
        outcome_policy="Report every registered window including full fallbacks, degenerate targets, unsupported inputs, and errors. No outcome-based fixes or selections without a recorded amendment.",
        interpretation="External numerical validation of archived mechanical force-displacement records. No new laboratory experiment, physical dissipation measurement, independent curvature calibration, or friction-rig validation is claimed.",
        register_sha256={name:sha((args.output/name).read_bytes()) for name in
            ("WINDOW_REGISTER.csv", "SPECIMEN_REGISTER.csv", "EXCLUSIONS.csv")},
        registration_script_sha256=sha(Path(__file__).read_bytes()),
        coordination="Root and a separate AI methodology reviewer accepted the metadata rule before any archive outcomes. This is a project protocol freeze, not an external preregistration or independent human review.")
    with (args.output/"PROTOCOL.json").open("xb") as stream:
        stream.write(canonical(protocol)+b"\n")
    print(json.dumps({"protocol_sha256":sha((args.output/"PROTOCOL.json").read_bytes()),
        "specimens":len(specimens), "windows":len(members),
        "min_n":min(m["n"] for m in members), "max_n":max(m["n"] for m in members),
        "selected_rows_with_boundary_repetition":sum(m["n"] for m in members),
        "selected_unique_rows":sum(s["selected_unique_rows"] for s in specimens),
        "window_counts_by_type":{k:sum(m["specimen_type"]==k for m in members) for k in ("BB","CNS","GP")}}, indent=2))


if __name__ == "__main__":
    main()
