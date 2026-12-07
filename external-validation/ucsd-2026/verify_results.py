#!/usr/bin/env python3
"""Verify the complete public ledger, optionally against original provider data.

Metadata-only mode checks completeness, exact rational inequalities and totals;
it cannot authenticate measurements. Source mode reconstructs every issued
archive from original rows and the recorded retained indices, verifies exact
admission, and reproduces both actual and full-envelope byte counts. It does not
rerun the floating-point proposal search; run_ucsd_validation.py does that.
"""
from __future__ import annotations
import argparse
import csv
from fractions import Fraction
import json
from pathlib import Path
import numpy as np
from register_ucsd import canonical, sha
from run_ucsd_validation import (context, diagnostics, fraction, load_study,
                                 member_array, summary_rows)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=Path(__file__).parent)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--source-dir", type=Path)
    parser.add_argument("--tool-dir", type=Path)
    parser.add_argument("--write-report", type=Path)
    args = parser.parse_args()
    root = args.results or args.package/"results"
    protocol = json.loads((args.package/"PROTOCOL.json").read_text())
    summary = json.loads((root/"SUMMARY.json").read_text())
    need(sha((args.package/"PROTOCOL.json").read_bytes()) == summary["protocol_sha256"], "Protocol identity")
    for name, digest in protocol["register_sha256"].items():
        need(sha((args.package/name).read_bytes()) == digest, f"Register identity: {name}")
    need(sha((root/"RESULTS.jsonl").read_bytes()) == summary["result_ledger_sha256"], "Ledger identity")
    with (args.package/"WINDOW_REGISTER.csv").open(newline="") as stream:
        members = list(csv.DictReader(stream))
    rows = [json.loads(line) for line in (root/"RESULTS.jsonl").read_text().splitlines()]
    need(len(rows)==len(members)==178, "Complete window denominator")
    need([r["record_id"] for r in rows]==[m["record_id"] for m in members], "Ordered member identity")
    need(len({r["record_id"] for r in rows})==len(rows), "Duplicate window")
    for row, member in zip(rows,members):
        need(row["registered_n"]==int(member["n"]), "Original size identity")
        for key in ("source_sha256","reference_sha256"):
            need(row[key]==member[key], key)
        if row["status"] != "EXACT_CONTRACT_RECOMPUTED":
            need("reason" in row and "exception_type" in row, "Undocumented failed case")
            continue
        header, stats, indices = row["header"], row["stats"], row["retained_indices"]
        metric = header["metrics"]
        n, k = header["n"], header["k"]
        need(n==row["registered_n"] and k==len(indices)==stats["k"], "Retained size")
        need(indices[0]==0 and all(i<j for i,j in zip(indices,indices[1:])) and indices[-1]<n, "Ordered original indices")
        need(header["profile"]=="extended" and header["policy"]=="reference", "Frozen method")
        need(header["eps"]=="1/100" and header["tau"]=="1/20", "Frozen tolerances")
        W = int(metric.get("reference_work",metric["w"]))
        need(W!=0 and 100*int(metric["b"])<=abs(W), "Exact terminal bound")
        need(metric["extrema"] is True, "Extrema metadata")
        need(fraction(metric["x"])<=Fraction(1,20) and fraction(metric["f"])<=Fraction(1,20), "Exact shape inequalities")
        need(fraction(metric["actual_prefix"])<=fraction(metric["prefix"])<=Fraction(1,100), "Exact prefix inequalities")
        need(fraction(row["exact_terminal_relative_error"])==Fraction(abs(W-int(metric["w"])),abs(W)), "Terminal error identity")
        need(stats["archive_bytes"]+stats["receipt_bytes"]<=row["full_archive_bytes"]+row["full_receipt_bytes"], "Same-envelope fallback")
        need(stats["full_bytes"]==row["full_archive_bytes"], "Full baseline identity")
        need(len(canonical(row["receipt"]))+1==stats["receipt_bytes"], "Receipt byte count")
        need(row["receipt"]["archive_sha256"]==row["archive_sha256"], "Receipt/archive identity")
        diagnostic = row["diagnostics"]
        need(fraction(diagnostic["exact_open_path_work"])+fraction(diagnostic["exact_closing_edge_work"])==fraction(diagnostic["exact_original_closed_work"]), "Closing-edge identity")
    expected_summary = summary_rows(rows)
    for key, value in expected_summary.items():
        need(summary[key]==value, f"Summary total mismatch: {key}")
    source_checked = 0
    if args.source_dir is not None or args.tool_dir is not None:
        need(args.source_dir is not None and args.tool_dir is not None, "Both source and unchanged tool paths required")
        _, loaded_members, sources, tool = load_study(args.package, args.source_dir, args.tool_dir)
        need(loaded_members==members, "Reloaded member identity")
        for row, member in zip(rows,members):
            a = member_array(member,sources)
            if row["status"] != "EXACT_CONTRACT_RECOMPUTED":
                continue
            prep = tool.prepare(a)
            indices = np.asarray(row["retained_indices"],dtype=np.int64)
            blob = tool.pack(a,indices,prep,"extended","reference",member["source_sha256"],context(member))
            header, verified_indices, receipt = tool.verify(a,blob,"extended","reference",member["source_sha256"],context(member))
            need(header==row["header"] and receipt==row["receipt"], "Exact original-data verification mismatch")
            need(sha(blob)==row["archive_sha256"] and len(blob)==row["stats"]["archive_bytes"], "Actual archive byte/hash mismatch")
            full_blob = tool.pack(a,np.arange(len(a)),prep,"extended","reference",member["source_sha256"],context(member))
            full_header,_,_=tool.unpack(full_blob)
            full_receipt=tool.receipt(full_blob,full_header)
            need(sha(full_blob)==row["full_archive_sha256"] and len(full_blob)==row["full_archive_bytes"], "Full archive byte/hash mismatch")
            need(len(canonical(full_receipt))+1==row["full_receipt_bytes"], "Full receipt byte mismatch")
            need(diagnostics(a,prep)==row["diagnostics"], "Original-data closure diagnostics mismatch")
            source_checked += 1
    report = dict(status="PASS", registered_windows=len(members), result_rows=len(rows),
        result_totals=summary["total"], exact_original_data_verifications=source_checked,
        mode="original-provider-data" if args.source_dir else "derived-ledger-only",
        limitations="No physical uncertainty/calibration validation. Full proposal rerun uses the separate runner. Derived-ledger-only mode does not authenticate original measurements.",
        protocol_sha256=summary["protocol_sha256"], result_ledger_sha256=summary["result_ledger_sha256"],
        verifier_sha256=sha(Path(__file__).read_bytes()))
    if args.write_report:
        with args.write_report.open("xb") as stream:
            stream.write(canonical(report)+b"\n")
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main()
