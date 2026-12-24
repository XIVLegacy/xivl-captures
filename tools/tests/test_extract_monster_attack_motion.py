import importlib.util
import struct
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "extractors" / "extract_monster_attack_motion.py"
sys.path.insert(0, str(SCRIPT.parent))
SPEC = importlib.util.spec_from_file_location("extract_monster_attack_motion", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

MONSTER = 0x44440001
UNNAMED = 0x44440002
PLAYER = 0x11110001


def move(x, rotation, state):
    app = bytearray(48)
    struct.pack_into("<ffff", app, 8, x, 0.0, 0.0, rotation)
    struct.pack_into("<H", app, 24, state)
    return bytes(app)


def result(command, animation=0x11001000):
    app = bytearray(88)
    struct.pack_into("<I", app, 4, animation)
    struct.pack_into("<H", app, 0x24, command)
    return bytes(app)


def rec(frame, stamp, op, app, src=MONSTER):
    return {
        "lane": 0,
        "direction": "s2c",
        "frame": frame,
        "sub": 0,
        "packet": frame + 1,
        "time_us": stamp * 2000,
        "stamp": stamp,
        "src": src,
        "op": op,
        "app": app,
    }


class MonsterAttackMotionTests(unittest.TestCase):
    def test_admission_needs_class_path_or_shared_command(self):
        records = [
            rec(0, 0, 0x00CC, b"/Chara/Npc/Monster/Synthetic"),
            rec(1, 1, 0x0139, result(23005), UNNAMED),
            rec(2, 2, 0x0139, result(22104), PLAYER),
        ]
        self.assertEqual(
            MODULE.admit(records, {23005}),
            {(0, MONSTER): "class-path", (0, UNNAMED): "shared-command"},
        )

    def test_attack_join_and_change_spacing(self):
        stream = [
            rec(0, 0, 0x00CF, move(1.0, 0.0, 0)),
            rec(1, 1000, 0x00CF, move(1.0, 1.0, 2)),
            rec(2, 1040, 0x0139, result(23005)),
            rec(3, 2000, 0x00CF, move(3.0, 1.0, 2)),
            rec(4, 3000, 0x00CF, move(3.0, 1.0, 2)),
            rec(5, 3500, 0x00CF, move(3.5, 1.0, 2)),
            rec(6, 5600, 0x0139, result(23003)),
        ]
        label = {"capture": "x", "monster": "m01", "admission": "class-path"}
        attacks, steps = MODULE.actor_rows(stream, label, Counter())
        first = attacks[0]
        self.assertEqual(
            (first["prior_lead_ms"], first["prior_lead_capture_ms"]), (40, 80)
        )
        self.assertEqual(
            (first["prior_position"], first["prior_rotation"]), ("same", "changed")
        )
        self.assertEqual(
            (first["next_change_ms"], first["next_change_distance"]), (960, "2.000")
        )
        self.assertEqual(
            (first["next_auto_ms"], first["change_before_next_auto"]), (4560, 1)
        )
        self.assertEqual(
            [
                (r["since_previous_change_ms"], r["auto_since_previous_change"])
                for r in steps
                if r["position"] == "changed"
            ],
            [("", ""), (1500, 0)],
        )

    def test_retained_products_match_their_rows(self):
        self.assertEqual(MODULE.validate_public_shape(), 0)


if __name__ == "__main__":
    unittest.main()
