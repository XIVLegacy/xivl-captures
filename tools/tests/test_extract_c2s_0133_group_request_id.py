import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "extractors"))

import extract_c2s_0133_group_request_id as module  # noqa: E402

# Synthetic ids. The first has a printable high byte, the second does not.
PRINTABLE_HIGH = bytes.fromhex("0102000000000025")
BINARY_HIGH = bytes.fromhex("0102000000000080")


def request(group):
    return {
        "connection": 0,
        "capture_packet": 5,
        "app": group + b"/_init" + bytes(26),
    }


def header(group, packet=4, connection=0):
    app = bytearray(120)
    app[0x28:0x30] = group
    app[48:52] = (10002).to_bytes(4, "little")
    return {"connection": connection, "capture_packet": packet, "app": bytes(app)}


class GroupRequestIdTests(unittest.TestCase):
    def test_full_id_is_not_a_masked_match(self):
        row = module.relate(request(PRINTABLE_HIGH), [header(PRINTABLE_HIGH)])
        self.assertTrue(row["full_at_28"])
        self.assertFalse(row["full_at_18"])
        self.assertFalse(row["masked_equal"])
        self.assertTrue(row["tail_is_init"])
        self.assertEqual((row["group_type"], row["high_byte"]), (10002, 0x25))

    def test_cleared_high_bits_match_only_after_mask(self):
        cleared = bytes.fromhex("0102000000000000")
        row = module.relate(request(cleared), [header(PRINTABLE_HIGH)])
        self.assertTrue(row["masked_only"])
        self.assertTrue(row["low_56_other_high_byte"])
        self.assertFalse(row["full_at_28"])

    def test_later_or_foreign_header_does_not_match(self):
        headers = [
            header(BINARY_HIGH, packet=5),
            header(BINARY_HIGH, connection=1),
        ]
        self.assertFalse(module.relate(request(BINARY_HIGH), headers)["full_at_28"])

    def test_sampler_scrub_takes_a_printable_high_byte_with_the_text(self):
        for group, first in ((PRINTABLE_HIGH, 7), (BINARY_HIGH, 8)):
            raw = bytes(16) + request(group)["app"]
            self.assertEqual(module.scrubbed_offsets(raw), list(range(first, 14)))


if __name__ == "__main__":
    unittest.main()
