#!/usr/bin/env python3
"""Build the sanitized study of monster position records around monster attacks.

Products carry capture names, packet locators, capture-local monster ordinals,
command and field values, distances, and millisecond deltas. Actor ids,
coordinates, absolute timestamps, and raw payloads stay out of the products.

A `_ms` delta is between the outer-frame stamps the server wrote. A
`_capture_ms` delta is between the capture packets that complete those frames.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from extract_c2s_battle_engage_order import (  # type: ignore  # noqa: E402
    MEMBER_COUNT,
    OBJECTS,
    REPO_ROOT,
    distribution,
    load_manifest_members,
    sha256,
    slim,
)

STUDY_ID = "monster-attack-motion"
OUT = REPO_ROOT / "studies" / STUDY_ID / "derived"

OP_SPAWN_CLASS = 0x00CC
OP_SET_POSITION = 0x00CE
OP_MOVE = 0x00CF
RESULT_OPCODES = (0x0139, 0x013A, 0x013B, 0x013C)
MONSTER_PATH = b"/Chara/Npc/Monster/"
FIRST_NON_PLAYER_ID = 0x40000000

# Application offsets count from the first byte after the 16-byte game-message header.
RESULT_ANIMATION = 0x04
RESULT_COMMAND = 0x24
MOVE_POSITION = 0x08
MOVE_STATE = 0x18
MOVE_APP_LEN = 48

MODE_COMMANDS = (21001, 21002)
AUTO_ANIMATION = 0x11001000
# Horizontal distance above which two records hold different positions.
MOVED_EPSILON = 0.05


def horizontal(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return math.hypot(a[0] - b[0], a[2] - b[2])


def turned(a: tuple[float, ...], b: tuple[float, ...]) -> bool:
    return abs(math.remainder(a[3] - b[3], math.tau)) > 0.001


def move_fields(app: bytes) -> tuple[tuple[float, ...], int]:
    if len(app) != MOVE_APP_LEN:
        raise ValueError(f"unexpected 0x00cf length {len(app)}")
    position = struct.unpack_from("<ffff", app, MOVE_POSITION)
    return position, struct.unpack_from("<H", app, MOVE_STATE)[0]


def result_fields(app: bytes) -> tuple[int, int]:
    """Return the animation dword and command id of one battle result record."""
    if len(app) < RESULT_COMMAND + 2:
        raise ValueError(f"short battle result record {len(app)}")
    animation = struct.unpack_from("<I", app, RESULT_ANIMATION)[0]
    return animation, struct.unpack_from("<H", app, RESULT_COMMAND)[0]


def action_class(animation: int, command: int) -> str:
    if command in MODE_COMMANDS:
        return "mode"
    return "auto" if animation == AUTO_ANIMATION else "other"


def ms(later: dict, earlier: dict) -> int:
    return later["stamp"] - earlier["stamp"]


def capture_ms(later: dict, earlier: dict) -> int:
    return round((later["time_us"] - earlier["time_us"]) / 1000)


def order(record: dict) -> tuple[int, int]:
    return record["frame"], record["sub"]


def decode_records(path: Path) -> list[dict]:
    from extract_00da_00e1_comparison import _decode_capture  # type: ignore
    from extract_streams import clear_packet_cache  # type: ignore

    events, totals, _lanes = _decode_capture(path)
    clear_packet_cache()
    for key in ("s2c_subevent_truncations", "s2c_compressed_frame_inflate_failures"):
        if totals.get(key):
            raise ValueError(f"{path.name}: {key} is nonzero")
    return [
        {**slim(e), "stamp": e["outer_value"]}
        for e in events
        if e["opcode_value"] is not None
    ]


def class_path_monsters(records: list[dict]) -> set[tuple[int, int]]:
    return {
        (r["lane"], r["src"])
        for r in records
        if r["direction"] == "s2c"
        and r["op"] == OP_SPAWN_CLASS
        and MONSTER_PATH in r["app"]
    }


def shared_commands(captures: dict[str, list[dict]]) -> set[int]:
    """Return command ids that class-path monsters use anywhere in the corpus."""
    found: set[int] = set()
    for records in captures.values():
        by_path = class_path_monsters(records)
        for r in records:
            if (
                r["direction"] == "s2c"
                and r["op"] in RESULT_OPCODES
                and (r["lane"], r["src"]) in by_path
            ):
                found.add(result_fields(r["app"])[1])
    return found - {0, *MODE_COMMANDS}


def admit(records: list[dict], commands: set[int]) -> dict[tuple[int, int], str]:
    """Admit (lane, actor) pairs by class path, else by a class-path command id."""
    admitted = {key: "class-path" for key in class_path_monsters(records)}
    server = [r for r in records if r["direction"] == "s2c"]
    any_class = {(r["lane"], r["src"]) for r in server if r["op"] == OP_SPAWN_CLASS}
    for r in server:
        key = (r["lane"], r["src"])
        if (
            r["op"] in RESULT_OPCODES
            and r["src"] >= FIRST_NON_PLAYER_ID
            and key not in any_class
            and result_fields(r["app"])[1] in commands
        ):
            admitted.setdefault(key, "shared-command")
    return admitted


def actor_rows(
    stream: list[dict], label: dict, set_positions: Counter
) -> tuple[list[dict], list[dict]]:
    """Join one monster's result records and position records in stream order."""
    stream = sorted(stream, key=order)
    moves = []
    previous = None
    for record in stream:
        if record["op"] == OP_SET_POSITION:
            set_positions[label["capture"]] += 1
        if record["op"] != OP_MOVE:
            continue
        position, state = move_fields(record["app"])
        entry = {
            "record": record,
            "position": position,
            "state": state,
            "previous": previous,
            "distance": None
            if previous is None
            else horizontal(previous["position"], position),
        }
        entry["moved"] = (
            entry["distance"] is not None and entry["distance"] > MOVED_EPSILON
        )
        moves.append(entry)
        previous = entry

    results = [r for r in stream if r["op"] in RESULT_OPCODES]
    attacks = []
    for index, record in enumerate(results):
        animation, command = result_fields(record["app"])
        kind = action_class(animation, command)
        if kind == "mode":
            continue
        before = [m for m in moves if order(m["record"]) < order(record)]
        after = [m for m in moves if order(m["record"]) > order(record)]
        last = before[-1] if before else None
        change = None
        if last is not None:
            change = next(
                (
                    m
                    for m in after
                    if horizontal(last["position"], m["position"]) > MOVED_EPSILON
                ),
                None,
            )
        next_auto = None
        other_between = False
        mode_between = False
        for later in results[index + 1 :]:
            later_kind = action_class(*result_fields(later["app"]))
            if later_kind == "auto":
                next_auto = later
                break
            other_between |= later_kind == "other"
            mode_between |= later_kind == "mode"
        row = {
            **label,
            "packet": record["packet"],
            "frame": record["frame"],
            "subevent": record["sub"],
            "opcode": f"0x{record['op']:04x}",
            "command": command,
            "animation": f"0x{animation:08x}",
            "class": kind,
            "prior_packet": "",
            "prior_lead_ms": "",
            "prior_lead_capture_ms": "",
            "prior_frame_gap": "",
            "prior_position": "",
            "prior_rotation": "",
            "prior_move_state": "",
            "next_change_packet": "",
            "next_change_ms": "",
            "next_change_capture_ms": "",
            "next_change_distance": "",
            "next_change_move_state": "",
            "next_change_before_next_auto": "",
            "next_auto_ms": "",
            "next_auto_capture_ms": "",
            "next_auto_packet": "",
            "other_action_before_next_auto": "",
            "mode_record_before_next_auto": "",
            "change_before_next_auto": "",
        }
        if last is not None:
            row["prior_packet"] = last["record"]["packet"]
            row["prior_lead_ms"] = ms(record, last["record"])
            row["prior_lead_capture_ms"] = capture_ms(record, last["record"])
            row["prior_frame_gap"] = record["frame"] - last["record"]["frame"]
            row["prior_move_state"] = last["state"]
            if last["previous"] is None:
                row["prior_position"] = "unknown"
                row["prior_rotation"] = "unknown"
            else:
                row["prior_position"] = "changed" if last["moved"] else "same"
                row["prior_rotation"] = (
                    "changed"
                    if turned(last["previous"]["position"], last["position"])
                    else "same"
                )
        if change is not None:
            row["next_change_packet"] = change["record"]["packet"]
            row["next_change_ms"] = ms(change["record"], record)
            row["next_change_capture_ms"] = capture_ms(change["record"], record)
            row["next_change_distance"] = (
                f"{horizontal(last['position'], change['position']):.3f}"
            )
            row["next_change_move_state"] = change["state"]
        if kind == "auto" and next_auto is not None:
            row["next_auto_ms"] = ms(next_auto, record)
            row["next_auto_capture_ms"] = capture_ms(next_auto, record)
            row["next_auto_packet"] = next_auto["packet"]
            row["other_action_before_next_auto"] = int(other_between)
            row["mode_record_before_next_auto"] = int(mode_between)
            changed_between = any(
                order(record) < order(m["record"]) < order(next_auto) and m["moved"]
                for m in moves
            )
            row["change_before_next_auto"] = int(changed_between)
            if change is not None:
                row["next_change_before_next_auto"] = int(
                    order(change["record"]) < order(next_auto)
                )
        attacks.append(row)

    autos = [
        order(r) for r in results if action_class(*result_fields(r["app"])) == "auto"
    ]
    steps = []
    last_change = None
    for entry in moves:
        previous = entry["previous"]
        if previous is None:
            continue
        record = entry["record"]
        since_change = ""
        auto_between = ""
        if entry["moved"]:
            if last_change is not None:
                since_change = ms(record, last_change)
                auto_between = int(
                    any(order(last_change) < a < order(record) for a in autos)
                )
            last_change = record
        steps.append(
            {
                **label,
                "packet": record["packet"],
                "frame": record["frame"],
                "subevent": record["sub"],
                "previous_packet": previous["record"]["packet"],
                "interval_ms": ms(record, previous["record"]),
                "distance": f"{entry['distance']:.3f}",
                "position": "changed" if entry["moved"] else "same",
                "move_state": entry["state"],
                "since_previous_change_ms": since_change,
                "auto_since_previous_change": auto_between,
            }
        )
    return attacks, steps


