#!/usr/bin/env python3
"""Relate the c2s 0x0133 group id to earlier s2c 0x017C header ids.

The product holds aggregates only. It carries no group id, actor id, or
timestamp.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from extract_group_combat_contracts import events  # noqa: E402
from extract_observations import default_corpus_paths  # noqa: E402
from extract_payload_samples import (  # noqa: E402
    scrub_text_bytes,
    walk_capture_payloads,
)

REPO = SCRIPT_DIR.parents[1]
OUT = REPO / "studies/c2s-0133-group-request-id/derived/accounting.json"
SAMPLES = REPO / "derived/payload_samples.json"

REQUEST_LEN = 40
HEADER_LEN = 120
# Application offsets of the two eight-byte group fields in s2c 0x017C.
HEADER_ID_OFFSETS = (0x18, 0x28)
# Bits 0-55 and bit 63: the comparison that discards bits 56-62.
MASK = 0x80FF_FFFF_FFFF_FFFF
LOW_56 = (1 << 56) - 1
TAIL = b"/_init".ljust(REQUEST_LEN - 8, b"\0")
# payload_samples.json bytes start with the 16-byte inner header.
SAMPLE_APP_START = 16


def _u64(app: bytes, offset: int) -> int:
    return int.from_bytes(app[offset : offset + 8], "little")


def relate(request: dict, headers: list[dict]) -> dict:
    """Compare one request with headers completed in earlier capture packets."""
    app = request["app"]
    if len(app) != REQUEST_LEN:
        raise ValueError("unexpected c2s 0x0133 extent")
    group = _u64(app, 0)
    prior = [
        h["app"]
        for h in headers
        if h["connection"] == request["connection"]
        and h["capture_packet"] < request["capture_packet"]
    ]
    full = {
        offset: [h for h in prior if _u64(h, offset) == group]
        for offset in HEADER_ID_OFFSETS
    }
    masked = [h for h in prior if _u64(h, 0x28) & MASK == group]
    low = [h for h in prior if _u64(h, 0x28) & LOW_56 == group & LOW_56]
    matched = full[0x28]
    types = {int.from_bytes(h[48:52], "little") for h in matched}
    if len(types) > 1:
        raise ValueError("matched headers disagree on group type")
    return {
        "full_at_18": bool(full[0x18]),
        "full_at_28": bool(matched),
        "masked_equal": bool(masked),
        "masked_only": bool(masked) and not matched,
        "low_56_equal": bool(low),
        "low_56_other_high_byte": bool(low) and not matched,
        "group_type": types.pop() if types else None,
        "high_byte": group >> 56,
        "tail_is_init": app[8:] == TAIL,
    }


def scrubbed_offsets(inner_and_app: bytes) -> list[int]:
    """Return application offsets that the payload sampler changes."""
    clean = scrub_text_bytes(inner_and_app)
    return [
        i - SAMPLE_APP_START
        for i, (before, after) in enumerate(zip(inner_and_app, clean))
        if before != after
    ]


def sample_shape(samples: dict) -> dict:
    """Describe the published, scrubbed c2s 0x0133 samples."""
    rows = [bytes.fromhex(s["bytes"]) for s in samples["c2s"]["0x0133"]["samples"]]
    apps = [row[SAMPLE_APP_START:] for row in rows]
    return {
        "samples": len(apps),
        "samples_all_zero_from_offset_08": sum(not any(a[8:]) for a in apps),
        "samples_zero_at_offset_07": sum(a[7] == 0 for a in apps),
    }


def _raw_records(path: Path) -> list[dict]:
    """Return events with the inner header needed to replay the sampler scrub."""
    return [
        r
        for r in walk_capture_payloads(path)
        if (r["direction"], r["opcode"]) in {("c2s", 0x133), ("s2c", 0x17C)}
    ]


def build(paths: list[Path]) -> bytes:
    source = yaml.safe_load(
        (REPO / "sources/pcap-1.23b/manifest.yaml").read_text("utf-8")
    )
    expected = {m["file"]: m["sha256"] for m in source["members"]}
    if sorted(p.name for p in paths) != sorted(expected):
        raise ValueError("incomplete canonical capture membership")
    inputs, rows, unmatched = [], [], []
    header_fields, scrub, header_scrub = Counter(), Counter(), Counter()
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected[path.name]:
            raise ValueError("capture member identity mismatch")
        inputs.append({"capture": path.name, "sha256": digest})
        stream = events(path)
        headers = [
            e for e in stream if e["direction"] == "s2c" and e["opcode"] == 0x17C
        ]
        for header in headers:
            app = header["app"]
            if len(app) != HEADER_LEN:
                raise ValueError("unexpected group header extent")
            header_fields["headers"] += 1
            header_fields["fields_differ"] += app[24:32] != app[40:48]
        for request in stream:
            if request["direction"] != "c2s" or request["opcode"] != 0x133:
                continue
            if (request["lane"], request["size"]) != ("main", 72):
                raise ValueError("unexpected c2s 0x0133 lane or subevent extent")
            row = {"capture": path.name, **relate(request, headers)}
            rows.append(row)
            if not row["full_at_28"]:
                group = request["app"][:8]
                unmatched.append(
                    {
                        "capture": path.name,
                        "capture_packet": request["capture_packet"],
                        "high_byte": f"0x{row['high_byte']:02X}",
                        "headers_anywhere_in_capture_with_id": sum(
                            group in (h["app"][24:32], h["app"][40:48]) for h in headers
                        ),
                        "later_s2c_017a_starting_with_id": sum(
                            e["direction"] == "s2c"
                            and e["opcode"] == 0x17A
                            and e["connection"] == request["connection"]
                            and e["capture_packet"] > request["capture_packet"]
                            and e["app"][:8] == group
                            for e in stream
                        ),
                    }
                )
        for record in _raw_records(path):
            raw = bytes.fromhex(record["bytes"])
            changed = scrubbed_offsets(raw)
            if record["opcode"] == 0x133:
                high = raw[SAMPLE_APP_START + 7]
                scrub[(high, tuple(changed))] += 1
            else:
                header_scrub["headers"] += 1
                header_scrub["id_field_changed"] += any(
                    o <= i < o + 8 for o in HEADER_ID_OFFSETS for i in changed
                )

    def tally(subset: list[dict]) -> dict:
        return {
            "requests": len(subset),
            "full_id_equals_prior_header_28": sum(r["full_at_28"] for r in subset),
            "full_id_equals_prior_header_18": sum(r["full_at_18"] for r in subset),
            "equals_prior_header_28_after_mask": sum(r["masked_equal"] for r in subset),
            "equals_only_after_mask": sum(r["masked_only"] for r in subset),
            "low_56_bits_equal_but_not_full_id": sum(
                r["low_56_other_high_byte"] for r in subset
            ),
            "offset_08_is_init_then_zero": sum(r["tail_is_init"] for r in subset),
        }

    by_type = []
    keys = sorted(
        {(r["group_type"] or 0, r["high_byte"]) for r in rows},
    )
    for group_type, high in keys:
        subset = [
            r
            for r in rows
            if (r["group_type"] or 0) == group_type and r["high_byte"] == high
        ]
        by_type.append(
            {
                "group_type": group_type or None,
                "request_high_byte": f"0x{high:02X}",
                **tally(subset),
            }
        )
    account = {
        "schema_version": 1,
        "evidence_class": "packet-capture",
        "inputs": inputs,
        "request_application_bytes": REQUEST_LEN,
        "comparison": "same connection, s2c 0x017C completed in an earlier captured TCP packet",
        "mask": f"0x{MASK:016X}",
        "totals": tally(rows),
        "by_group_type_and_high_byte": by_type,
        "by_capture": [
            {"capture": name, **tally([r for r in rows if r["capture"] == name])}
            for name in sorted({r["capture"] for r in rows})
        ],
        "unmatched": unmatched,
        "header_fields": dict(header_fields),
        "sampler_scrub": {
            "requests_by_high_byte_and_changed_offsets": [
                {
                    "request_high_byte": f"0x{high:02X}",
                    "changed_application_offsets": list(offsets),
                    "requests": count,
                }
                for (high, offsets), count in sorted(scrub.items())
            ],
            "headers": header_scrub["headers"],
            "headers_with_changed_id_field": header_scrub["id_field_changed"],
            "published_samples": sample_shape(
                json.loads(SAMPLES.read_text("utf-8"))["samples"]
            ),
        },
    }
    return (json.dumps(account, indent=2) + "\n").encode("ascii")


def validate_public_shape() -> None:
    account = json.loads(OUT.read_text("ascii"))
    manifest = yaml.safe_load(
        (REPO / "sources/pcap-1.23b/manifest.yaml").read_text("utf-8")
    )
    if {r["capture"]: r["sha256"] for r in account["inputs"]} != {
        m["file"]: m["sha256"] for m in manifest["members"]
    }:
        raise ValueError("study input identity drift")
    for name, count in account["totals"].items():
        for table in ("by_group_type_and_high_byte", "by_capture"):
            if sum(row[name] for row in account[table]) != count:
                raise ValueError("study row accounting drift")
    scrub = account["sampler_scrub"]
    if (
        sum(r["requests"] for r in scrub["requests_by_high_byte_and_changed_offsets"])
        != account["totals"]["requests"]
    ):
        raise ValueError("study scrub accounting drift")
    samples = json.loads(SAMPLES.read_text("utf-8"))["samples"]
    if sample_shape(samples) != scrub["published_samples"]:
        raise ValueError("published payload sample drift")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare, write nothing")
    parser.add_argument(
        "--public-shape",
        action="store_true",
        help="validate committed products without capture inputs",
    )
    args = parser.parse_args()
    if args.public_shape:
        validate_public_shape()
        print(
            "c2s-0133-group-request-id: public shape verified; source bytes not replayed"
        )
        return 0
    content = build(default_corpus_paths())
    if args.check:
        if not OUT.is_file() or OUT.read_bytes() != content:
            raise ValueError("stale study product: accounting.json")
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_bytes(content)
    print(f"c2s-0133-group-request-id: {'verified' if args.check else 'generated'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
