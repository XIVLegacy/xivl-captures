# Monster Position Records Around Monster Attacks

This study reads the server-to-client `0x00cf` MoveActorToPositionPacket
records of monsters around those monsters' own `0x0139` and `0x013a` records
in the 54 captures of `pcap-1.23b`. Names come from xivl-opcodes:opcodes.json
through the [adopted opcode snapshot](../../derived/opcode_names.json).

## Sample

15 monsters in 4 captures have an attack record. 87 records are auto attacks:
62 in `party_battle_leve.pcapng`, 20 in `war_quest_update2.pcapng`, 3 in
`combat_autoattack.pcapng`, and 2 in `combat_skills.pcapng`.

- A monster is admitted by a `/Chara/Npc/Monster/` class path in a `0x00cc`
  record. 9 monsters have one. The other 6 have no `0x00cc` record and are
  admitted because they use a command id that a class-path monster uses.
- An auto record is a `0x0139` or `0x013a` record whose animation dword at
  application offset 0x04 is `0x11001000`. Its command id at offset 0x24 is
  23003 or 23005. The name auto attack is INFERRED from that shape.
- Records with command 21001 or 21002 are mode records, not attacks.
- A position changed when its horizontal distance from the monster's previous
  `0x00cf` record is above 0.05. No record lies between 0 and 0.05.
- moveState is the word at application offset 0x18.

A time is the difference between outer-frame stamps unless it is labelled
capture time. Capture time is the difference between the capture packets that
complete the two frames. Reading the stamp unit as milliseconds is INFERRED
from its agreement with capture time.

## Findings

### Record ahead of an auto attack

- All 87 auto attacks have an earlier `0x00cf` record from the same monster.
  The lead is 0 to 113 ms, median 50 ms. It sits 1 outer frame earlier for 75,
  2 for 11, and in the same frame for 1.
- In capture time the lead is 0 to 396 ms, and 68 of the records complete in
  the same capture packet as the attack.
- 86 of those records repeat the position of the record before them. The
  other one has no earlier record to compare. No record ahead of an auto
  attack changes position.
- Of the 86, 34 change the rotation value and 52 repeat it.
- moveState on the 87 records is 0 for 46 and 2 for 41.

### Next position change

- After 42 auto attacks the capture holds a later position change by the same
  monster. After the other 45 it holds none.
- For 18 of the 42 the change precedes the monster's next auto attack. Those
  delays are 0 to 41 ms for 5, 974 to 1396 ms for 11, and 8701 and 21867 ms
  for 2. The distances are 0.156 to 6.819.
- For 4 of the 42 the monster has no later auto attack to compare against.

### Position change spacing

- 42 of 845 records with a predecessor change position. 38 carry moveState 2,
  3 carry moveState 1, and 1 carries moveState 0.
- 31 pairs of successive changes belong to one monster. 17 of them have no
  auto attack between. 14 of those 17 are 956 to 1333 ms apart. The others are
  2041, 2376, and 3085 ms apart.
- The 38 changed distances under moveState 2 run from 0.156 to 15.0.

### Records without a position change

- moveState 2 does not imply a position change. 244 records carry moveState 2
  and repeat the previous position. Their interval from the previous record
  has a median of 787 ms.
- 557 records carry moveState 0 and repeat the position, with a median
  interval of 1149 ms.

### Auto attack interval

- 72 auto attacks have a later auto attack by the same monster. The interval
  is 4041 to 26646 ms, median 4630 ms.
- 45 of those pairs have no position change, other attack record, or mode
  record between. Their interval is 4041 to 5169 ms, median 4550 ms. In
  capture time it is 3972 to 5183 ms, median 4619 ms.

[Attack rows](derived/attacks.csv) and [position rows](derived/positions.csv)
cite capture, packet, frame, and sub-event. Frames and sub-events count from 0
in one direction of one connection. Packets count from 1.
[Accounting](derived/accounting.json) holds the counts and distributions.

## Claim tiers

STATIC claims are read or counted directly from the pinned capture bytes.
INFERRED claims read a pattern as a rule. UNPROVED items have no supporting
record.

| Claim | Tier | Locator |
|---|---|---|
| A same-position `0x00cf` precedes 86 of 87 auto attacks within 113 ms | STATIC | `prior` |
| Next position change delays and distances | STATIC | `next_change` |
| Position change spacing and moveState counts | STATIC | `cadence` |
| Auto attack intervals | STATIC | `attack_interval` |
| Stamp deltas are milliseconds | INFERRED | `attack_interval.all_ms` against `attack_interval.all_capture_ms` |
| Animation `0x11001000` marks an auto attack | INFERRED | `attacks.csv`, `class` |
| The 6 actors admitted by a shared command id are monsters | INFERRED | `attacks.csv`, `admission` |
| The server sends a position record with each auto attack | INFERRED | `prior` |
| These monsters repeat an uninterrupted auto attack every 4 to 5 seconds | INFERRED | `attack_interval.quiet_sorted_ms` |
| Meaning of each moveState value | UNPROVED | none |
| Range, chase, or hold rule behind a position change | UNPROVED | none |
| Interval or cadence per monster kind or weapon delay | UNPROVED | none |

## Limits

- The sample is small and comes from 4 captures, mostly one party battle.
  Rows from one monster are not independent.
- Each capture holds what one client received. A missing later record can mean
  the capture ended, the monster died, or nothing was sent.
- The study does not join player positions, so it says nothing about the
  distance to a target.
- The same monsters have 11 `0x00ce` records, all in
  `party_battle_leve.pcapng`. Position changes carried by them are not counted.

Regenerate with `python tools/extractors/extract_monster_attack_motion.py`.
Use `--check` to compare regenerated bytes and `--public-shape` to validate
retained products without the captures.