def capture_rows(
    name: str, records: list[dict], commands: set[int]
) -> tuple[list[dict], list[dict], Counter]:
    """Return attack rows, position rows, and 0x00ce counts for one capture."""
    admitted = admit(records, commands)
    streams: dict[tuple[int, int], list[dict]] = {key: [] for key in admitted}
    for r in records:
        key = (r["lane"], r["src"])
        if r["direction"] == "s2c" and key in streams:
            streams[key].append(r)
    first = {
        key: min((r["packet"], order(r)) for r in stream)
        for key, stream in streams.items()
        if any(
            r["op"] in RESULT_OPCODES
            and result_fields(r["app"])[1] not in MODE_COMMANDS
            for r in stream
        )
    }
    attacks: list[dict] = []
    steps: list[dict] = []
    set_positions: Counter = Counter()
    for ordinal, key in enumerate(sorted(first, key=lambda k: (first[k], k)), 1):
        label = {
            "capture": name,
            "monster": f"m{ordinal:02d}",
            "admission": admitted[key],
        }
        a, s = actor_rows(streams[key], label, set_positions)
        attacks.extend(a)
        steps.extend(s)
    attacks.sort(key=lambda r: (r["packet"], r["frame"], r["subevent"]))
    steps.sort(key=lambda r: (r["packet"], r["frame"], r["subevent"]))
    return attacks, steps, set_positions


