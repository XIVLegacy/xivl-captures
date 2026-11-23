# Equip and soul change tail cells

## Result and scope

Every `samples.c2s.0x012d` entry of `derived/payload_samples.json` was
read. Eight have a gear command owner. The
[EventStart joins](../../c2s-012d-event-start/derived/accounting.json) give
all eight the event name `commandRequest` and selector 0.

| Sample index | Capture | Owner | Command | Zone field |
| ---: | --- | --- | ---: | ---: |
| 9 | `change_bodyarmor.pcapng` | `0xa0f02ee9` | 12009 | 244 |
| 10 | `change_helm.pcapng` | `0xa0f02ee9` | 12009 | 244 |
| 11 | `change_helm.pcapng` | `0xa0f02ee9` | 12009 | 244 |
| 12 | `change_to_botanist.pcapng` | `0xa0f02ee9` | 12009 | 150 |
| 13 | `change_to_botanist.pcapng` | `0xa0f02ee9` | 12009 | 150 |
| 27 | `gear_changesoul.pcapng` | `0xa0f02ef1` | 12017 | 244 |
| 28 | `gear_changeweapon.pcapng` | `0xa0f02ee9` | 12009 | 244 |
| 55 | `switch_to_weaver.pcapng` | `0xa0f02ee9` | 12009 | 155 |

## Method

Each sample's `bytes` field is the 16-byte game-message header followed by
the 184-byte payload. The typed tail starts at game-message offset `0x41`,
payload offset `0x31`, and ends at the first `0f` tag that closes a whole
stream. The tag table is the one every published `0x012d` sample decodes
under: `00` a big-endian int32, `05` nil, `07` an item reference of a
big-endian actor dword, a big-endian slot word and the package byte, and `09`
two big-endian 64-bit words. The name field before the tail is zero in
the published bytes, so the event name comes from the joins above.

## Tail cells

Cells are numbered from 1. "Session actor" is the capturing player's actor
id, the same dword as the payload's leading little-endian trigger actor.
"Record id" is a nonzero 64-bit word that differs per item.

| Sample | 1 | 2 | 3 | 4 to 8 | 9 | 10 |
| ---: | --- | --- | --- | --- | --- | --- |
| 9 | item: session actor, slot `0x008c`, package 0 | nil | int 0 | nil | int 11 | record id, 0 |
| 10 | nil | nil | int 0 | nil | int 9 | absent |
| 11 | item: session actor, slot `0x0071`, package 0 | nil | int 0 | nil | int 9 | record id, 0 |
| 12 | item: session actor, slot `0x0004`, package 0 | nil | int 0 | nil | int 1 | record id, 0 |
| 13 | item: session actor, slot `0x0010`, package 0 | nil | int 0 | nil | int 2 | record id, 0 |
| 28 | item: session actor, slot `0x004f`, package 0 | nil | int 0 | nil | int 1 | record id, 0 |
| 55 | item: session actor, slot `0x000f`, package 0 | nil | int 0 | nil | int 1 | record id, 0 |

Sample 27, the soul change, is int 1 followed by eight nils.

Samples 10 and 11 come from one capture, the unequip 10 before the equip
11 by their game-message timestamps. Their ninth cell is the same 9.

## Limits

- Seven 12009 tails and one 12017 tail are a small sample. They show the
  slot numbers 1, 2, 9 and 11 only, and one unequip.
- The tables give the slot numbers the requests carry. Which equipment
  slot each number names is a client script fact outside this corpus.
- The record id and the slot word are session values. Their join to the
  server's item records is outside this study.
