# Client Equip and Soul Change 0x012D Tails

The published payload samples hold eight client-to-server `0x012d` messages
whose owner is a gear command. Seven have owner `0xa0f02ee9`, the static
actor of command 12009, and one has owner `0xa0f02ef1`, command 12017. An
equip tail carries the bag item first and the equipment slot number ninth,
then the item's record pair. The helm unequip carries the slot number alone.

The [evidence map](derived/evidence-map.md) owns the sample indices, the
cell tables and the limits. The source is
[`pcap-1.23b`](../../sources/pcap-1.23b/manifest.yaml), evidence class
`packet-capture`, read through
[`derived/payload_samples.json`](../../derived/payload_samples.json). The
event name and selector of each message come from the
[EventStart joins](../c2s-012d-event-start/derived/accounting.json).