def counted(values) -> dict[str, int]:
    return {str(k): v for k, v in sorted(Counter(values).items(), key=str)}


def summarize(attacks: list[dict], steps: list[dict]) -> dict:
    auto = [r for r in attacks if r["class"] == "auto"]
    with_prior = [r for r in auto if r["prior_packet"] != ""]
    prior = {
        "auto_records": len(auto),
        "without_prior_record": len(auto) - len(with_prior),
        "position": counted(r["prior_position"] for r in with_prior),
        "position_rotation": counted(
            f"{r['prior_position']}, {r['prior_rotation']}" for r in with_prior
        ),
        "move_state": counted(r["prior_move_state"] for r in with_prior),
        "frame_gap": counted(r["prior_frame_gap"] for r in with_prior),
        "lead_ms": distribution([r["prior_lead_ms"] for r in with_prior]),
        "lead_capture_ms": distribution(
            [r["prior_lead_capture_ms"] for r in with_prior]
        ),
        "same_capture_packet": sum(
            r["prior_packet"] == r["packet"] for r in with_prior
        ),
    }
    changed = [r for r in with_prior if r["next_change_ms"] != ""]
    before_next = [r for r in changed if r["next_change_before_next_auto"] == 1]
    next_change = {
        "with_later_change": len(changed),
        "without_later_change": len(with_prior) - len(changed),
        "all_ms": distribution([r["next_change_ms"] for r in changed]),
        "before_next_auto": len(before_next),
        "before_next_auto_sorted_ms": sorted(r["next_change_ms"] for r in before_next),
        "before_next_auto_ms": distribution([r["next_change_ms"] for r in before_next]),
        "before_next_auto_capture_ms": distribution(
            [r["next_change_capture_ms"] for r in before_next]
        ),
        "before_next_auto_sorted_distance": sorted(
            float(r["next_change_distance"]) for r in before_next
        ),
    }
    paired = [r for r in auto if r["next_auto_ms"] != ""]
    quiet = [
        r
        for r in paired
        if not r["other_action_before_next_auto"]
        and not r["mode_record_before_next_auto"]
        and not r["change_before_next_auto"]
    ]
    interval = {
        "pairs": len(paired),
        "all_ms": distribution([r["next_auto_ms"] for r in paired]),
        "all_capture_ms": distribution([r["next_auto_capture_ms"] for r in paired]),
        "quiet_pairs": len(quiet),
        "quiet_ms": distribution([r["next_auto_ms"] for r in quiet]),
        "quiet_capture_ms": distribution([r["next_auto_capture_ms"] for r in quiet]),
        "quiet_sorted_ms": sorted(r["next_auto_ms"] for r in quiet),
    }
    changing = [r for r in steps if r["position"] == "changed"]
    spaced = [r for r in changing if r["since_previous_change_ms"] != ""]
    unbroken = [r for r in spaced if not r["auto_since_previous_change"]]
    states = sorted({r["move_state"] for r in steps})
    cadence = {
        "position_records_with_predecessor": len(steps),
        "changing": len(changing),
        "distance_in_zero_to_epsilon": sum(
            0 < float(r["distance"]) <= MOVED_EPSILON for r in steps
        ),
        "change_pairs": len(spaced),
        "change_pairs_without_auto": len(unbroken),
        "without_auto_sorted_ms": sorted(
            r["since_previous_change_ms"] for r in unbroken
        ),
        "by_move_state": [
            {
                "move_state": state,
                "changed": sum(r["move_state"] == state for r in changing),
                "same": sum(
                    r["move_state"] == state and r["position"] == "same" for r in steps
                ),
                "changed_sorted_distance": sorted(
                    float(r["distance"]) for r in changing if r["move_state"] == state
                ),
                "same_interval_ms": distribution(
                    [
                        r["interval_ms"]
                        for r in steps
                        if r["move_state"] == state and r["position"] == "same"
                    ]
                ),
            }
            for state in states
        ],
    }
    return {
        "attack_records": counted(
            f"{r['opcode']} {r['class']} command {r['command']}" for r in attacks
        ),
        "monsters": len({(r["capture"], r["monster"]) for r in attacks}),
        "monsters_by_admission": counted(
            a
            for _, _, a in {
                (r["capture"], r["monster"], r["admission"]) for r in attacks
            }
        ),
        "captures": counted(r["capture"] for r in attacks),
        "prior": prior,
        "next_change": next_change,
        "attack_interval": interval,
        "cadence": cadence,
    }


