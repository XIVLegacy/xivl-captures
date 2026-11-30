#!/usr/bin/env python3
"""Census of every self s2c 0x00CE and the client records that follow it.

The product holds packet locators, region and zone numbers, packet field
values, and counts. It carries no actor id, position, or timestamp.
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
OUT = REPO / "studies/seam-self-position-block/derived/accounting.json"

SELF_POSITION_LEN = 40
SET_MAP_LEN = 16
STAGE_REPORT_LEN = 8
ARRIVAL_END = 0xFFFFFFFF


def order(event: dict) -> tuple[int, int]:
    """Return the position of an event within one direction of a connection."""
    return event["frame"], event["subevent"]


def locator(event: dict | None) -> dict | None:
    if event is None:
        return None
    return {key: event[key] for key in ("capture_packet", "frame", "subevent")}


def classify(row: dict) -> str:
    """Group a block by the records that precede it, not by its 0x00CE fields."""
    if row["session_peer_record_earlier"]:
        return "initial_entry"
    if row["self_00e2"] is not None:
        return "set_map_after_00e2" if row["set_map"] else "move_after_00e2"
    return "set_map_without_00e2" if row["set_map"] else "unclassified"


def blocks(stream: list[dict]) -> list[dict]:
    """Return one row per self 0x00CE from the events of one capture."""
    rows = []
    for connection in sorted({e["connection"] for e in stream}):
        server = sorted(
            (
                e
                for e in stream
                if e["connection"] == connection and e["direction"] == "s2c"
            ),
            key=order,
        )
        client = [
            e
            for e in stream
            if e["connection"] == connection and e["direction"] == "c2s"
        ]
        previous = -1
        for index, event in enumerate(server):
            own = event["source_actor"] == event["destination_actor"]
            if event["opcode"] != 0x00CE or not own:
                continue
            app = event["app"]
            if len(app) != SELF_POSITION_LEN:
                raise ValueError("unexpected s2c 0x00CE extent")
            actor = event["source_actor"]
            mine = [e for e in server[:index] if e["source_actor"] == actor]
            since = server[previous + 1 : index]
            set_maps = [e for e in since if e["opcode"] == 0x0005]
            warps = [
                e for e in since if e["opcode"] == 0x00E2 and e["source_actor"] == actor
            ]
            opens = [e for e in mine if e["opcode"] == 0x00CA]
            closes = [e for e in mine if e["opcode"] == 0x00CC]
            opened = (
                opens[-1]
                if opens and (not closes or order(closes[-1]) < order(opens[-1]))
                else None
            )
            closed = next(
                (
                    e
                    for e in server[index + 1 :]
                    if e["source_actor"] == actor and e["opcode"] == 0x00CC
                ),
                None,
            )
            following = next(
                (
                    e
                    for e in server[index + 1 :]
                    if e["opcode"] == 0x0005
                    or (e["opcode"] == 0x00E2 and e["source_actor"] == actor)
                ),
                None,
            )
            limit = following["capture_packet"] if following else None
            window = sorted(
                (
                    e
                    for e in client
                    if e["capture_packet"] > event["capture_packet"]
                    and (limit is None or e["capture_packet"] < limit)
                ),
                key=order,
            )
            reports = [e for e in window if e["opcode"] == 0x0007]
            if any(len(e["app"]) != STAGE_REPORT_LEN for e in reports):
                raise ValueError("unexpected c2s 0x0007 extent")
            seen = [
                e["time_us"]
                for e in stream
                if e["connection"] == connection
                and e["capture_packet"] >= event["capture_packet"]
                and (limit is None or e["capture_packet"] < limit)
            ]
            set_map = None
            if set_maps:
                if len(set_maps[-1]["app"]) != SET_MAP_LEN:
                    raise ValueError("unexpected s2c 0x0005 extent")
                region, zone = struct.unpack_from("<II", set_maps[-1]["app"])
                set_map = {**locator(set_maps[-1]), "region": region, "zone": zone}
            warp = None
            if warps:
                warp = {
                    **locator(warps[-1]),
                    "value": struct.unpack_from("<I", warps[-1]["app"])[0],
                }
            row = {
                "connection": connection,
                "self_00ce": locator(event),
                "payload_04": f"0x{struct.unpack_from('<I', app, 0x04)[0]:08X}",
                "type": struct.unpack_from("<H", app, 0x24)[0],
                "flag": struct.unpack_from("<H", app, 0x26)[0],
                "session_peer_record_earlier": any(e["opcode"] == 0x0002 for e in mine),
                "set_map": set_map,
                "self_00e2": warp,
                "bracket_00ca": locator(opened),
                "bracket_00cc": locator(closed) if opened else None,
                "earlier_self_00ca": sum(
                    e["opcode"] == 0x00CA
                    and (opened is None or order(e) != order(opened))
                    for e in mine
                ),
                "window_ends_at": locator(following),
                "window_seconds": round((max(seen) - event["time_us"]) / 1e6, 1),
                "client_00ca_in_window": sum(e["opcode"] == 0x00CA for e in window),
                "client_0007_in_window": [
                    {
                        **locator(e),
                        "payload_04": (
                            f"0x{struct.unpack_from('<I', e['app'], 4)[0]:08X}"
                        ),
                    }
                    for e in reports
                ],
            }
            row["class"] = classify(row)
            rows.append(row)
            previous = index
    return rows


def summarize(rows: list[dict]) -> list[dict]:
    result = []
    for name in sorted({r["class"] for r in rows}):
        subset = [r for r in rows if r["class"] == name]
        values = Counter(
            (r["payload_04"], r["type"], r["flag"], r["bracket_00ca"] is not None)
            for r in subset
        )
        result.append(
            {
                "class": name,
                "blocks": len(subset),
                "fields": [
                    {
                        "payload_04": payload,
                        "type": kind,
                        "flag": flag,
                        "inside_self_bracket": bracket,
                        "blocks": count,
                    }
                    for (payload, kind, flag, bracket), count in sorted(values.items())
                ],
                "blocks_with_no_client_0007": sum(
                    not r["client_0007_in_window"] for r in subset
                ),
                "client_0007_end_values": sum(
                    int(e["payload_04"], 16) == ARRIVAL_END
                    for r in subset
                    for e in r["client_0007_in_window"]
                ),
                "blocks_with_client_00ca": sum(
                    r["client_00ca_in_window"] > 0 for r in subset
                ),
            }
        )
    return result


def build(paths: list[Path]) -> bytes:
    source = yaml.safe_load(
        (REPO / "sources/pcap-1.23b/manifest.yaml").read_text("utf-8")
    )
    expected = {m["file"]: m["sha256"] for m in source["members"]}
    if sorted(p.name for p in paths) != sorted(expected):
        raise ValueError("incomplete canonical capture membership")
    inputs, rows = [], []
    client_total = 0
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected[path.name]:
            raise ValueError("capture member identity mismatch")
        inputs.append({"capture": path.name, "sha256": digest})
        stream = events(path)
        client_total += sum(
            e["direction"] == "c2s" and e["opcode"] == 0x0007 for e in stream
        )
        rows.extend({"capture": path.name, **row} for row in blocks(stream))
    account = {
        "schema_version": 1,
        "evidence_class": "packet-capture",
        "inputs": inputs,
        "window": (
            "client records in later captured TCP packets on the same connection, "
            "up to the packet of the next s2c 0x0005 or self 0x00E2, "
            "else the end of the capture"
        ),
        "corpus_client_0007": client_total,
        "client_0007_in_windows": sum(len(r["client_0007_in_window"]) for r in rows),
        "by_class": summarize(rows),
        "blocks": rows,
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
    if account["by_class"] != summarize(account["blocks"]):
        raise ValueError("study class accounting drift")
    if any(row["class"] != classify(row) for row in account["blocks"]):
        raise ValueError("study class assignment drift")
    if account["client_0007_in_windows"] != sum(
        len(r["client_0007_in_window"]) for r in account["blocks"]
    ):
        raise ValueError("study client record accounting drift")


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
            "seam-self-position-block: public shape verified; source bytes not replayed"
        )
        return 0
    content = build(default_corpus_paths())
    if args.check:
        if not OUT.is_file() or OUT.read_bytes() != content:
            raise ValueError("stale study product: accounting.json")
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_bytes(content)
    print(f"seam-self-position-block: {'verified' if args.check else 'generated'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
