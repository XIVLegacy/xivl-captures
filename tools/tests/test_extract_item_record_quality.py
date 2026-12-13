import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extractors"))

import extract_item_record_quality as module  # noqa: E402


def record(instance, catalog, quality, block=None):
    data = bytearray(0x70)
    data[0:8] = instance.to_bytes(8, "little")
    data[12:16] = catalog.to_bytes(4, "little")
    data[0x28] = quality
    if block is not None:
        data[0x29] = 1
        data[0x2A:0x6A] = block
    return bytes(data)


def block(quality):
    data = bytearray(64)
    data[14:18] = bytes([quality]) * 4
    return bytes(data)


class ItemRecordQualityTests(unittest.TestCase):
    def test_empty_slots_are_skipped_and_fields_are_read(self):
        app = record(7, 3_010_003, 2, block(2)) + record(0, 0, 0) * 6
        app += record(9, 1_000_001, 1) + bytes(8)
        rows = module.parse_records(app, 0x149)
        self.assertEqual(
            [module.classify(r) for r in rows],
            [(2, 1, 2, (2, 2, 2)), (1, 0, None, None)],
        )

    def test_repeats_count_once_as_instances(self):
        app = record(7, 3_010_003, 2, block(2))
        rows = module.parse_records(app, 0x148) * 2
        self.assertEqual(
            [(r["records"], r["distinct_instances"]) for r in module.tally(rows)],
            [(2, 1)],
        )

    def test_consumable_summary_flags_unnamed_bytes(self):
        dirty = bytearray(block(1))
        dirty[0] = 3
        app = record(7, 3_010_003, 1, bytes(dirty))
        summary = module.consumable_blocks(module.parse_records(app, 0x148))
        self.assertEqual(summary["records_with_other_nonzero_bytes"], 1)
        self.assertEqual(summary["use_values"], [0])

    def test_short_packet_is_refused(self):
        with self.assertRaises(ValueError):
            module.parse_records(bytes(0x6F), 0x148)


if __name__ == "__main__":
    unittest.main()
