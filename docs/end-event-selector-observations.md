# EndEvent selector observations

The retail server sent `0x0131` EndEvent with selectors 0, 1 and 5 in the
retained captures. This page counts them, joins each to the client `0x012D`
EventStart of the same name, and records what followed the two client end
requests.

## Source and method

Evidence class: `packet-capture`, source `pcap-1.23b`. All 54 members of the
[source manifest](../sources/pcap-1.23b/manifest.yaml) matched their recorded
SHA-256 before decoding. The decoder is `decode_records` in
`tools/extractors/extract_c2s_battle_engage_order.py`. It yields 126 client
`0x012D` messages, the total of the
[EventStart study](../studies/c2s-012d-event-start/).

Application offsets start after the 16-byte game-message header. For `0x0131`
the selector is the byte at `+0x04`, the event type is the byte at `+0x08` and
the name starts at `+0x09`. For `0x012D` the type is at `+0x10` and the name at
`+0x11`. Each `0x0131` is joined to the earliest unanswered `0x012D` of the same
name in its capture. Records are ordered by completing capture packet.

## Counts

| Selector | Type | Event name | Messages |
| ---: | ---: | --- | ---: |
| 0 | 0 | `commandContent` | 4 |
| 0 | 0 | `commandDefault` | 44 |
| 0 | 0 | `commandForced` | 28 |
| 0 | 0 | `commandJudgeMode` | 5 |
| 0 | 1 | `talkDefault` | 15 |
| 1 | 0 | `commandRequest` | 1 |
| 1 | 2 | `caution` | 1 |
| 1 | 2 | `exit` | 1 |
| 5 | 1 | `talkDefault` | 1 |
| 5 | 5 | `noticeEvent` | 1 |

The type equals the type of the joined `0x012D` in all 101 messages. No message
has selector 2, 3 or 4.

These client starts have no `0x0131` of their name: 18 `commandRequest`, two
`caution`, two `exit` and one `regionChange`, and both type 101 requests.

## Selectors 1 and 5

Main connection 0. Frame and subevent numbers are zero-based and local to one
direction.

| Capture | Direction | Packet | Frame/subevent | Record |
| --- | --- | ---: | --- | --- |
| `gridania_to_coerthas.pcapng` | c2s | 3983 | 1268/0 | `0x012D` type 0 `commandRequest` |
| | s2c | 3985 | 1307/0 | `0x0131` selector 1 type 0 `commandRequest` |
| `party_battle_leve.pcapng` | s2c | 5444 | 3451/0 | `0x0131` selector 5 type 1 `talkDefault` |
| | c2s | 5454 | 1785/3 | `0x012D` type 101 `talkDefault` |
| `war_quest_update2.pcapng` | s2c | 837 | 635/0 | `0x0131` selector 5 type 5 `noticeEvent` |
| | c2s | 838 | 181/0 | `0x012D` type 101 `noticeEvent` |
| | c2s | 838 | 181/1 | `0x012D` type 2 `caution` |
| | c2s | 838 | 181/2 | `0x012D` type 2 `exit` |
| | s2c | 851 | 645/23 | `0x0131` selector 1 type 2 `caution` |
| | s2c | 851 | 645/24 | `0x0131` selector 1 type 2 `exit` |

Before the selector 5 of `party_battle_leve.pcapng`, the last function the
server ran in the talk was `eventTalkGuildleveWarp`. The client had answered it.

Both type 101 requests complete after a selector 5 for the same name, by 0.25
and 0.05 seconds. No `0x0131` of that name follows either one.

INFERRED: selector 0 is the ordinary end. Selector 1 answers a start that the
server does not run. The client routes in
`xivl-decomp:docs/event/npcsay-window-chain.md` ("EndEvent and the client
reply") are consistent with that, because selector 1 takes the cancel slot of
the record and selector 0 takes the completion slot.

## Not established

- The answer to a client end request that arrives before the server ended the
  event. No capture has one.
- Any type 100 request. The captures have none.
- Why the server chose selector 1 for these three starts.
- Whether a joined `0x0131` was caused by the start it is joined to.
