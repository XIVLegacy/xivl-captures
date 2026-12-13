# Item Record Quality and Modifier Block

This study relates the quality byte of a server item record to the modifier
block in the same record. It covers every occupied record of the
server-to-client `0x0148` through `0x014C` messages in the 54 captures of
`pcap-1.23b`. Evidence class: packet-capture.

Offsets are relative to the `0x70`-byte item record. The quality byte is at
`0x28`, the modifier-present flag at `0x29`, and the 64-byte block starts at
`0x2A`. Block offset 14 is the main quality and offsets 15 through 17 are the
three sub quality bytes, as
[the client work layout](https://github.com/XIVLegacy/xivl-decomp/blob/main/docs/script/item-modifier-work.md)
names them.

## Findings

The corpus holds 2982 occupied records for 243 distinct instances. An
instance is a pair of instance id and catalog id. Captures repeat the same
inventory, so instance counts are the narrower measure.

| Record quality | Block present | Main and sub quality | Records | Instances |
| ---: | --- | --- | ---: | ---: |
| 1 | no | none | 372 | 30 |
| 1 | yes | 1 | 2261 | 186 |
| 2 | yes | 2 | 349 | 27 |

- Every record with a quality byte of 2 carries the block. No record has a
  quality above 1 without it.
- In every record with a block, the main quality byte and the three sub
  quality bytes all equal the record quality byte.
- All 930 records with a catalog id from 3000000 to 3099999 carry the block,
  at quality 1 as well. In those blocks the only nonzero fields besides the
  quality bytes are the two-byte `use` field at offset 4, with values 0 and 1.
- Fifteen of those catalog ids occur at quality 2.
- Records without a block all have a catalog id below 3000000.

The [client work layout](https://github.com/XIVLegacy/xivl-decomp/blob/main/docs/script/item-modifier-work.md)
shows that a record without a block leaves the item's work bytes as they
were. It does not make the client read the quality byte at `0x28` as the main
quality.

## Reproduction and limits

Run `python tools/extractors/extract_item_record_quality.py` with the captures
restored. Add `--check` to compare bytes. `--check --public-shape` checks input
pins and retained accounting without capture bytes.

The [accounting](derived/accounting.json) holds counts by field values, catalog
id range and capture, plus the consumable catalog ids seen at quality 2. It
carries no instance id, actor id, or timestamp.

The captures come from a small set of characters. They do not establish how a
server chose the flag, which catalog ids can lack a block, or what a client
shows for a record that breaks the pattern.
