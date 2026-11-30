import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extractors"))

import extract_seam_self_blocks as module  # noqa: E402

SELF = 1
SYSTEM = 2


def event(direction, opcode, packet, app=b"", actor=SELF, subevent=0):
    return {
        "connection": 0,
        "direction": direction,
        "opcode": opcode,
        "capture_packet": packet,
        "frame": packet,
        "subevent": subevent,
        "time_us": packet * 1_000_000,
        "source_actor": actor,
        "destination_actor": SELF,
        "app": app,
    }


def position(payload_04, kind, flag):
    app = bytearray(40)
    struct.pack_into("<I", app, 4, payload_04)
    struct.pack_into("<HH", app, 0x24, kind, flag)
    return bytes(app)


def bracket(packet, app):
    return [
        event("s2c", 0x00CA, packet, subevent=1),
        event("s2c", 0x00CE, packet, app, subevent=2),
        event("s2c", 0x00CC, packet, subevent=3),
    ]


SET_MAP = struct.pack("<IIII", 103, 150, 40, 0)


class SeamSelfBlockTests(unittest.TestCase):
    def test_block_without_warp_record_collects_its_window(self):
        rows = module.blocks(
            [event("s2c", 0x0005, 10, SET_MAP, actor=SYSTEM)]
            + bracket(10, position(0, 1, 0))
            + [
                event("c2s", 0x00CA, 11),
                event("s2c", 0x00E2, 20, struct.pack("<II", 15, 0)),
                event("c2s", 0x0007, 21, bytes(8)),
            ]
        )
        (row,) = rows
        self.assertEqual(row["class"], "set_map_without_00e2")
        self.assertEqual((row["payload_04"], row["type"]), ("0x00000000", 1))
        self.assertEqual(row["bracket_00ca"]["capture_packet"], 10)
        self.assertEqual(row["client_00ca_in_window"], 1)
        self.assertEqual(row["client_0007_in_window"], [])
        self.assertEqual(row["window_ends_at"]["capture_packet"], 20)

    def test_warp_record_changes_the_class_and_keeps_the_report(self):
        end = struct.pack("<II", 0, module.ARRIVAL_END)
        rows = module.blocks(
            [
                event("s2c", 0x00E2, 5, struct.pack("<II", 2, 0)),
                event("s2c", 0x0005, 10, SET_MAP, actor=SYSTEM),
            ]
            + bracket(10, position(module.ARRIVAL_END, 2, 1))
            + [event("c2s", 0x0007, 12, end)]
        )
        (row,) = rows
        self.assertEqual(row["class"], "set_map_after_00e2")
        self.assertEqual(
            [e["payload_04"] for e in row["client_0007_in_window"]], ["0xFFFFFFFF"]
        )

    def test_other_actor_block_is_not_a_row(self):
        other = event("s2c", 0x00CE, 3, position(0, 1, 0), actor=SYSTEM)
        self.assertEqual(module.blocks([other]), [])


if __name__ == "__main__":
    unittest.main()