def build_accounting(attacks: list[dict], steps: list[dict], extra: dict) -> dict:
    return {
        "study": STUDY_ID,
        "moved_epsilon": MOVED_EPSILON,
        **extra,
        **summarize(attacks, steps),
    }


def csv_bytes(rows: list[dict]) -> bytes:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("ascii")


def read_csv(path: Path) -> list[dict]:
    """Read a product back with integer columns restored for the summary."""
    with path.open("r", encoding="ascii", newline="") as handle:
        return [
            {
                key: int(value) if value.removeprefix("-").isdigit() else value
                for key, value in row.items()
            }
            for row in csv.DictReader(handle)
        ]


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("ascii")


def build_outputs() -> dict[str, bytes]:
    members = load_manifest_members()
    if len(members) != MEMBER_COUNT:
        raise ValueError(f"expected {MEMBER_COUNT} source members, got {len(members)}")
    captures = {}
    hashes = {}
    for member in sorted(members, key=lambda m: m["file"]):
        name = member["file"]
        path = OBJECTS / name
        if path.stat().st_size != int(member["size_bytes"]):
            raise ValueError(f"{name}: size differs from the source manifest")
        if sha256(path) != member["sha256"]:
            raise ValueError(f"{name}: SHA-256 differs from the source manifest")
        captures[name] = decode_records(path)
        hashes[name] = member["sha256"]
    commands = shared_commands(captures)
    attacks: list[dict] = []
    steps: list[dict] = []
    set_positions: Counter = Counter()
    for name, records in captures.items():
        a, s, p = capture_rows(name, records, commands)
        attacks.extend(a)
        steps.extend(s)
        set_positions.update(p)
    extra = {
        "members_read": len(captures),
        "source_sha256": {r["capture"]: hashes[r["capture"]] for r in attacks},
        "shared_commands": sorted(commands),
        "set_position_records": dict(sorted(set_positions.items())),
    }
    return {
        "accounting.json": json_bytes(build_accounting(attacks, steps, extra)),
        "attacks.csv": csv_bytes(attacks),
        "positions.csv": csv_bytes(steps),
    }


