#!/usr/bin/env python3
"""Relate the s2c item record quality byte to its modifier block.

The product holds aggregates and client catalog ids only. It carries no item
instance id, actor id, or timestamp.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from extract_group_combat_contracts import events  # noqa: E402
from extract_observations import default_corpus_paths  # noqa: E402

REPO = SCRIPT_DIR.parents[1]
OUT = REPO / "studies/item-record-quality/derived/accounting.json"

# Records per packet for the single, x8, x16, x32 and x64 item opcodes.
ITEM_COUNTS = {0x148: 1, 0x149: 8, 0x14A: 16, 0x14B: 32, 0x14C: 64}
STRIDE = 0x70
QUALITY = 0x28
PRESENT = 0x29
BLOCK = 0x2A
BLOCK_END = BLOCK + 64
# Offsets inside the modifier block.
USE = slice(4, 6)
MAIN_QUALITY = 14
SUB_QUALITY = slice(15, 18)
CONSUMABLES = range(3_000_000, 3_100_000)


def parse_records(app: bytes, opcode: int) -> list[dict]:
    """Return the occupied item records of one item-update packet."""
    count = ITEM_COUNTS[opcode]
    if len(app) < count * STRIDE:
        raise ValueError("short item packet")
    rows = []
    for index in range(count):
        record = app[index * STRIDE : (index + 1) * STRIDE]
        instance, catalog = struct.unpack_from("<QxxxxI", record, 0)
        if not instance and not catalog:
            continue
        rows.append(
            {
                "instance": instance,
                "catalog_id": catalog,
                "quality": record[QUALITY],
                "present": record[PRESENT],
                "block": bytes(record[BLOCK:BLOCK_END]),
            }
        )
    return rows


def classify(row: dict) -> tuple:
    """Return the published field values of one record."""
    block = row["block"]
    if not row["present"]:
        return (row["quality"], row["present"], None, None)
    return (
        row["quality"],
        row["present"],
        block[MAIN_QUALITY],
        tuple(block[SUB_QUALITY]),
    )


def tally(rows: list[dict]) -> list[dict]:
    """Count records and distinct instances by published field values."""
    records, instances = Counter(), {}
    for row in rows:
        key = classify(row)
        records[key] += 1
        instances.setdefault(key, set()).add((row["instance"], row["catalog_id"]))
    out = []
    for key in sorted(records, key=repr):
        quality, present, main, sub = key
        out.append(
            {
                "quality": quality,
                "modifier_present": present,
                "main_quality": main,
                "sub_quality": None if sub is None else list(sub),
                "records": records[key],
                "distinct_instances": len(instances[key]),
            }
        )
    return out


def consumable_blocks(rows: list[dict]) -> dict:
    """Describe the modifier blocks of consumable records."""
    rows = [r for r in rows if r["catalog_id"] in CONSUMABLES]
    present = [r for r in rows if r["present"]]
    named = set(range(*USE.indices(64)))
    named.update({MAIN_QUALITY}, range(*SUB_QUALITY.indices(64)))
    return {
        "records": len(rows),
        "records_with_block": len(present),
        "use_values": sorted(
            {int.from_bytes(r["block"][USE], "little") for r in present}
        ),
        "records_with_other_nonzero_bytes": sum(
            any(b for i, b in enumerate(r["block"]) if i not in named) for r in present
        ),
        "catalog_ids_at_quality_above_1": sorted(
            {r["catalog_id"] for r in rows if r["quality"] > 1}
        ),
    }


def build(paths: list[Path]) -> bytes:
    source = yaml.safe_load(
        (REPO / "sources/pcap-1.23b/manifest.yaml").read_text("utf-8")
    )
    expected = {m["file"]: m["sha256"] for m in source["members"]}
    if sorted(p.name for p in paths) != sorted(expected):
        raise ValueError("incomplete canonical capture membership")
    inputs, rows, by_capture, recipients = [], [], [], set()
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected[path.name]:
            raise ValueError("capture member identity mismatch")
        inputs.append({"capture": path.name, "sha256": digest})
        found = []
        for event in events(path):
            if event["direction"] == "s2c" and event["opcode"] in ITEM_COUNTS:
                records = parse_records(event["app"], event["opcode"])
                if records:
                    recipients.add(event["destination_actor"])
                found.extend(records)
        rows.extend(found)
        if found:
            by_capture.append(
                {
                    "capture": path.name,
                    "records": len(found),
                    "records_above_quality_1": sum(r["quality"] > 1 for r in found),
                }
            )
    families = sorted({r["catalog_id"] // 1_000_000 for r in rows})
    account = {
        "schema_version": 1,
        "evidence_class": "packet-capture",
        "inputs": inputs,
        "record_bytes": STRIDE,
        "totals": {
            "records": len(rows),
            "distinct_instances": len({(r["instance"], r["catalog_id"]) for r in rows}),
            "distinct_recipient_actors": len(recipients),
            "captures_with_records": len(by_capture),
        },
        "by_field_values": tally(rows),
        "by_catalog_family": [
            {
                "catalog_millions": family,
                "values": tally(
                    [r for r in rows if r["catalog_id"] // 1_000_000 == family]
                ),
            }
            for family in families
        ],
        "consumables": consumable_blocks(rows),
        "by_capture": by_capture,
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
    total = account["totals"]["records"]
    if (
        sum(r["records"] for r in account["by_field_values"]) != total
        or sum(v["records"] for f in account["by_catalog_family"] for v in f["values"])
        != total
        or sum(r["records"] for r in account["by_capture"]) != total
    ):
        raise ValueError("study row accounting drift")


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
        print("item-record-quality: public shape verified; source bytes not replayed")
        return 0
    content = build(default_corpus_paths())
    if args.check:
        if not OUT.is_file() or OUT.read_bytes() != content:
            raise ValueError("stale study product: accounting.json")
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_bytes(content)
    print(f"item-record-quality: {'verified' if args.check else 'generated'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
