#!/usr/bin/env python3
"""Replay the frozen UCSD register with unchanged S20 archive issuance.

The public JSON ledger contains derived values and retained row indices, never
measurement coordinate arrays. Original and retained pairs remain in the optional
local/private archives. All registered cases, including failures, are retained.
"""
from __future__ import annotations
import argparse
import csv
from datetime import datetime, timezone
from fractions import Fraction
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import time
import numpy as np
from register_ucsd import canonical, load_source, sha, write_csv


def load_study(package, source_dir, tool_dir):
    protocol = json.loads((package/"PROTOCOL.json").read_text())
    for name, digest in protocol["register_sha256"].items():
        if sha((package/name).read_bytes()) != digest:
            raise ValueError(f"Frozen register mismatch: {name}")
    for name, digest in protocol["method"]["tool_sha256"].items():
        if sha((tool_dir/name).read_bytes()) != digest:
            raise ValueError(f"Unchanged S20 code mismatch: {name}")
    with (package/"WINDOW_REGISTER.csv").open(newline="") as stream:
        members = list(csv.DictReader(stream))
    if len(members) != protocol["selection"]["paired_ramp_windows"]:
        raise ValueError("Window denominator mismatch")
    sources = {}
    for m in members:
        if m["file"] not in sources:
            raw, columns, data = load_source(source_dir/m["file"])
            if sha(raw) != m["source_sha256"]:
                raise ValueError(f"Source file identity mismatch: {m['file']}")
            sources[m["file"]] = (columns, data)
    sys.path.insert(0, str(tool_dir.resolve()))
    import archive69
    return protocol, members, sources, archive69


def member_array(member, sources):
    columns, data = sources[member["file"]]
    begin, end = int(member["row_begin_0"]), int(member["row_end_0"])
    a = np.asarray(data[begin:end+1, [columns.index(member["x_column"]),
                                   columns.index(member["f_column"])]],
                   dtype="<f8", order="C")
    if len(a) != int(member["n"]) or sha(a.tobytes()) != member["reference_sha256"]:
        raise ValueError(f"Registered window identity mismatch: {member['record_id']}")
    return a


def context(member):
    return dict(record_id=member["record_id"], x_unit="inch", f_unit="kip",
        comparison_basis="UCSD native-index paired-ramp closed polygon; not physical cycle dissipation",
        force_zero="as supplied; no zero adjustment",
        orientation="original provider row order; numerical last-to-first closing edge")


def fpair(value):
    value = Fraction(value)
    return [str(value.numerator), str(value.denominator)]


def diagnostics(a, prep):
    X, F, xr, fr, cumulative, denominator, mandatory = prep
    work = Fraction(cumulative[-1], denominator)
    closing = Fraction((X[0]-X[-2])*(F[0]+F[-2]), denominator)
    dx = Fraction.from_float(float(a[-1,0]))-Fraction.from_float(float(a[0,0]))
    df = Fraction.from_float(float(a[-1,1]))-Fraction.from_float(float(a[0,1]))
    return dict(unit="kip inch", exact_original_closed_work=fpair(work),
        exact_open_path_work=fpair(work-closing), exact_closing_edge_work=fpair(closing),
        closing_abs_over_abs_closed_work=fpair(abs(closing/work)),
        endpoint_displacement_gap=fpair(dx), endpoint_force_gap=fpair(df),
        endpoint_displacement_gap_over_range=fpair(Fraction(abs(X[-2]-X[0]),xr)),
        endpoint_force_gap_over_range=fpair(Fraction(abs(F[-2]-F[0]),fr)),
        exactly_returns_in_both_coordinates=bool(X[-2]==X[0] and F[-2]==F[0]))


def fraction(value):
    return Fraction(int(value[0]), int(value[1]))


