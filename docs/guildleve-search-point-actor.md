# Guildleve search point actor

The eleven search points of the retained Guildleve 12487 observation are
`GuildleveSearchPoint` objects of actor class 1200036. This page records what
the server sends to create one.

The source is `party_battle_leve.pcapng` in `pcap-1.23b`, evidence class
`packet-capture`, 1,429,864 bytes, SHA-256
`6327e5e1f5cbd51a9baaa9bcbacf53ca51c50a98fe4b66ae3e6bdecd9198089f`
([source manifest](../sources/pcap-1.23b/manifest.yaml)). Records below are
server-to-client on main connection 0, sourced by the members `0x45100D46`
through `0x45100D50`. Their lifetimes are listed in the
[observed lifecycle](guildleve-12487-observed-lifecycle.md#associated-object-roster).
Positions are in `derived/spawn_observations.csv`.

## Creation

Member `0x45100D46` is created at frame 180. The frame and subevent below are
that creation's.

| Frame/subevent | Opcode | Observation |
| --- | --- | --- |
| 180/1 | `0x012E` | Talk condition `talkDefault`. |
| 180/2 | `0x016B` | Notice condition `pushCommand`. A second notice condition is `noticeEvent`. |
| 180/4 | `0x016F` | Push circle `pushCommandIn`, radius 3.0, height 30.0, inward, silent. `pushCommandOut` has the same size and is outward. |
| 180/9 | `0x00D6` | Appearance with model 20997. |
| 180/10 | `0x013D` | An all-zero name record. |
| 180/16 | `0x00CC` | Class `GuildleveSearchPoint`, path `/Chara/Npc/Object/GuildleveSearchPoint`, five false controls, then the values below. |
| 181/0 | `0x0136` | Enables `talkDefault`. Further records enable `pushCommandIn` and `pushCommandOut`. |

The class binding's values are `1200036, false, false, 0, 1, "TEST"`. All
eleven members carry the same values. The bonus treasure box of the same
content group carries 1200161 in the first value.

The appearance words of the eleven members are identical. Model 20997 and its
equipment words match the row for actor class 1200036 in the client table
`actorclass_graphic.csv`
(`xivl-client-data:manifests/tables.json`). Class 1200036 therefore accounts for
both the class binding and the appearance.

The first `0x0137` after each class binding sets `charaWork.property[0]` and
`[1]` to 1, `npcWork.pushCommand` to 10004 (two bytes) and
`npcWork.pushCommandPriority` to 12 (one byte).

## Limits

This is one recording of one kill-and-collect leve. It does not show what an
examination does, which point yields which item, or whether other point-search
leves use the same object.
