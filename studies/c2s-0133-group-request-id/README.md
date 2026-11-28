# Client Group Request 0x0133 Id

This study relates the eight-byte group id of the client-to-server `0x0133`
request to the ids of earlier server-to-client `0x017C` group headers. It
covers every c2s `0x0133` message in the 54 captures of `pcap-1.23b`, read
from capture bytes before any text scrubbing. This opcode is unrelated to s2c
`0x0133`. Evidence class: packet-capture.

Offsets are application offsets. They start after the 16-byte subevent header
and the 16-byte game-message prefix.

## Findings

- All 270 requests are on the main lane with a 72-byte subevent and a 40-byte
  application payload.
- The id at `0x00` equals, in all 64 bits, the id at `0x28` of a `0x017C`
  header completed earlier on the same connection in 269 of 270 requests.
- No request matches only after masking with `0x80FFFFFFFFFFFFFF`. No request
  without a full match shares the low 56 bits with an earlier `0x28` field.
- A masked comparison holds for 14 requests. Each has high byte `0x80`, which
  the mask leaves unchanged. The other 255 matched requests carry the header
  high byte as it is. Bits 56 to 62 of those ids are not all zero, so the
  mask would produce an id the client did not send.
- All 270 requests hold the six ASCII bytes `/_init` at `0x08` through `0x0d`.
  Bytes `0x0e` through `0x27` are zero. The capture bytes do not establish
  what the text means to the client or server.

| Header group type | Request high byte | Requests equal to the full header id |
| --- | --- | --- |
| 10001 | `0x80` | 1 |
| 10002 | `0x24` | 3 |
| 10002 | `0x25` | 77 |
| 10002 | `0x26` | 104 |
| 10002 | `0x28` | 57 |
| 10002 | `0x2B` | 13 |
| 30001 | `0x28` | 1 |
| 50001 | `0x80` | 1 |
| 80001 | `0x80` | 12 |

The high byte is a wire value. These counts do not assign it a meaning or make
it a function of the group type.

The remaining request is at capture packet 838 of `war_quest_update2.pcapng`.
Its high byte is `0x80`. No `0x017C` header in that capture carries its id at
either offset. One later s2c `0x017A` on the same connection starts with the
same eight bytes.

## The two header id fields

The `0x017C` header has eight-byte fields at `0x18` and `0x28`. They differ in
292 of 365 headers. The request follows the field at `0x28`. It also equals an
earlier field at `0x18` in only 3 requests. Compare against `0x28`.

## What the published samples change

Do not read ids or the text area of c2s `0x0133` from
[payload samples](../../derived/payload_samples.json). The
[payload sampler](../../tools/extractors/extract_payload_samples.py) zero-fills
a whole run of printable ASCII bytes when the run holds four or more
consecutive letters. `/_init` meets that rule. A printable id byte directly
before it belongs to the same run, although it is binary data and not text.

| Request high byte | Application bytes the sampler zeroes | Requests |
| --- | --- | --- |
| `0x24` | `0x06` through `0x0d` | 3 |
| `0x25`, `0x26`, `0x28`, `0x2B` | `0x07` through `0x0d` | 252 |
| `0x80` | `0x08` through `0x0d` | 15 |

In the 38 published request samples, every byte from `0x08` is zero. The byte
at `0x07` is zero in 25 of them although no capture request has a zero high
byte. A request id that appears to have bits 56 to 62 cleared in the samples
is a product of this scrub. For the `0x24` requests the byte at `0x06` is also
lost.

The sampler changes neither header id field in any of the 365 `0x017C`
messages it reads. Comparing a scrubbed request sample with a header sample
therefore produces a false difference. The same rule applies to any binary
byte that touches a text run in another payload sample.

## Reproduction and limits

Run `python tools/extractors/extract_c2s_0133_group_request_id.py` with the
captures restored. Add `--check` to compare bytes. `--check --public-shape`
checks input pins, retained accounting, and the shape of the published samples
without capture bytes.

The [accounting](derived/accounting.json) holds counts by capture, group type
and high byte, plus the scrubbed offsets. It carries no group id, actor id, or
timestamp. A header counts as earlier only when its frame completes in an
earlier captured TCP packet on the same connection.

The study does not establish when the client sends a request, how often it
repeats one, or what a server requires. A missing request is not evidence that
the client never sends one.