def summary_rows(rows):
    def one(group):
        ok = [r for r in group if r["status"] == "EXACT_CONTRACT_RECOMPUTED"]
        total = sum(r["stats"]["archive_bytes"]+r["stats"]["receipt_bytes"] for r in ok)
        full = sum(r["full_archive_bytes"]+r["full_receipt_bytes"] for r in ok)
        return dict(windows=len(group), issued=len(ok), failed=len(group)-len(ok),
            reduced=sum(r["stats"]["k"]<r["stats"]["n"] for r in ok),
            full_retention=sum(r["stats"]["k"]==r["stats"]["n"] for r in ok),
            input_pairs=sum(r["stats"]["n"] for r in ok),
            retained_pairs=sum(r["stats"]["k"] for r in ok),
            archive_plus_receipt_bytes=total, full_archive_plus_receipt_bytes=full,
            byte_saving_fraction=None if not full else 1-total/full,
            proposal_counts={p:sum(r["stats"]["proposal"]==p for r in ok)
                             for p in sorted({r["stats"]["proposal"] for r in ok})},
            fallback_counts={p:sum(r["stats"]["fallback"]==p for r in ok)
                             for p in sorted({r["stats"]["fallback"] for r in ok})})
    ok = [r for r in rows if r["status"] == "EXACT_CONTRACT_RECOMPUTED"]
    return dict(total=one(rows), by_type={k:one([r for r in rows if r["specimen_type"]==k])
               for k in ("BB","CNS","GP")},
        closure_diagnostics=dict(exactly_closed_windows=sum(r["diagnostics"]["exactly_returns_in_both_coordinates"] for r in ok),
            maximum_absolute_displacement_gap_inches=max((abs(float(fraction(r["diagnostics"]["endpoint_displacement_gap"]))) for r in ok), default=None),
            maximum_absolute_force_gap_kips=max((abs(float(fraction(r["diagnostics"]["endpoint_force_gap"]))) for r in ok), default=None),
            median_closing_abs_over_abs_closed_work=float(np.median([float(fraction(r["diagnostics"]["closing_abs_over_abs_closed_work"])) for r in ok])) if ok else None,
            maximum_closing_abs_over_abs_closed_work=max((float(fraction(r["diagnostics"]["closing_abs_over_abs_closed_work"])) for r in ok), default=None)),
        maximum_admitted_errors=dict(
            coordinate_x_over_range=max((float(fraction(r["header"]["metrics"]["x"])) for r in ok), default=None),
            coordinate_force_over_range=max((float(fraction(r["header"]["metrics"]["f"])) for r in ok), default=None),
            conservative_prefix_over_abs_work=max((float(fraction(r["header"]["metrics"]["prefix"])) for r in ok), default=None),
            actual_prefix_over_abs_work=max((float(fraction(r["header"]["metrics"]["actual_prefix"])) for r in ok), default=None),
            terminal_work_over_abs_work=max((r["terminal_relative_error"] for r in ok), default=None)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--tool-dir", type=Path, required=True)
    parser.add_argument("--package", type=Path, default=Path(__file__).parent)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--private-archives", type=Path)
    args = parser.parse_args()
    protocol, members, sources, tool = load_study(args.package, args.source_dir, args.tool_dir)
    args.output.mkdir(parents=True, exist_ok=True)
    if args.private_archives:
        args.private_archives.mkdir(parents=True, exist_ok=True)
    environment = dict(started_utc=datetime.now(timezone.utc).isoformat(),
        python=sys.version, platform=platform.platform(),
        packages={n:importlib.metadata.version(n) for n in ("numpy","numba","llvmlite")},
        protocol_sha256=sha((args.package/"PROTOCOL.json").read_bytes()),
        runner_sha256=sha(Path(__file__).read_bytes()),
        verifier="Unchanged S20 integer/rational admission, then a separate call to verify",
        reproducibility_scope="Exact rerun/re-verification against hash-pinned provider numerical records; physical truth and uncertainty not certified")
    (args.output/"ENVIRONMENT.json").write_bytes(canonical(environment)+b"\n")
    rows = []
    with (args.output/"RESULTS.jsonl").open("xb") as ledger:
        for i, m in enumerate(members, 1):
            started = time.perf_counter()
            row = dict(record_id=m["record_id"], file=m["file"], specimen_type=m["specimen_type"],
                source_sha256=m["source_sha256"], reference_sha256=m["reference_sha256"],
                registered_n=int(m["n"]))
            try:
                a = member_array(m, sources)
                prep = tool.prepare(a)
                row["diagnostics"] = diagnostics(a, prep)
                blob, issued_receipt, stats = tool.issue(a, "extended", "reference", m["source_sha256"], context(m))
                header, indices, verified_receipt = tool.verify(a, blob, "extended", "reference", m["source_sha256"], context(m))
                if issued_receipt != verified_receipt:
                    raise AssertionError("Independent verification receipt differs")
                full_blob = tool.pack(a, np.arange(len(a)), prep, "extended", "reference", m["source_sha256"], context(m))
                full_header, _, _ = tool.unpack(full_blob)
                full_receipt = tool.receipt(full_blob, full_header)
                full_receipt_bytes = len(canonical(full_receipt))+1
                if len(blob)+stats["receipt_bytes"] > len(full_blob)+full_receipt_bytes:
                    raise AssertionError("Same-envelope size fallback failed with receipts")
                exact_metrics = tool.exact(prep, indices, "extended")
                row.update(status="EXACT_CONTRACT_RECOMPUTED", header=header,
                    retained_indices=indices.tolist(), receipt=verified_receipt, stats=stats,
                    archive_sha256=sha(blob), full_archive_sha256=sha(full_blob),
                    full_archive_bytes=len(full_blob), full_receipt_bytes=full_receipt_bytes,
                    terminal_relative_error=float(Fraction(abs(exact_metrics["W"]-exact_metrics["Wr"]),abs(exact_metrics["W"]))),
                    exact_terminal_relative_error=fpair(Fraction(abs(exact_metrics["W"]-exact_metrics["Wr"]),abs(exact_metrics["W"]))))
                if args.private_archives:
                    with (args.private_archives/(m["record_id"]+".fla.gz")).open("xb") as stream:
                        stream.write(blob)
                    with (args.private_archives/(m["record_id"]+".receipt.json")).open("xb") as stream:
                        stream.write(canonical(verified_receipt)+b"\n")
            except Exception as exc:
                row.update(status="NOT_ISSUED", exception_type=type(exc).__name__, reason=str(exc))
            row["elapsed_seconds"] = time.perf_counter()-started
            ledger.write(canonical(row)+b"\n")
            ledger.flush()
            rows.append(row)
            if i % 5 == 0 or i == len(members) or row["status"] != "EXACT_CONTRACT_RECOMPUTED":
                print(json.dumps(dict(completed=i,total=len(members),record_id=m["record_id"],
                    status=row["status"],n=row["registered_n"],k=row.get("stats",{}).get("k"),
                    fallback=row.get("stats",{}).get("fallback"))), flush=True)
    summary = summary_rows(rows)
    summary.update(protocol_sha256=environment["protocol_sha256"],
        result_ledger_sha256=sha((args.output/"RESULTS.jsonl").read_bytes()),
        completed_utc=datetime.now(timezone.utc).isoformat(),
        scientific_scope="178 dependent paired-ramp stored polygons from 18 specimens; no calibrated physical dissipation or new laboratory experiment")
    (args.output/"SUMMARY.json").write_bytes(canonical(summary)+b"\n")
    compact = []
    for r in rows:
        compact.append(dict(record_id=r["record_id"], specimen_type=r["specimen_type"],
            status=r["status"], n=r["registered_n"], k=r.get("stats",{}).get("k",""),
            archive_plus_receipt_bytes=(r["stats"]["archive_bytes"]+r["stats"]["receipt_bytes"]) if "stats" in r else "",
            full_archive_plus_receipt_bytes=(r["full_archive_bytes"]+r["full_receipt_bytes"]) if "stats" in r else "",
            proposal=r.get("stats",{}).get("proposal",""), fallback=r.get("stats",{}).get("fallback",""),
            terminal_relative_error=r.get("terminal_relative_error",""),
            reason=r.get("reason","")))
    write_csv(args.output/"RESULTS.csv", compact)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
