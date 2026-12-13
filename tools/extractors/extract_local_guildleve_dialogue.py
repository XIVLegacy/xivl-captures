#!/usr/bin/env python3
"""Census retained processPgEvent calls and reproduce their bounded exchanges."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zlib
from collections import Counter
from pathlib import Path

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
sys.path.insert(0, str(SCRIPT_DIR))

from extract_00da_00e1_comparison import (  # noqa: E402
    GAME_MESSAGE_PREAMBLE_LEN,
    INNER_HEADER_LEN,
    _decode_capture,
    corpus_digest,
)

from extract_observations import parse_sub_events  # noqa: E402
from extract_property_stream_catalog import parse_records  # noqa: E402
from extract_streams import (  # noqa: E402
    GAME_SERVER_PORT,
    _server_endpoint,
    clear_packet_cache,
    maybe_inflate,
    parse_outer_frames,
    read_packets,
    reconstruct_lanes,
)

STUDY = "local-guildleve-dialogue"
CAPTURE = "local_leve_complete.pcapng"
CAPTURE_SIZE = 358296
CAPTURE_SHA256 = "4f0793f354140478725bf2c30642a3458a854460f47fb11a7af635c8881d95cd"
PARAMETER_OFFSET = 0x49
PARAMETER_SIZE = 64
EXPECTED_CALLS = [
    (14, 38, 365, 0x151A9000),
    (25, 79, 366, 0x04136000),
    (497, 1734, 368, 0x04140000),
]
EXPECTED_TOTALS = {
    "lanes": 2,
    "c2s_discarded_trailing_stream_bytes": 0,
    "c2s_admitted_unparsed_stream_bytes": 0,
    "c2s_frames": 504,
    "c2s_subevents": 1075,
    "c2s_wrapped_subevents": 1070,
    "s2c_discarded_trailing_stream_bytes": 0,
    "s2c_admitted_unparsed_stream_bytes": 0,
    "s2c_frames": 525,
    "s2c_subevents": 2292,
    "s2c_wrapped_subevents": 2287,
}


# Call packet, update packet, method, client values.
EXPECTED_REPLIES = [
    (128, 165, "start", [3, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
    (186, 199, "confirmLeve", [True]),
    (
        201,
        230,
        "start",
        [1, 0, 10005001, 10005001, 10007507, 10005301, 0, 0, 0, 0],
    ),
    (232, 237, "selectRcp", [1]),
    (242, 274, "confirmRcp", [True]),
    (658, 682, "askContinueLocalleve", [1]),
    (1240, 1271, "askContinueLocalleve", [1]),
    (1581, 1595, "askContinueLocalleve", [2]),
    (1597, 1658, "start", [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
]


# Prompt call packet, then each following main s2c call and the update after it.
EXPECTED_CONTINUATIONS = [
    (
        658,
        [1],
        [
            (687, "closeCraftStartWidget", [], 690, [None]),
            (728, "openCraftProgressWidget", [100, 0, 0], 731, [None]),
        ],
    ),
    (
        1240,
        [1],
        [
            (1285, "closeCraftStartWidget", [], 1288, [None]),
            (1311, "openCraftProgressWidget", [100, 0, 0], 1315, [None]),
        ],
    ),
    (
        1581,
        [2],
        [
            (1597, "start", [0, False] + [0] * 8, 1658, [0] * 10),
        ],
    ),
]


def decode_parameters(blob: bytes) -> tuple[list[dict], int]:
    """Decode only the tag forms present in this bounded parameter block."""
    if len(blob) != PARAMETER_SIZE:
        raise ValueError("expected exactly 64 parameter bytes")
    values = []
    offset = 0
    while offset < len(blob):
        tag_offset = offset
        tag = blob[offset]
        offset += 1
        item = {"tag_offset": tag_offset, "tag": tag}
        if tag == 15:
            if any(blob[offset:]):
                raise ValueError("nonzero parameter padding after END")
            return values, tag_offset
        if tag in (0, 6):
            if offset + 4 > len(blob):
                raise ValueError("truncated four-byte parameter")
            value = int.from_bytes(blob[offset : offset + 4], "big")
            item.update(
                type="actor" if tag == 6 else "integer",
                value_offset=offset,
                value=value,
                value_hex=f"0x{value:08X}",
            )
            offset += 4
        elif tag == 2:
            end = blob.find(b"\0", offset)
            if end < 0:
                raise ValueError("unterminated string parameter")
            item.update(
                type="string",
                value_offset=offset,
                value=blob[offset:end].decode("ascii"),
            )
            offset = end + 1
        elif tag in (3, 4):
            item.update(type="boolean", value=tag == 3)
        elif tag == 5:
            item.update(type="nil", value=None)
        else:
            raise ValueError(f"unsupported parameter tag {tag} at {tag_offset}")
        values.append(item)
    raise ValueError("parameter END is absent")


def application_bytes(event: dict) -> bytes:
    return event.get("sub_body", b"")[INNER_HEADER_LEN + GAME_MESSAGE_PREAMBLE_LEN :]


def delegate_prefix_string(function: str, parameters: bytes) -> str:
    """Read the actor/string prefix without decoding subsequent arguments."""
    if len(parameters) != PARAMETER_SIZE:
        raise ValueError("expected exactly 64 parameter bytes")
    if function == "delegateCommand":
        actor_count = 1
    elif function == "delegateEvent":
        actor_count = 2
    else:
        raise ValueError("unsupported delegate function")
    offset = 0
    for _ in range(actor_count):
        if parameters[offset] != 6:
            raise ValueError("expected actor in delegate prefix")
        offset += 5
    if parameters[offset] != 2:
        raise ValueError("expected string in delegate prefix")
    start = offset + 1
    end = parameters.find(b"\0", start)
    if end < 0:
        raise ValueError("unterminated delegate prefix string")
    try:
        return parameters[start:end].decode("ascii")
    except UnicodeDecodeError:
        raise ValueError("non-ASCII delegate prefix string") from None


def event_location(event: dict) -> dict:
    location = {key: value for key, value in event.items() if key != "sub_body"}
    location["opcode"] = f"0x{location.pop('opcode_value'):04X}"
    return location


def capture_admission(path: Path) -> dict:
    """Account for payload-bearing TCP connections without publishing endpoints."""
    connection_ports = {}
    for packet in read_packets(path):
        if not packet.haslayer("IP") or not packet.haslayer("TCP"):
            continue
        tcp = packet["TCP"]
        if not bytes(tcp.payload):
            continue
        ip = packet["IP"]
        key = tuple(sorted(((ip.src, tcp.sport), (ip.dst, tcp.dport))))
        connection_ports[key] = _server_endpoint(*key)[1]
    lanes = reconstruct_lanes(path)
    admitted = {
        tuple(sorted((lane["client_endpoint"], lane["server_endpoint"])))
        for lane in lanes
    }
    excluded = Counter(
        (
            "non-game-server-port"
            if port != GAME_SERVER_PORT
            else "no-admitted-game-frames",
            port,
        )
        for key, port in connection_ports.items()
        if key not in admitted
    )
    frame_counts = Counter()
    decoded_body_padding = Counter()
    for lane in lanes:
        for direction, blob in lane["streams"].items():
            for frame in parse_outer_frames(blob):
                inflated = maybe_inflate(frame["body"])
                flag = frame["marker"][1]
                if flag not in (0, 1) or (flag == 1) != (inflated is not None):
                    raise ValueError(f"{path.name}: compression flag/body mismatch")
                body = inflated if inflated is not None else frame["body"]
                parsed = parse_sub_events(body)
                consumed = sum(event.get("size", 0) for event in parsed)
                if any(body[consumed:]):
                    raise ValueError(
                        f"{path.name}: nonzero unparsed decoded-frame bytes"
                    )
                decoded_body_padding[direction] += len(body) - consumed
                frame_counts[
                    f"{direction}_compressed_frames"
                    if flag
                    else f"{direction}_raw_frames"
                ] += 1
    return {
        "payload_bearing_tcp_connections": len(connection_ports),
        "admitted_connections": len(admitted),
        "excluded_connections": [
            {"reason": reason, "server_port": port, "count": count}
            for (reason, port), count in sorted(excluded.items())
        ],
        "compression": dict(sorted(frame_counts.items())),
        "compression_flag_mismatches": 0,
        "decoded_frame_zero_padding_bytes": dict(sorted(decoded_body_padding.items())),
    }


def survey_corpus(
    repo: Path, objects: Path, selected_events, selected_totals, selected_lanes
) -> dict:
    manifest = yaml.safe_load(
        (repo / "sources/pcap-1.23b/manifest.yaml").read_text(encoding="utf-8")
    )
    members = manifest["members"]
    if len(members) != 54 or len({member["file"] for member in members}) != 54:
        raise ValueError("expected 54 distinct manifest members")
    rows = []
    aggregate = Counter()
    occurrences = []
    paths = []
    prefix_string_counts = {"delegateCommand": Counter(), "delegateEvent": Counter()}
    for member in sorted(members, key=lambda row: row["file"]):
        name = member["file"]
        if Path(name).name != name:
            raise ValueError("source member must be a root-level file")
        path = objects / name
        data = path.read_bytes()
        if (
            len(data) != member["size_bytes"]
            or hashlib.sha256(data).hexdigest() != member["sha256"]
        ):
            raise ValueError(f"{name}: manifest identity mismatch")
        row = {"capture": name, "size_bytes": len(data), "sha256": member["sha256"]}
        if path.suffix.lower() not in (".pcap", ".pcapng"):
            row["status"] = "excluded-non-pcap-member"
            rows.append(row)
            continue
        paths.append(path)
        if name == CAPTURE:
            events, totals, lanes = selected_events, selected_totals, selected_lanes
        else:
            events, totals, lanes = _decode_capture(path)
        for direction in ("c2s", "s2c"):
            for key in (
                "admitted_unparsed_stream_bytes",
                "compressed_frame_inflate_failures",
                "subevent_truncations",
                "wrapped_short_inner_headers",
            ):
                if totals[f"{direction}_{key}"]:
                    raise ValueError(f"{name}: unexpected {direction} {key}")
        function_counts = Counter()
        member_prefix_counts = {
            "delegateCommand": Counter(),
            "delegateEvent": Counter(),
        }
        hits = []
        for event in events:
            app = application_bytes(event)
            if event["opcode_value"] == 0x0130:
                if len(app) < PARAMETER_OFFSET:
                    raise ValueError(f"{name}: short RunEvent application")
                function = app[0x29:PARAMETER_OFFSET].split(b"\0", 1)[0].decode("ascii")
                function_counts[function] += 1
                if function in member_prefix_counts:
                    prefix = delegate_prefix_string(
                        function,
                        app[PARAMETER_OFFSET : PARAMETER_OFFSET + PARAMETER_SIZE],
                    )
                    member_prefix_counts[function][prefix] += 1
                    prefix_string_counts[function][prefix] += 1
            if b"processPgEvent" in app:
                hits.append(event_location(event))
        occurrences.extend(hits)
        row.update(
            status="decoded-clear-game-lanes",
            lanes=lanes,
            framing=dict(totals),
            admission=capture_admission(path),
            decoder_failures={
                f"{direction}_{key}": totals[f"{direction}_{key}"]
                for direction in ("c2s", "s2c")
                for key in (
                    "compressed_frame_inflate_failures",
                    "subevent_truncations",
                    "wrapped_short_inner_headers",
                )
            },
            processPgEvent_occurrences=hits,
            all_admitted_0x0130_function_counts=dict(sorted(function_counts.items())),
            all_admitted_0x0130_delegate_prefix_string_counts={
                function: dict(sorted(counts.items()))
                for function, counts in member_prefix_counts.items()
            },
        )
        aggregate.update(totals)
        rows.append(row)
        clear_packet_cache()
    expected = [
        (CAPTURE, "main", "s2c", frame, packet)
        for frame, packet, _, _ in EXPECTED_CALLS
    ]
    actual = [
        (
            event["capture"],
            event["lane"],
            event["direction"],
            event["frame_index"],
            event["capture_packet_index"],
        )
        for event in occurrences
    ]
    if (
        actual != expected
        or len(paths) != 54
        or aggregate["lanes"] != 84
        or aggregate["s2c_discarded_trailing_stream_bytes"] != 228
        or aggregate["c2s_discarded_trailing_stream_bytes"] != 0
    ):
        raise ValueError("complete corpus reconciliation changed")
    return {
        "manifest": "sources/pcap-1.23b/manifest.yaml",
        "manifest_members": len(members),
        "pcap_members": len(paths),
        "non_pcap_members": len(members) - len(paths),
        "corpus_digest_sha256": corpus_digest(paths),
        "framing": dict(aggregate),
        "selected_occurrences": len(occurrences),
        "all_admitted_0x0130_delegate_prefix_string_counts": {
            function: dict(sorted(counts.items()))
            for function, counts in prefix_string_counts.items()
        },
        "members": rows,
        "scope": "Every manifest member is identity-checked; every PCAP member is decoded through canonical clear port-54992 game admission. Non-game TCP connections and non-PCAP members are separate exclusions. Unlisted local files are outside scope. TLS and lobby plaintext are not searched.",
    }


def exchange_row(event: dict) -> dict:
    app = application_bytes(event)
    opcode = event["opcode_value"]
    row = {
        "location": event_location(event),
        "application_size": len(app),
        "application_hex": app.hex(),
        "application_sha256": hashlib.sha256(app).hexdigest(),
    }
    if opcode == 0x012D:
        if (
            app[17:29] != b"talkDefault\0"
            or int.from_bytes(app[4:8], "little") != 0x44B00005
        ):
            raise ValueError("unexpected bounded EventStart")
        row.update(
            event_name="talkDefault",
            owner_actor_id_hex="0x44B00005",
            owner_actor_application_offset=4,
        )
    elif opcode in (0x012E, 0x0130):
        offset = 17 if opcode == 0x012E else PARAMETER_OFFSET
        parameters = app[offset : offset + PARAMETER_SIZE]
        values, end = decode_parameters(parameters)
        row.update(
            parameter_application_offset=offset,
            parameter_size=PARAMETER_SIZE,
            parameters_hex=parameters.hex(),
            decoded_parameters=values,
            end_tag_offset=end,
            application_tail_hex=app[offset + PARAMETER_SIZE :].hex(),
        )
        if opcode == 0x012E:
            row["application_byte_16"] = app[16]
        else:
            row.update(
                function=app[0x29:PARAMETER_OFFSET].split(b"\0", 1)[0].decode("ascii"),
                owner_actor_id_hex=f"0x{int.from_bytes(app[4:8], 'little'):08X}",
                owner_actor_application_offset=4,
            )
    return row


def build_exchanges(events: list[dict]) -> dict:
    # Windows are pinned observations in each direction, not merged sequence offsets.
    windows = [((5, 33), (6, 30)), ((458, 475), (490, 505))]
    result = []
    for c2s_bounds, s2c_bounds in windows:
        directions = {}
        for direction, bounds in (("c2s", c2s_bounds), ("s2c", s2c_bounds)):
            selected = []
            for event in events:
                if (
                    event["lane_index"] != 0
                    or event["direction"] != direction
                    or not bounds[0] <= event["frame_index"] <= bounds[1]
                ):
                    continue
                opcode = event["opcode_value"]
                app = application_bytes(event)
                if direction == "c2s" and opcode in (0x012D, 0x012E):
                    selected.append(exchange_row(event))
                elif (
                    direction == "s2c"
                    and opcode == 0x0130
                    and int.from_bytes(app[4:8], "little") == 0x44B00005
                ):
                    selected.append(exchange_row(event))
                elif (
                    direction == "s2c"
                    and opcode == 0x0131
                    and app[9:21] == b"talkDefault\0"
                ):
                    selected.append(exchange_row(event))
            directions[direction] = selected
        result.append({"owner_actor_id_hex": "0x44B00005", "directions": directions})
    first, second = [window["directions"] for window in result]
    if [
        [row["location"]["capture_packet_index"] for row in window[direction]]
        for window in (first, second)
        for direction in ("c2s", "s2c")
    ] != [
        [16, 28, 35, 43, 75, 86, 90],
        [19, 30, 38, 49, 79, 89, 93],
        [1698, 1722, 1728, 1747, 1752],
        [1701, 1724, 1734, 1751, 1758],
    ]:
        raise ValueError("bounded exchange locators changed")
    comparisons = []
    for label, left, right, prefix_size in (
        ("EventStart", first["c2s"][0], second["c2s"][0], 184),
        ("switchEvent", first["s2c"][0], second["s2c"][0], 144),
        ("welcomeTalk", first["s2c"][1], second["s2c"][1], 144),
        ("integer-result-EventUpdate", first["c2s"][1], second["c2s"][1], 81),
    ):
        a, b = (
            bytes.fromhex(left["application_hex"]),
            bytes.fromhex(right["application_hex"]),
        )
        if a[:prefix_size] != b[:prefix_size] or (
            label == "integer-result-EventUpdate" and a[81:] == b[81:]
        ):
            raise ValueError("bounded exchange payload comparison changed")
        comparisons.append(
            {
                "comparison": label,
                "capture_packet_indexes": [
                    left["location"]["capture_packet_index"],
                    right["location"]["capture_packet_index"],
                ],
                "equal_application_prefix_size": prefix_size,
                "equal_prefix_sha256": hashlib.sha256(a[:prefix_size]).hexdigest(),
                "complete_application_equal": a == b,
                "remaining_application_hex": [
                    a[prefix_size:].hex(),
                    b[prefix_size:].hex(),
                ],
            }
        )
    for window in (first, second):
        if [
            (value["type"], value["value"])
            for value in window["c2s"][1]["decoded_parameters"]
        ] != [("integer", 0), ("integer", 2)]:
            raise ValueError("unexpected EventUpdate integer results")
        if any(
            [(value["type"], value["value"]) for value in row["decoded_parameters"]]
            != [("nil", None)]
            for row in window["c2s"][2:]
        ):
            raise ValueError("unexpected bounded nil result")
    return {
        "schema_version": 1,
        "study": STUDY,
        "capture": CAPTURE,
        "windows": result,
        "comparisons": comparisons,
        "association": "Each direction is in reconstructed lane-0 stream order. The two explicit windows retain every c2s EventStart/EventUpdate and owner-matching s2c RunEvent, plus the talkDefault end. EventUpdate carries no owner field identified here; membership is bounded context, not a proved response/callback pairing.",
        "packet_provenance": "Capture packet indexes identify earliest frame-completion packets. Cross-direction packet comparisons describe captured provenance, not the server's receive or execution order.",
        "producer_boundary": "processPgEvent and its two integers are observed on server-to-client 0x0130. The capture does not expose server code, server state, a source-column selector, or a binding from owner 0x44B00005 to a client-data actor class.",
    }


def build_progression(events: list[dict]) -> dict:
    """Retain selected intervening calls and exact synchronized field writes."""

    def selected(direction: str, frame: int, subevent: int, packet: int) -> dict:
        matches = [
            event
            for event in events
            if event["lane_index"] == 0
            and event["lane"] == "main"
            and event["direction"] == direction
            and event["frame_index"] == frame
            and event["subevent_index"] == subevent
        ]
        if len(matches) != 1 or matches[0]["capture_packet_index"] != packet:
            raise ValueError("progression locator changed")
        event = matches[0]
        if (
            event["transport_source_actor_id"] != 0x029B2941
            or event["transport_target_actor_id"] != 0x029B2941
        ):
            raise ValueError("progression transport actor changed")
        return event

    command_calls = []
    for frame, subevent, packet, method, integers in (
        (58, 0, 186, "confirmLeve", [120202, 2, 8030420, 0, 5, 1, 0]),
        (195, 2, 658, "askContinueLocalleve", [120202, 8030420, 1, 3, 4]),
        (362, 2, 1240, "askContinueLocalleve", [120202, 8030420, 2, 3, 3]),
        (464, 2, 1581, "askContinueLocalleve", [120202, 8030420, 3, 3, 2]),
    ):
        event = selected("s2c", frame, subevent, packet)
        app = application_bytes(event)
        if event["opcode_value"] != 0x0130 or len(app) != 144:
            raise ValueError("progression command envelope changed")
        row = exchange_row(event)
        if (
            row["function"] != "delegateCommand"
            or row["owner_actor_id_hex"] != "0xA0F055F1"
            or [(item["type"], item["value"]) for item in row["decoded_parameters"]]
            != [
                ("actor", 0xA0F4E203),
                ("string", method),
                ("actor", 0xA0F055F1),
                *[("integer", value) for value in integers],
            ]
        ):
            raise ValueError("progression command parameters changed")
        command_calls.append(row)

    selection = selected("c2s", 57, 1, 184)
    if selection["opcode_value"] != 0x012E:
        raise ValueError("craft selection opcode changed")
    selection_row = exchange_row(selection)
    if [
        (item["type"], item["value"]) for item in selection_row["decoded_parameters"]
    ] != [("actor", 0xA0F1D58A)]:
        raise ValueError("craft selection actor changed")

    field_names = {
        "0xcf97c045": "work.guildleveChecked[8]",
        "0x996ebb68": "work.guildleveDone[8]",
        "0x4f5efe11": "work.guildleveId[8]",
        "0x3e8a7bb7": "playerWork.questGuildleve[0]",
    }
    property_writes = []
    for frame, subevent, packet, expected in (
        (29, 0, 91, {"0xcf97c045": (1, 1)}),
        (461, 18, 1576, {"0x996ebb68": (1, 1)}),
        (
            503,
            0,
            1751,
            {
                "0x3e8a7bb7": (4, 0),
                "0x4f5efe11": (2, 0),
                "0x996ebb68": (1, 0),
                "0xcf97c045": (1, 0),
            },
        ),
    ):
        event = selected("s2c", frame, subevent, packet)
        app = application_bytes(event)
        if event["opcode_value"] != 0x0137 or len(app) != 136:
            raise ValueError("progression property envelope changed")
        records, declared, _, consumed = parse_records(app)
        if consumed != declared + 1 or any(app[consumed:]):
            raise ValueError("progression property bounds changed")
        retained = []
        for record in records:
            prop_hash = record["property_hash"]
            if prop_hash not in field_names:
                continue
            offset = record["stream_offset"]
            width = record["value_width"]
            record.update(
                field_name=field_names[prop_hash],
                record_application_offset=offset,
                hash_application_offset=offset + 1,
                value_application_offset=offset + 5,
                record_hex=app[offset : offset + 5 + width].hex(),
            )
            retained.append(record)
        if {
            record["property_hash"]: (record["value_width"], record["value_u_le"])
            for record in retained
        } != expected:
            raise ValueError("progression property values changed")
        property_writes.append(
            {
                "location": event_location(event),
                "application_size": len(app),
                "application_sha256": hashlib.sha256(app).hexdigest(),
                "application_hex": app.hex(),
                "declared_stream_bytes": declared,
                "selected_records": retained,
            }
        )

    attention_parameters = []
    for frame, subevent, packet, integers in (
        (191, 7, 648, [40119, 120202, 1, 3]),
        (357, 7, 1230, [40119, 120202, 2, 3]),
        (461, 14, 1576, [40121, 120202]),
    ):
        event = selected("s2c", frame, subevent, packet)
        app = application_bytes(event)
        if event["opcode_value"] != 0x0133 or len(app) != 192:
            raise ValueError("progression GenericData envelope changed")
        # These selected streams end within 64 bytes and have only zero padding.
        values, end = decode_parameters(app[:64])
        if any(app[end + 1 :]) or [
            (item["type"], item["value"]) for item in values
        ] != [
            ("string", "attention"),
            ("actor", 0x5FF80001),
            ("string", ""),
            *[("integer", value) for value in integers],
        ]:
            raise ValueError("progression GenericData parameters changed")
        attention_parameters.append(
            {
                "location": event_location(event),
                "application_size": len(app),
                "application_sha256": hashlib.sha256(app).hexdigest(),
                "parameter_application_offset": 0,
                "parameter_bytes_through_end_hex": app[: end + 1].hex(),
                "decoded_parameters": values,
                "end_tag_offset": end,
                "zero_padding_size": len(app) - end - 1,
            }
        )
    all_properties = [
        event
        for event in events
        if event["lane_index"] == 0
        and event["direction"] == "s2c"
        and event["opcode_value"] == 0x0137
    ]
    slot_id_values = [
        record["value_u_le"]
        for event in all_properties
        for record in parse_records(application_bytes(event))[0]
        if record["property_hash"] == "0x4f5efe11"
    ]
    if slot_id_values != [0]:
        raise ValueError("progression slot-ID baseline changed")
    return {
        "schema_version": 1,
        "study": STUDY,
        "input": {
            "source": "pcap-1.23b",
            "capture": CAPTURE,
            "size_bytes": CAPTURE_SIZE,
            "sha256": CAPTURE_SHA256,
            "manifest": "sources/pcap-1.23b/manifest.yaml",
        },
        "command_calls": command_calls,
        "craft_selection_input": selection_row,
        "player_property_writes": property_writes,
        "quest_keyed_attention_parameters": attention_parameters,
        "slot_id_coverage": {
            "main_s2c_property_packets_examined": len(all_properties),
            "guildleveId_8_values_in_stream_order": slot_id_values,
        },
        "property_name_interpretation": {
            "citation": "xivl-client-structs:manifests/gam_hash_names.json",
            "sha256": "4c6626aaec0569e8e857ae4d25ddd186614d8843c50b91904c4ac617283d2ca3",
            "qualification": "Exact backward MurmurHash2 name-to-hash matches. Target markers retain separate stream context. Both transport actor fields equal the player ID in these selected writes.",
        },
        "boundary": "Selected calls and writes retain direction-local order and earliest frame-completion packet provenance. The recording has no nonzero guildleveId[8] baseline identifying its quest. The adjacent 120202 calls do not independently bind slot 8 to that quest, establish a delivery request, expose server execution or a source-column selector, or prove that the done write selected text 368. GenericData rows retain typed arguments without assigning a text bank or server rule.",
    }


def build_replies(events: list[dict]) -> dict:
    """Retain selected craft calls with the client update that follows each."""
    main = [event for event in events if event["lane_index"] == 0]
    calls = {}
    for event in main:
        app = application_bytes(event)
        if event["direction"] == "s2c" and event["opcode_value"] == 0x0130:
            if app[0x29:PARAMETER_OFFSET].split(b"\0", 1)[0] == b"delegateCommand":
                calls[event["capture_packet_index"]] = event
    updates = sorted(
        (
            event
            for event in main
            if event["direction"] == "c2s" and event["opcode_value"] == 0x012E
        ),
        key=lambda event: event["capture_packet_index"],
    )

    def retained(event: dict, offset: int) -> tuple[dict, bytes, list]:
        app = application_bytes(event)
        parameters = app[offset : offset + PARAMETER_SIZE]
        values, end = decode_parameters(parameters)
        row = {
            "location": event_location(event),
            "application_size": len(app),
            "application_sha256": hashlib.sha256(app).hexdigest(),
            "parameter_application_offset": offset,
            "decoded_parameters": values,
            "end_tag_offset": end,
        }
        return row, app, [value["value"] for value in values]

    exchanges = []
    for call_packet, update_packet, method, client_values in EXPECTED_REPLIES:
        following = next(
            event for event in updates if event["capture_packet_index"] > call_packet
        )
        if (
            following["capture_packet_index"] != update_packet
            or call_packet not in calls
            or any(call_packet < packet < update_packet for packet in calls)
        ):
            raise ValueError("craft update association changed")
        call, app, supplied = retained(calls[call_packet], PARAMETER_OFFSET)
        if int.from_bytes(app[4:8], "little") != 0xA0F055F1 or supplied[:3] != [
            0xA0F4E203,
            method,
            0xA0F055F1,
        ]:
            raise ValueError("craft call prefix changed")
        call.update(method=method, owner_actor_id_hex="0xA0F055F1")
        update, app, observed = retained(following, 17)
        crc = zlib.crc32(app[17 : 17 + PARAMETER_SIZE])
        # Compare types too: True == 1 would hide a boolean/integer swap.
        if [(type(value), value) for value in observed] != [
            (type(value), value) for value in client_values
        ]:
            raise ValueError("craft update values changed")
        if (
            len(app) != 88
            or int.from_bytes(app[0:4], "little") != 0x029B2941
            or int.from_bytes(app[4:8], "little") != 0x25800000
            or any(app[8:12])
            or int.from_bytes(app[12:16], "little") != crc
            or app[16] != 0
        ):
            raise ValueError("craft update header changed")
        update.update(
            trigger_actor_id_hex="0x029B2941",
            server_codes_hex="0x25800000",
            application_byte_16=app[16],
            parameter_crc32_hex=f"0x{crc:08X}",
        )
        exchanges.append({"server_call": call, "client_update": update})
    selection = [
        row
        for row in exchanges
        if row["server_call"]["location"]["capture_packet_index"] == 201
    ][0]
    supplied, chosen = (
        [value["value"] for value in selection[side]["decoded_parameters"]]
        for side in ("server_call", "client_update")
    )
    # The call has a three-value delegate prefix before its integer and boolean.
    if supplied[5:] != chosen[2:]:
        raise ValueError("supplied and returned integer positions differ")
    start_packets = [
        packet
        for packet, event in sorted(calls.items())
        if application_bytes(event)[PARAMETER_OFFSET + 5 :].startswith(b"\x02start\0")
    ]
    if start_packets != [128, 201, 1597]:
        raise ValueError("start call census changed")
    return {
        "schema_version": 1,
        "study": STUDY,
        "input": {
            "source": "pcap-1.23b",
            "capture": CAPTURE,
            "size_bytes": CAPTURE_SIZE,
            "sha256": CAPTURE_SHA256,
            "manifest": "sources/pcap-1.23b/manifest.yaml",
        },
        "exchanges": exchanges,
        "main_s2c_start_call_packets": start_packets,
        "association": "Each client_update is the first main-lane c2s 0x012E whose frame-completion packet follows that of the server_call, with no other delegateCommand call completing between them. 0x012E carries no method name or owner identified here, so the join is capture-order context, not a proved callback pairing.",
        "boundary": "Values are typed wire observations. Their meaning as menu results, slot selections or item references is not established by this capture.",
    }


def build_continuations(events: list[dict]) -> dict:
    """Retain the delegated calls that follow each continue prompt reply."""
    main = [event for event in events if event["lane_index"] == 0]
    calls = sorted(
        (
            event
            for event in main
            if event["direction"] == "s2c"
            and event["opcode_value"] == 0x0130
            and application_bytes(event)[0x29:PARAMETER_OFFSET].split(b"\0", 1)[0]
            == b"delegateCommand"
        ),
        key=lambda event: event["capture_packet_index"],
    )
    updates = sorted(
        (
            event
            for event in main
            if event["direction"] == "c2s" and event["opcode_value"] == 0x012E
        ),
        key=lambda event: event["capture_packet_index"],
    )

    def typed(event: dict, offset: int) -> list:
        app = application_bytes(event)
        values, _ = decode_parameters(app[offset : offset + PARAMETER_SIZE])
        return [(type(row["value"]), row["value"]) for row in values]

    def expect(values: list) -> list:
        return [(type(value), value) for value in values]

    def locator(event: dict) -> dict:
        return {
            key: event[key]
            for key in ("frame_index", "subevent_index", "capture_packet_index")
        }

    def following_update(packet: int) -> dict:
        return next(row for row in updates if row["capture_packet_index"] > packet)

    prompts = []
    for prompt_packet, reply, expected in EXPECTED_CONTINUATIONS:
        index = next(
            i
            for i, event in enumerate(calls)
            if event["capture_packet_index"] == prompt_packet
        )
        prompt = calls[index]
        if typed(prompt, PARAMETER_OFFSET)[1] != (str, "askContinueLocalleve"):
            raise ValueError("continue prompt call changed")
        answer = following_update(prompt_packet)
        if typed(answer, 17) != expect(reply):
            raise ValueError("continue prompt reply changed")
        following = []
        for event, row in zip(calls[index + 1 :], expected):
            packet, method, supplied, update_packet, client = row
            observed = typed(event, PARAMETER_OFFSET)
            update = following_update(packet)
            if (
                event["capture_packet_index"] != packet
                or observed != expect([0xA0F4E203, method, 0xA0F055F1, *supplied])
                or update["capture_packet_index"] != update_packet
                or typed(update, 17) != expect(client)
            ):
                raise ValueError("call after continue prompt changed")
            following.append(
                {
                    "method": method,
                    "server_call": locator(event),
                    "call_parameters": supplied,
                    "client_update": locator(update),
                    "client_parameters": client,
                }
            )
        if len(following) != len(expected):
            raise ValueError("call after continue prompt is absent")
        prompts.append(
            {
                "prompt_call": locator(prompt),
                "reply_update": locator(answer),
                "reply_parameters": reply,
                "following_calls": following,
            }
        )
    ends = [
        event
        for event in main
        if event["direction"] == "s2c"
        and event["opcode_value"] == 0x0131
        and event["capture_packet_index"] > 1581
    ]
    end = min(ends, key=lambda event: event["capture_packet_index"])
    if end["capture_packet_index"] != 1664 or any(
        1597 < event["capture_packet_index"] < 1664 for event in calls
    ):
        raise ValueError("event end after the last prompt changed")
    if application_bytes(end)[9:26] != b"commandJudgeMode\0":
        raise ValueError("ended event name changed")
    return {
        "schema_version": 1,
        "study": STUDY,
        "input": {
            "source": "pcap-1.23b",
            "capture": CAPTURE,
            "size_bytes": CAPTURE_SIZE,
            "sha256": CAPTURE_SHA256,
            "manifest": "sources/pcap-1.23b/manifest.yaml",
        },
        "prompts": prompts,
        "event_end_after_last_prompt": {
            "opcode": "0x0131",
            "event_name": "commandJudgeMode",
            **locator(end),
        },
        "association": "Calls are consecutive main-lane s2c 0x0130 delegateCommand calls in capture order. Each update is the first main-lane c2s 0x012E whose frame-completion packet follows. The join is capture-order context, not a proved callback pairing.",
        "boundary": "Values are typed wire observations. The capture does not name the menu choice that a reply value stands for or expose the server rule.",
    }


def build_outputs(path: Path, repo: Path = REPO_ROOT) -> dict[str, bytes]:
    data = path.read_bytes()
    if len(data) != CAPTURE_SIZE or hashlib.sha256(data).hexdigest() != CAPTURE_SHA256:
        raise ValueError(f"{CAPTURE} identity mismatch")
    events, totals, lanes = _decode_capture(path)
    if dict(totals) != EXPECTED_TOTALS or lanes != {"chat": 1, "main": 1}:
        raise ValueError("unexpected capture framing or lane accounting")
    calls = []
    function_counts = Counter()
    for event in events:
        application = event.get("sub_body", b"")[
            INNER_HEADER_LEN + GAME_MESSAGE_PREAMBLE_LEN :
        ]
        if event["opcode_value"] == 0x0130:
            function = (
                application[0x29:PARAMETER_OFFSET].split(b"\0", 1)[0].decode("ascii")
            )
            function_counts[function] += 1
        if b"processPgEvent" not in application:
            continue
        if (
            event["opcode_value"] != 0x0130
            or event["lane_index"] != 0
            or event["lane"] != "main"
            or event["direction"] != "s2c"
            or event["subevent_index"] != 0
            or function != "delegateEvent"
            or len(application) != 144
            or int.from_bytes(application[4:8], "little") != 0x44B00005
        ):
            raise ValueError("unexpected processPgEvent envelope")
        parameters = application[PARAMETER_OFFSET : PARAMETER_OFFSET + PARAMETER_SIZE]
        values, end_offset = decode_parameters(parameters)
        observed = [(value["type"], value["value"]) for value in values]
        if observed[:3] != [
            ("actor", 0x029B2941),
            ("actor", 0xA0F1D58A),
            ("string", "processPgEvent"),
        ]:
            raise ValueError("unexpected delegate actors or method")
        if [value["type"] for value in values] != [
            "actor",
            "actor",
            "string",
            "integer",
            "integer",
            "nil",
            "nil",
        ] or end_offset != 38:
            raise ValueError("unexpected typed argument shape")
        if values[3]["tag_offset"] != 26 or values[3]["value_offset"] != 27:
            raise ValueError("unexpected first integer offset")
        location = {key: value for key, value in event.items() if key != "sub_body"}
        location["opcode"] = f"0x{location.pop('opcode_value'):04X}"
        calls.append(
            {
                "location": location,
                "function": function,
                "owner_actor_id_hex": f"0x{int.from_bytes(application[4:8], 'little'):08X}",
                "owner_actor_application_offset": 4,
                "application_prefix_hex": application[:0x29].hex(),
                "application_size": len(application),
                "application_sha256": hashlib.sha256(application).hexdigest(),
                "parameter_application_offset": PARAMETER_OFFSET,
                "parameter_size": PARAMETER_SIZE,
                "parameters_hex": parameters.hex(),
                "parameters_sha256": hashlib.sha256(parameters).hexdigest(),
                "decoded_parameters": values,
                "end_tag_offset": end_offset,
                "zero_padding_size": PARAMETER_SIZE - end_offset - 1,
                "application_tail_hex": application[
                    PARAMETER_OFFSET + PARAMETER_SIZE :
                ].hex(),
            }
        )
    observed_calls = [
        (
            row["location"]["frame_index"],
            row["location"]["capture_packet_index"],
            row["decoded_parameters"][3]["value"],
            row["decoded_parameters"][4]["value"],
        )
        for row in calls
    ]
    if observed_calls != EXPECTED_CALLS:
        raise ValueError("three expected call observations differ")
    accounting = {
        "schema_version": 1,
        "study": STUDY,
        "input": {
            "source": "pcap-1.23b",
            "capture": CAPTURE,
            "sha256": CAPTURE_SHA256,
            "size_bytes": CAPTURE_SIZE,
            "manifest": "sources/pcap-1.23b/manifest.yaml",
        },
        "framing": dict(totals),
        "lanes": lanes,
        "all_admitted_0x0130_function_counts": dict(sorted(function_counts.items())),
        "selected_calls": len(calls),
        "selection": "Every admitted application payload containing the ASCII processPgEvent literal, required to be a main s2c 0x0130 delegateEvent call.",
        "index_convention": "Lane, frame, subevent and direction-event indexes are zero-based; capture packet indexes are one-based. Frame stream offsets are wire bytes; subevent offsets are decoded-frame-body bytes. Parameter offsets are relative to the 64-byte block.",
        "packet_locator": "The earliest captured packet that completes the outer frame in reconstructed TCP sequence space.",
        "boundary": "The complete manifest-admitted clear-game corpus is censused. Exchange order is per connection direction; packet provenance does not prove server causality. Client-data source-column selection remains unestablished.",
        "consumer_interpretation": {
            "citation": "xivl-client-scripts:docs/passivegl-craft-columns.md#supplied-dialogue-consumer",
            "qualification": "Raw bytecode establishes text-ID and scheduler positional use, not runtime scheduler execution or source-column selection.",
        },
        "corpus": survey_corpus(repo, path.parent, events, totals, lanes),
    }
    return {
        name: (json.dumps(value, indent=2) + "\n").encode("ascii")
        for name, value in {
            "calls.json": calls,
            "accounting.json": accounting,
            "exchanges.json": build_exchanges(events),
            "progression.json": build_progression(events),
            "replies.json": build_replies(events),
            "continuations.json": build_continuations(events),
        }.items()
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO_ROOT)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    capture = (
        Path(
            os.environ.get(
                "XIVL_PCAP_OBJECTS_DIR", str(args.repo / "sources/pcap-1.23b/objects")
            )
        )
        / CAPTURE
    )
    out = args.out_dir or args.repo / "studies" / STUDY / "derived"
    outputs = build_outputs(capture, args.repo)
    if args.check:
        stale = [
            name
            for name, content in outputs.items()
            if not (out / name).is_file() or (out / name).read_bytes() != content
        ]
        if stale:
            raise ValueError("stale study products: " + ", ".join(stale))
    else:
        out.mkdir(parents=True, exist_ok=True)
        for name, content in outputs.items():
            (out / name).write_bytes(content)
    print(
        f"{STUDY}: {'verified' if args.check else 'generated'} {len(outputs)} products"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
