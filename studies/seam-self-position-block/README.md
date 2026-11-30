# Self Position Block at Map Changes

This study lists every server-to-client `0x00CE` whose source actor equals
its destination actor in the 54 captures of `pcap-1.23b`. For each one it
records the map and actor records before it and the client `0x0007` and
`0x00CA` records after it. Fields come from capture bytes, before any text
scrubbing. [Payload samples](../../derived/payload_samples.json) are not an
input. Evidence class: packet-capture. Capture file hashes are the `inputs` of
the [accounting](derived/accounting.json) and equal the
[source manifest](../../sources/pcap-1.23b/manifest.yaml).

Offsets are application offsets. A locator is the connection, the one-based
captured TCP packet that completes the outer frame, the zero-based outer frame
in that direction, and the zero-based subevent.

## Classes

A class depends only on the records before the block. It does not depend on
the `0x00CE` fields or on any client record. The `initial_entry` condition
looks back to the connection start, and it is tested first. In the other three
classes, "earlier" means since the previous self `0x00CE` on the connection, or
since the connection start when there is none.

| Class | Preceding records |
| --- | --- |
| `initial_entry` | An s2c `0x0002` from the self actor anywhere before the block on the connection |
| `set_map_after_00e2` | An earlier SetMap `0x0005` and an earlier self `0x00E2` |
| `set_map_without_00e2` | An earlier SetMap and no earlier self `0x00E2` |
| `move_after_00e2` | An earlier self `0x00E2` and no earlier SetMap |

This page calls the `set_map_without_00e2` blocks seamless. The captures do not
record how the character moved, so that label is INFERRED. Two of the five have
an earlier SetMap in the same capture, and it names the same region, 103. The
other three have no earlier SetMap in their capture.

## MEASURED: block fields

"+4" is the u32 at `0x04`. "Type" is the u16 at `0x24` and "flag" the u16 at
`0x26`.

| Class | Blocks | +4 | Type | Flag | Inside self `0x00CA`..`0x00CC` |
| --- | --- | --- | --- | --- | --- |
| `set_map_without_00e2` | 5 | `0x00000000` | 1 | 0 | all |
| `set_map_after_00e2` | 6 | `0xFFFFFFFF` | 2 (four) or 15 (two) | 1 | all |
| `initial_entry` | 1 | `0x00000000` | 1 | 0 | yes |
| `move_after_00e2` | 2 | `0x00000000` | 2 | 0 | neither |

| Capture | `0x00CE` packet / frame / subevent | SetMap region / zone |
| --- | --- | --- |
| `from_gridania_to_blackshroud.pcapng` | 757 / 237 / 10 | 103 / 150 |
| `gridania_to_coerthas.pcapng` | 594 / 176 / 10 | 103 / 150 |
| `gridania_to_coerthas.pcapng` | 2857 / 846 / 10 | 103 / 152 |
| `moving_around_gridania.pcapng` | 464 / 203 / 11 | 103 / 206 |
| `moving_around_gridania.pcapng` | 3567 / 1251 / 10 | 103 / 155 |

All five are on connection 0. The second `gridania_to_coerthas` block and the
second `moving_around_gridania` block follow an earlier self `0x00CA` in the
same capture. For the other three, no earlier self `0x00CA` was captured.

## MEASURED: client records after each block

The window holds client records in later captured packets on the same
connection. It ends at the packet of the next SetMap or self `0x00E2`, or at
the end of the capture.

- No c2s `0x0007` falls in any seamless window. Those windows span 14.2 to
  358.0 seconds of captured traffic.
- Each of the other nine windows holds exactly one c2s `0x0007` whose u32 at
  `0x04` is `0xFFFFFFFF`. Those windows span 6.6 to 40.2 seconds.
- The `initial_entry` window also holds `0x00000100` and `0x00000102` through
  `0x0000010F` ahead of the `0xFFFFFFFF` record. No other window holds any
  other value.
- All 24 c2s `0x0007` records in the corpus fall in these windows.
- Every window of every class holds c2s `0x00CA` records. The client position
  report therefore continues after a seamless block. Its presence does not
  separate the classes.

## Client routes these records meet

The cited pages own the static facts. They are not capture observations.

- The `0xFFFFFFFF` value matches the record that emitter `0x00586FB0` builds.
  Its two direct call sites are the last stage of the arrival tick and the self
  `0x00CE` type `0x16` arm. The `0x000001xx` values match the stage reports of
  an arrival with type 1 and flag 0. Other builders of `0x0007` are not
  excluded. See
  `xivl-decomp:docs/net/seam-layout-staging.md`, "Arrival records on the wire".
- While the rebuild gate is closed on the self element, a `0x00CE` whose +4 is
  not `0xFFFFFFFF` does not reach its case. A `0x00CE` whose +4 is
  `0xFFFFFFFF` does. See
  `xivl-client-structs:docs/client-architecture.md`, "The per-actor rebuild
  transaction".

## INFERRED: the seamless block is dropped

The five seamless `0x00CE` records sit inside a self bracket with +4 zero. With
the gate closed the client drops such a record, so it starts no arrival and
causes no arrival record. The missing `0x0007` agrees with that. The `initial_entry`
block has the same three field values, and its window holds the stage reports
and the end record.

The inference depends on one link that is not proved. At the repeated self
`0x00CA` of a seam, slot 2 of the implementation that the self element's holder
contains must return true. A retained LuaActorImpl is one sufficient way. See
`xivl-client-structs:docs/client-architecture.md`, "The per-actor rebuild
transaction". A capture does not show client memory. The arrival tick also has
waits, so a missing end record alone does not exclude an arrival that started and did not finish.

The layout side has its own unproved link. At a seam the layout element must
hold the incoming region with byte `+0xBC` clear. See
`xivl-decomp:docs/net/seam-layout-staging.md`, "Seam join".

## Reproduction and limits

Run `python tools/extractors/extract_seam_self_blocks.py` with the captures
restored. Add `--check` to compare bytes. `--check --public-shape` checks input
pins, class assignment, and summary accounting without capture bytes.

The [accounting](derived/accounting.json) holds one row per block. It carries
no actor id, position, or timestamp. The corpus holds no s2c `0x0004`,
`0x000E`, `0x0011`, or `0x00CD`. That absence is limited to these captures and
does not show that nothing replaces the self implementation. The study does not
establish what a server must send or how the client camera behaves.