def validate_public_shape() -> int:
    try:
        path = OUT / "accounting.json"
        acc = json.loads(path.read_text(encoding="ascii"))
        members = {m["file"]: m for m in load_manifest_members()}
        for name, digest in acc["source_sha256"].items():
            if digest != members[name]["sha256"]:
                raise ValueError(f"{name}: source hash differs from manifest")
        attacks = read_csv(OUT / "attacks.csv")
        steps = read_csv(OUT / "positions.csv")
        extra = {
            key: acc[key]
            for key in (
                "members_read",
                "source_sha256",
                "shared_commands",
                "set_position_records",
            )
        }
        if path.read_bytes() != json_bytes(build_accounting(attacks, steps, extra)):
            raise ValueError("accounting.json differs from the retained rows")
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"monster attack motion: public shape invalid: {exc}", file=sys.stderr)
        return 1
    print("verified monster attack motion public shape")
    return 0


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
        return validate_public_shape()
    products = build_outputs()
    stale = []
    for name, expected in products.items():
        target = OUT / name
        if args.check:
            if not target.is_file() or target.read_bytes() != expected:
                stale.append(name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(expected)
    if stale:
        print(
            "stale monster attack motion products: " + ", ".join(stale), file=sys.stderr
        )
        return 1
    action = "verified" if args.check else "wrote"
    print(f"{action} {len(products)} monster attack motion products")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
